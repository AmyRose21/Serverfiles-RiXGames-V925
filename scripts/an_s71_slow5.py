#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_slow5.py — S71: el lado NPC del slow: 0x3514bfd7 / 0x3514cbb8 / 0x3514ccd3.
Y las funciones hopping: getter 0x35029af0, setter 0x3504aa00, 0x3504aff0, 0x350d4f00.
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

IAT = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            IAT[imp.address] = imp.name.decode()

def dis(va, back, fwd, title):
    off = va2off(va)
    print(f"===== {title} =====")
    for i in md.disasm(data[off-back:off+fwd], va-back):
        ann = ""
        if i.mnemonic == "call":
            if i.op_str.startswith("dword ptr ["):
                try:
                    slot = int(i.op_str.split("[")[1].rstrip("]"), 16)
                    if slot in IAT:
                        ann = f"   ; {IAT[slot]}"
                except Exception:
                    pass
            elif i.op_str.startswith("0x"):
                ann = f"   ; sub_{int(i.op_str,16)-base:x}"
        m = " <<<" if i.address == va else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    print()

dis(0x3514bfd7, 0x60, 0x50, "sitio CNpcBase A: 0x3514bfd7")
dis(0x3514cbb8, 0x60, 0x50, "sitio CNpcBase B: 0x3514cbb8")
dis(0x3514ccd3, 0x60, 0x50, "sitio CNpcBase C: 0x3514ccd3")
dis(0x350d4f00, 0x00, 0x60, "hopping unregister? 0x350d4f00")
dis(0x3504aff0, 0x00, 0x50, "hopping getter2 0x3504aff0")
dis(0x3504aa00, 0x00, 0x60, "hopping setter 0x3504aa00")
dis(0x35029af0, 0x00, 0x40, "hopping getter 0x35029af0")
