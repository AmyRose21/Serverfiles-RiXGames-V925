#!/usr/bin/env python3
"""S89n — Disassemble the send wrappers at 0x45FC90..0x45FF00 (the two
first callers of 0x45F710) to learn the generic packet-build pattern."""
import pefile
from capstone import *

PE = "/home/z/my-project/repo/work/s89/rix.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections]
data = open(PE, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return pr + (rva - r)
    return None

off = va2off(0x45FC90)
print("### wrappers region 0x45FC90..0x45FF00")
for ins in md.disasm(data[off:off + 0x270], 0x45FC90):
    print("0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
