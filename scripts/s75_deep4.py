#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep4.py — S75: (1) census writers/readers of the hopping props
[npc+0x3920]/[npc+0x3948]; (2) disasm the strike fn's helper 0x35170230 +
dispatcher checks 0x35179550/0x35169c70; (3) rest of strike fns (hit timers,
[0x39d0] consumer); (4) the angel's attack sound+anim coupling (does the
paladin have the same twice-play dedup pattern?); (5) dispatcher fn start.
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

def disasm(start, end, note=""):
    print("=" * 76)
    print(f"DISASM {hex(start)}..{hex(end)} {note}")
    print("=" * 76)
    o = va2off(start)
    for ins in md.disasm(data[o:o + (end - start)], start):
        t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "call" and ins.op_str.startswith("dword ptr ["):
            try:
                slot = int(ins.op_str.split("[")[1].rstrip("]"), 16)
                names = {0x354be5c4: "IsAnimationPlaying", 0x354be5c0: "NewClearState",
                         0x354be524: "PlaySoundA", 0x354be264: "Set3DParameters",
                         0x354be278: "SetTimerAfter", 0x354be050: "Jump",
                         0x354be584: "xHoppingMemory::get"}
                if slot in names: t += f"   < {names[slot]}"
            except ValueError: pass
        if ins.mnemonic == "push":
            try:
                v = int(ins.op_str, 16)
                oo = va2off(v)
                if oo and 0x35000000 <= v < 0x35A00000:
                    s = data[oo:oo+24].split(b"\x00")[0]
                    if 3 <= len(s) <= 23 and all(32 <= c < 127 for c in s):
                        t += f'   ; "{s.decode()}"'
            except ValueError: pass
        print(t)

# ---- 1) census [reg+0x3920] / [reg+0x3948] in CNpcBase + wolf region ----
print("=== 1) census of [reg+0x3920]/[reg+0x3948] (0x35160000-0x35184000) ===")
o = va2off(0x35160000)
end = va2off(0x35184000)
hits = []
for ins in md.disasm(data[o:end], 0x35160000):
    op = ins.op_str
    if ("0x3920" in op or "0x3948" in op) and ins.mnemonic in (
            "mov", "lea", "push", "cmp", "fld", "fstp", "add", "sub"):
        hits.append((ins.address, ins.mnemonic, op))
for h in hits[:60]:
    print(f"  {hex(h[0])}: {h[1]} {h[2]}")
print(f"  total: {len(hits)}")

# ---- 2) helpers ----
disasm(0x35170230, 0x35170290, "strike fn first call 0x35170230")
disasm(0x35169c70, 0x35169cd0, "dispatcher check 0x35169c70")
disasm(0x35179550, 0x351795b0, "dispatcher call 0x35179550")

# ---- 3) rest of strike fn 1 (after PlaySoundA) + strike 2's anim ----
disasm(0x3517fe56, 0x3517ff00, "strike fn 1 tail (hit timers)")
disasm(0x3517fec0, 0x3517ff20, "strike fn 2 head (anim name + sound)")

# ---- 4) angel attack fn 0x35158670 head: does it PlaySoundA + anim name? ----
disasm(0x35158670, 0x35158740, "ANGEL Attack_02 head")
