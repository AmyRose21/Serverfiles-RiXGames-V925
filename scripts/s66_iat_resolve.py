#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66: resolve IAT slots used by the two RDs + strings + full 0x166e10."""
import struct, pefile
from capstone import *

DLL = '/home/z/my-project/rakion/repo/entitiesmp.dll'
d = open(DLL, 'rb').read()
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
IMG = pe.OPTIONAL_HEADER.ImageBase
TEXT = [s for s in secs if s[0]=='.text'][0]
md = Cs(CS_ARCH_X86, CS_MODE_32)

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro + (rva-va)
    raise ValueError(hex(rva))

# ---- IAT resolution ----
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            iat[imp.address] = f"{dll}!{imp.name.decode() if imp.name else '#'+str(imp.ordinal)}"

print("=== IAT slots used by the RDs ===")
for slot in [0x354be2a0, 0x354be074, 0x354be05c, 0x354be058, 0x354be054,
             0x354beb28, 0x354beb24, 0x354be6a0, 0x354be634, 0x354be6d4,
             0x354be8f8, 0x354bea44, 0x354bea3c, 0x354beb2c, 0x354be5b0,
             0x354be4bc, 0x354be248, 0x354be4c0, 0x354bf2b8, 0x354be050]:
    print(f"  [{slot:#x}] = {iat.get(slot, '??')}")

# ---- strings ----
print("\n=== strings at 0x354e56c4 / 0x354e56d0 ===")
for va in (0x354e56c4, 0x354e56d0):
    o = rva2off(va - IMG)
    s = d[o:o+48].split(b'\x00')[0]
    print(f"  {va:#x}: {s!r}")

# ---- full 0x166e10 ----
print("\n=== 0x166e10 full disasm (first 120 instrs) ===")
o = 0x166e10 - TEXT[1]
tbytes = d[TEXT[3]:TEXT[3]+TEXT[4]]
got = list(md.disasm(tbytes[o:o+900], 0x166e10))
for ins in got[:120]:
    print(f"  0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
    if ins.mnemonic.startswith('ret'): break
