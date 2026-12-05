#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s72_last_block.py — S72: parseo COMPLETO del ultimo bloque .reloc (pagina .exp2 0x9A9000).
Cuenta propia de entries y busqueda de targets dentro de los caves v40.
"""
import struct

R = "/home/z/my-project/rakion"
FILES = {
    "retail": f"{R}/work/s72/entitiesmp_retail.dll",
    "v37":    f"{R}/work/s72/entitiesmp_v37.dll",
    "v38":    f"{R}/work/s72/entitiesmp_v38.dll",
    "v40":    f"{R}/repo/entitiesmp.dll",
}
BLK_OFF = 0x6DA4F4   # inicio del ultimo bloque (PageRVA 0x9A9000)

for tag, path in FILES.items():
    data = open(path, "rb").read()
    page_rva, block_size = struct.unpack_from("<II", data, BLK_OFF)
    n = (block_size - 8) // 2
    ents = []
    for i in range(n):
        e, = struct.unpack_from("<H", data, BLK_OFF + 8 + i * 2)
        ents.append((e >> 12, e & 0xFFF))
    print(f"[{tag}] bloque @0x{BLK_OFF:X}: PageRVA=0x{page_rva:X} BlockSize=0x{block_size:X} entries={n}")
    offsets = [o for t, o in ents if t == 3]
    others = [(t, o) for t, o in ents if t != 3]
    print(f"   type3: {len(offsets)}  otros: {others if others else 'ninguno'}")
    lo, hi = min(offsets), max(offsets)
    print(f"   offsets min 0x{lo:X} max 0x{hi:X}")
    # busqueda de targets en zonas criticas (RVA = 0x9A9000 + offset)
    zones = [
        ("CAVE_A v40", 0xB00, 0xB81),
        ("CAVE_D v40", 0xB90, 0xBE0),
        ("stubs v37", 0xA62, 0xAF2),
        ("hueco restante", 0xAF2, 0x1000),
    ]
    for zname, zlo, zhi in zones:
        hits = [o for o in offsets if zlo <= o < zhi]
        print(f"   {zname} [off 0x{zlo:X}..0x{zhi:X}]: "
              f"{'LIMPIO' if not hits else f'{len(hits)} HITS!!! ' + ' '.join(hex(o) for o in hits)}")
    # histograma somero de zonas con entries
    print(f"   offsets: " + " ".join(f"{o:X}" for o in offsets[:20]) + " ... " +
          " ".join(f"{o:X}" for o in offsets[-20:]))
    print()
