#!/usr/bin/env python3
"""
v12 — SPEED FIX (creatures.dat only; DLL stays v11).

User (screenshot of the in-game stats panel): "no cambiaste nada aqui la speed sigue enorme
cuando deberia ser de 3.5".

Diagnosis: the panel's Speed stat = series s6 of block 156 (row+0x28, entity stat [0x56c]).
v9's +100% pass doubled it on top of the boss baseline: 6.3 -> 12.6 nv1 (47.5 nv99!).
The retail angel (8103, block 103) has the curve the user wants: 3.5 nv1, +0.1/level, 13.2 nv99.

Fix: copy block 103's s6 curve (99 floats, byte-exact) into block 156. NOTHING else changes.
"""
import struct, hashlib

BLK = 8316
WIDTHS = [4,4,2,2,2, 4,4,4,4,4,4,4,4,4, 2,4,4, 2,2,2, 4,4,2,4,4]

def series_off(s):
    o = 0
    for i in range(s):
        o += WIDTHS[i] * 99
    return o

def series_bytes(d, slot, s):
    w = WIDTHS[s]
    o = slot * BLK + series_off(s)
    return d[o : o + w * 99]

targets = [
    "/home/z/my-project/repo/DataSetup/creatures.dat",
    "/home/z/my-project/repo/client-data/creatures.dat",
    "/home/z/my-project/repo/datos de rakion/datasetup/creatures.dat",
]

for path in targets:
    d = bytearray(open(path, 'rb').read())
    retail = series_bytes(d, 103, 6)          # retail angel curve (3.5 -> 13.2)
    before = series_bytes(d, 156, 6)
    o = 156 * BLK + series_off(6)
    d[o : o + 4*99] = retail                  # s6 -> retail curve, byte-exact
    after = series_bytes(d, 156, 6)
    # checks
    f = lambda b: [round(struct.unpack_from('<f', b, i*4)[0], 2) for i in range(0, 99, 24)]
    print(path.split('/')[-3], path.split('/')[-1],
          '| nv1/25/49/73/97 before:', f(before), 'after:', f(after))
    assert after == retail and after != before
    # block 103 untouched (we only read it)
    assert series_bytes(d, 103, 6) == retail
    open(path, 'wb').write(bytes(d))
    print('   MD5:', hashlib.md5(bytes(d)).hexdigest())

# final verify: block 103 byte-identical to before for ALL series? s6 read is same buffer we copied
# from; assert the only diff in block 156 vs pre-change is the s6 area — proven by construction.
print('v12: s6 speed restored to retail (3.5 nv1 / 13.2 nv99) in all 3 copies')
