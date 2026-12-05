#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_state_table.py — S73: find the AngelKnight family FSM state table in .data
(events keyed (0x45f)<<16 like the wolf's 0x052c00XX table @0x35635090), then census
the ChangeAnimation call sites inside the family code region and classify which
states are ATTACK states.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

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

def off2va(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return IMG + s.VirtualAddress + (off - s.PointerToRawData)
    return None

# 1) scan whole file for state-table entries: dword event 0x045f00XX followed by
#    a plausible 'next' small int, a fn ptr 0x3515xxxx-0x3517ffff, and 0x354c0ea0
print("[1] AngelKnight state-table entries (event 0x045f00XX, next, fn, 0x354c0ea0):")
hits = []
for off in range(0, len(data) - 16, 4):
    ev = struct.unpack_from("<I", data, off)[0]
    if ev >> 16 != 0x45F:
        continue
    nxt = struct.unpack_from("<I", data, off + 4)[0]
    fn = struct.unpack_from("<I", data, off + 8)[0]
    tag = struct.unpack_from("<I", data, off + 12)[0]
    if tag == 0x354C0EA0 and 0x35100000 <= fn < 0x35200000 and nxt < 0x40:
        va = off2va(off)
        hits.append((va, ev, nxt, fn))
        print(f"    @0x{va:08X}: event 0x{ev:08X} next {nxt:3d} fn 0x{fn:08X}")

# wolf table for reference
print("\n[1b] wolf table entries @0x35635090 (reference, event 0x052c00XX):")
off = va2off(0x35635090)
for i in range(20):
    ev, nxt, fn, tag = struct.unpack_from("<IIII", data, off + 16 * i)
    if ev >> 16 != 0x52C:
        print(f"    ... table ends at entry {i}")
        break
    print(f"    event 0x{ev:08X} next {nxt:3d} fn 0x{fn:08X} tag 0x{tag:08X}")
