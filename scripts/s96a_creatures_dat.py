#!/usr/bin/env python3
"""s96a: parse creatures.dat slots 138..156 (Alistar=142, Blackstar=143)
and dump what GetCreatureStr would return for each slot.

From S91 RE: entitiesmp ?GetCreatureStr@@YA?AVCTString@@K@Z reads a
registry map (static @0x358F25D0) built from creatures.dat. The
creatures.dat format (from S91 scripts): header + records; each record
has the slot id and a class-name string. Let's find the strings first.
"""
import struct, sys

def strings(data, minlen=3):
    """Yield (offset, string) for ASCII printable runs."""
    out = []
    i = 0
    n = len(data)
    while i < n:
        if 32 <= data[i] < 127:
            j = i
            while j < n and 32 <= data[j] < 127:
                j += 1
            if j - i >= minlen:
                try:
                    out.append((i, data[i:j].decode('ascii')))
                except Exception:
                    pass
            i = j
        else:
            i += 1
    return out

for path in ("creatures.dat", "client-data/creatures.dat"):
    data = open(path, "rb").read()
    print(f"=== {path} ({len(data)} bytes) ===")
    ss = strings(data, 4)
    targets = ["Alistar", "Blackstar", "NpcAlistar", "NpcBlackstar",
               "Demolition", "Pumpkin", "Succubus", "Diablo", "Archangel",
               "AngelKnight", "NpcNak", "NpcPanzer", "MasterGolem",
               "NpcMasterGolem", "NpcGolem"]
    hits = [(o, s) for (o, s) in ss if any(t.lower() in s.lower() for t in targets)]
    for o, s in hits[:60]:
        ctx = data[max(0, o-32):o]
        print(f"  @0x{o:06X} ctx={ctx.hex()} | {s[:80]!r}")
    print(f"  total ascii strings: {len(ss)}")
    print()
