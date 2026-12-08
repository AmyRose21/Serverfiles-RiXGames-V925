#!/usr/bin/env python3
"""
S103 — THE items.dat TERMINATOR FIX (v55 data)
==============================================
ROOT CAUSE of the inventory crash (rix.exe+0xE223, 0xC0000005):
  EntitiesMP.dll's REAL items.dat parser (fn @RVA 0x3A59B0):
    1. reads the FIRST u16 of the file -> the ID UPPER BOUND (orig: 42501)
    2. loop: read record field-by-field; id==0 -> skip (not inserted)
    3. after each record: `cmp id, bound; jae exit`  <-- TERMINATOR
  The S101 build APPENDED record 8158 at EOF — i.e. AFTER the record with
  id 42501 (== bound). The parse loop exits at 42501 and NEVER reads 8158
  -> GetItemInfo(8158) returns NULL -> rix.exe inventory UI derefs NULL.

THE FIX: INSERT the 8158 record at its SORTED position (right after 8156's
record), keeping the ascending order so every record (incl. the 42501
terminator, which IS inserted) is parsed. The first u16 stays 42501 (still
the max id). This is compatible with BOTH parser styles (bound-terminated
as here, or plain EOF-driven).

Verification: FAITHFUL_REPLICA_PARSER below implements the REAL semantics
(0x353A5A2D first-u16 read; 0x353A6ACB `jae` terminator; id==0 skip) and
must show: repo original -> 4575 records; S101 appended file -> 8158 NOT
loaded (bug reproduced); fixed v55 file -> 8158 loaded (fix proven).
"""
import struct, hashlib, sys

REPO = "/home/z/my-project/rakion-work/repo-sparse/client-data/items.dat"
S101 = "/home/z/my-project/rakion-work/v54-data/datasetup/items.dat"
OUT = sys.argv[1] if len(sys.argv) > 1 else \
    "/home/z/my-project/rakion-work/v55-data/items.dat"

# ---------- the record walk (same field layout as S101, but instrumented) ----------
def walk_records(d):
    """Yield (start, end, id) for every record body (starts at byte 2)."""
    n = 2
    out = []
    while n < len(d):
        start = n
        rid = struct.unpack_from("<H", d, n)[0]; n += 2
        n += 12                                   # a, b, c (u32 x3)
        j = d.find(b"\x00", n); n = j + 1         # name
        n += 4                                    # dd (u32)
        j = d.find(b"\x00", n); n = j + 1         # desc
        j = d.find(b"\x00", n); n = j + 1         # model
        n += 3 + 20 + 25 + 28 + 3 + 16 + 12 + 2 + 4 + 1
        for _ in range(5):                        # tail strings
            j = d.find(b"\x00", n); n = j + 1
        out.append((start, n, rid))
    return out

# ---------- FAITHFUL REPLICA OF THE REAL PARSER (the S102/S103 ground truth) ----------
def real_parser_loads(d):
    """Replica of EntitiesMP RVA 0x3A59B0 semantics. Returns the set of ids
    that end up INSIDE the runtime map."""
    if len(d) < 2:
        return set()
    bound = struct.unpack_from("<H", d, 0)[0]      # 0x353A5A2D (first read)
    loaded = set()
    recs = walk_records(d)                          # field-by-field reads
    for (start, end, rid) in recs:
        if rid == 0:                                # 0x353A6A65: id==0 -> skip
            continue
        loaded.add(rid)                             # 0x353A6A99/AA8: insert
        if rid >= bound:                            # 0x353A6ACB: jae -> exit
            break
    return loaded

# ---------- analysis ----------
orig = open(REPO, "rb").read()
s101 = open(S101, "rb").read()
print(f"repo original : {len(orig)} B  md5 {hashlib.md5(orig).hexdigest()}")
print(f"S101 delivered: {len(s101)} B  md5 {hashlib.md5(s101).hexdigest()}")

lo = real_parser_loads(orig)
ls = real_parser_loads(s101)
print(f"\nREAL-parser view of ORIGINAL : {len(lo)} items loaded, bound="
      f"{struct.unpack_from('<H', orig, 0)[0]}  (8158 loaded? {8158 in lo})")
print(f"REAL-parser view of S101 file: {len(ls)} items loaded  "
      f"(8158 loaded? {8158 in ls})  <-- THE BUG: False = crash at inventory")
assert 8158 not in ls and 8158 not in lo, "unexpected: 8158 already loaded?"

# ---------- the fix: extract the appended record, insert at sorted position ----------
recs_s101 = walk_records(s101)
r8158 = [r for r in recs_s101 if r[2] == 8158]
assert len(r8158) == 1, "8158 record not found in S101 file"
new_rec = s101[r8158[0][0]:r8158[0][1]]
print(f"\n8158 record extracted: {len(new_rec)} bytes "
      f"(name={new_rec[18:18+20].split(b'0')[0].split(b'\\x00')[0][:14]}...)")

recs_o = walk_records(orig)
i8156 = [i for i, r in enumerate(recs_o) if r[2] == 8156][0]
insert_at = recs_o[i8156][1]           # end of 8156's record == sorted slot for 8158
print(f"insert position: after record id {recs_o[i8156][2]} "
      f"(file offset 0x{insert_at:X}), before id {recs_o[i8156+1][2]}")
assert recs_o[i8156][2] < 8158 < recs_o[i8156+1][2], "sorted position check"

fixed = orig[:insert_at] + new_rec + orig[insert_at:]
open(OUT, "wb").write(fixed)

# ---------- verification ----------
lf = real_parser_loads(fixed)
print(f"\nFIXED file    : {len(fixed)} B  md5 {hashlib.md5(fixed).hexdigest()}")
print(f"REAL-parser view of FIXED   : {len(lf)} items loaded  (8158 loaded? {8158 in lf})")
assert 8158 in lf, "FIX FAILED"
assert lf - lo == {8158}, f"unexpected extra ids: {lf - lo}"
assert lo - lf == set(), f"LOST ids: {lo - lf}"

# byte-diff: exactly one inserted record, nothing else
assert len(fixed) == len(orig) + len(new_rec)
prefix_ok = fixed[:insert_at] == orig[:insert_at]
suffix_ok = fixed[insert_at + len(new_rec):] == orig[insert_at:]
rec_ok = fixed[insert_at:insert_at + len(new_rec)] == new_rec
print(f"byte-identity: prefix={prefix_ok} inserted-record={rec_ok} suffix={suffix_ok}")
assert prefix_ok and suffix_ok and rec_ok

# ascending order preserved
ids = [r[2] for r in walk_records(fixed)]
print(f"records: {len(ids)}, ascending: {ids == sorted(ids)}, "
      f"last id: {ids[-1]} (terminator, still == bound)")
assert ids == sorted(ids) and ids[-1] == struct.unpack_from("<H", orig, 0)[0]
print(f"\nALL CHECKS PASSED — items.dat v55 written to {OUT}")
