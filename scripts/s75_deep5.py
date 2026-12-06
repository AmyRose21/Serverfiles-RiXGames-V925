#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep5.py — S75 final recon: (1) the Main dispatcher switch block
0x35180f00-0x35181200 (what routes to RUNFN/STRIKE1/STRIKE2); (2) the strike
length consumers 0x35180840-0x351809F0 (fld [0x39d0] -> SendEvent = damage);
(3) the strike-window logic around [0x39ac].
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
       0x354be354: "SetFlagOn", 0x354be634: "?check634", 0x354be584: "hopGet",
       0x354be07c: "IsOfClass", 0x354be264: "Set3DParameters", 0x354be524: "PlaySoundA",
       0x354be280: "_pTimer"}
CALLS = {0x3517fd80: "STRIKE1", 0x3517fec0: "STRIKE2", 0x35180a00: "RUNFN",
         0x35169c70: "checkRange", 0x35179550: "mkEvent", 0x35170230: "zeroHit",
         0x3515f8b0: "GetAnimLen", 0x3515ef30: "GetAnimID",
         0x35166af0: "hitWindow", 0x3516a940: "afterZero", 0x35172190: "D-retail"}

def disasm(start, end, note=""):
    print("=" * 76)
    print(f"DISASM {hex(start)}..{hex(end)} {note}")
    print("=" * 76)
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
                     (0x5a4, "hitT2"), (0x5bc, "nextHit"), (0x39d0, "strikeLen"),
                     (0x39ac, "strikeTick"), (0x588, "actTimer"), (0x58c, "curveTimer"),
                     (0x7e0, "cycleDelay"), (0x368, "TARGET")):
            if f"0x{f:x}" in op and ins.mnemonic in ("mov", "fld", "fstp", "cmp", "fldz",
                                                      "push", "fild", "fsub", "fadd", "sub", "add"):
                t += f"   <== {n}"
        if ins.mnemonic == "push":
            try:
                v = int(ins.op_str, 16)
                oo = va2off(v)
                if oo and 0x35400000 <= v < 0x35600000:
                    s = data[oo:oo+20].split(b"\x00")[0]
                    if 3 <= len(s) <= 19 and all(32 <= c < 127 for c in s):
                        t += f'   ; "{s.decode()}"'
            except ValueError: pass
        print(t)

disasm(0x35180840, 0x351809F8, "strike-length consumers + damage SendEvents")
disasm(0x35180F00, 0x35181100, "Main dispatcher switch (part 1)")
disasm(0x35181100, 0x35181200, "Main dispatcher switch (part 2)")
