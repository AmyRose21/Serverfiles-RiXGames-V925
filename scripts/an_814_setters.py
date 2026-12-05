#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_814_setters.py — S70: contexto de los 7 lea [reg+0x814] (setters del
bonus de velocidad de animacion). Que valor escriben y en que clase viven.
"""
import pefile, struct
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError

for va in (0x350cedce, 0x350d38a1, 0x350d397d, 0x3514bfd7, 0x3514cbb8,
           0x3514ccd3, 0x35175bd1):
    off = va2off(va)
    print(f"===== setter 0x{va:08x} (RVA 0x{va-base:x}) =====")
    start = off - 0x40
    for i in md.disasm(data[start:off+0x40], va-0x40):
        ann = ""
        if i.mnemonic == "call" and i.op_str.startswith("0x"):
            t = int(i.op_str, 16)
            ann = f"   ; sub_{t-base:x}"
        m = " <<<" if i.address == va else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    print()
