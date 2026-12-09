#!/usr/bin/env python3
"""S106 part 3: locate + disassemble every function that references the cipher
state global 0x364692f8 (the runtime key buffer). For each ref, find the
function start by scanning back to int3/nop padding, then disasm."""
import struct

import capstone
import pefile

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
OUT = "/home/z/my-project/rakion-work/s106_cipher"
pe = pefile.PE(ENG)
BASE = pe.OPTIONAL_HEADER.ImageBase
DATA = pe.__data__
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

REFS = [0x1F9A0A, 0x1FBBEF, 0x1FCF8B, 0x204BB4, 0x204C3C, 0x204E50, 0x204F52,
        0x204FCF, 0x2073AE, 0x2083A4, 0x2084A4, 0x208671, 0x208EA1, 0x208F71,
        0x20EDF2, 0x20EF94, 0x20F0DF, 0x2129F6, 0x212C96, 0x212DB1, 0x213171]


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)


def read(rva, n):
    off = rva2off(rva)
    return DATA[off:off + n]


def func_start(rva, back=0x2000):
    off = rva2off(rva)
    lo = max(0, off - back)
    # scan back for int3 int3 or nop nop nop nop padding (>=2)
    for i in range(off - 1, lo, -1):
        if DATA[i] == 0xCC and DATA[i - 1] == 0xCC:
            return rva_of_off(i + 1)
        if DATA[i] == 0x90 and DATA[i - 1] == 0x90 and DATA[i - 2] == 0x90:
            return rva_of_off(i + 1)
    return rva


def rva_of_off(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return s.VirtualAddress + (off - s.PointerToRawData)
    raise ValueError(off)


starts = {}
for r in REFS:
    st = func_start(r)
    starts.setdefault(st, []).append(r)
print("function starts:", {hex(k): [hex(x) for x in v] for k, v in starts.items()})

with open(f"{OUT}/state_writer_funcs.txt", "w") as f:
    for st, refs in sorted(starts.items()):
        f.write(f"\n\n########## function @ rva {st:#x} (VA {BASE + st:#x}) — refs {refs} ##########\n")
        code = read(st, 0x3000)
        n = 0
        for ins in md.disasm(code, BASE + st):
            mark = " <== STATE REF" if any(abs(ins.address - BASE - r) < 8 for r in refs) else ""
            f.write(f"{ins.address:08x}  {ins.bytes.hex():<22} {ins.mnemonic} {ins.op_str}{mark}\n")
            n += 1
            if ins.mnemonic == "int3" and n > 20:
                break
            if n >= 2600:
                f.write("-- maxn --\n")
                break
print("written state_writer_funcs.txt")
