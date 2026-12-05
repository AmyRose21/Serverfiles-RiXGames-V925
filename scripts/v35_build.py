#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v35 build — Modo IMPARABLE real para el Grand Paladin Angel (5 rutas de stagger).

CAUSA RAÍZ v34 (diagnóstico S63): el ReceiveDamage del angel (RVA 0x176b10)
despacha a CINCO funciones de stagger según damage-kind [edi+0x50]:
  0x72 -> 0x35175690 (stagger A, pain-child 0x44d09)   [cubierta por v34]
  0x7f -> 0x35167f80 (pain-child 0x44d0a)               [ABIERTA]
  0x70 -> 0x35168220 (pain-child 0x44d0b)               [ABIERTA]
  0x81 -> 0x351680c0 (pain-child 0x44d0c)               [ABIERTA]
  0x83 -> 0x35175410 (stagger B, pain-child 0x44d0e)    [ABIERTA]
El hook v34 solo cubría la rama 0x72; el arma del usuario dispara otra rama
y el angel siguió con animación de dolor.

READO del DIABLO (S63): CNpcDiablo::ReceiveDamage (RVA 0x1a31d0, 608 instrs)
NO llama a NINGUNA función de stagger: aplica daño, knockback, sonido y VFX,
pero jamás crea pain-children. Ese es TODO el secreto del modo imparable.

v35 (Opción B, house-style, blast-radius mínimo):
  - hook #1 0x176c10 (rama 0x72): YA instalado por v34 (stub @0x9a9a60) — intacto.
  - hook #2 0x176c54 (rama 0x7f): call -> stub @0x9a9a70
  - hook #3 0x176ca4 (rama 0x70): call -> stub @0x9a9a7e
  - hook #4 0x176ce5 (rama 0x81): call -> stub @0x9a9a8c
  - hook #5 0x176d2b (rama 0x83): call -> stub @0x9a9a9a
  Cada stub (14 B): cmp [ecx],0x359a9000 ; je +6->ret ; jmp <stagger original>
  = identidad por puntero de vtable del clon (ecx==this verificado en los 5 sites:
  'mov ecx, ebx' justo antes de cada call en retail).
  - 4 relocs HIGHLOW nuevas (block page 0x9a9000) para los imm32 0x359a9000.

Base: entitiesmp v34 (6689e77cee50e9b31afa69919d9f8028). Salida: v35.
"""
import hashlib, struct
import pefile

SRC = '/home/z/my-project/work/v34/entitiesmp_v34.dll'
OUT = '/home/z/my-project/work/v35/entitiesmp_v35.dll'
BASE = 0x35000000

import os
os.makedirs('/home/z/my-project/work/v35', exist_ok=True)
d = bytearray(open(SRC,'rb').read())
orig = bytes(d)
print(f'base v34 MD5: {hashlib.md5(orig).hexdigest()}')

pe = pefile.PE(data=orig)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs:
            return ro + (rva-va)
    raise ValueError(hex(rva))

# ---------------- 1) los 4 stubs ----------------
VT_CLONE = 0x359a9000
sites = [
    # (hook RVA, stub RVA, stagger target RVA, etiqueta)
    (0x176c54, 0x9a9a70, 0x167f80, 'rama 0x7f'),
    (0x176ca4, 0x9a9a7e, 0x168220, 'rama 0x70'),
    (0x176ce5, 0x9a9a8c, 0x1680c0, 'rama 0x81'),
    (0x176d2b, 0x9a9a9a, 0x175410, 'rama 0x83'),
]

def mk_stub(stub_rva, target_rva):
    # cmp dword ptr [ecx], imm32     81 39 <imm32>
    # je +6 (a la instrucción ret)   74 06
    # jmp rel32 <stagger>             e9 <rel32>   (ret cae detrás: la ruta
    #                                     "no-clon" cae al jmp; la ruta clon
    #                                     salta el jmp... NO: je +6 salta
    #                                     el jmp de 5 bytes y cae en c3)
    # ret                             c3
    stub_va = BASE + stub_rva
    tgt_va  = BASE + target_rva
    # layout: cmp (6B @0) + je (2B @6) + jmp (5B @8) + ret (1B @13)
    rel = tgt_va - (stub_va + 8 + 5)
    b  = b'\x81\x39' + struct.pack('<I', VT_CLONE)
    b += b'\x74\x05'   # je +5 -> cae EXACTO en el ret (+13); v34 usó +6 (1 byte de más, bug latente)
    b += b'\xe9' + struct.pack('<i', rel)
    b += b'\xc3'
    assert len(b) == 14, len(b)
    return b

# stub v34 heredado @0x9a9a60: mismo bug je+6 (cae 1 byte tras el ret).
# Re-fix: reescribirlo con je+5 (el jmp ya apunta bien al stagger A).
fix_legacy = mk_stub(0x9a9a60, 0x175690)
off_legacy = rva2off(0x9a9a60)
cur = bytes(d[off_legacy:off_legacy+14])
print(f'stub legacy 0x9a9a60: {cur.hex()} -> {fix_legacy.hex()}')
d[off_legacy:off_legacy+14] = fix_legacy

for hook_rva, stub_rva, tgt_rva, label in sites:
    sb = mk_stub(stub_rva, tgt_rva)
    off = rva2off(stub_rva)
    # zona debe ser ceros
    assert all(x == 0 for x in d[off:off+len(sb)]), f'zona {stub_rva:#x} no libre'
    d[off:off+len(sb)] = sb
    # hook: e9 rel32 -> stub
    hoff = rva2off(hook_rva)
    cur = bytes(d[hoff:hoff+5])
    rel = (BASE + stub_rva) - (BASE + hook_rva + 5)
    d[hoff:hoff+5] = b'\xe9' + struct.pack('<i', rel)
    print(f'[stub {label}] hook RVA {hook_rva:#x}: {cur.hex()} -> e9 {struct.pack("<i",rel).hex()}  '
          f'(call {BASE+tgt_rva:#x} desviado a stub RVA {stub_rva:#x})')

# ---------------- 2) relocs: añadir 4 entries HIGHLOW al block page 0x9a9000 ----
# El block existe (v34 añadió entry 0x3a62). Las nuevas entries:
#   stub imm32 @ stub_rva+2 -> offset dentro de la page 0x9a9000
reloc_sec = [s for s in secs if s[0] == '.reloc'][0]
ro = reloc_sec[3]
# recorrer bloques del .reloc y encontrar el de page 0x9a9000
page = 0x9a9000
found = None
p = ro
end = ro + reloc_sec[4]
while p < end:
    pgva, sz = struct.unpack('<II', d[p:p+8])
    if pgva == page:
        found = p
        break
    p += sz
assert found is not None, 'no encontré el block page 0x9a9000'
pgva, sz = struct.unpack('<II', d[found:found+8])
n_entries = (sz - 8) // 2
print(f'block page {page:#x}: size {sz}, entries {n_entries}')
entries = [struct.unpack('<H', d[found+8+2*i:found+8+2*i+2])[0] for i in range(n_entries)]

# construir entries nuevas (offset del imm dentro de la page)
new_entries = []
for hook_rva, stub_rva, tgt_rva, label in sites:
    imm_off_in_page = (stub_rva + 2) - page  # imm32 empieza en stub+2
    e = (imm_off_in_page) | (3 << 12)       # type 3 (HIGHLOW) + offset
    new_entries.append((imm_off_in_page, e))

# validar: no duplicar un fixup tipo3 existente
existing = {e & 0xfff for e in entries if (e >> 12) == 3}
for off_in_page, e in new_entries:
    assert off_in_page not in existing, f'fixup duplicado {off_in_page:#x}'
    existing.add(off_in_page)

# reconstruir el block: entries ordenadas, SIN duplicados, padding válido
all_entries = sorted(set([e for e in entries if (e >> 12) != 0] + [e for _, e in new_entries]))
# las type-0 (padding) viejas se descartan y se regenera padding final
n = len(all_entries)
new_sz = 8 + 2*n
# padding a múltiplo de 4
while new_sz % 4:
    all_entries.append(0)  # type 0, offset 0 = padding
    new_sz += 2
new_sz = 8 + 2*len(all_entries)

old_sz = sz
# el block crece a lo sumo 8B; detrás de este block hay un terminator (pg=0,sz=0)
# seguido de ~9.6KB de padding CERO dentro del .reloc: crecer in-situ y
# desplazar SOLO terminator+padding hacia adelante NO toca nada fuera del
# .reloc. VERIFICADO en S63: el shift del tail completo pisaba el .exp2.
assert new_sz <= old_sz + 8, 'el block crece más de lo que el hueco permite'

# desplazar solo lo que hay detrás del block hasta el fin del .reloc
next_block = found + old_sz
tail = bytes(d[next_block:end])
# el tail es terminator (8B) + padding cero: el loader para en el terminator,
# el padding es irrelevante => basta reescribir terminator en su sitio nuevo
# y dejar el resto del padding intacto (todo ceros ya lo está).
d[next_block + (new_sz - old_sz):next_block + (new_sz - old_sz) + 8] = struct.pack('<II', 0, 0)
print(f'terminator movido {new_sz - old_sz} B dentro del padding .reloc (tail {len(tail)} B intacto)')

# escribir el block reconstruido
blk = struct.pack('<II', page, new_sz)
for e in all_entries:
    blk += struct.pack('<H', e)
d[found:found+len(blk)] = blk

print(f'block page {page:#x}: size {old_sz} -> {new_sz}, entries {n_entries} -> {len(all_entries)}')
print('nuevas entries:', [hex(e) for _, e in new_entries])

# ---------------- 3) verificación de cabeecera PE ----------------
pe2 = pefile.PE(data=bytes(d))
try:
    pe2.parse_data_directories()
    print('pefile parse OK tras la edición')
except Exception as e:
    raise SystemExit(f'pefile FALLO: {e}')

out = open(OUT,'wb').write(bytes(d))
md5 = hashlib.md5(bytes(d)).hexdigest()
print(f'\nv35 escrito: {OUT}')
print(f'MD5 v35: {md5}')
print(f'rollback v34: {hashlib.md5(orig).hexdigest()}')

# ---------------- 4) diff summary ----------------
diffs = [i for i in range(len(d)) if d[i] != orig[i]]
print(f'diff bytes: {len(diffs)}')
# agrupar
groups = []
for i in diffs:
    if groups and i - groups[-1][-1] <= 8:
        groups[-1].append(i)
    else:
        groups.append([i])
for g in groups:
    print(f'  zona RVA/fileoff {rva2off_inv if False else g[0]:#x}..{g[-1]:#x}')
