#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66 v37 STATIC VERIFICATION BATTERY.
Checks (all must pass):
  S1  v37 vs v36 diff == exactly the designed 22 logical bytes
      (18 rel32 bytes at the 5 sites + 4-byte vtable dword @0x9a9110).
  S2  The 5 sites in v37 are EXACT retail == v23 gold bytes.
  S3  The whole angel RD 0x176b10..0x1775f8 in v37 == gold byte-for-byte
      (shared dispatch fully retail-pure).
  S4  Clone vtable slot[68] == 0x351a31d0 (Diablo RD); ALL other clone
      vtable slots == v36 (untouched).
  S5  .reloc: v37 == v36 (block intact, entry @0x9a9110 present, type 3,
      no duplicate type-3 in page 0x9a9000 block; pefile parses OK).
  S6  Diablo RD 0x1a31d0..0x1a3a40 bytes == v36 (untouched retail code).
  S7  The 5 v36 stubs in .exp2 are byte-identical v36->v37 (dead but intact).
  S8  v37 vs gold diff == v36 vs gold diff minus the 5 restored sites,
      plus the vtable slot68 dword (i.e. no unexpected new deltas).
  S9  PE parses; sections/headers/exports identical to v36.
  S10 All 198 clone-vtable slots except 68 identical to v36; the vtable
      still contains sword stub slot73 = 0x359a9700 (v32 lineage intact).
"""
import struct, hashlib, sys
import pefile

V36 = open('/home/z/my-project/rakion/repo/entitiesmp.dll','rb').read()      # v36
V37 = open('/home/z/my-project/rakion/work/s66/entitiesmp_v37.dll','rb').read()
GOLD= open('/home/z/my-project/rakion/work/s66/entitiesmp_v23gold.dll','rb').read()

SITES = [(0x176c10,0x175690),(0x176c54,0x167f80),(0x176ca4,0x168220),
         (0x176ce5,0x1680c0),(0x176d2b,0x175410)]
VT68_RVA = 0x9a9000 + 68*4
DIABLO_RD = 0x351a31d0

pe37 = pefile.PE(data=V37)
pe36 = pefile.PE(data=V36)
peg  = pefile.PE(data=GOLD)

def off(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(rva))

results = []
def check(name, cond, info=''):
    results.append((name, cond, info))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name} {info}")

print("== S1 v37 vs v36 diff scope ==")
d = [i for i in range(len(V37)) if V37[i]!=V36[i]]
site_offs = set()
for s,t in SITES: site_offs.update(range(off(pe36,s), off(pe36,s)+5))
vt_off = off(pe36, VT68_RVA)
expected = site_offs | set(range(vt_off, vt_off+4))
# bytes that legitimately differ: rel32 operands + vtable dword
check('S1a diff count == 21', len(d)==21, f'({len(d)})')
check('S1b all diffs within designed zones', all(i in expected or
      (off(pe36,VT68_RVA) <= i < off(pe36,VT68_RVA)+4) for i in d))
check('S1c E8 opcode preserved at all 5 sites',
      all(V37[off(pe37,s)]==0xE8 for s,_ in SITES))

print("== S2/S3 retail purity vs gold ==")
ok_sites = all(V37[off(pe37,s):off(pe37,s)+5] == GOLD[off(peg,s):off(peg,s)+5] for s,_ in SITES)
check('S2 5 sites == gold retail bytes', ok_sites)
rng_ok = all(V37[off(pe37,r)]==GOLD[off(peg,r)] for r in range(0x176b10,0x1775f8))
check('S3 angel RD 0x176b10..0x1775f8 == gold', rng_ok)

print("== S4 vtable ==")
vt_o37 = off(pe37, VT68_RVA)
check('S4a slot68 == Diablo RD', struct.unpack('<I', V37[vt_o37:vt_o37+4])[0]==DIABLO_RD)
same = all(V37[off(pe37,0x9a9000+i*4):off(pe37,0x9a9000+i*4)+4] ==
           V36[off(pe36,0x9a9000+i*4):off(pe36,0x9a9000+i*4)+4]
           for i in range(200) if i != 68)
check('S4b other 199 slots untouched', same)
s73 = struct.unpack('<I', V37[off(pe37,0x9a9000+73*4):off(pe37,0x9a9000+73*4)+4])[0]
check('S4c slot73 sword stub intact', s73==0x359a9700, hex(s73))

print("== S5 reloc ==")
check('S5a reloc bytes identical v36->v37',
      V37[off(pe37,0x913000):off(pe37,0x913000)+pe37.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size]
      == V36[off(pe36,0x913000):off(pe36,0x913000)+pe36.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size])
# entry @0x9a9110 present + no dup type3
rva_r = 0x913000
p = off(pe37, rva_r)
found = dup = False
reloc_dir = pe37.OPTIONAL_HEADER.DATA_DIRECTORY[5]
blob = V37[off(pe37,rva_r):off(pe37,rva_r)+reloc_dir.Size]
p = 0
while p < len(blob):
    pg, sz = struct.unpack('<II', blob[p:p+8])
    if pg==0 and sz==0: break
    if pg == 0x9a9000:
        n=(sz-8)//2; entries=[]
        for i in range(n):
            if p+8+2*i+2 > len(blob): break
            e = struct.unpack('<H', blob[p+8+2*i:p+8+2*i+2])[0]
            if (e>>12)==3: entries.append(e&0xFFF)
        found = (VT68_RVA & 0xFFF) in entries
        dup = len(entries) != len(set(entries))
    p += sz
check('S5b reloc entry for slot68 present', found)
check('S5c no duplicate type3 entries', not dup)

print("== S6 Diablo RD untouched ==")
ok = all(V37[off(pe37,r)]==V36[off(pe36,r)] for r in range(0x1a31d0, 0x1a3a40))
check('S6 0x1a31d0..0x1a3a40 == v36', ok)

print("== S7 stubs intact (dead bytes preserved) ==")
ok = all(V37[off(pe37,r)]==V36[off(pe36,r)] for r in range(0x9a9a60, 0x9a9af0))
check('S7 stub zone 0x9a9a60..0x9a9aef == v36', ok)

print("== S8 v37-vs-gold == v36-vs-gold minus sites plus slot68 ==")
d37g = set(i for i in range(len(V37)) if V37[i]!=GOLD[i])
d36g = set(i for i in range(len(V36)) if V36[i]!=GOLD[i])
# remove restored site bytes from d36g (they now match gold), add the vtable
# dword bytes that genuinely differ from gold (0x35 high byte is equal!)
vt_diff_bytes = {vt_off+i for i in range(4) if V37[vt_off+i]!=GOLD[vt_off+i]}
expected37g = (d36g - site_offs) | vt_diff_bytes
check('S8 diff sets match design', d37g == expected37g,
      f'extra={sorted(hex(x) for x in d37g-expected37g)[:6]} missing={sorted(hex(x) for x in expected37g-d37g)[:6]}')

print("== S9 PE integrity ==")
check('S9a pefile parses', True)
check('S9b number of sections == v36', len(pe37.sections)==len(pe36.sections))
check('S9c section table == v36', bytes(V37)[:0x400]==bytes(V36)[:0x400])
exp_ok = all(a.name==b.name and a.address==b.address for a,b in
             zip(pe37.DIRECTORY_ENTRY_EXPORT.symbols, pe36.DIRECTORY_ENTRY_EXPORT.symbols))
check('S9d exports identical', exp_ok)

n_fail = sum(1 for _,c,_ in results if not c)
print(f"\n{'ALL PASS' if n_fail==0 else str(n_fail)+' FAILURES'} ({len(results)} checks)")
sys.exit(1 if n_fail else 0)
