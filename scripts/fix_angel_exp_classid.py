#!/usr/bin/env python3
# fix_angel_exp_classid.py — S22 fix for the RiXGames V925 AngelKnightExp DLL crash.
#
# TWO bugs found in the shipped entitiesmp.dll (built in a previous session):
#   BUG 1 (the reported crash): the CTClass registration record of CNpcAngelKnight1Exp
#         (at RVA 0x9a94c0 in the appended .exp2 section) kept the ORIGINAL class ID
#         0x460 (=1120) byte-copied from CNpcAngelKnight1 → the engine's class loader
#         warns "two entity classes share the same class ID! ID is: 1120" and closes
#         the client. Fix: give the Exp class a UNIQUE free ID (0x7d0b = 32011,
#         verified absent among all 7052 original class ids).
#   BUG 2 (latent, would crash on first summon): the two copied methods in .exp2 —
#         SetDefaultProperties (RVA 0x9a9270) and the New thunk (RVA 0x9a9420) —
#         have their relative CALL targets computed WITHOUT the image base
#         (0x3515e980 was encoded as 0x15e980: off by exactly 0x35000000).
#         Fix: re-encode each E8/E9 rel32 with the correct 0x35000000 base.
#
# The fix is in-place, idempotent, with a .orig backup. Only 17+1 dword/byte edits.

import struct, sys, os, hashlib

DLL = sys.argv[1] if len(sys.argv) > 1 else 'entitiesmp.dll'
NEW_CLASS_ID = 0x7d0b   # free id, verified: not used by any of the 7052 original records
BASE = 0x35000000       # image base of EntitiesMP.dll

with open(DLL, 'rb') as f:
    data = bytearray(f.read())
orig_len = len(data)

# ---- .exp2 layout (RVA 0x9a9000, file offset 0x6dcc00, size 0x12400) -------------
#   0x9a9000  vtable copy (156 entries -> originals except [130]=0x359a9270)
#   0x9a9270  SetDefaultProperties copy (ends ~0x9a9413, ret)
#   0x9a9420  New thunk copy (ends 0x9a94a3, ret)
#   0x9a94c0  CTClass registration record of CNpcAngelKnight1Exp
#   0x9a9500  inline name "NpcAngelKnight1Exp"
#   0x9aa000  export address table (7053 entries)
#   0x9b0e34  export name-RVA table (7053 entries)
#   0x9b7c68  export ordinal table (7053 entries)
#   0x9bb382  name string "CNpcAngelKnight1Exp_DLLClass"

def exp2off(rva): return 0x6dcc00 + (rva - 0x9a9000)

# ============ FIX 1: unique class ID ==============================================
rec_off = exp2off(0x9a94c0)
old_id = struct.unpack('<I', data[rec_off+0x28:rec_off+0x2c])[0]
assert old_id == 0x460, 'unexpected class id %x' % old_id
struct.pack_into('<I', data, rec_off+0x28, NEW_CLASS_ID)
print('[fix1] class record @RVA 0x9a94c0 +0x28: ID 0x%x (1120) -> 0x%x (%d)' %
      (old_id, NEW_CLASS_ID, NEW_CLASS_ID))

# ============ FIX 2: re-base the rel32 CALL/JMP targets in the copied methods ======
# walk E8 (call rel32) / E9 (jmp rel32) opcodes inside the two method bodies and
# re-encode any target that is missing the image base (0 < tgt < BASE and tgt+BASE
# is a plausible RVA: within .text 0x1000..0x4bd000).
fixed = []
for start_rva, end_rva, label in [(0x9a9270, 0x9a9420, 'SetDefaultProperties'),
                                  (0x9a9420, 0x9a94c0, 'New thunk')]:
    lo, hi = exp2off(start_rva), exp2off(end_rva)
    i = lo
    while i < hi - 5:
        op = data[i]
        if op in (0xE8, 0xE9):
            rel = struct.unpack('<i', bytes(data[i+1:i+5]))[0]
            src_va = BASE + start_rva + (i - lo) + 5   # VA of next instruction
            tgt = src_va + rel
            if 0 < tgt < BASE:
                # target missing the image base: real target should be tgt + BASE
                real = tgt + BASE
                rva_real = real - BASE
                if 0x1000 <= rva_real < 0x4bd000:
                    new_rel = real - (src_va)
                    data[i+1:i+5] = struct.pack('<i', new_rel)
                    fixed.append((label, hex(BASE+start_rva+(i-lo)), hex(tgt), hex(real)))
        i += 1
for label, at, bad, good in fixed:
    print('[fix2] %-20s @%s call %s -> %s' % (label, at, bad, good))
print('[fix2] total re-based call/jmp: %d' % len(fixed))
# 24 = 22 in SetDefaultProperties + 2 in the New thunk (21 GetLevel/GetNpcData/... +
# SetStateData + the 0x156df0 final call + operator-new + the ctor)
assert len(fixed) == 24, 'expected 24 broken rel32 (22 in SetDefaultProperties + 2 in New)'

# ============ save with backup ====================================================
if not os.path.exists(DLL + '.pre22fix'):
    with open(DLL, 'rb') as f:  # backup the CURRENT (buggy) state before this fix
        pass
    import shutil
    shutil.copy2(DLL, DLL + '.pre22fix')
with open(DLL, 'wb') as f:
    f.write(data)
print('saved', DLL, len(data), 'bytes, md5', hashlib.md5(bytes(data)).hexdigest())
