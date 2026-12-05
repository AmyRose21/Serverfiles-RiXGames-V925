#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66 census part 2:
1. Identify containing functions of the non-angel-RD call sites (are they
   family vt[68] RD overrides, or independent CC paths?).
2. Proper 0x83c/0x7ec census (writes+reads, substring match).
3. Identify the 70KB occupied run at .exp2 0x9aa000+.
"""
import struct, pefile
from capstone import *

DLL = '/home/z/my-project/rakion/repo/entitiesmp.dll'
d = open(DLL, 'rb').read()
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
IMG = 0x35000000
TEXT = [s for s in secs if s[0]=='.text'][0]
RDATA = [s for s in secs if s[0]=='.rdata'][0]
EXP2 = [s for s in secs if s[0]=='.exp2'][0]
md = Cs(CS_ARCH_X86, CS_MODE_32)

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro + (rva-va)
    raise ValueError(hex(rva))

to, tsize = TEXT[1], TEXT[4]
tbytes = d[TEXT[3]:TEXT[3]+tsize]

def find_func_start(site_rva):
    """walk back over CC/int3 padding to find the function start."""
    off = rva2off(site_rva)
    i = off
    while i > TEXT[3]:
        i -= 1
        # padding = run of 0xCC (int3) or 0x90 (nop) before a function
        if d[i] == 0xCC:
            # count run
            j = i
            while j > TEXT[3] and d[j-1] == 0xCC: j -= 1
            if i - j >= 1:   # at least 1 CC
                return to + (j - TEXT[3])
    return None

SITES_TO_IDENTIFY = [0x15c940, 0x174723, 0x183709, 0x187499, 0x197039, 0x1ad8a6,
                     0x1dfbb9, 0x1ec190, 0x238de9, 0x23dee9, 0x243569, 0x250959, 0x255759]
print("=== 1. containing functions of the census site groups ===")
func_starts = {}
for s in SITES_TO_IDENTIFY:
    fs = find_func_start(s)
    func_starts[s] = fs
    print(f"  site 0x{s:x} -> func 0x{fs:x}" if fs else f"  site 0x{s:x} -> NOT FOUND")

print("\n=== vtable lookup for those function starts (vt[68]=RD hypothesis) ===")
rbytes = d[RDATA[3]:RDATA[3]+RDATA[4]]
for s in SITES_TO_IDENTIFY:
    fs = func_starts[s]
    if not fs: continue
    needle = struct.pack('<I', IMG+fs)
    idx = 0; found = []
    while True:
        i = rbytes.find(needle, idx)
        if i < 0: break
        found.append(i); idx = i+1
    for i in found:
        slot68 = i - 68*4
        # a vtable start would be slot68; check that surrounding dwords look like VAs
        ok = False
        if slot68 >= 0 and slot68+80*4 < len(rbytes):
            vts = struct.unpack('<I', rbytes[slot68:slot68+4])[0]
            ok = IMG < vts < IMG+0x600000
        # also check in exp2 (the clone vtable)
        vt_rva = RDATA[1] + slot68
        print(f"  func 0x{fs:x} (site 0x{s:x}): .rdata hit @rva 0x{RDATA[1]+i:x} -> vtable start would be 0x{RDATA[1]+i-272:x} {'(plausible)' if ok else ''}")

print("\n=== 2. proper 0x83c/0x7ec census (whole .text) ===")
hits = {'w': [], 'r': []}
for insn in md.disasm(tbytes, to):
    s = insn.op_str
    if '0x83c' not in s and '0x7ec' not in s: continue
    # only [reg+disp] forms with the exact offsets
    tag = None
    if '+ 0x83c]' in s or '+0x83c]' in s: tag = 0x83c
    if '+ 0x7ec]' in s or '+0x7ec]' in s: tag = tag or 0x7ec
    if tag is None: continue
    if insn.mnemonic == 'mov':
        # dst = first operand
        dst = s.split(',')[0]
        if ']' in dst.split('+')[-1] and dst.strip().startswith(('dword','word','byte','qword')) or dst.startswith('['):
            hits['w'].append((insn.address, insn.mnemonic, s))
        else:
            hits['r'].append((insn.address, insn.mnemonic, s))
    else:
        hits['r'].append((insn.address, insn.mnemonic, s))
for k in ('w','r'):
    print(f"  -- {k} hits: {len(hits[k])}")
    for a,m,o in hits[k][:60]:
        fs = find_func_start(a)
        print(f"  0x{a:06x} (func 0x{fs:x}): {m} {o}")

print("\n=== 3. what is at .exp2 0x9aa000..0x9bb39e (70KB occupied)? ===")
base = EXP2[1]; boff = rva2off(base)
for rva in (0x9aa000, 0x9ab000, 0x9b0000, 0x9bb000):
    o = rva2off(rva)
    chunk = d[o:o+64]
    print(f"  0x{rva:x}: {chunk[:32].hex()}")
    # try ASCII
    print(f"        ascii: {chunk[:48]}")
