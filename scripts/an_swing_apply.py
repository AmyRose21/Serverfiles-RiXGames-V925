#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_swing_apply.py — S70: contexto de los consumidores de [ent+0x2f14]/
[ent+0x2f1c] para ver como se aplica el multiplicador a la animacion,
y del llamante 0x3529b96b (quien invoca al lector Deathblow 0x3528b360).
"""
import pefile, struct
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2fileoff(va):
    for s in pe.sections:
        if s.VirtualAddress <= va - base < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (va - base - s.VirtualAddress)
    return None

def show(va, back=0x30, fwd=0x60, title=""):
    off = va2fileoff(va)
    start = off - back
    print(f"===== {title} (ancla 0x{va:08x}) =====")
    for i in md.disasm(data[start:off+fwd], va - back):
        mark = " <<<<" if i.address <= va < i.address + i.size else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{mark}")
    print()

# consumidores interesantes (varias zonas distintas)
show(0x35027c66, 0x28, 0x50, "consumidor A: 0x35027c66 [eax+0x2f14]")
show(0x35314616, 0x30, 0x50, "consumidor B: 0x35314616 [eax+0x2f1c]")
show(0x35150306, 0x30, 0x50, "consumidor C: 0x35150306 [eax+0x2f1c]")
show(0x3529b96b, 0x40, 0x40, "llamante del lector Deathblow: 0x3529b96b")
