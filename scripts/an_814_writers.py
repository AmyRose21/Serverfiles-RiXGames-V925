#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_814_writers.py — S70: quien escribe [this+0x814] (el campo speed de
ChangeAnimation) y quien escribe/lee [this+0x7dc] (el gate que fuerza 1.0).
Tambien dump del float constante 0x354c145c.
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

TEXT = None
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".text":
        TEXT = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
trva, toff, tsize = TEXT
text = data[toff:toff+tsize]

def fileoff2va(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return base + s.VirtualAddress + (off - s.PointerToRawData)
    return None

def va2fileoff(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

# escritores de [reg+0x814]: mov [reg+0x814], reg/imm -> 89 xx 14 81 00 00 / c7 xx 14 81 00 00
print("=== escrituras a [reg+0x814] ===")
for m in re.finditer(re.escape(struct.pack("<I", 0x814)), text):
    o = m.start()
    # mirar 2-3 bytes antes
    for back in (2, 3):
        chunk = text[o-back:o]
        ins = list(md.disasm(chunk + text[o:o+6], 0, count=1))
        if ins and ins[0].mnemonic in ("mov",) and ("0x814]" in ins[0].op_str) and ins[0].op_str.startswith("dword ptr ["):
            va = fileoff2va(o - back + toff - toff) if False else base + trva + (o - back)
            print(f"  @VA 0x{base + trva + o - back:08x}: {ins[0].mnemonic} {ins[0].op_str}")
            break

# lecturas [reg+0x814]
print("\n=== lecturas de [reg+0x814] (fld/mov) ===")
for m in re.finditer(re.escape(struct.pack("<I", 0x814)), text):
    o = m.start()
    for back in (2, 3):
        chunk = text[o-back:o]
        ins = list(md.disasm(chunk + text[o:o+6], 0, count=1))
        if ins and (ins[0].mnemonic in ("fld", "mov", "fild", "push") or
                   (ins[0].mnemonic == "cmp")):
            if "0x814]" in ins[0].op_str:
                va = base + trva + o - back
                print(f"  @VA 0x{va:08x}: {ins[0].mnemonic} {ins[0].op_str}")
            break

# accesos a [reg+0x7dc]
print("\n=== accesos a [reg+0x7dc] ===")
for m in re.finditer(re.escape(struct.pack("<I", 0x7dc)), text):
    o = m.start()
    for back in (2, 3):
        chunk = text[o-back:o]
        ins = list(md.disasm(chunk + text[o:o+6], 0, count=1))
        if ins and "0x7dc]" in ins[0].op_str:
            va = base + trva + o - back
            print(f"  @VA 0x{va:08x}: {ins[0].mnemonic} {ins[0].op_str}")
            break

# constante 0x354c145c
off = va2fileoff(0x354c145c)
print(f"\nconst 0x354c145c = {struct.unpack('<f', data[off:off+4])[0]:g} (0x{0x354c145c:08x})")
# y una segunda constante cercana por si acaso
for c in (0x354c1458, 0x354c1460):
    off = va2fileoff(c)
    print(f"const 0x{c:08x} = {struct.unpack('<f', data[off:off+4])[0]:g}")
