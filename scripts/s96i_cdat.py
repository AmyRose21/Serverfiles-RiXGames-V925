#!/usr/bin/env python3
"""s96i: parse creatures.dat (client + server copies). Structure hint:
0x18C = start of a dword table (0x23, 0x69, 0xD2, 0x15E...) then data.
The registry value struct = 0x42 bytes (66). If the per-creature stat
blocks are keyed by slot, does slot 142 (Alistar) / 143 (Blackstar) have
a block in the CLIENT's creatures.dat? Are 142/143 missing => AI reads
garbage => CRASH?"""
import struct

def parse(path):
    d = open(path, "rb").read()
    print(f"=== {path} ({len(d)} bytes) ===")
    t0 = 0x18C
    # dump the dword table
    vals = []
    off = t0
    while off < len(d):
        v = struct.unpack_from("<I", d, off)[0]
        vals.append(v)
        off += 4
        if len(vals) > 400:
            break
    # find where the table ends: first run of huge/FF values? print first 64
    print("table dwords[0..63]:", [hex(v) for v in vals[:64]])
    # diffs
    diffs = [vals[i+1]-vals[i] for i in range(min(63, len(vals)-1))]
    print("diffs[0..62]:", [hex(x) for x in diffs[:63]])
    return d, vals

d1, v1 = parse("creatures.dat")
d2, v2 = parse("client-data/creatures.dat")
print("\ntable equal?", v1[:80] == v2[:80])
