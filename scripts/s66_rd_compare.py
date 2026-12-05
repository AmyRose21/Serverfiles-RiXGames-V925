#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66: skeleton-compare angel RD (0x176b10) vs Diablo RD (0x1a31d0).
Extract: all direct calls, all indirect/virtual calls, kind-dispatch cmps on
[esi+0x50] / [edi+0x50], writes to [reg+field], so the two functions can be
diffed mechanically. This is the final safety gate before pointing the boss
vtable at the Diablo RD."""
import re, sys
from collections import defaultdict

def parse(path):
    calls, cmps, writes, vslots = [], [], [], []
    for line in open(path):
        m = re.match(r'0x([0-9a-f]+): ([0-9a-f]+)\s+(\S+) (.*)', line.strip())
        if not m: continue
        addr, _, mnem, ops = m.groups()
        a = int(addr, 16)
        if mnem == 'call':
            if ops.startswith('0x'):
                calls.append((a, int(ops, 16)))
            else:
                calls.append((a, ops))
            if '+ 0x' in ops and ops.startswith('dword ptr ['):
                mm = re.search(r'\[edx \+ (0x[0-9a-f]+)\]', ops)
                if mm: vslots.append((a, int(mm.group(1), 16)//4))
            mm = re.search(r'\[edx\+(0x[0-9a-f]+)\]', ops)
            if mm: vslots.append((a, int(mm.group(1), 16)//4))
        elif mnem == 'cmp':
            mm = re.search(r'\[(?:esi|edi|ebx) \+ 0x50\]', ops)
            if mm: cmps.append((a, ops))
        elif mnem in ('mov', 'fld', 'fstp') and re.search(r'\[(esi|edi|ebx) \+ 0x', ops):
            dst = ops.split(',')[0]
            mm = re.search(r'\+ (0x[0-9a-f]+)\]', dst)
            if mm: writes.append((a, mnem, dst.strip()))
    return calls, cmps, writes, vslots

ang = parse('/home/z/my-project/rakion/work/s66/angel_rd_dis.txt')
dia = parse('/home/z/my-project/rakion/work/s66/diablo_rd_dis.txt')

def summarize(name, sk):
    calls, cmps, writes, vslots = sk
    print(f"\n########## {name} ##########")
    print(f"-- direct calls ({len([c for c in calls if isinstance(c[1], int)])}):")
    for a,t in calls:
        if isinstance(t, int): print(f"   0x{a:x}: call 0x{t:x}")
    print(f"-- indirect calls ({len([c for c in calls if not isinstance(c[1], int)])}):")
    for a,t in calls:
        if not isinstance(t, int): print(f"   0x{a:x}: call {t}")
    print(f"-- vtable slots used:")
    for a,s in vslots: print(f"   0x{a:x}: vt[{s}]")
    print(f"-- DI kind cmps ([x+0x50]):")
    for a,o in cmps: print(f"   0x{a:x}: {o}")
    print(f"-- field accesses (dst): {len(writes)}")

summarize('ANGEL RD 0x176b10 (588 instrs)', ang)
summarize('DIABLO RD 0x1a31d0 (608 instrs)', dia)

# focused diffs
print("\n=== kind dispatch values compared ===")
def kinds(sk):
    out = []
    for a,o in sk[1]:
        m = re.search(r'cmp.*?, (0x[0-9a-f]+|[0-9]+)$', o)
        if m: out.append(m.group(1))
    return out
print("angel kinds:", kinds(ang))
print("diablo kinds:", kinds(dia))

print("\n=== direct call targets (sets) ===")
ac = sorted({t for a,t in ang[0] if isinstance(t,int)})
dc = sorted({t for a,t in dia[0] if isinstance(t,int)})
print("angel only:", [hex(x) for x in ac if x not in dc])
print("diablo only:", [hex(x) for x in dc if x not in ac])
print("common:", len([x for x in ac if x in dc]))
