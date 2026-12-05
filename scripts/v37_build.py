#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S66 — BUILD v37 "IMPARABLE NATIVO (patrón Diablo)" for the Grand Paladin Angel
===============================================================================
WHAT: give the boss clone (NpcAngelKnight1Exp, vtable @.exp2 0x9a9000) the
RETAIL Diablo-family ReceiveDamage as its OWN vt[68] — the exact native
anti-stagger mechanism verified in S65 (all 5 Diablo variants ship it:
vt[68] = 0x351a31d0, ZERO pain/control routes inside).

EDITS (exactly 2 logical changes):
  1. clone vtable slot[68]: 0x35176b10 (shared angel RD) -> 0x351a31d0
     (Diablo retail RD). 4 bytes at .exp2 RVA 0x9a9110. The .reloc fixup
     for this dword already exists (entry @0x9a9110, type 3, verified) so
     the new VA is ASLR-relocated by the loader exactly like the old one.
  2. RESTORE the 5 v36 hook call sites inside the shared angel RD 0x176b10
     to retail bytes (E8 rel32 -> pain fn). After this the ENTIRE shared
     dispatch is byte-identical to the user's v23 gold reference.
     (The 5 v36 stubs in .exp2 become unreachable dead bytes — left in
     place, documented, with their relocs; nothing executes them.)

RESULT:
  - Boss: ReceiveDamage = Diablo retail code -> no stagger / no Tried /
    no AcidPoison / no Weakening / no Stun. Damage, knockback, CP-to-
    attacker, death, blood: all retail (Diablo-proven).
  - ALL other NPCs (135 sharing the angel RD + every family): 100% retail
    bytes — zero hooks left in shared code.

Derived from: repo HEAD 132a95de entitiesmp.dll (v36, MD5 04524894...).
"""
import struct, hashlib, pefile, shutil, sys

SRC = '/home/z/my-project/rakion/repo/entitiesmp.dll'          # v36
DST = '/home/z/my-project/rakion/work/s66/entitiesmp_v37.dll'
GOLD = '/home/z/my-project/rakion/work/s66/entitiesmp_v23gold.dll'

V36_MD5 = '04524894bab51c240107a5dbfcbc51b7'
DIABLO_RD = 0x351a31d0
CLONE_VT = 0x9a9000
VT68_RVA = CLONE_VT + 68*4          # 0x9a9110
ANGEL_RD_OLD = 0x35176b10

SITES = [   # (hook site RVA, retail pain target)
    (0x176c10, 0x175690),   # kind 0x72 -> stagger
    (0x176c54, 0x167f80),   # kind 0x7f -> Tried
    (0x176ca4, 0x168220),   # kind 0x70 -> AcidPoison
    (0x176ce5, 0x1680c0),   # kind 0x81 -> Weakening
    (0x176d2b, 0x175410),   # kind 0x83 -> Stun
]

d = bytearray(open(SRC, 'rb').read())
assert hashlib.md5(d).hexdigest() == V36_MD5, 'source is not v36!'
pe = pefile.PE(data=bytes(d))
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.PointerToRawData)
        for s in pe.sections]
def off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(rva))

# --- sanity: pre-state ---
o = off(VT68_RVA)
assert struct.unpack('<I', d[o:o+4])[0] == ANGEL_RD_OLD, 'vtable slot68 unexpected'

# --- edit 1: vtable slot 68 -> Diablo RD ---
d[o:o+4] = struct.pack('<I', DIABLO_RD)

# --- edit 2: restore the 5 retail call sites ---
for site, pain in SITES:
    so = off(site)
    assert d[so] == 0xE8, f'site {site:#x} not a call'
    rel = pain - (site + 5)
    d[so:so+5] = b'\xe8' + struct.pack('<i', rel)

# reloc fixup for the vtable dword must exist (type 3, page block 0x9a9000)
rva, vs, ro, rs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
                   for s in pe.sections if s.Name.decode().rstrip('\x00') == '.reloc'][0]
p, found = ro, False
while p < ro + rs:
    pg, sz = struct.unpack('<II', bytes(d[p:p+8]))
    if pg == 0 and sz == 0: break
    if pg == (VT68_RVA & 0xFFFFF000):
        n = (sz-8)//2
        for i in range(n):
            e = struct.unpack('<H', bytes(d[p+8+2*i:p+8+2*i+2]))[0]
            if (e >> 12) == 3 and (e & 0xFFF) == (VT68_RVA & 0xFFF):
                found = True
        break
    p += sz
assert found, 'reloc fixup for vtable slot68 missing!'

open(DST, 'wb').write(bytes(d))
print('v37 written:', DST)
print('MD5:', hashlib.md5(bytes(d)).hexdigest())

# --- immediate post-build verification: diff v37 vs v36 and vs gold ---
v36 = open(SRC, 'rb').read()
gold = open(GOLD, 'rb').read()
v37 = bytes(d)
d36 = [i for i in range(len(d)) if v37[i] != v36[i]]
dg  = [i for i in range(len(d)) if v37[i] != gold[i]]
print(f'v37 vs v36: {len(d36)} bytes differ at file-offsets',
      [hex(x) for x in d36])
# translate gold-diff into RVAs (only .exp2 + .reloc zones should differ)
pe_g = pefile.PE(data=gold)
def off_g(rva):
    for s in pe_g.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
runs = []
for i in dg:
    if runs and i - runs[-1][1] <= 1: runs[-1][1] = i
    else: runs.append([i, i])
print('v37 vs gold: differing file-offset runs:')
for a, b in runs:
    print(f'  file 0x{a:x}-0x{b:x} ({b-a+1}B)')
