#!/usr/bin/env python3
"""s97c: BUILD entitiesmp-v51-BULLFIX.dll - THE DIRECT FILE PATCH the user
asked for ("eso debe ser un patch directo al entities").

Base: the TRUE STOCK v48 (aaae85aa..., derived+verified by s97a).
Patch: CNpcBullBase_DLLClass component COUNT 2 -> 0 (file offset 0x6344DC,
the +0x1C dword of the class object at VA 0x35635AC0). This is the exact
repair S96 RE'd (11 passes): the class is the ONLY one of 419 with a NULL
components array + count>0, the engine's ComponentForTypeAndID
(Engine.dll+0x145970, the WER crash site) walks the parent chain, enters
the loop on count=2 and derefs NULL+4 -> 0xC0000005 for EVERY client that
sees an Alistar/Blackstar/Bull spawn (stage or GM summon - the 0x309
broadcast creates the creature locally on every machine). A runtime patch
can only protect the GM's client: the FILE patch cures everyone, which is
why the user's call ("el gm no puede resolver esto") is architecturally
right. CNpcTaurusBase_DLLClass ships count=0 from the factory and Taurus
works - count=0 is the pattern the engine fully supports.

v51 contains ONLY this fix: the GM-only features (summon gate S92, stage
cellclear S93, room limit S93) stay as RiXGM runtime patches (stock bytes
at their RVAs are untouched, so the sig gates still pass on v51).
"""
import hashlib, struct, sys

STOCK  = "/home/z/my-project/work/s97/entitiesmp-stock.dll"
OUT    = "/home/z/my-project/work/s97/entitiesmp-v51-BULLFIX.dll"
V48    = "aaae85aa3b820bea6f2dee361bf915b5"   # documented stock (WORKLOG S92)
BULL_OFF  = 0x6344DC                          # count dword (+0x1C)
ARR_OFF   = 0x6344D8                          # array dword (+0x18) - untouched

d = bytearray(open(STOCK, "rb").read())
assert hashlib.md5(bytes(d)).hexdigest() == V48, "base is not the stock v48!"

# --- preconditions: the class is broken EXACTLY the documented way ---------
assert d[ARR_OFF:ARR_OFF+4]   == b"\x00\x00\x00\x00", "array ptr not NULL?!"
assert d[BULL_OFF:BULL_OFF+4] == b"\x02\x00\x00\x00", "count != 2?!"

# --- THE PATCH: 4 bytes ------------------------------------------------------
d[BULL_OFF:BULL_OFF+4] = b"\x00\x00\x00\x00"           # count 2 -> 0
open(OUT, "wb").write(bytes(d))

v51 = open(OUT, "rb").read()
md5 = hashlib.md5(v51).hexdigest()
print(f"v51 written : {OUT}")
print(f"v51 md5     : {md5}")
print(f"size        : {len(v51)} (stock {len(d)})")

# --- verification: byte-diff isolation (exactly 1 byte vs stock: 02 -> 00;
#     the count dword is 02 00 00 00 at rest, so only the low byte changes) -
stock = open(STOCK, "rb").read()
diffs = [i for i in range(len(stock)) if stock[i] != v51[i]]
print(f"byte-diff vs stock: {len(diffs)} offsets {['%X' % o for o in diffs]}")
assert diffs == [BULL_OFF], "diff isolation FAILED"
assert stock[BULL_OFF] == 0x02 and v51[BULL_OFF] == 0x00
assert stock[BULL_OFF:BULL_OFF+4] == b"\x02\x00\x00\x00"
assert v51[BULL_OFF:BULL_OFF+4]   == b"\x00\x00\x00\x00"
assert v51[ARR_OFF:ARR_OFF+4]     == b"\x00\x00\x00\x00"   # untouched

# --- PE integrity: headers, sections, exports byte-identical ---------------
pe = struct.unpack_from("<I", stock, 0x3C)[0]
assert v51[:BULL_OFF] == stock[:BULL_OFF], "region before the patch differs!"
assert v51[BULL_OFF+4:] == stock[BULL_OFF+4:], "region after differs!"
nsec = struct.unpack_from("<H", stock, pe + 6)[0]
optsz = struct.unpack_from("<H", stock, pe + 20)[0]
# the .data raw range contains our offset; sections table is way before it
assert 0x6344DC > pe + 24 + optsz + nsec * 40, "patch inside the headers?!"

# --- census re-run ON THE PATCHED FILE: no broken classes remain -----------
base = struct.unpack_from("<I", stock, pe + 0x34)[0]
secs = []
off = pe + 24 + optsz
for i in range(nsec):
    s = stock[off:off+40]
    vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
    secs.append((s[:8].rstrip(b"\0").decode(), va, vsz, ro, rsz))
    off += 40
def rva2off(rva):
    for name, va, vsz, ro, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            return ro + (rva - va)
    return None
exp_rva = struct.unpack_from("<I", stock, pe + 0x78)[0]
eo = rva2off(exp_rva)
nfun, nnam = struct.unpack_from("<II", stock, eo + 0x14)
aof = struct.unpack_from("<I", stock, eo + 0x1C)[0]
aon = struct.unpack_from("<I", stock, eo + 0x20)[0]
aoo = struct.unpack_from("<I", stock, eo + 0x24)[0]
broken = []
for i in range(nnam):
    nrva = struct.unpack_from("<I", stock, rva2off(aon + 4*i))[0]
    orda = struct.unpack_from("<H", stock, rva2off(aoo + 2*i))[0]
    frva = struct.unpack_from("<I", stock, rva2off(aof + 4*orda))[0]
    nm = stock[rva2off(nrva):].split(b"\0")[0].decode(errors="replace")
    if not nm.endswith("_DLLClass"):
        continue
    o = rva2off(frva)
    a, c = struct.unpack_from("<II", v51, o + 0x18)
    if a == 0 and c > 0:
        broken.append((nm, c))
print(f"census on v51: broken classes = {broken}")
assert broken == [], "v51 still has a broken class!"

# --- the 4 GM-feature regions are STILL STOCK on v51 (sig gates pass) ------
# S92 summon gate: file offset 0x27E285 (VA 0x3527EE85) = 74 2D stock
assert v51[0x27E285:0x27E287] == b"\x74\x2D", "summon gate not stock in v51!"
# S93 stage cellclear: VA 0x352E8B90 -> RVA 0x2E8B90 -> file 0x2E7F90 (.text
# delta +0xC00) = 55 8B EC stock
assert v51[0x2E7F90:0x2E7F93] == b"\x55\x8B\xEC", "stage clear not stock in v51!"
print("GM-feature sigs still stock on v51 (RiXGM runtime patches keep working)")
print("\nALL V51 CHECKS PASS")
