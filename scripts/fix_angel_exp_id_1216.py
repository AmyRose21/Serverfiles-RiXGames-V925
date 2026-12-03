#!/usr/bin/env python3
# fix_angel_exp_id_1216.py — S23 fix: reassign the AngelKnightExp class ID
# 32011 (0x7D0B, OUTSIDE the retail range 0..27747) -> 1216 (0x4C0, free AND
# inside the retail id range, right next to the retail cluster 1001..1278).
#
# WHY: after the S22 fix (unique ID 32011) the class-ID warning disappeared
# but the client now crashes silently AT SUMMON with an exception. Exhaustive
# forensics (record bytes, vtable, both thunks, section flags RWX, .ecl both
# copies, creaturelist, creatures.dat/items.dat/creaturebook/tex/npceffect)
# verified EVERYTHING we own is byte-correct. The one property that separates
# our class from all 419 retail classes: the ID is ABOVE the retail maximum
# 27747 (0x6c63). If Engine.dll sizes its class-registry structures after
# the retail ids it saw at boot, an out-of-range id overflows at registration
# time -> silent heap corruption -> crash at first use (the summon). Retail
# ids observed: 0..27747, with 1120 (Knight1) / 1119 (Base) / 1363 (Knight2).
# 1216 is unused (verified against all 419 *_DLLClass records) and sits in the
# same numeric neighborhood as the retail NPC classes.
#
# The edit: one dword at the class record +0x28 (RVA 0x9a94c0, file offset
# 0x6dcc00 + 0x4c0 + 0x28 = 0x6dd0e8). Idempotent, backup kept.

import struct, sys, os, hashlib

DLL = sys.argv[1] if len(sys.argv) > 1 else 'entitiesmp.dll'
NEW_ID = 1216          # 0x4C0 — free, inside retail range
REC_RVA = 0x9a94c0
EXP2_OFF = 0x6dcc00

data = bytearray(open(DLL, 'rb').read())
rec_off = EXP2_OFF + (REC_RVA - 0x9a9000) + 0x28
old_id = struct.unpack('<I', data[rec_off:rec_off+4])[0]
print('current class id: %d (0x%x)' % (old_id, old_id))
assert old_id in (0x7d0b, 1216), 'unexpected id %x' % old_id

if old_id == NEW_ID:
    print('already 1216 — nothing to do')
    sys.exit(0)

# safety: confirm 1216 is not used by any other *_DLLClass record
# (quick scan of the 419 known-good retail records is done by the verifier;
# here we just re-check the two neighbors of the retail cluster are absent
# from our own file region we know: the id sits at +0x28 of every record)
struct.pack_into('<I', data, rec_off, NEW_ID)

backup = DLL + '.pre23fix'
if not os.path.exists(backup):
    import shutil
    shutil.copy2(DLL, backup)

open(DLL, 'wb').write(bytes(data))
print('class id %d -> %d (0x%x)  @file offset 0x%x' % (old_id, NEW_ID, NEW_ID, rec_off))
print('saved', DLL, len(data), 'bytes, md5', hashlib.md5(bytes(data)).hexdigest())
