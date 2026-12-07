#!/usr/bin/env python3
"""S89e — Trace the lobby wire send path in rix.exe.

  1. Find all `call [send]` / `call [recv]` / `call [connect]` sites
     (FF 15 xx: indirect call via IAT).
  2. Disassemble around the IV anchor 0x45F5DC to identify the crypto fn.
  3. For each send call site, walk back to find the enclosing function
     start (standard prologue scan) and report VA + size estimate.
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
md.detail = False

def va2off(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return pr + (rva - r)
    return None

def sec_of_va(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return n
    return None

IAT = {'send': 0x5FF2A4, 'recv': 0x5FF2D4, 'connect': 0x5FF2C8,
       'socket': 0x5FF2C4, 'closesocket': 0x5FF2DC, 'WSASocketA': 0x5FF2AC}

print("=== indirect call sites (FF 15 <iat>) ===")
sites = {}
for name, slot in IAT.items():
    pat = b'\xFF\x15' + struct.pack('<I', slot)
    start = 0
    hits = []
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        va = off2va = None
        # convert to VA
        for n, r, vs, pr, sz in secs:
            if pr <= i < pr + sz:
                va = base + r + (i - pr)
                break
        if va and sec_of_va(va) == '.text':
            hits.append(va)
        start = i + 1
    sites[name] = hits
    print("%-12s slot 0x%08X -> %d call sites: %s" %
          (name, slot, len(hits), ["0x%08X" % v for v in hits]))

# also direct jmp/cmp of IAT slots (stored function pointers)
print("\n=== other references (mov/lea/push) to send/recv IAT ===")
for name in ('send', 'recv'):
    slot = IAT[name]
    pat = struct.pack('<I', slot)
    start = 0
    refs = []
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        va = None
        for n, r, vs, pr, sz in secs:
            if pr <= i < pr + sz:
                va = base + r + (i - pr)
                break
        if va:
            refs.append((va, sec_of_va(va)))
        start = i + 1
    print("%s: %s" % (name, ["0x%08X(%s)" % (v, s) for v, s in refs]))

# function start scan: walk back up to 0x800 bytes for a standard prologue
def find_func_start(va):
    off = va2off(va)
    for back in range(0, 0x800):
        o = off - back
        if o < 0:
            break
        b = data[o:o + 3]
        # push ebp; mov ebp, esp  OR  sub esp  OR push regs (common)
        if b[0] == 0x55 and b[1] == 0x8B and b[2] == 0xEC:
            v = None
            for n, r, vs, pr, sz in secs:
                if pr <= o < pr + sz:
                    v = base + r + (o - pr)
                    break
            if v:
                return v, back
    return None, None

print("\n=== enclosing functions of send call sites ===")
for name in ('send', 'recv'):
    for va in sites[name]:
        fs, back = find_func_start(va)
        print("%-5s call@0x%08X  -> func ~0x%08X (+%d bytes in)" %
              (name, va, fs or 0, back or -1))

# disassemble around the IV anchor
print("\n=== IV anchor 0x45F5DC context (-0x100..+0x140) ===")
off = va2off(0x45F5DC)
code_start = off - 0x100
for ins in md.disasm(data[code_start:off + 0x140], 0x45F5DC - 0x100):
    mark = " <<<<<< IV" if ins.address == 0x45F5DC else ""
    print("0x%08X  %-24s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
