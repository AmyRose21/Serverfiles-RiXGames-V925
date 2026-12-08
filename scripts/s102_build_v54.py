#!/usr/bin/env python3
"""
S102 — BUILD entitiesmp-v54-DEMON-AMELIA.dll (THE LOADER FIX)
================================================================
WHY: the user's client refuses to load v53 with 0xc000007b
(STATUS_INVALID_IMAGE_FORMAT, "Bad Image" dialog from rfx.exe).

ROOT CAUSES (found by a strict Windows-loader emulation, s102_loader_check.py):
  1. SizeOfImage stayed 0x9BC000 (the OLD .exp2 end) while .exp2 was grown
     to VA 0x9A9000 + VSize 0x25000 = 0x9CE000. The export tables rebuilt
     in .exp2 (EAT 0x9BC600, names 0x9C3440, ords 0x9CA280) sit ABOVE
     SizeOfImage -> NtCreateSection rejects the image. ALWAYS FATAL.
  2. The BASE_RELOCATION directory size (0x93864) is 0xC bytes short of the
     real block stream: the blocks are contiguous through 0x939E4
     (1496 blocks: ...+ v52 page 0x9A9000/0x17C + v52 page 0x9BB000/0xC +
     v53 page 0x9BC000/0x168). A final block that overruns the declared
     directory size -> the loader aborts the load with the same status
     (fatal on any ASLR relocation).

THE FIX (v53 -> v54, pure header fields — code/data untouched):
  - SizeOfImage      0x9BC000 -> 0x9CE000   (file 0x140)
  - BASERELOC size   0x93864  -> 0x939E4    (file 0x194)
  - CheckSum         0x0      -> real value (file 0x148, hygiene)
Lineage: v48 retail + v52 + v53 + v54(this).
"""
import struct, sys, hashlib

SRC = "/home/z/my-project/download/entitiesmp-v53-DEMON-AMELIA.dll"
DST = "/home/z/my-project/download/entitiesmp-v54-DEMON-AMELIA.dll"

SOI_OFF   = 0x140   # SizeOfImage
RELOC_SZ_OFF = 0x194  # data dir[5] BASERELOC size
CKSUM_OFF = 0x148   # CheckSum

NEW_SOI = 0x9CE000
NEW_RELOC_SZ = 0x939E4

d = bytearray(open(SRC, "rb").read())

def rd(off):
    return struct.unpack_from("<I", d, off)[0]

# --- pre-patch safety asserts (lineage identity) ---
assert hashlib.md5(bytes(d)).hexdigest() == "b0571be0c12bfc985aa7a7f08a829356", "SRC is not the delivered v53!"
assert rd(SOI_OFF) == 0x9BC000, hex(rd(SOI_OFF))
assert rd(RELOC_SZ_OFF) == 0x93864, hex(rd(RELOC_SZ_OFF))
assert rd(CKSUM_OFF) == 0x0
print(f"pre : SizeOfImage=0x{rd(SOI_OFF):X}  relocsz=0x{rd(RELOC_SZ_OFF):X}  cksum=0x{rd(CKSUM_OFF):X}")

# --- patch 1: SizeOfImage ---
struct.pack_into("<I", d, SOI_OFF, NEW_SOI)
# --- patch 2: reloc directory size ---
struct.pack_into("<I", d, RELOC_SZ_OFF, NEW_RELOC_SZ)
# --- patch 3: real checksum (compute with the field zeroed) ---
struct.pack_into("<I", d, CKSUM_OFF, 0)
calc = 0
n = len(d)
i = 0
while i + 4 <= n:
    v = struct.unpack_from("<I", d, i)[0]
    calc = (calc + v) & 0xFFFFFFFF
    calc = (calc & 0xFFFF) + (calc >> 16)
    i += 4
calc = ((calc & 0xFFFF) + (calc >> 16)) & 0xFFFFFFFF
calc = (calc + n) & 0xFFFFFFFF
struct.pack_into("<I", d, CKSUM_OFF, calc)

open(DST, "wb").write(bytes(d))
print(f"post: SizeOfImage=0x{rd(SOI_OFF):X}  relocsz=0x{rd(RELOC_SZ_OFF):X}  cksum=0x{calc:X}")
print(f"wrote {DST}  size={len(d)}  md5={hashlib.md5(bytes(d)).hexdigest()}")

# --- immediate re-read verification (rule 6: never trust the write) ---
d2 = open(DST, "rb").read()
assert struct.unpack_from("<I", d2, SOI_OFF)[0] == NEW_SOI
assert struct.unpack_from("<I", d2, RELOC_SZ_OFF)[0] == NEW_RELOC_SZ
assert struct.unpack_from("<I", d2, CKSUM_OFF)[0] == calc
assert len(d2) == len(d)
print("re-read OK: all three fields persisted, size identical")
