#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_gate2.py — S73: robust scan for ALL instructions using disp32 0x38ac in
.text and .exp2 (raw pattern 'AC 38 00 00'), disassembling a window around
each hit to decode the actual instruction (writer/reader/gate).
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)
md = Cs(CS_ARCH_X86, CS_MODE_32)

def dis_win(buf, base_va, hit_off, before=12, after=8):
    """disassemble a window ending exactly at each possible instruction that
    contains the hit; return the best-decoding instruction covering hit_off."""
    results = []
    for start in range(max(0, hit_off - 12), hit_off + 1):
        try:
            insns = list(md.disasm(buf[start:hit_off + 8], base_va + start))
            for j, ins in enumerate(insns):
                if ins.address + len(ins.bytes) > hit_off + 4 and hit_off >= ins.address:
                    results.append(ins)
                    break
        except Exception:
            pass
    return results

for sname in (".text", ".exp2"):
    s = [x for x in pe.sections if x.Name.rstrip(b"\0") == sname.encode()][0]
    buf = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
    base = IMG + s.VirtualAddress
    print(f"===== {sname} (VA 0x{base:08X}+, size 0x{len(buf):X}) =====")
    pos = 0
    total = 0
    while True:
        pos = buf.find(b"\xac\x38\x00\x00", pos)
        if pos < 0:
            break
        cands = dis_win(buf, base, pos)
        for ins in cands:
            if "0x38ac" in ins.op_str:
                print(f"  0x{ins.address:08X}: {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}")
                total += 1
                break
        pos += 1
    print(f"  total: {total}")
