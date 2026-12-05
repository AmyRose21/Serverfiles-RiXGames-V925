#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_slow3.py — S71: el consumidor del slow.
(1) census de lectores/consumidores de [reg+0x2ec8]/[reg+0x2ecc] en todo .text.
(2) Disensamblar los consumidores (el que aplica slow a la victima).
(3) Verificar si IceBullet/CIceWind (region 0x3510f000-0x35113000) escribe
    [victim+0x814] o que campo toca en la victima.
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

def off2va(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return base + s.VirtualAddress + (off - s.PointerToRawData)
    return None

IAT = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            IAT[imp.address] = imp.name.decode()

# .text bounds
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".text":
        T_OFF, T_VA = s.PointerToRawData, base + s.VirtualAddress
        text = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]

# (1) census 0x2ec8 / 0x2ecc
for target, name in ((0x2ec8, "SlowProbability acumulado"), (0x2ecc, "FreezeProbability acumulado")):
    print(f"=== (1) accesos a [reg+0x{target:x}] ({name}) ===")
    for m in re.finditer(re.escape(struct.pack("<I", target)), text):
        o = m.start()
        va = T_VA + o
        for back in (2, 3):
            chunk = text[o-back:o]
            ins = list(md.disasm(chunk + text[o:o+6], 0, count=1))
            if ins and "0x%x]" % target in ins[0].op_str:
                print(f"  0x{T_VA + o - back:08x}: {ins[0].mnemonic} {ins[0].op_str}")
                break

# (3) la region del IceBullet: buscar writes [reg+0x814] y que hace al golpear
print("\n=== (3) writes [reg+0x814] en region IceBullet 0x3510f000-0x35113000 ===")
off_lo = va2off(0x3510f000); off_hi = va2off(0x35113000)
region = data[off_lo:off_hi]
found = False
for m in re.finditer(re.escape(struct.pack("<I", 0x814)), region):
    o = m.start()
    for back in (2, 3):
        ins = list(md.disasm(region[o-back:o+6], 0, count=1))
        if ins and "0x814]" in ins[0].op_str:
            print(f"  0x{0x3510f000 + o - back:08x}: {ins[0].mnemonic} {ins[0].op_str}")
            found = True
if not found:
    print("  (ninguno)")

# vtable CIceWind completa: slots no-thunk
print("\n=== vtable CIceWind 0x354c8ad4 slots 96-130 ===")
off = va2off(0x354c8ad4)
for i in range(96, 130):
    p = struct.unpack("<I", data[off+i*4:off+i*4+4])[0]
    if not (base <= p < base + 0xa00000):
        break
    mark = "" if (0x353fd000 <= p < 0x353fe000) else "   <== REAL"
    print(f"  slot[{i}] = 0x{p:08x}{mark}")
