#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_npc_ctor_814.py — S70: buscar la inicializacion de [this+0x814] en el
ctor CNpcBase 0x1777a0 y alrededores (fld1/fst [esi+0x814], o el memset del
ctor). Si el ctor lo deja en 0.0 -> 1/0 = inf (imposible, el juego funciona),
asi que debe existir un init a 1.0 en alguna parte (ctor o InitializeVar).
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)

# dump del ctor CNpcBase 0x1777a0
print("=== CNpcBase ctor 0x351777a0 (buscando init de 0x814) ===")
off = rva2off(0x1777a0)
n = 0
for i in md.disasm(data[off:off+0x300], 0x351777a0):
    n += 1
    ann = ""
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        ann = f"   ; sub_{int(i.op_str,16)-base:x}"
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}")
    if n > 90: break
