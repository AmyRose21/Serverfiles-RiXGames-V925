#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep9.py — S75 pre-build: (1) census ALL readers/writers of [reg+0x39d0]
(wolf region) and [reg+0x39cc] (boss region) — must be only the 2 strike
stores + deadline blocks; (2) find the NewClearState thunk (FF 25 C0 E5 4B 35)
and the CTString copy/dtor thunks in .text; (3) verify the 5 hook-site bytes;
(4) the boss's [0x39ac]+[0x39cc] deadline block shape.
"""
import capstone, pefile, struct

DLL = "/home/z/my-project/work/s74/entitiesmp_v44.dll"
data = open(DLL, "rb").read()
pe = pefile.PE(data=data)
IB = pe.OPTIONAL_HEADER.ImageBase

def va2off(va):
    for s in pe.sections:
        base = s.VirtualAddress + IB
        if base <= va < base + max(s.Misc_VirtualSize, s.SizeOfRawData):
            if va - base < s.SizeOfRawData:
                return s.PointerToRawData + (va - base)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
tsec = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".text"][0]
T_VA, T_RAW, T_SZ = tsec.VirtualAddress + IB, tsec.PointerToRawData, tsec.SizeOfRawData
blob = data[T_RAW:T_RAW+T_SZ]

# 1) census [0x39d0] / [0x39cc] / [0x39ac]
print("=== census: [reg+0x39d0] (wolf 0x35170000-0x35184000) ===")
o, end = va2off(0x35170000), va2off(0x35184000)
for ins in md.disasm(data[o:end], 0x35170000):
    if "0x39d0" in ins.op_str:
        print(f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}")
print("=== census: [reg+0x39cc] + [reg+0x39ac] (boss 0x351a8000-0x351ac000) ===")
o, end = va2off(0x351a8000), va2off(0x351ac000)
for ins in md.disasm(data[o:end], 0x351a8000):
    if "0x39cc" in ins.op_str or "0x39ac" in ins.op_str:
        print(f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}")

# 2) thunks
print("\n=== thunks in .text ===")
for name, pat in (("NewClearState", bytes.fromhex("ff25c0e54b35")),
                  ("IsAnimationPlaying", bytes.fromhex("ff25c4e54b35")),
                  ("CTString-copy", bytes.fromhex("ff2508e34b35")),
                  ("CTString-dtor", bytes.fromhex("ff2548e24b35"))):
    i = blob.find(pat)
    print(f"  {name}: {'0x%08x' % (T_VA + i) if i >= 0 else 'NOT FOUND'}")

# 3) hook-site bytes
print("\n=== hook site bytes (v44) ===")
for site in (0x351a96c7, 0x351a9940, 0x3517fdfc, 0x3517ff34, 0x359bb4cc):
    o = va2off(site)
    print(f"  {hex(site)}: {data[o:o+8].hex(' ')}")

# 4) boss deadline block
print("\n=== boss [0x39ac]/[0x39cc] deadline context ===")
o = va2off(0x351a8000)
for ins in md.disasm(data[o:o+0x4000], 0x351a8000):
    if ins.mnemonic in ("fld", "fadd", "fstp") and ("0x39cc" in ins.op_str or "0x39ac" in ins.op_str):
        print(f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}")
