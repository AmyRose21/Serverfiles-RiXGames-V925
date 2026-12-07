#!/usr/bin/env python3
"""S89f — Disassemble the lobby connection functions of rix.exe.

Targets:
  A. 0x45F570  net init (AES key + IV + WSAStartup) — full body
  B. send callers: 0x477220-ish, 0x477D60-ish, 0x47F020-ish — full bodies
     to identify which one moves data through 0x685320 (world/lobby).
  C. 0x45F400-ish recv loop region (references send IAT @0x45F4CD).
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

def disas(start_va, length, title):
    print("\n" + "=" * 70)
    print("%s  (0x%08X, %d bytes)" % (title, start_va, length))
    print("=" * 70)
    off = va2off(start_va)
    for ins in md.disasm(data[off:off + length], start_va):
        print("0x%08X  %-8s %-40s" % (ins.address, ins.mnemonic, ins.op_str))

disas(0x45F570, 0x1E0, "A: net-init (AES key + IV + WSAStartup)")
disas(0x477220, 0x200, "B1: send caller region 0x477220")
disas(0x477D60, 0x120, "B2: send caller region 0x477D60")
disas(0x47F020, 0xC0, "B3: send caller region 0x47F020")
