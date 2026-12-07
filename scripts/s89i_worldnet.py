#!/usr/bin/env python3
"""S89i — Disassemble the world/lobby net class functions completely.

Regions:
  R1: 0x45F6B0 .. 0x45F900  (post-init: crypto helpers / send?)
  R2: 0x4686D0 .. 0x4689A0  (recv + dispatch)
  R3: 0x4689A0 .. 0x468C60  (connect + socket setup)
"""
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

disas(0x45F6B0, 0x1A0, "R1a: crypto helper region")
disas(0x45F850, 0x100, "R1b: region with ctx1 read @0x45F81C..wait 0x45F8xx")
disas(0x4686D0, 0x130, "R2a: recv fn start")
disas(0x468800, 0x1A0, "R2b: decrypt + dispatch")
disas(0x4689A0, 0x2C0, "R3: connect + socket")
