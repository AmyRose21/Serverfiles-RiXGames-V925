#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_angel_vtable.py — S73: dump the NpcAngelKnight1Exp clone vtable (.exp2 RVA 0x9a9000),
find the retail source vtable, and list which slots point into .exp2 (clone-exclusive).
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

CLONE_VT_VA = 0x359A9000
off = va2off(CLONE_VT_VA)

slots = []
for i in range(256):
    v = struct.unpack_from("<I", data, off + 4 * i)[0]
    if not (IMG <= v < IMG + 0xA00000):
        break
    slots.append(v)
print(f"[+] clone vtable @VA 0x{CLONE_VT_VA:08X}: {len(slots)} slots")

# slots pointing into .exp2 (RVA >= 0x9a9000) = clone-exclusive content
exp2_base_rva = 0x9A9000
print("[+] slots pointing INTO .exp2 (clone-exclusive):")
for i, v in enumerate(slots):
    if v - IMG >= exp2_base_rva:
        print(f"    vt[{i:3d}] = 0x{v:08X}  (RVA 0x{v-IMG:X})")

# find retail vtable = identical run in .rdata/.data
retail_hits = []
for s in pe.sections:
    sec = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
    base_rva = s.VirtualAddress
    first = struct.pack("<I", slots[0])
    pos = 0
    while True:
        pos = sec.find(first, pos)
        if pos < 0:
            break
        diffs = []
        for i, sv in enumerate(slots):
            v = struct.unpack_from("<I", sec, pos + 4 * i)[0]
            if v != sv:
                diffs.append((i, v, sv))
        if len(diffs) <= 3:
            retail_hits.append((IMG + base_rva + pos, diffs))
        pos += 4
print("[+] retail vtable matches (max 3 slots differing):")
for va, diffs in retail_hits:
    ds = ", ".join(f"slot[{i}] {a:08X}!={b:08X}" for i, a, b in diffs) or "IDENTICAL"
    print(f"    0x{va:08X}  ({ds})")

# known key slots
print("\n[+] key slots of the clone vtable:")
for i in (68, 71, 73, 75, 77, 78):
    if i < len(slots):
        print(f"    vt[{i}] = 0x{slots[i]:08X}")
