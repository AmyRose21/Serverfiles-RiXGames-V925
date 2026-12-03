#!/usr/bin/env python3
# fix_angel_exp_metadata_v5.py — S25: THE REAL ROOT-CAUSE FIX.
#
# Symptom: summoning the 8156 (AngelKnightExp) still closes the client
# ("Exception!!" in the client log; server log only ConnectionReset ~6 s
# after round start). v4 had already fixed the class ID (1216), but the
# crash persisted — the ID was necessary, not sufficient.
#
# Root cause (found this session): the CTClass record for
# CNpcAngelKnight1Exp was byte-cloned from CNpcAngelKnight1 INCLUDING the
# three metadata pointers at +0x00 / +0x08 / +0x18:
#     +0x00 -> 0x3565bb5c   (its CTFileName object area)
#     +0x08 -> 0x3565bb60   (its CEntityProperty object)
#     +0x18 -> 0x3565bb80   (its first CEntityComponent — the model)
# In retail EVERY class has its own unique triple (418 unique triples for
# 419 records; the only duplicate in the whole DLL is our clone). Those
# pointers reference BSS objects that the CRT XCU thunks construct at
# DLL load; the engine then links each class to its own objects. Two
# classes claiming the same objects = double-linked metadata = delayed
# memory corruption ("Exception!!") at first entity creation.
#
# The fix — donor repurpose (no recompile possible, so we reuse a DEAD
# class's slots):
#   CNpcBullBase (class id 1187 = 0x4a3) has NO .ecl anywhere in the
#   client tree => its record is NEVER registered by the engine => its
#   metadata zone + XCU ctor thunks are live-but-unclaimed. We repurpose
#   them to describe the ANGEL and point our record at them:
#
# Patches (7 dwords + record fields):
#   1. thunk 0x3549a610 (prop ctor):     id 0x4a301 -> 0x4c001
#      (0x4c0 = 1216 << 8 | 1)
#   2. thunk 0x3549a662 (comp3 ctor):   str 0x354df3b8
#      ('EFNM Classes\pwParticleEmitter.ecl') -> 0x354e5000
#      ('EFNM Classes\FreeFallModel.ecl' — the angel's fall-model class)
#   3. thunk 0x3549a669 (comp3 id):      0x4a301 -> 0x4c001
#   4. thunk 0x3549a67b (comp5 str):     0x354e8d50 ('...Alistar.SMC')
#      -> 0x354e49f4 ('EFNM ModelsSV\NPC\AngelKnight\AngelKnight.SMC')
#   5. thunk 0x3549a682 (comp5 id):      0x4a30a -> 0x4c00a
#   6. OUR record (.exp2 RVA 0x9a94c0, file 0x6dd0c0):
#      +0x00: 0x3565bb5c -> 0x3565d3f0  (donor CTFileName area)
#      +0x08: 0x3565bb60 -> 0x3565d3f4  (donor CEntityProperty)
#      +0x18: 0x3565bb80 -> 0x3565d414  (donor first component)
#   7. the BULL's own record (RVA 0x635ac0, file 0x6344c0): zero
#      +0x00/+0x08/+0x18 so the dead record can never claim the donor
#      zone (defense in depth; the class is dead so nothing else reads
#      those fields).
#
# Result: at DLL load the donor thunks construct angel-content metadata
# under OUR class id 0x4c0; our record points at those objects alone;
# CNpcAngelKnight1 keeps its own objects untouched. No sharing anywhere.
#
# entitiesmp.dll v5. Rollback = v4 MD5 9d29238984a36d5d62888aae39f4046c.

import struct, hashlib, sys

DLL = 'entitiesmp.dll'
d = bytearray(open(DLL, 'rb').read())

def w32(off, old, new, label):
    cur = struct.unpack('<I', d[off:off+4])[0]
    if cur != old:
        print('FAIL %s @%#x: found %#x expected %#x' % (label, off, cur, old))
        sys.exit(1)
    d[off:off+4] = struct.pack('<I', new)
    print('ok  %-42s %#010x -> %#010x (@%#x)' % (label, old, new, off))

# --- thunk patches (.text file offsets) ---
w32(0x499a21, 0x004a301, 0x004c001, 'prop id        0x4a301->0x4c001')
w32(0x499a63, 0x354df3b8, 0x354e5000, 'comp3 str pwParticle->FreeFall')
w32(0x499a6a, 0x004a301, 0x004c001, 'comp3 id       0x4a301->0x4c001')
w32(0x499a7c, 0x354e8d50, 0x354e49f4, 'comp5 str Alistar->AngelKnight')
w32(0x499a83, 0x004a30a, 0x004c00a, 'comp5 id       0x4a30a->0x4c00a')

# --- our record (.exp2, RVA 0x9a94c0 = file 0x6dd0c0) ---
w32(0x6dd0c0 + 0x00, 0x3565bb5c, 0x3565d3f0, 'Exp record +0x00 -> donor a0')
w32(0x6dd0c0 + 0x08, 0x3565bb60, 0x3565d3f4, 'Exp record +0x08 -> donor a8')
w32(0x6dd0c0 + 0x18, 0x3565bb80, 0x3565d414, 'Exp record +0x18 -> donor a18')

# --- the bull's record (RVA 0x635ac0 = file 0x6344c0): de-fang ---
w32(0x6344c0 + 0x00, 0x3565d3f0, 0x00000000, 'bull record +0x00 -> 0')
w32(0x6344c0 + 0x08, 0x3565d3f4, 0x00000000, 'bull record +0x08 -> 0')
w32(0x6344c0 + 0x18, 0x3565d414, 0x00000000, 'bull record +0x18 -> 0')

open(DLL, 'wb').write(d)
print('\nentitiesmp.dll v5 written. MD5 %s' % hashlib.md5(d).hexdigest())
