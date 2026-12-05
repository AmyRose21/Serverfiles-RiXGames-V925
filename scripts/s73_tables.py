#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_tables.py — S73: dump the .data tables around 0x35633000-0x35635000 that
reference angel-family functions (state tables). Interpret entry formats and
map: event code -> state function -> ChangeAnimation sites inside.
"""
import pefile, struct

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

ANGEL_LO, ANGEL_HI = 0x35156000, 0x3515E000

# scan .data for dwords pointing into the angel code region
sec = None
for s in pe.sections:
    if s.Name.rstrip(b"\0") == b".data":
        sec = s
d_va = IMG + sec.VirtualAddress
d = data[sec.PointerToRawData:sec.PointerToRawData + sec.SizeOfRawData]

hits = []
for i in range(0, len(d) - 4, 4):
    v = struct.unpack_from("<I", d, i)[0]
    if ANGEL_LO <= v < ANGEL_HI:
        hits.append(d_va + i)
print(f"[+] .data dwords pointing into angel code region: {len(hits)}")
# cluster consecutive
clusters = []
for h in hits:
    if clusters and h - clusters[-1][-1] <= 8:
        clusters[-1].append(h)
    else:
        clusters.append([h])
for c in clusters:
    print(f"    cluster 0x{c[0]:08X}-0x{c[-1]:08X} ({len(c)} entries)")

# dump the big clusters as qword/pair sequences
def dump_region(va0, va1):
    print(f"\n===== dump 0x{va0:08X}-0x{va1:08X} =====")
    off = va2off(va0)
    for va in range(va0, va1, 8):
        a, b = struct.unpack_from("<II", data, off + (va - va0))
        taga = "ANGELFN" if ANGEL_LO <= a < ANGEL_HI else ""
        tagb = "ANGELFN" if ANGEL_LO <= b < ANGEL_HI else ""
        print(f"  0x{va:08X}: 0x{a:08X} 0x{b:08X}  {taga} {tagb}")

# the two known xref tables + the wolf table neighborhood
for c in clusters:
    if len(c) >= 4:
        dump_region(c[0] & ~7, c[-1] + 8)
