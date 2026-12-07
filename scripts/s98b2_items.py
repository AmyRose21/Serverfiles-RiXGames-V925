#!/usr/bin/env python3
"""s98b2: parse client items.dat around ids 8000..8160 (cell creatures)
- verify the item<->creature-slot mapping (0x1F40+slot per the wire)."""
import struct, re

d = open("/home/z/my-project/Serverfiles-RiXGames-V925/client-data/items.dat","rb").read()
print("items.dat size:", len(d))

# find ascii strings near numbers 8000-8200: look for the item records.
# approach: find all occurrences of the dword values 8000..8010 and 8140..8160
for needle_id in (8000, 8001, 8002, 8004, 8007, 8010, 8125, 8142, 8143):
    pat = struct.pack("<I", needle_id)
    i = 0
    found = []
    while True:
        j = d.find(pat, i)
        if j < 0: break
        i = j+1
        found.append(j)
    print(f"id {needle_id}: {len(found)} raw dword hits at {[hex(x) for x in found[:6]]}")
