#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_census2.py — S73: robust census of ChangeAnimation (A/B/C/D) call sites:
scan .text raw for E8 rel32 whose target is one of the 4 variants, then
disassemble context windows around each hit. Classify angel-family sites.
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
print(f"[+] .text VA 0x{TXT_VA:08X} raw 0x{TXT_RAW:X} size 0x{TXT_SZ:X}")

VARIANTS = {0x3516AC00: "A", 0x3516AC70: "B", 0x3516AB20: "C", 0x35172190: "D"}

# scan E8 rel32
sites = []
raw = data[TXT_RAW:TXT_RAW + TXT_SZ]
for i in range(len(raw) - 5):
    if raw[i] != 0xE8:
        continue
    va = TXT_VA + i
    rel = struct.unpack_from("<i", raw, i + 1)[0]
    tgt = va + 5 + rel
    if tgt in VARIANTS:
        sites.append((va, VARIANTS[tgt]))
print(f"[+] total call sites to ChangeAnimation variants: {len(sites)}")

md = Cs(CS_ARCH_X86, CS_MODE_32)

def context(va, before=40, after=28):
    """disassemble a window around va; return list of insns."""
    start_off = va - TXT_VA - before
    win = raw[start_off:va - TXT_VA + after]
    out = list(md.disasm(win, va - before))
    return out

# group sites by containing function using int3/ret boundaries heuristic:
# a function START is a ret/int3 boundary followed by a prologue-ish byte.
def func_start(va):
    """walk back from va to find function start: 0xCC 0xCC padding then code."""
    off = va - TXT_VA
    # walk back max 0x2000 bytes looking for CC CC followed by non-CC
    i = off
    while i > 0 and off - i < 0x4000:
        if raw[i - 1] == 0xCC and raw[i - 2] == 0xCC:
            # found end of previous function padding; skip any run of CC
            j = i
            while raw[j - 1] == 0xCC:
                j -= 1
            return TXT_VA + j
        i -= 1
    return None

angel = [(a, v) for a, v in sites if 0x35150000 <= a < 0x35164000]
print(f"[+] sites in angel-family window 0x35150000-0x35164000: {len(angel)}")
from collections import Counter
cnt = Counter(v for a, v in sites)
print("[+] variant counts:", dict(cnt))

print("\n[+] ANGEL-FAMILY sites:")
for a, v in angel:
    fs = func_start(a)
    print(f"  site 0x{a:08X} variant {v}  (func ~0x{fs:08X})")
