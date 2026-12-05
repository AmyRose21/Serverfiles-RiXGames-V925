#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_gate3.py — S73 (fixed): robust decode of every instruction using disp32
0x38ac in .text and .exp2: for each raw 'AC 38 00 00' hit, try disassembling
from each start offset in [hit-10, hit] and keep any decoded instruction whose
bytes cover the hit and whose op_str mentions 0x38ac.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)
md = Cs(CS_ARCH_X86, CS_MODE_32)

for s in pe.sections:
    name = s.Name.rstrip(b"\0").decode()
    if name not in (".text", ".exp2"):
        continue
    buf = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
    base = IMG + s.VirtualAddress
    print(f"===== {name} VA 0x{base:08X}+ =====")
    seen = set()
    pos = 0
    while True:
        pos = buf.find(b"\xac\x38\x00\x00", pos)
        if pos < 0:
            break
        for back in range(0, 11):
            start = pos - back
            try:
                for ins in md.disasm(buf[start:start + 24], base + start):
                    a0, a1 = ins.address, ins.address + len(ins.bytes)
                    if a0 <= pos and pos + 4 <= a1 and "0x38ac" in ins.op_str:
                        key = ins.address
                        if key not in seen:
                            seen.add(key)
                            print(f"  0x{ins.address:08X}: {ins.bytes.hex():<26} {ins.mnemonic} {ins.op_str}")
                        break
            except Exception:
                pass
        pos += 1
    print(f"  total: {len(seen)}")
