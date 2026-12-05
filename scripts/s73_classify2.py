#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_classify2.py — S73: fixed classifier. Disassemble a wide window around each
of the 10 angel sites, find the true containing function (walk back to a ret+CC
padding boundary), search xrefs (dd references AND rel32 calls) to identify
each function, and print enough context to tag: attack / idle / walk / die.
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

md = Cs(CS_ARCH_X86, CS_MODE_32)
SITES = [0x35156EC1, 0x35157358, 0x3515766B, 0x351585A7, 0x351586F4,
         0x351594A1, 0x351598C8, 0x35159BDB, 0x3515B346, 0x3515C04A]

def func_start(va):
    """walk back to find: bytes CC CC ... (>=1) then non-CC = next fn start."""
    off = va - TXT_VA
    i = off - 1
    while i > 0x10 and (off - i) < 0x8000:
        if raw[i] == 0xCC and raw[i + 1] != 0xCC:
            # candidate boundary: CC run ends at i, fn starts at i+1
            return TXT_VA + i + 1
        i -= 1
    return None

KNOWN = {0x35158540: "fnA (pushes 0x45f0008/9; state entry?)",
         0x35158670: "fnB (weapon 0x368; state entry?)"}

def xrefs(fn):
    """all dd references (data) + E8/E9 rel32 references (code) to fn."""
    out = []
    # data refs in all sections
    for s in pe.sections:
        sec = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
        base_va = IMG + s.VirtualAddress
        want = struct.pack("<I", fn)
        pos = 0
        while True:
            pos = sec.find(want, pos)
            if pos < 0:
                break
            out.append(("dd", base_va + pos))
            pos += 4
    # code refs: E8/E9 rel32
    for i in range(len(raw) - 5):
        if raw[i] in (0xE8, 0xE9):
            va = TXT_VA + i
            rel = struct.unpack_from("<i", raw, i + 1)[0]
            if va + 5 + rel == fn:
                out.append(("call" if raw[i] == 0xE8 else "jmp", va))
    return out

print("[+] Function starts (fixed heuristic):")
fns = {}
for site in SITES:
    fs = func_start(site)
    fns.setdefault(fs, []).append(site)
    print(f"  site 0x{site:08X} -> func 0x{fs:08X} {KNOWN.get(fs,'')}")

print("\n[+] xrefs per containing function:")
for fs, ss in fns.items():
    xr = xrefs(fs)
    print(f"  fn 0x{fs:08X} {KNOWN.get(fs,'')} sites {['0x%x'%x for x in ss]}")
    for kind, a in xr:
        print(f"      {kind} from 0x{a:08X}")
