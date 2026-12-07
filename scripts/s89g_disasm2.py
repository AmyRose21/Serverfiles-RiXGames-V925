#!/usr/bin/env python3
"""S89g — Full disasm of the wire send/recv functions + recv loop start.

  1. Find the start of the recv-loop function containing 0x45F4CD (scan
     back for int3 padding + prologue).
  2. Full bodies of send callers: 0x477220, 0x477D60, 0x47F020.
  3. Identify which uses *[0x685320] crypto contexts (+0x22CEC/+0x22CF0).
"""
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

# 1) find start of the function containing 0x45F4CD: scan back for
#    int3 padding or 'ret' + prologue
def find_func(va, maxback=0x1000):
    off = va2off(va)
    for back in range(0, maxback):
        o = off - back
        if o < 1:
            break
        prev = data[o - 1]
        if prev in (0xC3, 0xCC) or data[o - 2:o] == b'\xC3\xCC':
            # candidate boundary; next must be a prologue-ish
            nxt = data[o:o + 3]
            if nxt[0] in (0x55, 0x53, 0x56, 0x57, 0x51, 0x52, 0x8B, 0xE9,
                          0x6A, 0x68, 0x33, 0x83, 0x80) or nxt[:2] in (
                    b'\x8B\xFF', b'\x8B\x0D'):
                return va - back
    return None

recv_fn = find_func(0x45F4CD)
print("recv-loop function start guess: 0x%08X" % (recv_fn or 0))

def disas(start_va, length, title):
    print("\n" + "=" * 72)
    print("%s  (0x%08X)" % (title, start_va))
    print("=" * 72)
    off = va2off(start_va)
    for ins in md.disasm(data[off:off + length], start_va):
        print("0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))

disas(0x477220, 0x1B0, "send caller 1")
disas(0x477D60, 0x90, "send caller 2")
disas(0x47F020, 0x70, "send caller 3")
