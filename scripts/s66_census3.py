#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66 census 3 (fixed): robust linear disasm (resume on undecodable bytes).
  Q1: all reads/writes of [reg+0x83c] and [reg+0x7ec] in .text — can the
      boss instance ever have them nonzero? (Diablo RD no-damage windows)
  Q2: dump angel RD (0x176b10) and Diablo RD (0x1a31d0) full disasm to files
      for semantic comparison (CP formula, tail order, windows).
  Q3: identify function containing the isolated 0x174723/0x174737 sites
      (Weakening+Tried without stagger) — can it run on the boss?
  Q4: confirm the REAL function starts (padding heuristic fixed: return the
      address AFTER the CC run).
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
to, tsize = TEXT[1], TEXT[4]
tbytes = d[TEXT[3]:TEXT[3]+tsize]
md = Cs(CS_ARCH_X86, CS_MODE_32)

def disasm_all():
    """yield (addr, mnemonic, op_str) for the whole .text, resuming on bad bytes."""
    off = 0
    while off < len(tbytes):
        got = list(md.disasm(tbytes[off:], to+off, count=0))
        if not got:
            off += 1
            continue
        for ins in got:
            yield ins
        off += got[-1].address - (to+off) + got[-1].size

def func_start(site_rva):
    o = site_rva - to
    i = o
    while i > 0:
        i -= 1
        if tbytes[i] == 0xCC:
            j = i
            while j > 0 and tbytes[j-1] == 0xCC: j -= 1
            # function start = end of the CC run
            return to + i + 1
    return None

# ---- Q1: 0x83c / 0x7ec access census ----
print("=== Q1: accesses to +0x83c / +0x7ec in .text ===")
acc = []
for ins in disasm_all():
    s = ins.op_str
    if '0x83c]' in s or '0x7ec]' in s:
        acc.append((ins.address, ins.mnemonic, s))
for a,m,o in acc:
    fs = func_start(a)
    print(f"  0x{a:06x} (in func 0x{fs:x}): {m} {o}")
print(f"  TOTAL {len(acc)}")

# ---- Q2: dump both RDs ----
def dump_fn(start_rva, end_hint, fname):
    o = start_rva - to
    lines = []
    got = list(md.disasm(tbytes[o:o+(end_hint-start_rva)], start_rva))
    # find function end: last ret followed by CC padding
    end_at = None
    for i, ins in enumerate(got):
        lines.append(f"0x{ins.address:08x}: {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
        if ins.mnemonic.startswith('ret') and i+1 < len(got):
            nxt = got[i+1]
            if nxt.mnemonic == 'int3' or (nxt.mnemonic == 'nop' and '00' in nxt.bytes.hex()):
                end_at = i+1; break
    if end_at: lines = lines[:end_at]
    open(fname, 'w').write('\n'.join(lines))
    print(f"  dumped {fname}: {len(lines)} instrs, span 0x{start_rva:x}..0x{start_rva+sum([len(l.split(':')[0])and 0 or 0 for l in lines]):x}")

print("\n=== Q2: dumping angel RD 0x176b10 and Diablo RD 0x1a31d0 ===")
dump_fn(0x176b10, 0x176b10+0x800, '/home/z/my-project/rakion/work/s66/angel_rd_dis.txt')
dump_fn(0x1a31d0, 0x1a31d0+0xa00, '/home/z/my-project/rakion/work/s66/diablo_rd_dis.txt')

# ---- Q4: real function starts of all census groups ----
print("\n=== Q4: real function starts (after CC run) ===")
GROUPS = [0x15c940, 0x174723, 0x183709, 0x187499, 0x197039, 0x1ad8a6,
          0x1dfbb9, 0x1ec190, 0x238de9, 0x23dee9, 0x243569, 0x250959, 0x255759]
starts = {}
for s in GROUPS:
    fs = func_start(s)
    starts[fs] = starts.get(fs, 0) + 1
    print(f"  site 0x{s:x} -> func 0x{fs:x}")

# ---- vtable lookup: is each containing function a vt[68] override? ----
print("\n=== vtable lookup (dword == IMG+func in .rdata; check slot index 68) ===")
rbytes = d[secs[2][3]:secs[2][3]+secs[2][4]]
rva_rdata = secs[2][1]
for fs in sorted(starts):
    needle = struct.pack('<I', IMG+fs)
    idx = 0
    while True:
        i = rbytes.find(needle, idx)
        if i < 0: break
        rva_hit = rva_rdata + i
        # is this at slot 68 of a vtable starting 272 bytes earlier?
        vt_start = rva_hit - 272
        print(f"  func 0x{fs:x}: found @ .rdata rva 0x{rva_hit:x} (would be vt[68] of vtable @0x{vt_start:x})" )
        idx = i + 1

# ---- Q3: disassemble the 0x1747xx function head to identify it ----
print("\n=== Q3: head of function containing 0x174723/0x174737 ===")
fs = func_start(0x174723)
o = fs - to
got = list(md.disasm(tbytes[o:o+400], fs))
for ins in got[:45]:
    print(f"  0x{ins.address:08x}: {ins.mnemonic} {ins.op_str}")
