#!/usr/bin/env python3
"""S100e — reloc + hole safety analysis for the v52 patch."""
import struct

buf = open("/home/z/my-project/repo-rix925/entitiesmp.dll", "rb").read()
roff, rsize = 0x646E00, 0x95D0E

# ---- parse all reloc blocks
blocks = []
p = roff
while p < roff + rsize - 8:
    page, sz = struct.unpack_from("<II", buf, p)
    if sz < 8:
        break
    blocks.append((page, sz, p))
    p += sz
print("blocks:", len(blocks))

# ---- 1) entries near 0xAD8 in the 0x635000 block
for page, sz, off in blocks:
    if page == 0x635000:
        n = (sz - 8) // 2
        for k in range(n):
            e = struct.unpack_from("<H", buf, off + 8 + k * 2)[0]
            if (e & 0xFFF) in (0xAD0, 0xAD4, 0xAD8, 0xADC, 0xAE0):
                print(f"reloc @ rva 0x{0x635000 + (e & 0xFFF):X}: type={e >> 12} (3=HIGHLOW)")
        break

# ---- 2) hole safety: refs to 0x356482E8..0x35648400 anywhere in .text raw
refs = []
for va in range(0x356482E8, 0x35648400, 4):
    le = struct.pack("<I", va)
    i = buf.find(le, 0, 0x4BCE00)
    if i >= 0:
        refs.append((hex(va), hex(0x35000000 + i + 0xC00)))
print("refs to hole range:", refs if refs else "NONE — safe hole")
print("hole all zeros:", all(b == 0 for b in buf[0x646CE8:0x646E00]))

# ---- 3) slack after the 0x648000 reloc block
for idx, (page, sz, off) in enumerate(blocks):
    if page == 0x648000:
        nxt = blocks[idx + 1]
        gap = nxt[2] - (off + sz)
        n = (sz - 8) // 2
        last = [hex(struct.unpack_from("<H", buf, off + 8 + k * 2)[0] & 0xFFF) for k in range(n - 4, n)]
        print(f"block 0x648000: size 0x{sz:X} at 0x{off:X}, {n} entries, last offsets {last}")
        print(f"next block 0x{nxt[0]:X} at 0x{nxt[2]:X}; slack = {gap} bytes")
        # entries must stay sorted when adding; our record offset = 0x2E8+0xC = 0x2F4 (if hole at 0x6482E8)
        print("record entries needed: 0x2F4 (filename ptr) in page 0x648000")

# ---- 4) also check the tail bytes of reloc section (global slack at the end)
last_block = blocks[-1]
tail_free = (roff + rsize) - (last_block[2] + last_block[1])
print(f"last block page 0x{last_block[0]:X} size 0x{last_block[1]:X}; reloc tail free = {tail_free} bytes")
