#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_gate.py — S73: verify [npc+0x38ac] semantics (the boss gate): census its
WRITERS in .text (mov [reg+0x38ac], reg/imm). Expected: creature slot id,
written at entity creation. Also: extract the v41 wolf CAVE_A bytes (proven
in-game) from .exp2 extended tail + disassemble them.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA = IMG + TXT.VirtualAddress
raw = data[TXT.PointerToRawData:TXT.PointerToRawData + TXT.SizeOfRawData]
md = Cs(CS_ARCH_X86, CS_MODE_32)

# ---- 1) writers/readers of [reg+0x38ac] ----
# forms: 89 /r with disp32 = 0x38ac (mov [reg+0x38ac], reg)
#        C7 /0 id (mov [reg+0x38ac], imm32)
#        8B /r (mov reg, [reg+0x38ac]) readers
print("[1] instructions touching [reg+0x38ac] (disp32 0x38ac) in .text:")
found = 0
for ins in md.disasm(raw, TXT_VA):
    op = ins.op_str
    if "0x38ac" in op and ins.mnemonic in ("mov", "cmp", "add", "sub", "push", "lea"):
        print(f"  0x{ins.address:08X}: {ins.mnemonic} {op}")
        found += 1
print(f"  total: {found}")

# ---- 2) extract v41 wolf CAVE_A bytes ----
def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

off = va2off(0x359BB400)
cave = data[off:off + 0x90]
print("\n[2] v41 wolf CAVE_A @VA 0x359BB400 (file 0x%X) first 0x90 bytes:" % off)
print("    " + cave.hex())
print("\n    disassembly:")
for ins in md.disasm(cave, 0x359BB400):
    extra = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        t = int(ins.op_str, 16)
        if t == 0x35029AF0: extra = " <== hopping getter (guard)"
    print(f"    0x{ins.address:08X}: {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}{extra}")

# where does it end? find the ret 8
off_d = va2off(0x359BB490)
print(f"\n[3] CAVE_D @0x359BB490 (file 0x{off_d:X}) exists (wolf): {data[off_d:off_d+8].hex()}")

# 1.35f bits:
print(f"\n[4] 1.35f = 0x{struct.unpack('<I', struct.pack('<f', 1.35))[0]:08X}")
print(f"    1.25f = 0x{struct.unpack('<I', struct.pack('<f', 1.25))[0]:08X} (v41 reference)")
