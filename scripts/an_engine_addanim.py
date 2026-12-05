#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_engine_addanim.py — S70: engine.dll ?AddAnimation@CEntity@@UAEXJKMJJMMJ@Z
— como usa el argumento SPEED (arg6, offset [ebp+0x1c] tras 2 args this+...
thiscall: this=ecx, args en [ebp+8]=animID,[ebp+0xc]=K,[ebp+0x10]=M(1.0),
[ebp+0x14]=J(1),[ebp+0x18]=J(-1),[ebp+0x1c]=M(speed),[ebp+0x20]=M(0.05),
[ebp+0x24]=J(41)). Buscar fld [ebp+0x1c] y como se combina.
"""
import pefile, struct, re
from capstone import *

ENG = "/home/z/my-project/rakion/repo/engine.dll"
pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENG, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

# export RVA
target_name = "?AddAnimation@CEntity@@UAEXJKMJJMMJ@Z"
exp_rva = None
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name and exp.name.decode() == target_name:
        exp_rva = exp.address
        break
print(f"{target_name} RVA 0x{exp_rva:x} VA 0x{base+exp_rva:08x}")

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)

off = rva2off(exp_rva)
count = 0
print("--- desensamblado (primeros ~120 ins) ---")
for i in md.disasm(data[off:off+0x400], base + exp_rva):
    count += 1
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}")
    if count > 120 or i.mnemonic == "ret":
        break
