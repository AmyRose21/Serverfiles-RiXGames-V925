#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_items_deathblow.py — S70: localizar el anillo Deathblow en items.dat.
Busca strings ASCII y UTF-16LE con 'death'/'blow', dumpea el entorno del
registro y los strings vecinos para identificar la estructura del registro.
"""
import re, struct

PATH = "/home/z/my-project/rakion/repo/datos de rakion/datasetup/items.dat"
data = open(PATH, "rb").read()
print(f"items.dat: {len(data)} bytes")

hits = []
for m in re.finditer(rb"[Dd][Ee][Aa][Tt][Hh]", data):
    hits.append(m.start())
print(f"\nstrings con 'death' (ASCII): {len(hits)}")
for h in hits[:40]:
    # entorno string: desde el inicio de palabra imprimible
    s = h
    while s > 0 and 32 <= data[s-1] < 127:
        s -= 1
    e = h
    while e < len(data) and 32 <= data[e] < 127:
        e += 1
    print(f"  @0x{h:06x}: {data[s:e].decode('ascii', 'replace')!r}")

# UTF-16LE
hits16 = []
for m in re.finditer(b"[Dd]\x00[Ee]\x00[Aa]\x00[Tt]\x00[Hh]\x00", data):
    hits16.append(m.start())
print(f"\nstrings con 'death' (UTF-16LE): {len(hits16)}")
for h in hits16[:20]:
    s = h
    while s >= 2 and 32 <= data[s-2] < 127 and data[s-1] == 0:
        s -= 2
    e = h
    while e + 1 < len(data) and 32 <= data[e] < 127 and data[e+1] == 0:
        e += 2
    print(f"  @0x{h:06x}: {data[s:e].decode('utf-16le', 'replace')!r}")

# tambien 'Blow'
hits2 = [m.start() for m in re.finditer(rb"[Bb]low", data)]
print(f"\nstrings con 'blow' (ASCII): {len(hits2)}")
for h in hits2[:20]:
    s = h
    while s > 0 and 32 <= data[s-1] < 127:
        s -= 1
    e = h
    while e < len(data) and 32 <= data[e] < 127:
        e += 1
    print(f"  @0x{h:06x}: {data[s:e].decode('ascii', 'replace')!r}")
