#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm7.py — S74 parte 7:
1) Dump handlers ev9 (0x35157890) y ev10 (0x35157950) — la cadena post-Attack_01.
2) Dump Attack_02 desde su SetTimerAfter (0x35158AEA) hasta el final.
3) Bytes exactos en los 2 sites SetTimerAfter (para el retarget v43).
4) Scan de refs absolutas 0x35xxxxxx existentes en .exp2 (precedente: ¿los
   stubs v37/v41 ya usan direcciones absolutas?).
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

def disasm(start_va, n_bytes, title=""):
    print(f"--- {title} 0x{start_va:08X} (+0x{n_bytes:X}) ---")
    o = va2off(start_va)
    for ins in md.disasm(data[o:o + n_bytes], start_va):
        print(f"  0x{ins.address:08X}: {ins.bytes.hex():<16} {ins.mnemonic:<8s} {ins.op_str}")

disasm(0x35157890, 0x60, "[1] handler ev9 0x35157890 (post-Attack_01, estado 1)")
print()
disasm(0x35157950, 0x50, "[2] handler ev10 0x35157950")
print()
disasm(0x35158AEA, 0x50, "[3] Attack_02: desde SetTimerAfter hasta el ret")
print()

print("[4] bytes exactos en los 2 sites SetTimerAfter:")
for va in (0x35158623, 0x35158AEA):
    o = va2off(va)
    print(f"  0x{va:08X}: {data[o:o+8].hex()}")

print("\n[5] refs absolutas 0x35xxxxxx existentes en la cola .exp2 (file 0x6DD600-0x6EF400):")
cnt = 0
for off in range(0x6DD600, 0x6EF400 - 4, 1):
    v = struct.unpack_from("<I", data, off)[0]
    if 0x35000000 <= v < 0x35A00000:
        # solo si esta alineado o en medio de codigo/cave — reportar igualmente
        cnt += 1
        if cnt <= 25:
            print(f"  file 0x{off:X}: dword 0x{v:08X}")
print(f"  total dwords tipo VA: {cnt}")
