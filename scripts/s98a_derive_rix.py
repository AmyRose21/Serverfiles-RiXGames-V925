#!/usr/bin/env python3
"""s98a: derive STOCK rix.exe from rix-v93-LIMITE3.exe by reverting the
S93 room_limit3 patch (17B at file offset 0x15B823), verifying against the
documented sig/write pair (dictionary S93/S94). Leaves stock rix.exe in
/home/z/my-project/work/s98/ for all S98 RE."""
import hashlib

SRC = "/home/z/my-project/download/rix-v93-LIMITE3.exe"
OUT = "/home/z/my-project/work/s98/rix.exe"
OFF  = 0x15B823
SIG  = bytes.fromhex("8B159CA46A00 88 82A9450000 A19CA46A00".replace(" ",""))
WRITE= bytes.fromhex("8B159CA46A00 C6 82A9450000 03 8BC2 9090".replace(" ",""))
assert len(SIG)==17 and len(WRITE)==17, (len(SIG), len(WRITE))

d = bytearray(open(SRC,"rb").read())
cur = bytes(d[OFF:OFF+17])
print("current bytes @0x15B823:", cur.hex())
assert cur == WRITE, "LIMITE3 does not carry the S93 write here!"
d[OFF:OFF+17] = SIG
open(OUT,"wb").write(bytes(d))
md5 = hashlib.md5(bytes(d)).hexdigest()
print("derived stock rix.exe ->", OUT)
print("size", len(d), "md5", md5)
