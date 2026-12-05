#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_xrefs2.py — S73: exact xrefs (dd + rel32) for the TRUE function starts of
the 10 angel ChangeAnimation sites, to identify: which are vtable slots, which
are state-table entries, and which family member (AngelKnight1 vs Archangel)
each attack handler belongs to.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA = IMG + TXT.VirtualAddress
raw = data[TXT.PointerToRawData:TXT.PointerToRawData + TXT.SizeOfRawData]

# true starts (from CC-padding walk + full context reads)
FNS = {
    0x35156E60: "site1 Idle00/01/02",
    0x35157320: "site2 replay[0x644]",
    0x35157620: "site3 Rise_Front",
    0x35158540: "site4 Attack_01 (A)",
    0x35158670: "site5 Attack_02 (A)",
    0x35159440: "site6 Idle00/01/02",
    0x35159890: "site7 replay[0x644]",
    0x35159B90: "site8 Rise_Front",
    0x3515B2E0: "site9 Attack_01 (B)",
    0x3515BFB0: "site10 Attack_0%d sprintf (B)",
}

def xrefs(fn):
    out = []
    for s in pe.sections:
        sec = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
        base_va = IMG + s.VirtualAddress
        want = struct.pack("<I", fn)
        pos = 0
        while True:
            pos = sec.find(want, pos)
            if pos < 0:
                break
            out.append(("dd", base_va + pos, s.Name.rstrip(b"\0").decode()))
            pos += 4
    for i in range(len(raw) - 5):
        if raw[i] in (0xE8, 0xE9):
            va = TXT_VA + i
            rel = struct.unpack_from("<i", raw, i + 1)[0]
            if va + 5 + rel == fn:
                out.append(("call" if raw[i] == 0xE8 else "jmp", va, ".text"))
    return out

# vtable slot lookup: build map of vtable VA -> slot for clone + retail + family
CLONE_VT = 0x359A9000
RETAIL_VT = 0x354E4784

def vtable_slot(vt_va, fn):
    for s in pe.sections:
        rva = vt_va - IMG
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            for i in range(200):
                v = struct.unpack_from("<I", data, off + 4 * i)[0]
                if not (IMG <= v < IMG + 0xA00000):
                    break
                if v == fn:
                    return i
    return None

for fn, name in FNS.items():
    xr = xrefs(fn)
    slot_c = vtable_slot(CLONE_VT, fn)
    slot_r = vtable_slot(RETAIL_VT, fn)
    print(f"\n[{name}] fn 0x{fn:08X}:")
    if slot_c is not None or slot_r is not None:
        print(f"    vtable slots: clone vt[{slot_c}] retail vt[{slot_r}]")
    for kind, a, sec in xr:
        print(f"    {kind} @0x{a:08X} ({sec})")
    if not xr and slot_c is None and slot_r is None:
        print("    (no refs found)")
