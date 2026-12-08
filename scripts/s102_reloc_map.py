#!/usr/bin/env python3
"""S102 — dump ALL reloc blocks in .reloc raw area, including beyond declared dir size"""
import struct

PATH = "/home/z/my-project/download/entitiesmp-v53-DEMON-AMELIA.dll"
d = open(PATH, "rb").read()

# from s102 validation:
RELOC_RVA = 0x913000
RELOC_RAW = 0x646E00
DIR_SIZE  = 0x93864          # declared in data dir[5]
RELOC_SEC_VSZ = 0x95D0E      # section raw 0x95E00
EXP2_VA, EXP2_VSZ = 0x9A9000, 0x25000

print(f"declared dir size: 0x{DIR_SIZE:X}")
print(f".reloc raw area:   0x0 .. 0x{RELOC_SEC_VSZ + (0x95E00 - 0x95D0E):X} (raw size 0x95E00)")
print("\nblocks (offset, PageRVA, BlockSize): contiguous walk over the WHOLE raw area")
pos = 0
blocks = []
while pos + 8 <= 0x95E00:
    pager, blocksz = struct.unpack_from("<II", d, RELOC_RAW + pos)
    if blocksz == 0:
        print(f"  @0x{pos:06X}: ZERO BlockSize — padding begins (PageRVA=0x{pager:X})")
        break
    blocks.append((pos, pager, blocksz))
    pos += blocksz
print(f"  total contiguous blocks: {len(blocks)}  walk end: 0x{pos:X}")

print("\nlast 6 blocks:")
for (o, pg, bs) in blocks[-6:]:
    nent = (bs - 8) // 2
    ntype3 = sum(1 for k in range(nent)
                 if (struct.unpack_from("<H", d, RELOC_RAW + o + 8 + 2*k)[0] >> 12) == 3)
    ntype0 = sum(1 for k in range(nent)
                 if (struct.unpack_from("<H", d, RELOC_RAW + o + 8 + 2*k)[0] >> 12) == 0)
    print(f"  @0x{o:06X} page=0x{pg:X} size=0x{bs:X} entries={nent} "
          f"(type3={ntype3} type0/abs={ntype0})")

# where does the DECLARED size end vs the walk end?
print(f"\ndeclared dir end: 0x{DIR_SIZE:X}   true walk end: 0x{pos:X}   delta: 0x{pos - DIR_SIZE:X}")
# what's at walk end? show 32 bytes
print(f"bytes at walk end 0x{pos:X}: {d[RELOC_RAW + pos:RELOC_RAW + pos + 32].hex(' ')}")
print(f"delta bytes 0x{DIR_SIZE:X}..0x{pos:X}: {d[RELOC_RAW + DIR_SIZE:RELOC_RAW + pos].hex(' ')}")

# check entries of the last block target within .exp2
lb = blocks[-1]
o, pg, bs = lb
nent = (bs - 8) // 2
print(f"\nlast block entries (page 0x{pg:X}):")
tg = []
for k in range(nent):
    e = struct.unpack_from("<H", d, RELOC_RAW + o + 8 + 2*k)[0]
    typ, ofs = e >> 12, e & 0xFFF
    tg.append((k, typ, pg + ofs))
print(f"  first 5: {tg[:5]}")
print(f"  last 5:  {tg[-5:]}")
out = [t for (k, typ, t) in tg if t + 4 > EXP2_VA + EXP2_VSZ]
print(f"  entries outside .exp2 range: {len(out)}")

# every target must be inside a valid section: .exp2 covers 0x9A9000..0x9CE000
bad = [t for (k, typ, t) in tg if not (0x9A9000 <= t < 0x9CE000)]
print(f"  entries outside [0x9A9000,0x9CE000): {len(bad)}")
