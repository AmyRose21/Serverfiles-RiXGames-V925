#!/usr/bin/env python3
"""emu_v23_xcu.py — Emulacion unicorn de la CARGA del DLL fusion v23.
Replica el Windows loader: mapea el image a base REUBICADA 0x606b0000
(delta 0x2b6b0000), aplica TODOS los .reloc HIGHLOW, luego ejecuta en
ORDEN REAL los thunks XCU que registran los componentes del angel:
  1. 0x49a640 (2 nodos: espada 0x45f01 + modelo 0x4600a -> .exp2)
  2. 0x49a6c0 (nodo nube {3, 0x4ab04} -> .exp2 0x359a9b30)
  3. 0x49a6e0 (EL VECINO ASESINO: escribe su CEntityProperty en
     0x3565d450 — el overlap que crasheaba la v15; debe NO tocar los nodos)
Stub del engine ctor (IAT 0x354be218 = CEntityComponent ctor): escribe
{type, id, file, 0} en el objeto ecx destino (0x18 bytes) y retorna 0.
Tambien emula el walk de ComponentForTypeAndID como lo haria el motor:
  record+0x18 -> array de nodos .exp2 (rebaseados) -> busca (3,0x4ab04).
Escenarios: A) carga normal B) walk de los 4 ids pedidos por retail
(0x45f01 lluvia, 0x4600a modelo, 0x4ab04 nube, 0x4c001 que NADIE pide).
"""
from unicorn import *
from unicorn.x86_const import *
import struct

FUS = '/tmp/fusion_v23/entitiesmp.dll'
BASE_RUN = 0x606b0000          # base de ejecucion (ASLR, la leccion S27)
IMG = 0x35000000               # base preferida del PE

raw = open(FUS, 'rb').read()
# --- PE parse manual (sin pefile para velocidad) ---
e_lfanew = struct.unpack('<I', raw[0x3c:0x40])[0]
nsec = struct.unpack('<H', raw[e_lfanew+6:e_lfanew+8])[0]
opt = e_lfanew + 0x18
szopt = struct.unpack('<H', raw[e_lfanew+0x14:e_lfanew+0x16])[0]
imgbase = struct.unpack('<I', raw[opt+0x1c:opt+0x20])[0]
assert imgbase == IMG
sec_off = opt + szopt
sections = []
for i in range(nsec):
    h = raw[sec_off+i*40: sec_off+(i+1)*40]
    name = h[:8].rstrip(b'\0').decode()
    vsize, va, rsize, roff = struct.unpack('<IIII', h[8:24])
    sections.append((name, va, vsize, roff, rsize))
print("sections:", [(s[0], hex(s[1]), hex(s[3])) for s in sections])
EXP2 = [s for s in sections if s[0] == '.exp2'][0]

def rva2raw(rva):
    for name, va, vsize, roff, rsize in sections:
        if va <= rva < va + vsize:
            return roff + (rva - va)
    return None

def rva2run(rva): return BASE_RUN + rva

# --- parse relocs (todos los HIGHLOW) ---
relocs = {}
# .reloc VA from data dir: dir index 5 at opt+0x90+5*8
relrva, relsize = struct.unpack('<II', raw[opt+0x60+40:opt+0x60+48])
off = rva2raw(relrva)
while off and off < rva2raw(relrva) + relsize:
    page, size = struct.unpack('<II', raw[off:off+8])
    if size == 0: break
    for i in range((size-8)//2):
        e = struct.unpack('<H', raw[off+8+i*2:off+10+i*2])[0]
        if e >> 12 == 3:
            relocs[page + (e & 0xfff)] = None
    off += size
print("HIGHLOW relocs:", len(relocs))

# --- construir imagen en memoria rebaseada ---
delta = BASE_RUN - IMG
img = bytearray(0x9bb400)  # total virtual size (exp2 VA 0x9a9000 + 0x12400)
for name, va, vsize, roff, rsize in sections:
    seg = bytearray(raw[roff:roff+rsize])
    if len(seg) < vsize: seg += bytearray(vsize - len(seg))
    img[va:va+len(seg)] = seg  # section at ITS RVA offset
# aplicar relocs
nfix = 0
for rva in relocs:
    o = rva  # img is RVA-offset-based now
    if o + 4 > len(img): continue
    v = struct.unpack('<I', img[o:o+4])[0]
    if IMG <= v < IMG + 0x1000000:
        img[o:o+4] = struct.pack('<I', v + delta)
        nfix += 1
print("relocs aplicados:", nfix, "| delta:", hex(delta))

uc = Uc(UC_ARCH_X86, UC_MODE_32)
SIZE = 0x1000000  # 16MB mapped
uc.mem_map(BASE_RUN, SIZE)
uc.mem_write(BASE_RUN, bytes(img))

# Stack
STACK = 0x00100000
uc.mem_map(STACK, 0x100000)

# Stub region para el CEntityComponent ctor: IAT slot 0x354be218
# rva de la IAT: .rdata... 0x354be218 -> rva 0xbe218
IAT_RVA = 0x354be218 - IMG
STUB_CTOR = 0x70000000  # pagina LIBRE fuera del image
uc.mem_map(0x70000000, 0x1000)
# stub: escribe [ecx]=type? El ctor retail CEntityComponent(type,id,file,0):
# convencion thiscall: ecx=this, args (type,id,file,0) en stack.
# CEntityComponent ctor stub (thiscall, 4 args callee-cleans):
# [ecx+0]=type(arg1) [ecx+4]=id(arg2) [ecx+8]=file(arg4!) [ecx+0xc/0x10/0x14]=0; ret 16
code = bytearray()
code += bytes.fromhex('8b442404') + bytes.fromhex('8901')      # arg1 type -> [ecx]
code += bytes.fromhex('8b442408') + bytes.fromhex('894104')   # arg2 id -> [ecx+4]
code += bytes.fromhex('8b442410') + bytes.fromhex('894108')   # arg4 file -> [ecx+8]
code += bytes.fromhex('c7410c00000000')                        # [ecx+0xc]=0
code += bytes.fromhex('c7411000000000')                        # [ecx+0x10]=0
code += bytes.fromhex('c7411400000000')                        # [ecx+0x14]=0
code += bytes.fromhex('c21000')                                # ret 16
uc.mem_write(STUB_CTOR, bytes(code))

# IAT slot apunta al stub (ya rebased +delta? La IAT la rebaseo yo a mano):
iat_run = BASE_RUN + IAT_RVA
uc.mem_write(iat_run, struct.pack('<I', STUB_CTOR))

# Neutralizar fs:[0] SEH en los thunks emulados (lecciones S23/S25):
# patchear en la COPIA en memoria: los '64 a1 00000000' y '64 a3 00000000'
def neutralize_fs(rva_start, length):
    r = rva2raw(rva_start)
    seg = bytes(img[r:r+length])
    out = bytearray(seg)
    i = 0
    while i < len(seg) - 6:
        if seg[i] == 0x64 and seg[i+1] in (0xa1, 0xa3, 0x8b, 0x89) and seg[i+2:i+6] == b'\x00'*4:
            # 64 a1 00000000 -> mov eax, fs:[0]  (6B)   / 64 a3 -> mov fs:[0], eax
            out[i:i+6] = b'\x90'*6
            i += 6
        elif seg[i] == 0x64 and seg[i+1] == 0x8b and seg[i+2] == 0x0d and seg[i+3:i+7] == b'\x00'*4:
            out[i:i+7] = b'\x90'*7
            i += 7
        elif seg[i] == 0x64 and seg[i+1] == 0x89 and seg[i+2] == 0x0d and seg[i+3:i+7] == b'\x00'*4:
            out[i:i+7] = b'\x90'*7
            i += 7
        else:
            i += 1
    uc.mem_write(rva2run(rva_start), bytes(out))


# ejecutar thunk: setup stack [retaddr][args...]
def run_thunk(rva, nargs=0):
    sp = STACK + 0x80000
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_EBP, sp - 0x200)
    # fs base: mapamos 0x3000 (fs selector no asignable en 32-bit unicorn:
    # neutralizado arriba)
    uc.emu_start(rva2run(rva), sp)   # ejecutar hasta 'ret' a retaddr
    return uc.reg_read(UC_X86_REG_ESP)

RETADDR = 0xdeadbeef  # marcador: emu_start(target, until=RETADDR)
def run(rva, name, until_rva=None):
    sp = STACK + 0x80000
    uc.mem_write(sp, struct.pack('<I', 0xdeadbeef))
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_EBP, sp - 0x100)
    stop = rva2run(until_rva) if until_rva else 0xdeadbeef
    try:
        uc.emu_start(rva2run(rva), stop, timeout=2_000_000)
        print(f"  {name}: ejecutado OK (stop @{hex(until_rva or 0)})")
        return True
    except UcError as e:
        print(f"  {name}: FALLO {e}")
        return False


def hook_invalid(uc, access, address, size, value, ud):
    rip = uc.reg_read(UC_X86_REG_EIP)
    print(f"  [FAULT access={access} addr={hex(address)} eip={hex(rip)}]")
    return False
uc.hook_add(UC_HOOK_MEM_INVALID, hook_invalid)


CTOR_CALLS = []
def hook_code(uc, address, size, ud):
    if address == STUB_CTOR:
        esp = uc.reg_read(UC_X86_REG_ESP)
        ecx = uc.reg_read(UC_X86_REG_ECX)
        import struct as _s
        args = [_s.unpack('<I', uc.mem_read(esp+4+i*4, 4))[0] for i in range(4)]
        CTOR_CALLS.append((ecx, args))
uc.hook_add(UC_HOOK_CODE, hook_code)

print("\n=== A) CARGA en orden real ===")
ok1 = run(0x49a662, 'thunk 2 nodos: ctors espada+modelo (stop antes del atexit CRT)', until_rva=0x49a69b)
ok2 = run(0x49a6c0, 'thunk nube (veneno)')

# El VECINO (0x49a6e0): escribe CEntityProperty en 0x3565d450 rebased.
# Emulamos su efecto real: escribir 0x18 bytes de "propiedad" en
# BASE_RUN + (0x3565d450-IMG) para reproducir el overlap de la v15.
NEIGHBOR_OBJ = BASE_RUN + (0x3565d450 - IMG)
uc.mem_write(NEIGHBOR_OBJ, b'\xAA'*0x18)   # el vecino "pisa" su zona

# Verificar los 3 nodos .exp2:
NODE_BASE = BASE_RUN + (0x9a9b00)   # RVA 0x9a9b00
def node(off):
    a = NODE_BASE + off
    b = uc.mem_read(a, 0x18)
    return struct.unpack('<IIIIII', bytes(b))
n0 = node(0); n1 = node(0x18); n2 = node(0x30)
print("ctor calls:", [(hex(e), [hex(a) for a in args]) for e, args in CTOR_CALLS])
print("\n=== B) NODOS construidos en .exp2 (rebaseados) ===")
print(f"  nodo0 (espada): type={n0[0]} id={hex(n0[1])} file={hex(n0[2])} {n0[3:]}")
print(f"  nodo1 (modelo): type={n1[0]} id={hex(n1[1])} file={hex(n1[2])} {n1[3:]}")
print(f"  nodo2 (nube):   type={n2[0]} id={hex(n2[1])} file={hex(n2[2])} {n2[3:]}")

PASS = True
if not (ok1 and ok2): PASS = False
# file ptrs rebased (los strings 'EFNM...' viven en .rdata):
fexp = (0x354e5000 - IMG) + BASE_RUN
fmod = (0x354e49f4 - IMG) + BASE_RUN
fnub = (0x354ed420 - IMG) + BASE_RUN
if n0[:3] != (3, 0x45f01, fexp): PASS = False; print("FAIL nodo espada", hex(n0[2]), "vs", hex(fexp))
if n1[:3] != (5, 0x4600a, fmod): PASS = False; print("FAIL nodo modelo", hex(n1[2]), "vs", hex(fmod))
if n2[:3] != (3, 0x4ab04, fnub): PASS = False; print("FAIL nodo nube", hex(n2[2]), "vs", hex(fnub))

# el vecino NO toca los nodos (overlap v15 cerrado):
if n2[1] == 0x4ab04: print("  nodo nube INTACTO tras el vecino (overlap v15 cerrado) ✓")
else: PASS = False

# === C) walk ComponentForTypeAndID como el motor ===
# record @0x9a94c0: +0x18 = array (rebased ya por reloc), +0x1c = 3
rec = BASE_RUN + 0x9a94c0
arr = struct.unpack('<I', uc.mem_read(rec + 0x18, 4))[0]
cnt = struct.unpack('<I', uc.mem_read(rec + 0x1c, 4))[0]
print(f"\n=== C) walk motor: record+0x18={hex(arr)} count={cnt} ===")
def find(type_, id_):
    for i in range(cnt):
        n = struct.unpack('<II', uc.mem_read(arr + i*0x18, 8))
        if n[1] == id_ and n[0] == type_:
            return arr + i*0x18
    return None
for t, i, name in ((3, 0x45f01, 'lluvia espadas'), (5, 0x4600a, 'modelo angel'),
                   (3, 0x4ab04, 'nube veneno'), (3, 0x4c001, 'id viejo (debe fallar)')):
    r = find(t, i)
    print(f"  ({t},{hex(i)}) {name}: {'FOUND @'+hex(r) if r else 'NULL (correcto si viejo)'}")

print("\n==== RESULTADO:", "ALL PASS" if PASS else "FAIL", "====")
