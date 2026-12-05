#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66 census — the complete control-effect route map for the anti-stagger work.

1. .exp2 occupancy map (free zones for a possible copied-RD placement).
2. Census ALL direct callers (E8 rel32 / E9 rel32) of the 5 pain functions
   {stagger 0x175690, Tried 0x167f80, AcidPoison 0x168220, Weakening 0x1680c0,
    Stun 0x175410} across the ENTIRE .text — not just the angel RD: answers
   "can anything stagger the boss WITHOUT going through its vt[68]?".
3. Census writes to [reg+0x83c] and [reg+0x7ec] (Diablo RD invulnerability
   windows) — do angel-family code paths ever set them?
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
EXP2 = [s for s in secs if s[0]=='.exp2'][0]
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = False

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro + (rva-va)
    raise ValueError(hex(rva))

# ---------- 1. .exp2 occupancy ----------
print("=== 1. .exp2 occupancy (non-zero runs) ===")
off = EXP2[3]; size = EXP2[2]  # raw pointer, raw size (= vsize here)
blob = d[off:off+size]
runs, i = [], 0
while i < size:
    if blob[i] != 0:
        j = i
        while j < size and blob[j:j+16].count(b'\x00'*16) == 0 or (j < size and blob[j] != 0):
            j += 1
            if j-i > 4000: break
        # simplify: scan for the next 64-byte all-zero window
        j = i
        while j < size:
            if blob[j:j+64] == b'\x00'*64: break
            j += 1
        runs.append((i, j))
        i = j + 64
    else:
        i += 1
for a,b in runs:
    print(f"  0x{EXP2[1]+a:06x} .. 0x{EXP2[1]+b:06x}  ({b-a} bytes)  {'<== FREE/ZERO beyond' if a>0x9b00 else ''}")
free = [(EXP2[1]+b, EXP2[1]+a2) for (a,b),(a2,b2) in zip(runs, runs[1:])]
print("  zero gaps between runs:")
for a,b in free:
    if b-a >= 64: print(f"  0x{a:06x}..0x{b:06x} = {b-a} bytes free")

# ---------- 2. census of direct calls/jmps to the 5 pain functions ----------
PAIN = {0x175690:'stagger(0x72)', 0x167f80:'Tried(0x7f)', 0x168220:'AcidPoison(0x70)',
        0x1680c0:'Weakening(0x81)', 0x175410:'Stun(0x83)'}
print("\n=== 2. ALL direct callers of the 5 pain functions (whole .text) ===")
to, tsize = TEXT[1], TEXT[4]
tbytes = d[TEXT[3]:TEXT[3]+tsize]
callers = []
for i in range(tsize-5):
    b = tbytes[i]
    if b in (0xE8, 0xE9):
        rel = struct.unpack('<i', tbytes[i+1:i+5])[0]
        tgt = to + i + 5 + rel
        if tgt in PAIN:
            callers.append((to+i, b, tgt))
for site, op, tgt in callers:
    kind = 'call' if op==0xE8 else 'jmp'
    print(f"  0x{site:06x}: {kind} 0x{tgt:x} [{PAIN[tgt]}]")
print(f"  TOTAL: {len(callers)} sites")

# classify: which functions contain these sites? locate containing function via
# known anchors: angel RD 0x176b10; base RD 0x15c840; list of RD overrides later.
# For now, show sites NOT in the angel RD range.
ANGEL_RD = (0x176b10, 0x176d80)   # generous range covering the 5 sites
print("\n  sites OUTSIDE the angel RD range 0x%x-0x%x:" % ANGEL_RD)
for site, op, tgt in callers:
    if not (ANGEL_RD[0] <= site < ANGEL_RD[1]):
        print(f"    !! 0x{site:06x} -> 0x{tgt:x} [{PAIN[tgt]}]")

# ---------- 3. census writes to [reg+0x83c] / [reg+0x7ec] ----------
print("\n=== 3. writes to [reg+0x83c] / [reg+0x7ec] (Diablo RD no-damage windows) ===")
hits = []
for insn in md.disasm(tbytes, to):
    if insn.mnemonic == 'mov' and insn.op_str.startswith('dword ptr ['):
        # patterns: mov [reg+0x83c], imm/reg  -> dest is memory
        try:
            ops = insn.op_str.split(', ', 1)
            dst, src = ops[0], ops[1]
        except ValueError:
            continue
        if dst.endswith('+0x83c]') or dst.endswith('+0x7ec]') or dst.endswith('+0x3920]') or dst.endswith('+0x3948]'):
            hits.append((insn.address, insn.mnemonic, insn.op_str))
for a,m,o in hits:
    print(f"  0x{a:06x}: {m} {o}")
print(f"  TOTAL: {len(hits)}")

# also find reads (cmp) of 0x83c/0x7ec to know their consumers
print("\n  (reads/cmp of +0x83c / +0x7ec for context)")
rd_hits = []
for insn in md.disasm(tbytes, to):
    s = insn.op_str
    if (insn.mnemonic in ('cmp','test','mov','fld','fild') and ('+0x83c]' in s or '+0x7ec]' in s)):
        rd_hits.append((insn.address, insn.mnemonic, s))
for a,m,o in rd_hits:
    print(f"  0x{a:06x}: {m} {o}")
