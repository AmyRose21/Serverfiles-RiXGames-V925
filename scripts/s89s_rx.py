#!/usr/bin/env python3
"""S89s — RX path of the lobby: recv fn 0x4686D0 + decrypt + dispatch.
Goal: find where received frames go and if there's a callable
'add line to lobby chat box'."""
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

off = va2off(0x4686D0)
print("### RX fn 0x4686D0 (recv + dispatch)")
for ins in md.disasm(data[off:off + 0x1D0], 0x4686D0):
    print("0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
