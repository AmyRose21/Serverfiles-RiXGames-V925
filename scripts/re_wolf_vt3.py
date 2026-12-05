#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_wolf_vt3.py — S68 paso 5: mapa completo de la zona de vtables berserker
(.rdata 0x4e6800-0x4e6d80) + quien instala cada una.

Hechos confirmados:
  - New CNpcBerserkerWolf (ficha 0x634ff8 +0x30 = 0x3517c560):
      push 0x39b0; operator new; ctor 0x351777a0; mov [esi], 0x354e6b2c; ret
    => objeto runtime [this] = 0x354e6b2c => slot[68] EFECTIVO = dword @RVA
       0x4e6b2c+0x110 = 0x4e6c3c.
  - Otro instalador de 0x354e6b2c @0x3517c6e2 (¿quien es?).
  - Instalador de 0x354e68b4 @0x3517c5e8 (¿CNpcBerserkerWolfBase?).
"""
import pefile, struct
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()

exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[ib + e.address] = e.name.decode(errors="replace")

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def u32(rva):
    return struct.unpack("<I", data[rva2off(rva): rva2off(rva)+4])[0]

md = Cs(CS_ARCH_X86, CS_MODE_32)

FUNC_KNOWN = {}
for va, n in exp.items():
    FUNC_KNOWN.setdefault(va, n)

print("=== ZONA VTABLES BERSERKER: .rdata 0x4e6800..0x4e6d80 (dwords) ===")
for rva in range(0x4e6800, 0x4e6d80, 4):
    v = u32(rva)
    ann = ""
    if 0x35000000 <= v < 0x35700000:
        if v in FUNC_KNOWN:
            nm = FUNC_KNOWN[v]
            ann = "  EXPORT " + nm[:60]
        else:
            # thunk jmp [IAT]? leer bytes en .text
            off = rva2off(v - ib)
            if off:
                b = data[off:off+6]
                if b[0] == 0xff and b[1] == 0x25:
                    tgt_iat = struct.unpack("<I", b[2:6])[0]
                    ann = f"  THUNK->IAT 0x{tgt_iat:08x}"
                else:
                    ann = "  .text"
    marks = []
    for label, marker in [("<<A vt[68] stub RD", 0x4e6a5c), ("<<B+0x110 slot68_efectivo", 0x4e6c3c),
                          ("<<stub RD otra vtable", 0x4e6cd4), ("A-ini", 0x4e694c),
                          ("B-ini(instalada)", 0x4e6b2c), ("B'-ini(base)", 0x4e68b4),
                          ("C-ini?", 0x4e6bc4)]:
        if rva == marker:
            marks.append(label)
    print(f"  RVA 0x{rva:06x} (VA 0x{ib+rva:08x}): 0x{v:08x}{ann} {' '.join(marks)}")

print("\n=== FUNCION DEL SEGUNDO INSTALADOR de 0x354e6b2c (@0x3517c6e2) ===")
off = rva2off(0x17c6c0)
for ins in md.disasm(data[off:off+0x80], 0x3517c6c0):
    print(f"  0x{ins.address:08x}  {ins.mnemonic} {ins.op_str}")

print("\n=== FUNCION DEL INSTALADOR de 0x354e68b4 (@0x3517c5e0, repaso) ===")
off = rva2off(0x17c5e0)
for ins in md.disasm(data[off:off+0x30], 0x3517c5e0):
    print(f"  0x{ins.address:08x}  {ins.mnemonic} {ins.op_str}")
