#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v34_build.py — MODO IMPARABLE v34 (FIX del gate de la v33).

CAUSA RAÍZ v33: el gate leía [this+0x38ac] — un campo INEXISTENTE en el
layout del NPC (cero writes en todo el DLL) => nunca == 156 => siempre
ejecutaba el stagger retail => el boss seguía con animación de dolor.

MECANISMO REAL v34: identidad por PUNTERO DE VTABLE.
El ctor del clon (RVA 0x9a9420, .exp2) instala SU vtable propia con
    mov dword [esi], 0x359a9000   (reloc HIGHLOW presente @0x9a948e)
=> en runtime, [this] == VA de la vtable del clon para TODO entity del boss.
El gate compara [ecx] (vtable del this) contra 0x359a9000 y, si coincide,
RETORNA sin llamar al stagger (pain anim / knockdown / VFX) — exactamente
la exención que el retail da a NpcMasterGolem/NpcGoldGolem por NOMBRE.

STUB v34 @ .exp2 RVA 0x9a9a60 (mismo sitio que v33, 20 bytes usados):
    81 39 00 90 9a 35     cmp dword ptr [ecx], 0x359a9000   ; vtable del clon
    74 06                  je  skip (8)                        ; es el boss
    e9 <rel32 al stagger>  jmp 0x35175690                      ; retail para todos
  skip:
    c3                     ret                                 ; boss: sin stagger
Layout elegido (imm32 al principio): el fixup de reloc del imm cae en
0x9a9a60+2 — añadimos un relocation entry HIGHLOW nuevo al bloque de
página 0x9a9000 del .reloc existente.

HOOK: RVA 0x176c10 = call <stub> (idéntico al de v33, ya presente en el
binario; SOLO cambia el cuerpo del stub).
"""

import struct, hashlib, shutil
import pefile

SRC  = "/home/z/my-project/work/v34/entitiesmp_v33_backup.dll"   # v33 (con hook)
DST  = "/home/z/my-project/work/v34/entitiesmp_v34.dll"

data = bytearray(open(SRC, "rb").read())
pe = pefile.PE(SRC, data=bytes(data))
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode(errors='replace').rstrip('\0'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def rva2off(rva):
    for n, r0, vs, raw, rs in secs:
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    return None

STUB_RVA   = 0x9a9a60
STAGGER_RVA = 0x175690
VT_CLONE   = 0x359a9000           # VA vtable clon (con reloc se reubica bien)

# ---------------- 1) construir el cuerpo nuevo del stub ----------------
# bytes: cmp [ecx], imm32 ; je +6 ; jmp rel32 ; ret
#   81 39 00 90 9a 35   cmp dword ptr [ecx], 0x359a9000     (6 B)
#   74 06               je +6 -> ret (0x9a9a68+6 = 0x9a9a6e? NO: je corto)
# recompute:
# offset 0x00: 81 39 00 90 9a 35   (6)
# offset 0x06: 74 06               (2) -> salta a 0x0e (ret) — 8 bytes después de 0x06
# offset 0x08: e9 <rel32>          (5) -> jmp stagger
# offset 0x0d: (padding 1B)
# offset 0x0e: c3                  (1) ret
# total 15 bytes; rellenar a 20 con nops? v33 ocupó 18; libres 0x9a9a60..0x9a9b00.

stub = bytearray()
stub += b"\x81\x39" + struct.pack("<I", VT_CLONE)   # cmp [ecx], imm32
stub += b"\x74\x06"                                  # je +6 (a la pos 0x0e)
# jmp rel32 al stagger: desde pos 0x08, len 5 => next = 0x0d
rel = STAGGER_RVA - (STUB_RVA + 0x08 + 5)
stub += b"\xe9" + struct.pack("<i", rel)            # jmp stagger (pos 0x08..0x0d)
assert len(stub) == 0x0d, len(stub)
stub += b"\xc3"                                      # ret (pos 0x0d)
assert len(stub) == 14, len(stub)

# ---------------- 2) escribir el stub en .exp2 ----------------
# layout final (14 bytes):
#   0x00: 81 39 00 90 9a 35   cmp dword ptr [ecx], 0x359a9000
#   0x06: 74 06               je -> 0x0d (ret)
#   0x08: e9 <rel32>          jmp stagger
#   0x0d: c3                  ret
o = rva2off(STUB_RVA)
old = bytes(data[o:o+18])
print(f"[i] stub v33 original: {old.hex(' ')}")
data[o:o+14] = stub
# los bytes 0x9a9a6e..0x9a9a72 (4 restantes de los 18 de v33) quedan en 00:
data[o+14:o+18] = b"\x00\x00\x00\x00"

# ---------------- 3) añadir RELOC para el imm32 del stub ----------------
# El imm VA 0x359a9000 está en el stub a fileoff o+2 => RVA 0x9a9a62.
# Buscar el bloque de reloc de la página 0x9a9000 y AÑADIR la entrada si
# no existe. Los bloques .reloc: {page_rva, block_size, entries u16...}
RELOC_RVA = 0x913000
ro = rva2off(RELOC_RVA)
rel_end = ro + 0x95e00   # SizeOfRawData de .reloc (0x95e00)

# localizar el bloque de la página 0x9a9000
pos = ro
block_off = None
while pos < rel_end:
    page_rva, block_size = struct.unpack("<II", bytes(data[pos:pos+8]))
    if block_size == 0:
        break
    if page_rva == 0x9a9000:
        block_off = pos
        break
    pos += block_size

FIXUP_RVA = 0x9a9a62      # dirección del imm32 (stub+2)
entry_new = (3 << 12) | (FIXUP_RVA & 0xFFF)   # typ=3 HIGHLOW, off=0xa62

if block_off is None:
    raise SystemExit("!! no se halló bloque reloc página 0x9a9000 — ABORT")

page_rva, block_size = struct.unpack("<II", bytes(data[block_off:block_off+8]))
n_entries = (block_size - 8) // 2
existing = [struct.unpack("<H", bytes(data[block_off+8+2*i:block_off+10+2*i]))[0] for i in range(n_entries)]
if entry_new in existing:
    print(f"[i] reloc ya existente para {FIXUP_RVA:#x} (raro pero OK)")
else:
    # añadir la entrada al final del bloque y extender block_size en 2
    if block_size + 2 > 4096:
        raise SystemExit("!! bloque reloc excedería 4096 — ABORT")
    data[block_off+8+n_entries*2 : block_off+8+n_entries*2+2] = struct.pack("<H", entry_new)
    data[block_off+4:block_off+8] = struct.pack("<I", block_size + 2)
    print(f"[+] reloc añadido: página {page_rva:#x}, fixup RVA {FIXUP_RVA:#x} (HIGHLOW)")

# ---------------- 4) sanity del hook ----------------
oh = rva2off(0x176c10)
hook = bytes(data[oh:oh+5])
assert hook[0] == 0xE8, "hook site corrupto"
tgt = 0x176c10 + 5 + struct.unpack("<i", hook[1:5])[0]
assert tgt == STUB_RVA, f"hook apunta a {tgt:#x}"
print(f"[+] hook 0x176c10 intacto -> stub 0x9a9a60")

# ---------------- 5) guardar + MD5 ----------------
open(DST, "wb").write(bytes(data))
md5 = hashlib.md5(bytes(data)).hexdigest()
print(f"\n[OK] {DST}\n     MD5 {md5}")
print(f"[i] bytes cambiados vs v33: stub 15 B + reloc entry 2 B (block_size +2)")
