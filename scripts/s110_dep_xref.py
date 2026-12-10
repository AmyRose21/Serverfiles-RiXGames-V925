#!/usr/bin/env python3
"""
S110 — Complete dependency xref: for every Amelia-ish path/string in the ported
region, find the code references (imm32) and classify the containing function
as AMELIA-OWN (her aux handlers) / SHARED-NPCBASE / other-ported.
"""
import pefile, struct, bisect

DLL = "/home/z/my-project/repo_rix/entitiesmp.dll"
BASE = 0x35000000
pe = pefile.PE(DLL, fast_load=True)
data = open(DLL, 'rb').read()

def off_of(r):
    if r >= BASE:
        r -= BASE
    return pe.get_offset_from_rva(r)

# family aux functions
recs = {'amelia': 0xA5D7C0, 'base': 0xA5D810, 'npcbase': 0xA5D860, 'attr': 0xA5D8B0}
family = {}
for label, rr in recs.items():
    o = off_of(rr)
    aux_ptr, naux = struct.unpack_from('<II', data, o + 16)
    ao = off_of(aux_ptr)
    for i in range(naux):
        ev, src, fn, bnd = struct.unpack_from('<IIII', data, ao + i * 16)
        if fn:
            family.setdefault(fn - BASE, set()).add(label)
fam_starts = sorted(family)

def nearest_fam(site):
    i = bisect.bisect_right(fam_starts, site) - 1
    if i < 0:
        return None, None, None
    n = fam_starts[i]
    return n, site - n, family.get(n, set())

# portmap function extents (ported closure)
import json
pm = json.load(open('/home/z/my-project/repo_rix/portmap-v58.json'))
fn_bounds = []
for srcva, blocks in pm['fn_blocks'].items():
    for b in blocks:
        s, e = int(b[0], 16), int(b[1], 16)
        if s >= 0x9CE000:
            fn_bounds.append((s, e))
fn_bounds.sort()
starts = [s for s, _ in fn_bounds]

def fn_of(rva):
    i = bisect.bisect_right(starts, rva) - 1
    if i >= 0 and fn_bounds[i][0] <= rva < fn_bounds[i][1]:
        return fn_bounds[i][0]
    return None

PORT_OFF = 0x701c00  # file offset of RVA 0x9CE000

def find_refs(string):
    """all imm32 references to every occurrence of this string"""
    out = []
    needle = string.encode() + b'\0'
    idx = PORT_OFF
    while True:
        i = data.find(needle, idx)
        if i < 0:
            break
        try:
            rva = pe.get_rva_from_offset(i)
        except Exception:
            rva = None
        if rva:
            va = BASE + rva
            pat = struct.pack('<I', va)
            j = PORT_OFF
            while True:
                k = data.find(pat, j)
                if k < 0:
                    break
                out.append((0x9CE000 + (k - PORT_OFF), va))
                j = k + 1
        idx = i + 1
    return out

targets = ['hand_L.smc', 'hand_R.smc', 'R_Shoulder.smc',
           'accessory1_R_Forearm.smc', 'accessory2_R_Shoulder.smc',
           'Fallen_Skull2.SMC', 'Amelia_Origin.smc', 'idle02.wav',
           'Blood_spirit', 'Dance_of_Scythe', 'Breath_life_of_curse',
           'Struck.wav', 'die.wav', 'run.wav', 'Idle01.wav', 'Recall.wav',
           'Walk', 'Attack_01', 'Die', 'CollisionDie']
for t in targets:
    refs = find_refs(t)
    if not refs:
        print(f'{t:<28} NO imm32 code refs')
        continue
    print(f'{t:<28} {len(refs)} refs:')
    seen = set()
    for site, sva in refs[:8]:
        n, d, labels = nearest_fam(site)
        own = n is not None and d is not None and d < 3000 and any(l in labels for l in ('base', 'amelia', 'attr'))
        fnrva = fn_of(site)
        tag = 'AMELIA-OWN' if own else ('shared-npcbase' if labels == {'npcbase'} and d and d < 3000 else 'other')
        line = f'   site@0x{site:X} str@0x{sva-BASE:X} -> {tag} (fam 0x{n:X} +{d})' if n else f'   site@0x{site:X} str@0x{sva-BASE:X} -> below-family'
        if line not in seen:
            seen.add(line)
            print(line)
