#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_items_rings.py — S70: estructura de items.dat alrededor de los anillos.
Busca nombres 'Ring'/'Anillo'/'DeathBlow' y dumpea hex+strings del entorno
para entender el layout del registro (id, tipo, efecto).
"""
import re, struct

PATH = "/home/z/my-project/rakion/repo/datos de rakion/datasetup/items.dat"
data = open(PATH, "rb").read()

def printable_strings(data, base=0):
    out = []
    for m in re.finditer(rb"[\x20-\x7e]{4,}", data):
        out.append((base + m.start(), m.group().decode()))
    return out

hits = [(m.start(), m.group()) for m in re.finditer(rb"[\x20-\x7e]{4,}", data)
        if re.search(rb"ring|Ring|RING", m.group())]
print(f"strings con 'ring': {len(hits)}")
for off, s in hits[:60]:
    print(f"  @0x{off:06x}: {s!r}")

# nombre exacto 'DeathBlow' / 'Death Blow' / 'Golpe'
for pat in (rb"DeathBlow", rb"Death Blow", rb"deathblow", rb"death blow",
            rb"Golpe", rb"Mortal"):
    f = [m.start() for m in re.finditer(pat, data)]
    print(f"\npatron {pat!r}: {len(f)} hits")
    for h in f[:10]:
        s = h
        while s > 0 and 32 <= data[s-1] < 127:
            s -= 1
        e = h
        while e < len(data) and 32 <= data[e] < 127:
            e += 1
        print(f"  @0x{h:06x}: {data[s:e].decode('ascii','replace')!r}")
