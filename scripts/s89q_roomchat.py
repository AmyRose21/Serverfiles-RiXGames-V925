#!/usr/bin/env python3
"""S89q — 1) Disasm 0x462090 (op 71/72 sender: room chat?).
2) Find callers of 0x460DF0 (SendChannelChat) — the UI Enter handler.
3) Quick look at the RX dispatch path 0x4686D0 for the op34 display side."""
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

text = [s for s in secs if s[0] == '.text'][0]
tdata = data[text[3]:text[3] + text[4]]
tva = base + text[1]

def callers_of(tgt):
    out = []
    for i in range(len(tdata) - 5):
        if tdata[i] == 0xE8:
            rel = struct.unpack('<i', tdata[i + 1:i + 5])[0]
            if tva + i + 5 + rel == tgt:
                out.append(tva + i)
    return out

def disas(start_va, length, title):
    print("\n" + "#" * 72)
    print("## %s (0x%08X)" % (title, start_va))
    print("#" * 72)
    off = va2off(start_va)
    for ins in md.disasm(data[off:off + length], start_va):
        print("0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))

print("callers of 0x460DF0 (SendChannelChat): %s" %
      ["0x%08X" % c for c in callers_of(0x460DF0)])
print("callers of 0x462090 (op71/72): %s" %
      ["0x%08X" % c for c in callers_of(0x462090)])
disas(0x462090, 0xE8, "op71/72 sender")
