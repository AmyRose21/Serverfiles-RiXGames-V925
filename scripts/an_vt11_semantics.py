#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_vt11_semantics.py — S70: slot 11 (0x2c/4) de la vtable runtime del
berserker (0x354e6b2c): que hace con el argumento SPEED que le pasa
ChangeAnimation. Verificar semantica aditiva (1.0 + bonus).
+ dump del handler de ataque del berserker (0x3517d62c ventana amplia).
"""
import pefile, struct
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

# vtable runtime berserker @RVA 0x4e6b2c
VT = 0x4e6b2c
print("=== vtable berserker slots 9..13 (RVA 0x4e6b2c) ===")
for slot in range(9, 14):
    off = rva2off(VT + slot * 4)
    ptr = struct.unpack("<I", data[off:off+4])[0]
    print(f"  slot[{slot}] @RVA 0x{VT+slot*4:x} = 0x{ptr:08x}")

off = rva2off(VT + 11 * 4)
ptr = struct.unpack("<I", data[off:off+4])[0]
rva_fn = ptr - base
print(f"\n=== desensamblado slot[11] (0x{ptr:08x}, RVA 0x{rva_fn:x}) ===")
fo = rva2off(rva_fn)
for i in md.disasm(data[fo:fo+0x130], ptr):
    ann = ""
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        t = int(i.op_str, 16)
        ann = f"   ; sub_{t-base:x}"
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}")
    if i.mnemonic == "ret":
        break
