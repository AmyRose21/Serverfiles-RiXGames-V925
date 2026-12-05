#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_items_layout.py — S70: deducir el layout de registro de items.dat.
Punto conocido: registro del item 8103 (AngelKnight) con nombre @0x75872.
Hex+ascii alrededor para ver inicio de registro, campos y registro siguiente.
"""
PATH = "/home/z/my-project/rakion/repo/datos de rakion/datasetup/items.dat"
data = open(PATH, "rb").read()

def hexdump(off, before, after):
    s = max(0, off - before)
    e = min(len(data), off + after)
    for i in range(s, e, 16):
        chunk = data[i:i+16]
        hx = " ".join(f"{b:02x}" for b in chunk)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        print(f"  {i:08x}  {hx:<48s}  {asc}")

print("=== registro AngelKnight (nombre @0x75872): 0x75800..0x75980 ===")
hexdump(0x75872, 0x72, 0x110)
print()
print("=== siguiente zona (donde empieza otro registro tras los campos) ===")
hexdump(0x75980, 0, 0x100)
