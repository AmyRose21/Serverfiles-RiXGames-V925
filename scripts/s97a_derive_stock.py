#!/usr/bin/env python3
"""s97a: derive STOCK entitiesmp v48 from the delivered v49 (revert the
S92 summon-gate 2 bytes at file offset 0x27E285: 90 90 -> 74 2D), verify
the MD5 == aaae85aa (the documented stock), and leave the stock file at
/home/z/my-project/work/s97/entitiesmp-stock.dll for all further work."""
import hashlib, os, struct

SRC = "/home/z/my-project/download/entitiesmp-v49-SUMMON.dll"
OUT_DIR = "/home/z/my-project/work/s97"
OUT = os.path.join(OUT_DIR, "entitiesmp-stock.dll")
GATE_OFF = 0x27E285           # S92: file offset of the summon-gate je
EXPECT_STOCK_MD5 = "aaae85aa"  # prefix, from WORKLOG S92

os.makedirs(OUT_DIR, exist_ok=True)
d = bytearray(open(SRC, "rb").read())

# sanity: v49 must carry the patch bytes 90 90 at the gate
assert d[GATE_OFF:GATE_OFF+2] == b"\x90\x90", \
    f"v49 gate bytes unexpected: {d[GATE_OFF:GATE_OFF+2].hex()}"
# revert to stock
d[GATE_OFF:GATE_OFF+2] = b"\x74\x2D"
open(OUT, "wb").write(bytes(d))

md5 = hashlib.md5(bytes(d)).hexdigest()
print(f"derived stock : {OUT}")
print(f"size          : {len(d)}")
print(f"md5           : {md5}")
print(f"expected pfx  : {EXPECT_STOCK_MD5}")
print("MATCH" if md5.startswith(EXPECT_STOCK_MD5) else "MISMATCH!!")

# also re-verify v50 lineage: v50 = v49 + stage-cellclear ret at 0x2E8B90
v50 = open("/home/z/my-project/download/entitiesmp-v50-STAGE.dll", "rb").read()
print(f"\nv50 md5       : {hashlib.md5(v50).hexdigest()} (expect 4fd306a7...)")
print(f"v50 stage ret : {v50[0x2E8B90:0x2E8B93].hex()} (expect c20c00)")
