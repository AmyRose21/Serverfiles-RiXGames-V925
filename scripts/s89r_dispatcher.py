#!/usr/bin/env python3
"""S89r — The chat submit dispatcher containing calls at 0x409101 (op34)
and 0x4091B1 (op71). Find its start and full body."""
import pefile, struct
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

# find start: scan back for int3 boundary
def find_func_start(va, maxback=0x4000):
    off = va2off(va)
    for back in range(0, maxback):
        o = off - back
        if o < 1:
            break
        if data[o - 1] == 0xCC and data[o] != 0xCC:
            return va - back
    return None

fs = find_func_start(0x409101)
print("dispatcher fn start: 0x%08X" % (fs or 0))
off = va2off(fs)
length = 0x300
print("### dispatcher full body")
for ins in md.disasm(data[off:off + length], fs):
    mark = ""
    if ins.address == 0x409101:
        mark = "   <<< SendChannelChat(op34)"
    if ins.address == 0x4091B1:
        mark = "   <<< SendFieldChatTCP(op71)"
    print("0x%08X  %-8s %-42s%s" % (ins.address, ins.mnemonic,
                                     ins.op_str, mark))
