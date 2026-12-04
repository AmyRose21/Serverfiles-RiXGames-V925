#!/usr/bin/env python3
"""
v17 — FIX DEFINITIVO DEL CRASH DE LA NUBE DE VENENO (colisión BSS v15).

EVIDENCIA (22:17/22:19, módulo unknown, EIP 0x2fa/0x293): el crash persiste
tras v16. El dump disponible (20:50, pre-v16) muestra la cadena:
  v11 wrapper 0x9a9700 -> driver veneno (0x2145e0..0x21506b, vía 0x214d60)
  -> helper nube 0x214850 -> engine CreateEntity(0x4ab04)
  -> ComponentForTypeAndID(Exp,3,0x4ab04) = NULL -> [NULL+0x14] AV.

ROOT CAUSE (la de verdad — la v15 registró el nodo en un slot MALDITO):
  El nodo de la nube (v15) vive en BSS 0x3565d444..0x3565d45c (0x18 bytes).
  La clase vecina del chain donor registra una CEntityProperty en
  0x3565d450 (ctor XCU 0x49a6e0, 'mov ecx,0x3565d450; jmp [??0CEntityProperty]'),
  que corre INMEDIATAMENTE DESPUÉS del nuestro en la tabla XCU
  (CRT RVA 0x4bfc20 -> 0x4bfc24). El ctor vecino pisa 12 bytes de la cola de
  nuestro nodo — exactamente los campos id (+0xc) y file (+0x10):
     nodo2:    0x3565d444..0x3565d45c
     vecino:   0x3565d450..0x3565d4xx
     overlap:  0x3565d450..0x3565d45c = 12 BYTES
  => el nodo queda corrupto tras el load => el lookup (3,0x4ab04) falla =>
  NULL => crash. v16 no tocaba esto (re-label de otro nodo).
  La v15 "pasó" la emulación porque esta verificaba los ARGUMENTOS del ctor
  nuestro, pero nunca ejecutó el ctor VECINO que viene después en la misma
  tabla XCU.

FIX v17 — REUBICAR los 3 nodos del Exp a .exp2 (sección WRITABLE, zona cero
libre tras los stubs):
  nodos nuevos: 0x359a9b00 (0x45f01), 0x359a9b18 (0x4600a), 0x359a9b30 (0x4ab04)
  1) XCU 0x49a670: mov ecx,0x3565d414 -> 0x359a9b00   (imm @0x49a672)
  2) XCU 0x49a689: mov ecx,0x3565d42c -> 0x359a9b18   (imm @0x49a68b)
  3) XCU 0x49a6c7: mov ecx,0x3565d444 -> 0x359a9b30   (imm @0x49a6c9)
  4) record 0x9a94c0 +0x18: 0x3565d414 -> 0x359a9b00 (imm @RVA 0x9a94d8)
  5) array-dtor 0x4b8f6a 'push 0x3565d414' -> 0x359a9b00 (imm @0x4b8f6b)
     + el count del dtor sigue 3 (destruye los 3 nodos nuevos al unload ✓)
  6) atexit reg del dtor (0x49a69b push 0x354b8f60) SIN CAMBIOS — el mismo
     thunk dtor ahora limpia los nodos nuevos.
  RELOCS:
   - imm @0x49a672 (page 0x49a000 offset 0x672): ¿cubierto? VERIFICAR.
   - imm @0x49a68b (offset 0x68b): ¿cubierto?
   - imm @0x49a6c9 (offset 0x6c9): ¿cubierto?
   - imm @0x4b8f6b (page 0x4b8000 offset 0xf6b): ¿cubierto?
   - imm @RVA 0x9a94d8 (page 0x9a9000 offset 0x94d8): NO cubierto -> usar el
     zero slot [181] del bloque page-0x9a9000.
   Los antiguos valores 0x3565d4xx dejan de apuntar a nada nuestro: los
   relocs que cubrían esas viejas imms se vuelven inofensivos (rebasan el
   nuevo valor .exp2 igual — el loader suma delta a lo que haya: correcto
   para VAs absolutos: 0x359a9b00 - 0x35000000 + base ✓ MIENTRAS el entry
   exista; si NO existía (0x672/0x68b/0x6c9/0xf6b sin entrada), hay que
   AÑADIR entradas o confirmar que ya están (el bloque ya cubría 0x6c3/0x6c8
   de v15 — los imms de v15 viven en offsets CUBIERTOS: file push @0x6c3,
   ecx @0x6c8... nuestro nuevo ecx imm @0x6c9?? ¡OJO! v15 puso el imm de ecx
   en 0x6c8 (bytes 'mov ecx' = b9 XX XX XX XX @0x49a6c7, imm @0x49a6c8)!
   Re-dump exacto antes de parchear.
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

md = Cs(CS_ARCH_X86, CS_MODE_32)

# ---- EXACT imm offsets (b9 + 4-byte imm: imm RVA = insn_rva + 1) ----
def imm_off_at(imm_rva, expected_old, label):
    o = rva2off(imm_rva)
    cur = struct.unpack_from('<I', data, o)[0]
    assert cur == expected_old, f'{label}: RVA {imm_rva:#x} holds {cur:#x}, expected {expected_old:#x}'
    print(f'{label}: imm @RVA {imm_rva:#x} = {cur:#x}')
    return o

imm_off_at(0x49a671, 0x3565d414, 'XCU node0 ecx')
imm_off_at(0x49a68a, 0x3565d42c, 'XCU node1 ecx')
imm_off_at(0x49a6c8, 0x3565d444, 'XCU node2 ecx (v15)')
imm_off_at(0x4b8f6b, 0x3565d414, 'array-dtor base')
imm_off_at(0x9a94d8, 0x3565d414, 'record +0x18 array')

# ---- reloc coverage for the five imms ----
RELOC_START = 0x646e00; RELOC_END = RELOC_START + 0x93864
def page_entries(pg):
    j = RELOC_START
    while j + 8 <= RELOC_END:
        p, sz = struct.unpack_from('<II', bytes(data), j)
        if p == 0 or sz < 8:
            break
        if p == pg:
            n = (sz - 8) // 2
            return j, list(struct.unpack_from('<%dH' % n, bytes(data), j + 8))
        j += sz
    return None, None

for rva in (0x49a671, 0x49a68a, 0x49a6c8, 0x4b8f6b):
    pg = rva & 0xfffff000
    _, entries = page_entries(pg)
    off = rva & 0xfff
    covered = any((e >> 12 == 3) and (e & 0xfff) == off for e in entries)
    print(f'reloc {rva:#x} (pg {pg:#x} off {off:#x}): covered={covered}')

pg, entries = page_entries(0x9a9000)
off = 0x94d8
covered = any((e >> 12 == 3) and (e & 0xfff) == off for e in entries)
zeros = [k for k, e in enumerate(entries) if e == 0]
print(f'reloc record+0x18 (pg 0x9a9000 off 0x94d8): covered={covered}, zero slots={zeros}')
