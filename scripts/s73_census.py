#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_census.py — S73: census ALL ChangeAnimation (A/B/C/D) call sites in the
AngelKnight family code region + classify them (which containing function, which
anim getter / flags / event pushes nearby). Goal: find the ATTACK anim sites the
boss runs, mirroring the S71 wolf census.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA = IMG + TXT.VirtualAddress
TXT_RAW = TXT.PointerToRawData
TXT_SZ = TXT.SizeOfRawData

md = Cs(CS_ARCH_X86, CS_MODE_32)

VARIANTS = {0x3516AC00: "A", 0x3516AC70: "B", 0x3516AB20: "C", 0x35172190: "D"}

# disassemble the whole .text linearly once (fast enough at this size)
insns = []
for ins in md.disasm(data[TXT_RAW:TXT_RAW + TXT_SZ], TXT_VA):
    insns.append(ins)
print(f"[+] .text disassembled: {len(insns)} instructions")

# find all call sites to the variants
sites = []
for i, ins in enumerate(insns):
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        tgt = int(ins.op_str, 16)
        if tgt in VARIANTS:
            sites.append((ins.address, VARIANTS[tgt], i))
print(f"[+] total ChangeAnimation call sites in .text: {len(sites)}")

# classify by region
def region(va):
    if 0x35150000 <= va < 0x35164000: return "angel-family?"
    if 0x35164000 <= va < 0x3517C000: return "npc-base/shared"
    if 0x3517C000 <= va < 0x35184000: return "wolf-family"
    return "other"

from collections import Counter
print("[+] sites per region:", Counter(region(a) for a, v, i in sites))

# the angel family region: dump every site with context
print("\n[+] ANGEL-FAMILY SITES (0x35150000-0x35164000) with context:")
for addr, var, idx in sites:
    if not (0x35150000 <= addr < 0x35164000):
        continue
    print(f"\n--- site 0x{addr:08X} variant {var} ---")
    for ins in insns[max(0, idx - 8):idx + 6]:
        mark = "==>" if ins.address == addr else "   "
        print(f"  {mark} 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}")
