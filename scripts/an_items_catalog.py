#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_items_catalog.py — S70: catalogo (id, nombre) de items.dat via patron
[id LE u32][id BE u32][u32 0][u16 0][nombre\0]. Luego filtra anillos.
"""
import struct, re

PATH = "/home/z/my-project/rakion/repo/datos de rakion/datasetup/items.dat"
data = open(PATH, "rb").read()

items = {}
for o in range(0, len(data) - 14):
    id_le = struct.unpack("<I", data[o:o+4])[0]
    if id_le < 100 or id_le > 99999:
        continue
    if data[o+4:o+8] != struct.pack(">I", id_le):
        continue
    if struct.unpack("<I", data[o+8:o+12])[0] != 0:
        continue
    if data[o+12:o+14] != b"\x00\x00":
        continue
    e = data.find(b"\x00", o+14)
    if e == -1 or e - (o+14) > 64:
        continue
    name = data[o+14:e].decode("ascii", "replace")
    if name and not name.isprintable():
        continue
    items[o] = (id_le, name)

print(f"registros con patron idLE+idBE: {len(items)}")
ids = sorted(set(i for _, (i, _) in items.items()))
print(f"ids unicos: {len(ids)} (rango {min(ids)}..{max(ids)})")

# nombres con Ring / ring / Anillo
print("\n=== posibles ANILLOS ===")
for o, (i, n) in sorted(items.items()):
    if re.search(r"ring", n, re.I) or "Anillo" in n:
        print(f"  id={i:5d} @0x{o:06x}  {n!r}")

# nombres con Death / Blow / Deadly / Swift / Quick / Nimble
print("\n=== nombres con Death/Blow/Speed/Swift/Nimble/Quick/Fast ===")
for o, (i, n) in sorted(items.items()):
    if re.search(r"death|blow|speed|swift|nimble|quick|fast|haste", n, re.I):
        print(f"  id={i:5d} @0x{o:06x}  {n!r}")
