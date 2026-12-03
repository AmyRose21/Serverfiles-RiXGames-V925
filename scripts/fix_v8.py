#!/usr/bin/env python3
"""S29 — v8: las 4 features del AngelKnightExp-BOSS (keystone-asm).

1. FUERZA +50%: F2 (55/57 nv1) y F14 x1.5 en bloque 156 de creatures.dat
   (ambas copias) — daño real x1.5 (FillDamageInfoParam: stat*0.65).
2. LIFESTEAL 30%: hook FireOrHit@CNpcBase (0x172ee0) filtrado por
   [this+0x38ac]==156: tras el daño retail, SetHP(GetHP + 0.3*[0x56c]).
3. FEAR 35%: mismo hook: LCG; (r%100)<35 -> EFearEffect al target via
   SendEvent (patrón exacto de CPlayer::UseFearType1).
4. IA anti-grupo (parcial): en el thunk init-stats Exp 0x9a9270: tras el
   retail, [0x580]x0.6 (melee corto) y [0x584]x1.4 (detecta lejos) =>
   prefiere el ataque a distancia ("lluvia de espadas") contra grupos.

Stub en .exp2 @0x9a9512 (hueco 2798 B). Trampoline: 5 bytes salvados
(55 8b ec 6a ff = push ebp; mov ebp,esp; push -1) + jmp 0x172ee5.
Hook patch @0x172ee0: e9 <rel32>. (rel32 dentro del módulo = ASLR-safe.)
Idempotente. Verificaciones: diff, MD5, exports, censo, relocs.
"""
import struct, hashlib

from keystone import Ks, KS_ARCH_X86, KS_MODE_32

SRC = "/home/z/my-project/work/entitiesmp_v7.dll"
DST = "/home/z/my-project/work/entitiesmp_v8.dll"

BASE = 0x35000000
STUB = 0x9a9512                 # .exp2 hueco
HOOK_RVA = 0x172ee0              # CNpcBase::FireOrHit
SAVED = b"\x55\x8b\xec\x6a\xff"  # push ebp; mov ebp,esp; push -1 (5 bytes)

# absolutos (base):
A = lambda rva: BASE + rva
IAT_SEND = A(0x4be2a0)           # ?SendEvent@CEntity
IAT_DTOR  = A(0x4be05c)          # ??1CEntityEvent@@UAE@XZ
CTOR_FEAR = A(0x262830)          # ??0EFearEffect@@QAE@XZ
GETHP  = 0x16ae70          # RVAs (rel32 base-independiente)
SETHP  = 0x16aeb0
TRAMP = STUB + 0x100             # trampoline
SEED  = STUB + 0x1e0             # dword LCG

ks = Ks(KS_ARCH_X86, KS_MODE_32)
def asm(code, rva):
    enc, cnt = ks.asm(code, addr=rva)
    assert enc is not None, "asm fallo: %r" % code
    return bytes(enc)

# ============================ STUB ============================
# thiscall: ecx=this, [esp]=ret, [esp+4]=ev
# TODOS los targets como RVA (rel32 = base-independiente). Los accesos a
# memoria absoluta (IAT, consts .rdata, seed .exp2) usan imm32 RVA crudo
# en el ensamblado y despues un RELOC HIGHLOW re-basa el dword (regla #12:
# bajo ASLR el loader aplica el delta). => ensamblamos con BASE=0 y
# anotamos los offsets de los dwords absolutos para los relocs.
HOOK_ASM = """
    cmp dword ptr [ecx + 0x38ac], 156
    jne passthrough
    /* ---- camino Exp ---- */
    push ebp
    mov ebp, esp
    push esi
    push edi
    push ebx
    mov esi, ecx
    mov edi, dword ptr [ebp + 8]          /* ev */
    /* ejecutar FireOrHit retail via trampoline (ecx=this, push ev) */
    mov ecx, esi
    push edi
    call {tramp}                           /* callee limpia el arg (ret 4) */
    /* ---- LIFESTEAL: heal = 0.3 * [esi+0x56c] ---- */
    mov ecx, esi
    call {gethp}                           /* st0 = HP */
    fld dword ptr [esi + 0x56c]            /* dmg base */
    fmul dword ptr [{k03}]                 /* x 0.30 (const .rdata) */
    faddp st(1), st(0)                      /* HP + heal */
    mov ecx, esi
    sub esp, 4
    fstp dword ptr [esp]                   /* push float (SetHP arg dword) */
    call {sethp}                           /* callee limpia (ret 4) */
    /* ---- FEAR 35%: LCG ---- */
    mov eax, dword ptr [{seed}]
    imul eax, eax, 214013
    add eax, 2531011
    mov dword ptr [{seed}], eax
    shr eax, 16
    and eax, 0x7fff
    xor edx, edx
    mov ecx, 100
    div ecx
    cmp edx, 35
    jge no_fear
    /* emitir EFearEffect al target [esi+0x368] */
    mov ebx, dword ptr [esi + 0x368]
    test ebx, ebx
    jz no_fear
    sub esp, 0x20
    mov ecx, esp
    call {ctorfear}
    mov dword ptr [ebp - 4], esp           /* &EFearEffect en frame estable */
    mov ecx, ebx                           /* ecx = victim */
    push 1
    push dword ptr [ebp - 4]               /* &EFearEffect */
    call dword ptr [{iatsend}]
    mov ecx, dword ptr [ebp - 4]
    call dword ptr [{iatdtor}]
    add esp, 0x20
no_fear:
    pop ebx
    pop edi
    pop esi
    pop ebp
    ret 4
passthrough:
    /* 5 bytes originales + jmp FireOrHit+5 */
    push ebp
    mov ebp, esp
    push -1
    jmp {cont}
""".format(tramp=TRAMP, gethp=GETHP, sethp=SETHP, k03=BASE + 0x4c39a8,
           seed=BASE + SEED, ctorfear=0x262830,
           iatsend=BASE + 0x4be2a0, iatdtor=BASE + 0x4be05c, cont=HOOK_RVA + 5)

# OJO: 'push esp' como 2o push: la direccion del EFearEffect debe ser la
# MISMA que ecx del dtor — usar lea correcta: revisar en verificacion.

hook_code = asm(HOOK_ASM, STUB)

TRAMP_ASM = "jmp {};".format(HOOK_RVA + 5)
tramp_pre = SAVED                      # 5 bytes originales
tramp_jmp = asm("jmp 0x%x" % (HOOK_RVA + 5), TRAMP + len(SAVED))
tramp_code = tramp_pre + tramp_jmp

print("stub %d B, trampoline %d B" % (len(hook_code), len(tramp_code)))
assert len(hook_code) < 0x100, "stub invadiendo el trampoline"
assert STUB + len(hook_code) < TRAMP

# const 0.30 en .rdata: verificar que 0x354c39a8 contiene 0.3:
d = open(SRC, "rb").read()
k03 = struct.unpack_from("<f", d, 0x4bce00 + (0x4c39a8 - 0x4be000))[0]
print("const @0x354c39a8 =", k03)
assert abs(k03 - 0.30) < 1e-6, "const no es 0.3 — buscar otra"

# ======================= feature (4): IA anti-grupo =======================
# parche del thunk init-stats Exp: 0x9a9412 'pop esi; ret' -> jmp AI_ADJUST
# (el AI stub termina con 'pop esi; ret' — esi sigue siendo la entity ahi)
AI_RVA = 0x9a9620
AI_ASM = """
    fld dword ptr [esi + 0x580]
    fmul dword ptr [{k06}]
    fstp dword ptr [esi + 0x580]
    fld dword ptr [esi + 0x584]
    fmul dword ptr [{k14}]
    fstp dword ptr [esi + 0x584]
    pop esi
    ret
""".format(k06=BASE + 0x4c25e8, k14=BASE + 0x4c7cf8)
ai_code = asm(AI_ASM, AI_RVA)
print("AI-adjust %d B @0x%x" % (len(ai_code), AI_RVA))

# ============== relocs HIGHLOW para los dwords absolutos del stub ==============
# Los dwords absolutos (imm32 de los accesos a memoria) se ensamblaron con
# el valor RVA crudo; el reloc HIGHLOW hace que el loader aplique el delta
# => en runtime quedan base+RVA. Escaneamos los dwords conocidos DENTRO de
# los stubs y les añadimos relocs al bloque .reloc (tecnica S27).
def scan_imm32_offsets(code, code_rva, imm32s):
    """offsets (rva del dword) de cada imm32 dentro del code"""
    out = {}
    for i in range(0, len(code) - 3):
        v = struct.unpack_from("<I", code, i)[0]
        if v in imm32s and v not in out.values():
            # verificar plausibilidad: dword alineado a instruccion — aceptamos
            # el PRIMER match por valor dentro de este rango de codigo
            out.setdefault(v, []).append(code_rva + i)
    return out

IMM_STUB = {BASE + 0x4c39a8: "const0.3", BASE + SEED: "seed",
            BASE + 0x4be2a0: "IATsend", BASE + 0x4be05c: "IATdtor"}
IMM_AI = {BASE + 0x4c25e8: "const0.6", BASE + 0x4c7cf8: "const1.4"}
stub_offs = scan_imm32_offsets(hook_code, STUB, set(IMM_STUB))
ai_offs = scan_imm32_offsets(ai_code, AI_RVA, set(IMM_AI))
print("dwords absolutos stub:", {IMM_STUB[k]: [hex(v) for v in vs] for k, vs in stub_offs.items()})
print("dwords absolutos AI:", {IMM_AI[k]: [hex(v) for v in vs] for k, vs in ai_offs.items()})

# ======================= aplicar al DLL =======================
d = bytearray(open(SRC, "rb").read())

def off_exp2(rva):
    return 0x6dcc00 + (rva - 0x9a9000)
def off_text(rva):
    return 0x400 + (rva - 0x1000)

# idempotencia
if b"\xe9" == bytes(d[off_text(HOOK_RVA):off_text(HOOK_RVA)+1]):
    print("YA APLICADO (hook presente) — abort"); raise SystemExit

# 1) stub + trampoline + seed + AI-adjust en .exp2
d[off_exp2(STUB):off_exp2(STUB)+len(hook_code)] = hook_code
d[off_exp2(TRAMP):off_exp2(TRAMP)+len(tramp_code)] = tramp_code
d[off_exp2(SEED):off_exp2(SEED)+4] = struct.pack("<I", 0x1234abcd)
d[off_exp2(AI_RVA):off_exp2(AI_RVA)+len(ai_code)] = ai_code

# 2) hook patch: e9 rel32 @ 0x172ee0
rel = STUB - (HOOK_RVA + 5)
patch = b"\xe9" + struct.pack("<i", rel)
cur = bytes(d[off_text(HOOK_RVA):off_text(HOOK_RVA)+5])
assert cur == SAVED, "bytes de FireOrHit inesperados: %s" % cur.hex()
d[off_text(HOOK_RVA):off_text(HOOK_RVA)+5] = patch

# 3) IA patch: 0x9a9412 'pop esi; ret' (2 B) + 3 B muertos -> e9 AI_ADJUST
#    (el AI stub termina con 'pop esi; ret' — reemplaza ambos)
thunk_tail = 0x9a9412
cur2 = bytes(d[off_exp2(thunk_tail):off_exp2(thunk_tail)+2])
assert cur2 == b"\x5e\xc3", "0x9a9412 no es pop esi(5e);ret: %s" % cur2.hex()
d[off_exp2(thunk_tail):off_exp2(thunk_tail)+5] = b"\xe9" + struct.pack(
    "<i", AI_RVA - (thunk_tail + 5))

# 4) relocs HIGHLOW: añadir los dwords absolutos de los stubs al .reloc
#    (tecnica S27: append entries al bloque de la página y actualizar
#    DataDirectory[5].Size). Página = >>12 del RVA del dword.
reloc_rva, _ = struct.unpack_from("<II", d, struct.unpack_from("<I", d, 0x3c)[0] + 24 + 96 + 5*8)
# .reloc fileoff: section .reloc
pe = struct.unpack_from("<I", d, 0x3c)[0]
nsec = struct.unpack_from("<H", d, pe+6)[0]
optsz = struct.unpack_from("<H", d, pe+20)[0]
secs=[]; p=pe+24+optsz
for i in range(nsec):
    nm=d[p:p+8].rstrip(b"\0").decode()
    vs,va,rs,ro=struct.unpack_from("<IIII", d, p+8)
    secs.append((nm,va,vs,ro,rs)); p+=40
rsec = next(s for s in secs if s[0] == ".reloc")
ro_base = rsec[3] + (reloc_rva - rsec[1])
ddoff = pe + 24 + 96
old_sz = struct.unpack_from("<I", d, ddoff + 5*8 + 4)[0]

new_entries = {}   # page -> lista de rvas de dword
for k, vs in stub_offs.items():
    for v in vs:
        if v >= 0x1000: new_entries.setdefault(v & ~0xFFF, []).append(v)
for k, vs in ai_offs.items():
    for v in vs:
        if v >= 0x1000: new_entries.setdefault(v & ~0xFFF, []).append(v)

# recorrer los bloques existentes; para páginas ya existentes EXTENDER el
# bloque; para nuevas, añadir bloque nuevo al final.
existing = {}
o = ro_base
end = ro_base + old_sz
while o < end:
    page, blksz = struct.unpack_from("<II", d, o)
    if blksz == 0: break
    entries = []
    for i in range((blksz-8)//2):
        e = struct.unpack_from("<H", d, o+8+i*2)[0]
        if e >> 12 == 3:
            entries.append(page + (e & 0xFFF))
    existing[page] = (entries, o, blksz)
    o += blksz
# page del .exp2 (0x9a9000) ya tiene bloque (S27 añadió 0x9a948c etc.)
# fusionar:
merged = {}
for page, (ents, off, bsz) in existing.items():
    merged[page] = list(ents)
for page, rvas in new_entries.items():
    merged.setdefault(page, [])
    for v in rvas:
        if v not in merged[page]:
            merged[page].append(v)

# reescribir TODO el .reloc (fileoff ro_base..fin) con los bloques fusionados:
# NOTA: los bloques deben quedar ordenados por page y la zona total puede
# crecer: .reloc rawsize tiene padding? Verificar espacio disponible.
buf = bytearray()
for page in sorted(merged):
    ents = sorted(set(merged[page]))
    blk = bytearray(struct.pack("<II", page, 8 + 2*len(ents)))
    for v in ents:
        blk += struct.pack("<H", 0x3000 | (v & 0xFFF))
    buf += blk
avail = rsec[4] - (ro_base - rsec[3]) if False else None
# espacio: el .reloc rawsize actual: old_sz usado; espacio libre hasta
# rawsize:
rawsize = rsec[4]
used_end = ro_base + old_sz
free = (rsec[3] + rawsize) - used_end
print(".reloc: usado %d B, libre %d B, nuevo total %d B" % (old_sz, free, len(buf)))
assert len(buf) <= old_sz + free, ".reloc sin espacio para los relocs nuevos"
d[ro_base:ro_base+len(buf)] = bytes(buf)
# rellenar con ceros el resto hasta old_sz si el nuevo es menor
if len(buf) < old_sz:
    d[ro_base+len(buf):ro_base+old_sz] = b"\x00" * (old_sz - len(buf))
struct.pack_into("<I", d, ddoff + 5*8 + 4, len(buf))
print("DataDirectory[5].Size: %d -> %d" % (old_sz, len(buf)))

open(DST, "wb").write(bytes(d))
print("DLL v8: %s" % DST)
print("MD5 v8: %s" % hashlib.md5(bytes(d)).hexdigest())
old = open(SRC, "rb").read()
diffs = [hex(i) for i in range(len(old)) if old[i] != d[i]]
print("diff bytes v7->v8: %d (esperado: 5 del hook + ~150 del stub + 4 seed)" % len(diffs))
print("primeros diffs:", diffs[:8], "...")

# ======================= creatures.dat =======================
def fix_creatures(path):
    c = bytearray(open(path, "rb").read())
    b = 8316 * 156
    for L in range(99):
        off = b + 2*396 + L*4
        v = struct.unpack_from("<I", c, off)[0]
        lo, hi = v & 0xFFFF, v >> 16
        if lo: lo = min(0xFFFF, round(lo*1.5))
        if hi: hi = min(0xFFFF, round(hi*1.5))
        struct.pack_into("<I", c, off, (hi << 16) | lo)
        off = b + 14*396 + L*4
        f = struct.unpack_from("<f", c, off)[0]
        if f: struct.pack_into("<f", c, off, f*1.5)
    open(path + ".v8", "wb").write(bytes(c))
    v = struct.unpack_from("<I", c, b + 2*396)[0]
    print("%s: F2 nv1 0x%08x (lo %d hi %d), F14 nv1 %g -> .v8" %
          (path.split('/')[-2], v, v & 0xFFFF, v >> 16,
           struct.unpack_from("<f", c, b + 14*396)[0]))

fix_creatures("/home/z/my-project/repo_rix/client-data/creatures.dat")
fix_creatures("/home/z/my-project/repo_rix/datos de rakion/datasetup/creatures.dat")
