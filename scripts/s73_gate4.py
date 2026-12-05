#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_gate4.py — S73: decode every 0x38ac-disp instruction (direct slicing).
Goal: verify [npc+0x38ac] is the CREATURE SLOT (writers at entity creation;
retail AngelKnight1 vt130 gates on 0x67=103; clone Main gates on 0x9C=156).
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

SECTIONS = [(".text", 0x400, 0x4BCA00, 0x1000), (".exp2", 0x6DCC00, 0x12600, 0x9A9000)]

for name, raw, size, rva in SECTIONS:
    buf = data[raw:raw + size]
    print(f"===== {name} VA 0x{IMG+rva:08X}+ =====")
    seen = set()
    pos = 0
    while True:
        pos = buf.find(b"\xac\x38\x00\x00", pos)
        if pos < 0:
            break
        for back in range(0, 11):
            start = pos - back
            ok = False
            for ins in md.disasm(buf[start:start + 26], IMG + rva + start):
                a0, a1 = ins.address, ins.address + len(ins.bytes)
                if a0 <= IMG + rva + pos and IMG + rva + pos + 4 <= a1 and "0x38ac" in ins.op_str:
                    if ins.address not in seen:
                        seen.add(ins.address)
                        print(f"  0x{ins.address:08X}: {ins.bytes.hex():<28} {ins.mnemonic} {ins.op_str}")
                    ok = True
                break  # only first instruction from each start
            if ok:
                break
        pos += 1
    print(f"  total: {len(seen)}")
