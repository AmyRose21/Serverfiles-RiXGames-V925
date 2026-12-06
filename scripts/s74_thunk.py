#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_thunk.py — S74: 1) buscar thunk jmp [0x354be278] (SetTimerAfter) en .text
(para jmp rel32 position-independent). 2) Inspeccionar la region de stubs v37
(0x6DD660): son codigo con refs absolutas o data?
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s73/entitiesmp_v42.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

# [1] scan FF 25 78 E2 4B 35 (jmp [IAT SetTimerAfter]) en TODO el archivo
pat = bytes([0xFF, 0x25]) + struct.pack("<I", 0x354BE278)
print("[1] buscando thunk 'jmp [0x354be278]' (SetTimerAfter):")
found = []
start = 0
while True:
    i = data.find(pat, start)
    if i < 0:
        break
    found.append(i)
    start = i + 1
for i in found:
    # a que VA corresponde?
    for s in pe.sections:
        if s.PointerToRawData <= i < s.PointerToRawData + s.SizeOfRawData:
            va = IMG + s.VirtualAddress + (i - s.PointerToRawData)
            print(f"  file 0x{i:X} -> VA 0x{va:08X} (seccion {s.Name.rstrip(b'0').decode(errors='replace')})")
print(f"  total: {len(found)}")

# [2] que hay en la region de stubs v37 (file 0x6DD660)?
print("\n[2] region stubs v37 (file 0x6DD660, VA 0x359A9660) — primeras 40 instrucciones decodificadas:")
o = 0x6DD660
cnt = 0
pos = o
while pos < o + 0x200 and cnt < 40:
    got = list(md.disasm(data[pos:pos+16], IMG + 0x9a9660 + (pos - o)))
    if not got:
        pos += 1
        continue
    for g in got[:1]:
        print(f"  0x{g.address:08X}: {g.bytes.hex():<14} {g.mnemonic} {g.op_str}")
        cnt += 1
    pos += len(got[0].bytes)

# [3] los dwords 0x359A9000 @file 0x6DD662+8k: ver contexto como data
print("\n[3] hexdump file 0x6DD650-0x6DD6A0:")
print("  " + data[0x6DD650:0x6DD6A0].hex(" "))
