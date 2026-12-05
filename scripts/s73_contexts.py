#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_contexts.py — S73: disassemble wide windows around each of the 10 angel
ChangeAnimation sites + the animID getter 0x3515ef30, to classify which sites
belong to ATTACK states.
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

def win(va, before=0x90, after=0x50):
    start = va - TXT_VA - before
    out = list(md.disasm(raw[start:va - TXT_VA + after], va - before))
    return out

def show(va, tag, before=0x90, after=0x50):
    print(f"\n===== {tag}: around 0x{va:08X} =====")
    for ins in win(va, before, after):
        mark = "==>" if ins.address == va else "   "
        extra = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            if t == 0x3516AC00: extra = " <== ChangeAnimation A (animID, flags)"
            elif t == 0x3515EF30: extra = " <== animID getter?"
            elif t == 0x3515F8B0: extra = " <== post-anim fn"
        print(f"  {mark} 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}{extra}")

# animID getter first
show(0x3515EF30, "animID getter fn", before=0x0, after=0x140)

SITES = [0x35156EC1, 0x35157358, 0x3515766B, 0x351585A7, 0x351586F4,
         0x351594A1, 0x351598C8, 0x35159BDB, 0x3515B346, 0x3515C04A]
for i, s in enumerate(SITES, 1):
    show(s, f"site {i}")
