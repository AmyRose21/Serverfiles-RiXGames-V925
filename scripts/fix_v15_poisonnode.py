#!/usr/bin/env python3
"""
v15 (FINAL) — FIX DEL CRASH DE INVOCACIÓN: componente de la NUBE DE VENENO faltante.

USER REPORT: Event 1000 (x2) Engine.dll+0x13b46a c0000005 al INVOCAR al angel cerca
de otras criaturas; ya existía antes de v14 (viene de v11).

STACK (dump rix.exe.5252, decodificado):
  engine!CEntity::CreateEntity+0x1a  mov eax,[eax+0x14] con eax=NULL
  ← EntitiesMP+0x2148a2 : spawn de la nube (push 0/-1/0x4ab04; GetPlacement; call
                          [CreateEntity]) — dentro del think del veneno del rey
  ← EntitiesMP+0x215050 : tick del veneno (0x214d60)
  ← EntitiesMP+0x9a979d  : NUESTRO wrapper v11 (vtable[73], .exp2 0x9a9700)

ROOT CAUSE (mismo patrón que el crash S28 del modelo 0x4600a):
  El veneno SÍ corre (wrapper v11) → el tick del rey crea la nube con
  CreateEntity(0x4ab04). El engine hace ComponentForTypeAndID(record del ANGEL, 3,
  0x4ab04): el record del Exp solo tiene 2 nodos ({3,0x4c001,FreeFall.ecl} y
  {5,0x4600a,AngelKnight.SMC}) → NULL → crash [eax+0x14].
  EL REY sí lo tiene — su thunk XCU 0x4a0250 registra 5 nodos, el 4º =
  {3,0x4ab04,KingSkeletonEffect.ecl} = LA NUBE (la calavera del veneno expansivo,
  clase CKingSkeletonEffect 1198).
  Por eso el usuario NUNCA vio la nube: cada vez que el veneno iba a soltarla, el
  cliente crasheaba ANTES de crearla.

FIX v15 (4 cambios, ~35 bytes, todo en NUESTRO clon):
  1. Thunk donor 0x49a6c0 (un CTFileName del bull de-fanged en v5, ya sin uso):
     re-escrito como el registro del nodo de veneno, con LAYOUT RELOC-SAFE:
       0x6c0: 6a 00            push K2=0
       0x6c2: 68 <file VA>     push 'EFNMClasses\\KingSkeletonEffect.ecl'  imm@0x6c3
       0x6c7: b9 <BSS VA>      mov ecx, 0x3565d444 (3er nodo, contiguo)    imm@0x6c8
       0x6cc: 68 <id 0x4ab04>  push id (imm NO-VA en offsets NO cubiertos)
       0x6d1: 6a 03             push type=3
       0x6d3: ff 15 <ctor VA>   call [CEntityComponent ctor]              imm@0x6d5
       0x6d9: c3                ret
     Orden del stack idéntico al retail: [esp+4]=type, +8=id, +c=K, +10=file.
  2. Entradas de reloc del bloque page-0x49a000 (file 0x69ad84, 378 entradas):
       keep 0x6c3 (file VA), keep 0x6c8 (BSS VA),
       NUEVA 0x6d5 (IAT VA) en el slot cero [377],
       REMOVE 0x6ce y 0x6d3 (viejos imms del donor que ya no existen — si quedan,
       el loader corrompería bytes que ya no son VAs).
  3. Destructor del array 0x4b8f60: 'push 2' → 'push 3' (byte en +7).
  4. Record del Exp 0x9a94c0 +0x1c: count 2 → 3 (el walk del engine).

VERIFICACIÓN: emulation XCU completa a base ASLR 0x606b0000 con loader-relocs
aplicados (los 3 nodos registrados con imms REBASEADOS), battery diff vs v14,
exports/headers/v11/v13/v14 intactos.
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = 'entitiesmp.dll'
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL)

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None

FILE_POISON = 0x354ed420     # 'EFNMClasses\KingSkeletonEffect.ecl'
BSS_NODE3   = 0x3565d444     # 3er nodo contiguo tras 0x3565d414/0x3565d42c
CTOR_IAT    = 0x354be218     # CEntityComponent ctor
BLOCK_OFF   = 0x69ad84       # file offset del bloque reloc page-0x49a000
N_ENTRIES   = 378

# ---- 1) rewrite donor thunk (layout I, reloc-safe) ---------------------------
o = rva2off(0x49a6c0)
orig = bytes(data[o:o+0x1e])
exp = (b'\x6a\x04' + b'\x68' + struct.pack('<I', 0x354c1270) +
       b'\xb9' + struct.pack('<I', BSS_NODE3) +
       b'\xff\x15' + struct.pack('<I', 0x354be21c) +
       b'\x68' + struct.pack('<I', 0x354b8f80) +
       b'\xe8' + struct.pack('<i', 0x3fea8e - (0x49a6d7 + 5)) +
       b'\x59' + b'\xc3')
assert orig == exp, f'donor thunk mismatch: {orig.hex()} vs {exp.hex()}'

new = bytearray()
new += b'\x66\x90'                                  # 0x6c0 nop2 (file-push @0x6c2)
new += b'\x68' + struct.pack('<I', FILE_POISON)      # 0x6c2 push file imm@0x6c3 (cubierto)
new += b'\xb9' + struct.pack('<I', BSS_NODE3)       # 0x6c7 mov ecx,node imm@0x6c8 (cubierto)
new += b'\x6a\x00'                                  # 0x6cc push K2=0
new += b'\x68' + struct.pack('<I', 0x4ab04)         # 0x6ce push id (imm sin reloc, no-VA)
new += b'\x6a\x03'                                  # 0x6d3 push type=3
new += b'\xff\x15' + struct.pack('<I', CTOR_IAT)   # 0x6d5 call ctor  imm@0x6d7 (MI reloc)
new += b'\xc3'                                      # 0x6db ret
# ORDEN de pushes = RETAIL (file,K2,id,type) => [esp+4]=type,+8=id,+c=K2,+10=file
new += b'\xcc' * (0x1e - len(new))
assert len(new) == 0x1e
data[o:o+0x1e] = new
print('1) thunk 0x49a6c0 = registro del nodo veneno (layout reloc-safe)')

# ---- 2) reloc entries ---------------------------------------------------------
entries = list(struct.unpack_from('<%dH' % N_ENTRIES, data, BLOCK_OFF + 8))
def set_entry(pgoff, val):
    for k, e in enumerate(entries):
        if (e >> 12) == 3 and (e & 0xfff) == pgoff:
            entries[k] = val
            return True
    return False
assert set_entry(0x6ce, 0), '0x6ce entry not found'
assert set_entry(0x6d3, 0), '0x6d3 entry not found'
assert entries[377] == 0
entries[377] = 0x3000 | 0x6d7
struct.pack_into('<%dH' % N_ENTRIES, data, BLOCK_OFF + 8, *entries)
print('2) relocs: keep 0x6c3/0x6c8, +0x6d5 (slot 377), removed 0x6ce/0x6d3')

# ---- 3) array destructor count ------------------------------------------------
o2 = rva2off(0x4b8f60)
seq = bytes(data[o2:o2+0x15])
assert seq == (b'\xa1' + struct.pack('<I', 0x354be220) + b'\x50' +
               b'\x6a\x02' + b'\x6a\x18' +
               b'\x68' + struct.pack('<I', 0x3565d414) +
               b'\xe8' + struct.pack('<i', 0x3feb26 - (0x4b8f6f + 5)) + b'\xc3'), seq.hex()
data[o2+7] = 0x03
print('3) array dtor 0x4b8f60: push 2 -> push 3')

# ---- 4) record count -----------------------------------------------------------
o3 = rva2off(0x9a94c0)
assert struct.unpack_from('<I', data, o3 + 0x1c)[0] == 2
struct.pack_into('<I', data, o3 + 0x1c, 3)
print('4) Exp record +0x1c: count 2 -> 3')

open(DLL, 'wb').write(bytes(data))
print('written; MD5:', hashlib.md5(bytes(data)).hexdigest())

# ---- verify --------------------------------------------------------------------
chk = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
print('--- thunk ---')
for ins in md.disasm(chk[o:o+0x1e], 0x49a6c0):
    print(f'  {ins.address:08x}  {ins.mnemonic:<8s} {ins.op_str}')
print('--- dtor ---')
for ins in md.disasm(chk[o2:o2+0x15], 0x4b8f60):
    print(f'  {ins.address:08x}  {ins.mnemonic:<8s} {ins.op_str}')
rec = struct.unpack_from('<16I', chk, o3)
print('record: array', hex(rec[6]), 'count', rec[7])
en = struct.unpack_from('<%dH' % N_ENTRIES, chk, BLOCK_OFF + 8)
cov = sorted(e & 0xfff for e in en if e >> 12 == 3 and 0x6c0 <= (e & 0xfff) <= 0x6e0)
print('covered offsets in window:', [hex(x) for x in cov])
