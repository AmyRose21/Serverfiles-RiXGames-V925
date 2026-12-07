#!/usr/bin/env python3
"""S89h — Find all code referencing the world-net object offsets.

The net-init (0x45F570) writes:
   *[0x685320] + 0x22CEC  crypto ctx 2 (key 807B0CDD..., IV 0x1A7C9)
   *[0x685320] + 0x22CF0  crypto ctx 1 (v925 key, IV 0xC47F)
   *[0x685320] + 0x22CF4  SOCKET (recv loop reads it)
   +0x22CF8 / +0x22D10    critical sections

Scan .text for displacement patterns [reg+0x22CEC..0x22D10] and for
references to global 0x685320. Print each hit with context bytes.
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

text_sec = [s for s in secs if s[0] == '.text'][0]
tpr, tsz = text_sec[3], text_sec[4]
tva = base + text_sec[1]
tdata = data[tpr:tpr + tsz]

OFFS = [0x22CEC, 0x22CF0, 0x22CF4, 0x22CF8, 0x22D10]
print("=== displacement refs in .text ===")
hits = []
for off in OFFS:
    # common encodings: 8B/89/03/8D + modrm(10) with disp32, or 8B 8x etc.
    # just search the 4-byte LE disp in .text and disasm around
    pat = struct.pack('<i', off)
    start = 0
    while True:
        i = tdata.find(pat, start)
        if i < 0:
            break
        va = tva + i
        # disasm a window around to validate it's a real instruction
        window = tdata[max(0, i - 12):i + 8]
        ins_list = list(md.disasm(window, va - 12))
        for ins in ins_list:
            if (off in [x for x in ins.operands and [0]] if False else False):
                pass
        hits.append((va, off))
        start = i + 1
print("raw disp32 hits: %d" % len(hits))

# validate + show: disasm from a bit before and check any operand matches
valid = []
for va, off in hits:
    for back in range(1, 8):
        try:
            ins_list = list(md.disasm(tdata[va - back - tva:va - tva + 12],
                                      va - back))
        except Exception:
            continue
        for ins in ins_list:
            if ('0x%x' % off) in ins.op_str.replace(' ', '').lower() and \
                    '+' in ins.op_str:
                if (ins.address, off) not in [(v[0], v[3]) for v in valid]:
                    valid.append((ins.address, ins.mnemonic, ins.op_str, off))
                break
print("\nvalid instruction refs:")
for a, m, ops, off in sorted(set(valid)):
    print("0x%08X  %-8s %s   (offset 0x%X)" % (a, m, ops, off))

# refs to global 0x685320
print("\n=== refs to global 0x685320 ===")
pat = struct.pack('<I', 0x685320)
start = 0
g = []
while True:
    i = tdata.find(pat, start)
    if i < 0:
        break
    g.append(tva + i)
    start = i + 1
print("%d hits: %s" % (len(g), ["0x%08X" % v for v in g]))
