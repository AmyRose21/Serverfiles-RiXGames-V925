#!/usr/bin/env python3
"""S106 part 2: disassemble the block disk reader (0x36206570) that feeds the
cache, plus the custom cipher cluster around it:
  0x361fafe0  init (copies 32-byte blob from 0x364692f8)
  0x361fb010  mixing/cipher function (rotations, table 0x36306c10)
Dump: blob bytes, the 0x36306c10 table, and full disasm of all three.
"""
import struct

import capstone
import pefile

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
OUT = "/home/z/my-project/rakion-work/s106_cipher"
pe = pefile.PE(ENG)
BASE = pe.OPTIONAL_HEADER.ImageBase
DATA = pe.__data__


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)


def read(rva, n):
    off = rva2off(rva)
    return DATA[off:off + n]


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def disasm(rva, name, maxn=1200):
    code = read(rva, 8192)
    out = [f"==== {name} @ rva {rva:#x} (VA {BASE + rva:#x}) ===="]
    n = 0
    for ins in md.disasm(code, BASE + rva):
        out.append(f"{ins.address:08x}  {ins.bytes.hex():<22} {ins.mnemonic} {ins.op_str}")
        n += 1
        if ins.mnemonic == "int3" and n > 10:
            out.append(f"-- int3 padding after {n} --")
            break
        if n >= maxn:
            out.append("-- maxn reached --")
            break
    return "\n".join(out)


txt = []
txt.append(disasm(0x206570, "block_disk_read_0x36206570"))
txt.append(disasm(0x1fafe0, "init32_0x361fafe0"))
txt.append(disasm(0x1fb010, "mixer_0x361fb010"))
txt.append(disasm(0x1fafb0, "zeroer_0x361fafb0"))
with open(f"{OUT}/blockreader_disasm.txt", "w") as f:
    f.write("\n\n".join(txt))
print("written blockreader_disasm.txt")

# 32-byte blob at VA 0x364692f8 -> rva 0x4692f8
blob = read(0x4692f8, 64)
print("blob @0x364692f8 (64B):", blob.hex())
with open(f"{OUT}/blob_364692f8.bin", "wb") as f:
    f.write(blob)

# table at 0x36306c10 -> rva 0x306c10 (dump 256 dwords and look around)
t = read(0x306c10 - 0x40, 0x400 + 0x40)
vals = struct.unpack("<144I", t)
with open(f"{OUT}/table_36306c10.txt", "w") as f:
    f.write("context -0x40 .. +0x400 around 0x36306c10:\n")
    for i, v in enumerate(vals):
        rva = 0x306c10 - 0x40 + i * 4
        f.write(f"  rva {rva:#x}: {v:08x}\n")
print("table dumped")
print("first 16 dwords from 0x36306c10:", [hex(v) for v in struct.unpack_from("<16I", read(0x306c10, 64))])

# also: where is 0x361fb010 / 0x361fafe0 called from? scan rel32 calls
import re
code_rva = None
for s in pe.sections:
    if s.Characteristics & 0x20000000:  # IMAGE_SCN_MEM_EXECUTE
        code_rva = s.VirtualAddress
        code_len = s.Misc_VirtualSize
        code = read(code_rva, code_len)
        print(f"exec section rva {code_rva:#x} len {code_len:#x}")
        for target, name in ((0x1fafe0, "init32"), (0x1fb010, "mixer"), (0x206570, "blockread")):
            tva = BASE + target
            hits = []
            for i in range(len(code) - 5):
                if code[i] == 0xE8:
                    rel = struct.unpack_from("<i", code, i + 1)[0]
                    va = BASE + code_rva + i
                    if va + 5 + rel == tva:
                        hits.append(va - BASE)
            print(f"callers of {name}: {[hex(h) for h in hits]}")
        break
