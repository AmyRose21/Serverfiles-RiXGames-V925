#!/usr/bin/env python3
"""S89j — Rest of the lobby send function (0x45F710): header + wire send."""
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

def disas(start_va, length, title):
    print("\n" + "#" * 74)
    print("## %s  (0x%08X)" % (title, start_va))
    print("#" * 74)
    off = va2off(start_va)
    for ins in md.disasm(data[off:off + length], start_va):
        print("0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))

disas(0x45F837, 0x160, "send fn part 2 (post-encrypt)")
disas(0x45F990, 0x120, "send fn part 3 (queue/flush?)")
