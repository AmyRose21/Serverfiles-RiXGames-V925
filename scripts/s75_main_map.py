#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_main_map.py — S75: dump the wolf MAIN (vt[73]=0x3517eae0) and map:
  - all push 0x52c00XX (attack event initiations: Jump/SendEvent)
  - all SetTimerAfter / Jump / SendEvent calls
  - the calls to strike fns / run player / helpers (with branch structure)
  - where [0x39a8]/[0x7c4]/[0x5a0]/[0x5bc] gate decisions
Output: a compact annotated instruction map to study the AI choreography.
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
       0x354be274: "EBegin::ctor", 0x354be5c4: "IsAnimationPlaying",
       0x354be5c0: "NewClearState", 0x354be354: "SetFlagOn",
       0x354be264: "Set3DParameters", 0x354be524: "PlaySoundA",
       0x354be2a4: "UnsetTimer", 0x354be634: "?check634", 0x354be584: "hopGet",
       0x354be07c: "IsOfClass", 0x354be268: "EInternal::dtor",
       0x354be26c: "EInternal::ctor", 0x354be270: "EBegin::dtor"}

MAIN = 0x3517eae0
END = 0x35181300

o = va2off(MAIN)
print(f"=== WOLF MAIN {hex(MAIN)}..{hex(END)} — annotated map ===")
interesting_calls = {0x3517fd80: "STRIKE1", 0x3517fec0: "STRIKE2", 0x35180a00: "RUNFN",
                    0x35169c70: "checkRange?", 0x35179550: "mkEvent?", 0x35170230: "zeroHit",
                    0x3515f8b0: "GetAnimLen", 0x3515ef30: "GetAnimID",
                    0x35166af0: "hitWindow?", 0x3516a940: "base_after_zero"}
last_push = []
for ins in md.disasm(data[o:o + (END - MAIN)], MAIN):
    t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
    note = ""
    if ins.mnemonic == "push":
        try:
            v = int(ins.op_str, 16)
            last_push.append((ins.address, v))
            if v in (0x52c0008, 0x52c000b, 0x52c000c, 0x52c000d):
                note += f"   <<< EVENT 0x{v:08x}"
            oo = va2off(v)
            if oo and 0x35400000 <= v < 0x35600000:
                s = data[oo:oo+20].split(b"\x00")[0]
                if 3 <= len(s) <= 19 and all(32 <= c < 127 for c in s):
                    note += f'   ; "{s.decode()}"'
        except ValueError:
            pass
    if ins.mnemonic == "call":
        op = ins.op_str
        if op.startswith("dword ptr [0x"):
            try:
                slot = int(op.split("[")[1].rstrip("]"), 16)
                if slot in IAT: note += f"   < {IAT[slot]}"
            except ValueError: pass
        else:
            try:
                tgt = int(op, 16)
                if tgt in interesting_calls: note += f"   <<< {interesting_calls[tgt]}"
                elif 0x359bb400 <= tgt <= 0x359bbd00: note += "   <<< CAVE"
            except ValueError: pass
    # interesting field writes/reads
    op = ins.op_str
    for f, n in ((0x39a8, "[0x39a8] action"), (0x7c4, "[0x7c4] comboIdx"),
                 (0x5a0, "[0x5a0] hitT1"), (0x5a4, "[0x5a4] hitT2"),
                 (0x5bc, "[0x5bc] nextHit"), (0x39d0, "[0x39d0] strikeLen"),
                 (0x39ac, "[0x39ac] strikeTick"), (0x12c, "[0x12c] watchT"),
                 (0x588, "[0x588] actTimer"), (0x58c, "[0x58c] curveTimer"),
                 (0x7e0, "[0x7e0] cycleDelay")):
        if f"0x{f:x}" in op and ins.mnemonic in ("mov", "fld", "fstp", "cmp", "fldz", "push", "fild"):
            note += f"   <== {n}"
    if note:
        print(t + note)
print("\n(last pushes tracked for context; only noted lines shown)")
