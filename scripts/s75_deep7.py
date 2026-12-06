#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep7.py — S75 FINAL: (1) the strike-length consumer block
0x35180790-0x35180A00 (SendEvent chains + [0x39d0] timing + [0x39a8] switch);
(2) the angel-family D-wrapper call sites (0x351a96xx boss region +
0x351dc1xx knight region): what strings they push (which are attacks) and
their sound coupling; (3) full wolf D wrapper 0x35172190 + variant C tail
for the v45 clone design (exact bytes/offsets of the IsAnimationPlaying
check to neutralize).
"""
import capstone, pefile, struct

DLL = "/home/z/my-project/work/s74/entitiesmp_v44.dll"
data = open(DLL, "rb").read()
pe = pefile.PE(data=data)
IB = pe.OPTIONAL_HEADER.ImageBase

def va2off(va):
    for s in pe.sections:
        base = s.VirtualAddress + IB
        if base <= va < base + max(s.Misc_VirtualSize, s.SizeOfRawData):
            if va - base < s.SizeOfRawData:
                return s.PointerToRawData + (va - base)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
IAT = {0x354be278: "SetTimerAfter", 0x354be050: "Jump", 0x354be2a0: "SendEvent",
       0x354be5c4: "IsAnimationPlaying", 0x354be5c0: "NewClearState",
       0x354be264: "Set3DParameters", 0x354be524: "PlaySoundA",
       0x354be634: "?check634", 0x354be07c: "IsOfClass", 0x354be05c: "dtor?",
       0x354be280: "_pTimer"}
CALLS = {0x3516ab20: "variant C", 0x35172190: "D-wrapper", 0x3515f8b0: "GetAnimLen",
         0x3515ef30: "GetAnimID", 0x3516ac00: "variant A", 0x3515dbc0: "mkDamage",
         0x3517fd80: "STRIKE1", 0x3517fec0: "STRIKE2", 0x35180a00: "RUNFN"}

def disasm(start, end, note=""):
    print("=" * 74)
    print(f"DISASM {hex(start)}..{hex(end)} {note}")
    print("=" * 74)
    o = va2off(start)
    for ins in md.disasm(data[o:o + (end - start)], start):
        t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "call":
            op = ins.op_str
            if op.startswith("dword ptr [0x"):
                try:
                    slot = int(op.split("[")[1].rstrip("]"), 16)
                    if slot in IAT: t += f"   < {IAT[slot]}"
                except ValueError: pass
            else:
                try:
                    tgt = int(op, 16)
                    if tgt in CALLS: t += f"   <<< {CALLS[tgt]}"
                    elif 0x359bb400 <= tgt <= 0x359bbd00: t += "   <<< CAVE"
                except ValueError: pass
        op = ins.op_str
        for f, n in ((0x39a8, "ACTION"), (0x7c4, "comboIdx"), (0x5a0, "hitT1"),
                     (0x5a4, "hitT2"), (0x39d0, "strikeLen"), (0x39ac, "strikeTick"),
                     (0x368, "TARGET")):
            if f"0x{f:x}" in op and ins.mnemonic in ("mov", "fld", "fstp", "cmp", "fldz",
                                                      "push", "fild", "fsub", "sub"):
                t += f"   <== {n}"
        if ins.mnemonic == "push":
            try:
                v = int(ins.op_str, 16)
                oo = va2off(v)
                if oo and 0x35400000 <= v < 0x35600000:
                    s = data[oo:oo+24].split(b"\x00")[0]
                    if 3 <= len(s) <= 23 and all(32 <= c < 127 for c in s):
                        t += f'   ; "{s.decode()}"'
                if 0x44d0000 <= v <= 0x44d001f: t += f"   <== 0x44D EVENT {hex(v)}"
                if 0x52c0000 <= v <= 0x52c001f: t += f"   <== 0x52C EVENT {hex(v)}"
                if 0x50013 <= v <= 0x50014: t += f"   <== TIMER EVENT {hex(v)}"
            except ValueError: pass
        print(t)

# 1) strike-length consumers
disasm(0x351807d1, 0x35180A00, "wolf: [0x39a8] switch + strikeLen consumers + SendEvents")

# 2) angel family D sites: dump each call site's preceding pushes (string arg)
print("\n=== ANGEL/BOSS family D-wrapper call sites (strings + context) ===")
D_SITES = [0x351a9605, 0x351a96c7, 0x351a9807, 0x351a9940, 0x351a9a05,
           0x351a9b31, 0x351aab61, 0x351b60a5,
           0x351dc135, 0x351dc1f2, 0x351dc317, 0x351dc445, 0x351dc4e5,
           0x351dc611, 0x351dc6bc, 0x351dd111, 0x351e0e81, 0x351e0f2c]
for site in D_SITES:
    o = va2off(site - 0x30)
    pushes = []
    for ins in md.disasm(data[o:o + 0x30], site - 0x30):
        if ins.mnemonic == "push":
            try:
                v = int(ins.op_str, 16)
                oo = va2off(v)
                if oo and 0x35400000 <= v < 0x35600000:
                    s = data[oo:oo+24].split(b"\x00")[0]
                    if 3 <= len(s) <= 23 and all(32 <= c < 127 for c in s):
                        pushes.append(s.decode())
            except ValueError: pass
        if ins.mnemonic == "call" and ins.op_str == "dword ptr [0x354be524]":
            pushes.append("<<PlaySoundA>>")
        if ins.mnemonic == "call" and ins.op_str == "dword ptr [0x354be264]":
            pushes.append("<<Set3DParams>>")
    print(f"  {hex(site)}: {pushes}")
