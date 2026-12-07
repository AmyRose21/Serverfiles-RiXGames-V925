#!/usr/bin/env python3
"""S89m — Find the ChannelChat (opcode 34) sender among the 0x45F710 callers.

Method: for each E8 call site of 0x45F710, disassemble the 0x120 bytes
before it and look for stores of the immediate 34 (0x22) into the packet
buffer (mov word/dword [x], 0x22 / push 0x16). Also list the enclosing
function start (int3-scan) so we can name the sender functions.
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

text = [s for s in secs if s[0] == '.text'][0]
tdata = data[text[3]:text[3] + text[4]]
tva = base + text[1]

callers = []
for i in range(len(tdata) - 5):
    if tdata[i] == 0xE8:
        rel = struct.unpack('<i', tdata[i + 1:i + 5])[0]
        if tva + i + 5 + rel == 0x45F710:
            callers.append(tva + i)

def find_func_start(va):
    off = va2off(va)
    for back in range(0, 0x3000):
        o = off - back
        if o < 1:
            break
        if data[o - 1] == 0xCC and data[o] != 0xCC:  # int3 padding boundary
            return va - back
    return None

print("=== callers whose preceding bytes store 0x22 (opcode 34) ===")
for c in callers:
    off = va2off(c)
    back = tdata[off - 0x150:off]
    hit = False
    for pat in (b'\x22\x00\x00\x00', b'\x22\x00'):
        # look for c7-type stores: 34 as imm32 or imm16 with C7/66C7 nearby
        idx = back.find(pat)
        while idx >= 0:
            pre = back[max(0, idx - 8):idx]
            if b'\xc7' in pre or b'\x66\xc7' in pre or b'\x68' in pre or \
                    b'\x6a' in pre or b'\xba' in pre or b'\xb8' in pre:
                hit = True
                break
            idx = back.find(pat, idx + 1)
        if hit:
            break
    if hit:
        fs = find_func_start(c)
        print("call@0x%08X  enclosing fn ~0x%08X" % (c, fs or 0))

# ALSO: search pushes of 0x16 (22 dec = 'push 6Ah 16'?) no — push 0x16 = 6A 16
print("\n=== push 0x16 / mov imm 0x16 near send calls (alt encoding) ===")
for c in callers:
    off = va2off(c)
    back = tdata[off - 0x60:off]
    if b'\x6a\x16' in back or b'\x68\x16\x00\x00\x00' in back:
        fs = find_func_start(c)
        print("call@0x%08X  enclosing fn ~0x%08X" % (c, fs or 0))
