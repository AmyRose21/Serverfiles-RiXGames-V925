#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_items_catalog2.py — S70: catalogo relajado: [id LE u32][id BE u32][0..8 bytes
de padding/flags][nombre imprimible].
"""
import struct, re

PATH = "/home/z/my-project/rakion/repo/datos de rakion/datasetup/items.dat"
data = open(PATH, "rb").read()

items = []
for o in range(0, len(data) - 10):
    id_le = struct.unpack("<I", data[o:o+4])[0]
    if id_le < 100 or id_le > 99999:
        continue
    if data[o+4:o+8] != struct.pack(">I", id_le):
        continue
    # buscar nombre en los siguientes 16 bytes: empieza tras <=4 NULs/bytes bajos
    p = o + 8
    skipped = 0
    while skipped < 6 and p < len(data) and not (32 <= data[p] < 127):
        p += 1
        skipped += 1
    if p >= len(data) or not (32 <= data[p] < 127):
        continue
    e = p
    while e < len(data) and 32 <= data[e] < 127:
        e += 1
    if e >= len(data) or data[e] != 0:
        continue
    name = data[p:e].decode("ascii", "replace")
    if not (2 <= len(name) <= 48):
        continue
    items.append((o, id_le, name))

# dedup por (id, name)
seen = {}
for o, i, n in items:
    seen.setdefault((i, n), []).append(o)
print(f"pares (id, nombre): {len(seen)}")
ids = sorted(set(i for (i, n) in seen))
print(f"ids unicos: {len(ids)} (rango {min(ids)}..{max(ids)})")

print("\n=== ANILLOS (Ring) ===")
for (i, n), offs in sorted(seen.items()):
    if re.search(r"ring", n, re.I):
        print(f"  id={i:5d} @0x{offs[0]:06x}  {n!r}")

print("\n=== Death/Blow/Speed/Swift/Nimble/Quick/Fast/Haste ===")
for (i, n), offs in sorted(seen.items()):
    if re.search(r"death|blow|speed|swift|nimble|quick|fast|haste|rapid", n, re.I):
        print(f"  id={i:5d} @0x{offs[0]:06x}  {n!r}")

import json
json.dump({f"{i}:{n}": offs[0] for (i, n), offs in seen.items()},
          open("/home/z/my-project/rakion/work/s70_items_catalog.json", "w"))
print("\ncatalogo completo -> work/s70_items_catalog.json")
