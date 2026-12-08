#!/usr/bin/env python3
"""
S100 — BUILD entitiesmp-v52-BULLBASE-REPAIR.dll

THE REPAIR (from the Rakion 1085 international reference):
  The 925's CNpcBullBase_DLLClass is broken from the factory: comps array = NULL
  with count = 2 (the compiler never emitted the records). In the 1085 the SAME
  class has exactly ONE component:
      {type=3 (ECT_CLASS), id=0x4A301, "EFNMClasses\\pwParticleEmitter.ecl"}
  which pre-loads the pwParticleEmitter entity class (its .ecl registers entity
  id 0x4A301) so the bull-family code (CNpcBull*::Initialize @ ~0x3518A5C0) can
  CreateEntity(0x4A301) for the spawn/charge particle aura.

PATCH GEOMETRY (base = retail v48 lineage, MD5 aaae85aa...):
  1) NEW static CEntityComponent record (24 B) at .exp2 extended tail
     RVA 0x9BBE00 (file 0x6EFA00):
       +0x00 u32 type      = 3 (ECT_CLASS)
       +0x04 u32 id        = 0x4A301
       +0x08 u32           = 0
       +0x0C u32 filename  = 0x354DF3BC  (char* = "EFNMClasses\pwParticleEmitter.ecl"+4
                                           -> "Classes\pwParticleEmitter.ecl", the
                                           EFNM-stripped form the engine expects)
       +0x10 u32           = 0
       +0x14 u32           = 0
  2) BullBase class record @ VA 0x35635AC0 (file 0x6344C0):
       +0x18 (file 0x6344D8): 0x00000000 -> 0x359BBE70   (reloc entry pre-exists!)
       +0x1C (file 0x6344DC): 0x02        -> 0x01
  3) NEW reloc block appended after the last block (file end of the 0x9A9000
     block), inside .reloc raw + directory size bounds:
       {page 0x009BB000, size 0x0000000C, entry 0x3E7C (HIGHLOW @ 0x9BBE7C), pad 0}
"""
import struct, sys, hashlib

SRC = "/home/z/my-project/repo-rix925/entitiesmp.dll"
DST = "/home/z/my-project/download/entitiesmp-v52-BULLBASE-REPAIR.dll"

BULLBASE_FILE   = 0x6344C0   # CNpcBullBase_DLLClass record
ARR_FIELD_FILE  = 0x6344D8   # +0x18 (comps array ptr)
CNT_FIELD_FILE  = 0x6344DC   # +0x1C (count)
RECORD_FILE     = 0x6EFA70   # .exp2 extended tail (RVA 0x9BBE70, after v48 caves)
RECORD_VA      = 0x359BBE70
FILENAME_VA     = 0x354DF3BC  # "Classes\pwParticleEmitter.ecl" (= EFNM string + 4)
STRING_FILE    = 0x4DE1B8    # "EFNMClasses\pwParticleEmitter.ecl"

def main():
    buf = bytearray(open(SRC, "rb").read())
    assert len(buf) == 0x6EFC00, f"unexpected size {len(buf):X}"

    # ---- pre-flight checks -------------------------------------------------
    # 1) BullBase record sanity
    assert struct.unpack_from("<I", buf, BULLBASE_FILE)[0] == 0, "props should be 0"
    arr, cnt = struct.unpack_from("<II", buf, ARR_FIELD_FILE)
    assert arr == 0 and cnt == 2, f"BullBase not retail-broken: arr={arr:X} cnt={cnt}"
    # name check: 'NpcBullBase' string ptr at +0x20 -> name
    name_ptr = struct.unpack_from("<I", buf, BULLBASE_FILE + 0x20)[0]
    noff = name_ptr - 0x35000000 - 0x1200
    nm = buf[noff:buf.find(b"\x00", noff, noff + 40)].decode()
    assert nm == "NpcBullBase", f"class name mismatch: {nm!r}"
    # 2) the EFNM string
    s = buf[STRING_FILE:buf.find(b"\x00", STRING_FILE, STRING_FILE + 60)]
    assert s == b"EFNMClasses\\pwParticleEmitter.ecl", f"string mismatch: {s!r}"
    # 3) record area free (zeros)
    assert all(b == 0 for b in buf[RECORD_FILE:RECORD_FILE + 24]), "record area not free"
    # 4) relocs pre-exist for the array field
    roff, rsize = 0x646E00, 0x95D0E
    p, last_end, found_ad8 = roff, None, False
    blocks = []
    while p < roff + rsize - 8:
        page, sz = struct.unpack_from("<II", buf, p)
        if sz < 8:
            break
        blocks.append((page, sz, p))
        if page == 0x635000:
            n = (sz - 8) // 2
            for k in range(n):
                e = struct.unpack_from("<H", buf, p + 8 + k * 2)[0]
                if (e & 0xFFF) == 0xAD8 and (e >> 12) == 3:
                    found_ad8 = True
        last_end = p + sz
        p += sz
    assert found_ad8, "reloc for BullBase+0x18 missing"
    # 5) the tail after the last block must be zeros (we append there)
    assert all(b == 0 for b in buf[last_end:last_end + 16]), "reloc tail not free"

    # ---- write the record ---------------------------------------------------
    rec = struct.pack("<6I", 3, 0x4A301, 0, FILENAME_VA, 0, 0)
    buf[RECORD_FILE:RECORD_FILE + 24] = rec

    # ---- patch the class record --------------------------------------------
    struct.pack_into("<I", buf, ARR_FIELD_FILE, RECORD_VA)
    buf[CNT_FIELD_FILE] = 1

    # ---- append the reloc block --------------------------------------------
    # {page_rva=0x9BB000, size=0xC, entry=0x3E7C (HIGHLOW, off 0xE7C), pad=0x0000}
    blk = struct.pack("<IIHH", 0x009BB000, 0x0000000C, 0x3E7C, 0x0000)
    assert last_end + len(blk) <= roff + rsize, "reloc raw overflow"
    buf[last_end:last_end + len(blk)] = blk

    # ---- write --------------------------------------------------------------
    data = bytes(buf)
    open(DST, "wb").write(data)
    md5 = hashlib.md5(data).hexdigest()
    print(f"v52 written: {DST}")
    print(f"size={len(data)} md5={md5}")

    # ---- verify (read-back) -------------------------------------------------
    chk = open(DST, "rb").read()
    assert struct.unpack_from("<I", chk, ARR_FIELD_FILE)[0] == RECORD_VA
    assert chk[CNT_FIELD_FILE] == 1
    assert struct.unpack_from("<6I", chk, RECORD_FILE) == (3, 0x4A301, 0, FILENAME_VA, 0, 0)
    # reloc walk validation
    p, npages = roff, 0
    seen = {}
    last_valid = None   # (page, sz, file_off) of the last processed block
    while p < roff + rsize - 8:
        page, sz = struct.unpack_from("<II", chk, p)
        if sz < 8:
            break
        if page == 0:
            break
        assert page not in seen or seen[page] < p, "unsorted blocks"
        seen[page] = p
        last_valid = (page, sz, p)
        npages += 1
        p += sz
    # my block must be present and last
    assert last_valid is not None, "no blocks?"
    page, sz, boff = last_valid
    assert page == 0x9BB000 and sz == 0xC, f"appended block not found: {last_valid}"
    e = struct.unpack_from("<H", chk, boff + 8)[0]
    assert e == 0x3E7C, f"entry mismatch {e:X}"
    print(f"reloc walk OK: {npages} blocks, appended block verified at file 0x{boff:X}")
    print("ALL STATIC CHECKS PASSED")

if __name__ == "__main__":
    main()
