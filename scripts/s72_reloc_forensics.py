#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s72_reloc_forensics.py — S72: forense completa de .reloc (la cola que nadie parseo).

Hipotesis: relocations apuntando DENTRO de los caves v40 (RVA 0x9A9B00-0x9A9BE0)
y de los stubs v37 (0x9A9A69-0x9A9AF2). El loader con ASLR les suma delta
-> corrompe el codigo clonado -> crash al atacar el lobo.

1. Walk COMPLETO de .reloc en RETAIL (fuerza resync en bloques invalidos).
2. Walk de v37 y v40 igual.
3. Entries en rango caves v40 / stubs v37 / hueco en general.
4. Dump de los bytes del bloque "invalido" 0x359A66F4: retail vs v37 (que edito v37).
"""
import struct, hashlib
import pefile

R = "/home/z/my-project/rakion"
F = {
    "retail": f"{R}/work/s72/entitiesmp_retail.dll",
    "v37":    f"{R}/work/s72/entitiesmp_v37.dll",
    "v38":    f"{R}/work/s72/entitiesmp_v38.dll",
    "v40":    f"{R}/repo/entitiesmp.dll"[:0],  # placeholder
}
F["v40"] = f"{R}/repo/entitiesmp.dll"

CAVE_LO_RVA, CAVE_HI_RVA = 0x9A9B00 - 0, 0x9A9BE0 - 0   # RVA absoluta (base 0x35000000)
BASE = 0x35000000

def load(tag):
    return open(F[tag], "rb").read()

def sections_of(data):
    pe = pefile.PE(data=data, fast_load=True)
    return pe, [(s.Name.rstrip(b"\0").decode(errors="replace"), s.VirtualAddress,
                 s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
                for s in pe.sections]

def rva2off(secs, rva):
    for name, vaddr, vsz, rptr, rsz in secs:
        if vaddr <= rva < vaddr + max(vsz, rsz):
            return rptr + (rva - vaddr)
    return None

def walk_reloc(data, secs, dir_rva, dir_size, tag):
    """Walk con resync: si un bloque es invalido, avanza 8 bytes y sigue."""
    off0 = rva2off(secs, dir_rva)
    end = off0 + dir_size
    entries = []          # (rva, type)
    blocks = []           # (file_off, page_rva, block_size, n)
    bad = []
    p = off0
    while p + 8 <= end:
        page_rva, block_size = struct.unpack_from("<II", data, p)
        ok = (8 <= block_size <= 0x1000) and (block_size % 2 == 0) and (p + block_size <= end)
        if ok:
            n = 0
            for i in range((block_size - 8) // 2):
                e, = struct.unpack_from("<H", data, p + 8 + i * 2)
                etype, eoff = e >> 12, e & 0xFFF
                if etype:
                    entries.append((page_rva + eoff, etype))
                    n += 1
            blocks.append((p, page_rva, block_size, n))
            p += block_size
        else:
            bad.append((p, page_rva, block_size))
            p += 8   # resync forzado
    print(f"[{tag}] dir RVA 0x{dir_rva:X} size 0x{dir_size:X} | bloques {len(blocks)} "
          f"entries {len(entries)} | bloques invalidos {len(bad)}: "
          f"{[(hex(p), hex(pr), hex(bs)) for p, pr, bs in bad[:6]]}")
    return entries, blocks, bad

for tag in ("retail", "v37", "v38", "v40"):
    data = load(tag)
    pe, secs = sections_of(data)
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    ent, blocks, bad = walk_reloc(data, secs, d.VirtualAddress, d.Size, tag)

    # entries en zonas interesantes (RVA absoluta, ojo: rva ya es relativo a base)
    zones = [
        ("CAVE_A v40", 0x9A9B00, 0x9A9B81),
        ("CAVE_D v40", 0x9A9B90, 0x9A9BE0),
        ("stubs v37",  0x9A9A69, 0x9A9AF2),
        ("hueco exp2 post-v37", 0x9A9AF2, 0x9AA000),
    ]
    print(f"  [{tag}] hits por zona:")
    for zname, lo, hi in zones:
        hits = [(r, t) for (r, t) in ent if lo <= r < hi]
        print(f"    {zname} [RVA 0x{lo:X}..0x{hi:X}): "
              f"{'LIMPIO' if not hits else f'{len(hits)} RELOCS!!! ' + str([hex(h[0]) for h in hits[:12]])}")
    # ultimo bloque valido y primer bloque invalido: contexto
    if bad:
        print(f"  [{tag}] primer bloque invalido @file 0x{bad[0][0]:X} PageRVA=0x{bad[0][1]:X} BlockSize=0x{bad[0][2]:X}")
        ctx = blocks[-3:] if len(blocks) >= 3 else blocks
        print(f"  [{tag}] ultimos bloques validos: " +
              ", ".join(f"(file 0x{p:X} page 0x{pr:X} sz 0x{sz:X} n={n})" for p, pr, sz, n in ctx))
    print()

# dump de bytes .reloc alrededor del bloque invalido: retail vs v37 vs v40
print("=== bytes .reloc alrededor de file 0x6DA4E0..0x6DA540 ===")
for tag in ("retail", "v37", "v40"):
    data = load(tag)
    print(f"[{tag}]")
    for row in range(0, 0x60, 16):
        off = 0x6DA4E0 + row
        print(f"  0x{off:06X}: {data[off:off+16].hex(' ')}")
print()
print("=== bytes .reloc alrededor de file 0x6DA630..0x6DA6B0 (2a edicion v37) ===")
for tag in ("retail", "v37"):
    data = load(tag)
    print(f"[{tag}]")
    for row in range(0, 0x80, 16):
        off = 0x6DA630 + row
        print(f"  0x{off:06X}: {data[off:off+16].hex(' ')}")
