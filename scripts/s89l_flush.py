#!/usr/bin/env python3
"""S89l — Find the queue FLUSHER (reads rIdx +0x22CE6, sends wire frames)
and the callers of SendEncrypted 0x45F710 (E8 rel32 xrefs)."""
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

# 1) find E8 callers of 0x45F710 and 0x477D60 and 0x477150
print("=== E8 callers ===")
for tgt in (0x45F710, 0x477D60, 0x477150, 0x47F020):
    callers = []
    for i in range(len(tdata) - 5):
        if tdata[i] == 0xE8:
            rel = struct.unpack('<i', tdata[i + 1:i + 5])[0]
            if tva + i + 5 + rel == tgt:
                callers.append(tva + i)
    print("call 0x%08X <- %s" % (tgt, ["0x%08X" % c for c in callers]))

# 2) find readers of +0x22CE6 (rIdx) / +0xECE6 (ring base)
print("\n=== disp32 0x22CE6/0x22CE8/0xECE6 refs in .text ===")
for off in (0x22CE6, 0x22CE8, 0xECE6):
    pat = struct.pack('<i', off)
    start = 0
    hits = []
    while True:
        i = tdata.find(pat, start)
        if i < 0:
            break
        va = tva + i
        hits.append(va)
        start = i + 1
    print("0x%X: %s" % (off, ["0x%08X" % v for v in hits]))

# 3) disassemble after 0x45FAE0 (flush candidates)
print("\n=== 0x45FAF0.. region ===")
off = va2off(0x45FAF0)
for ins in md.disasm(data[off:off + 0x200], 0x45FAF0):
    print("0x%08X  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
