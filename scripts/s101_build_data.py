#!/usr/bin/env python3
"""S101 — build the Demon Amelia DATA package (slot 158 / item 8158).
Inputs: the repo's client-data copies. Outputs -> /home/z/my-project/rakion-work/v53-data/
  1. NpcDaemonAmelia.ecl            (new — 2-line text class file)
  2. creaturelist.txt               (155 -> 156 lines: '158  Classes\\NpcDaemonAmelia.ecl')
  3. creatures.dat                  (block 158 := Alistar's block 142; secondary 158 := 142)
  4. creaturebook.xml               (+ <Creature ItemID="8158" />)
  5. items.dat                      (+ the 8158 summon record, appended, parser-verified)
  6. charged_158/uncharged_158.tex  (copies of the 142 icons)
  7. iteminfo-8158.sql              (the DB row)
"""
import os
import struct

REPO = "/home/z/my-project/rakion-work/repo"
OUT = "/home/z/my-project/rakion-work/v53-data"
os.makedirs(OUT, exist_ok=True)

# ---------- 1) the .ecl ----------
ecl = b"Package: TFNM Bin\\Entities.dll\nClass: CNpcDaemonAmelia\n"
open(f"{OUT}/NpcDaemonAmelia.ecl", "wb").write(ecl)
print("ecl:", len(ecl), "bytes")

# ---------- 2) creaturelist ----------
src = open(f"{REPO}/client-data/creaturelist.txt", "rb").read()

line = b"158\tClasses\\NpcDaemonAmelia.ecl\n"
assert b"\n158\t" not in src
open(f"{OUT}/creaturelist.txt", "wb").write(src + line)
print("creaturelist:", len(src) + len(line), "bytes (added slot 158)")

# ---------- 3) creatures.dat ----------
cd = bytearray(open(f"{REPO}/creatures.dat", "rb").read())
BLK, SEC, SEC_OFF = 8316, 363, 1330560
assert len(cd) == 1388640
# sanity: 158 currently holds the "template" (non-zero ~1088) — we overwrite it
cd[158 * BLK : 159 * BLK] = cd[142 * BLK : 143 * BLK]
cd[SEC_OFF + 158 * SEC : SEC_OFF + 159 * SEC] = cd[SEC_OFF + 142 * SEC : SEC_OFF + 143 * SEC]
open(f"{OUT}/creatures.dat", "wb").write(bytes(cd))
import hashlib
print("creatures.dat:", len(cd), "md5", hashlib.md5(bytes(cd)).hexdigest())

# ---------- 4) creaturebook.xml ----------
cb = open(f"{REPO}/client-data/xml/creaturebook/creaturebook.xml", "rb").read()
assert b'ItemID="8158"' not in cb
entry = b'    <Creature ItemID="8158" />\n'
# insert before the closing tag
pos = cb.rfind(b"</")
assert pos > 0
open(f"{OUT}/creaturebook.xml", "wb").write(cb[:pos] + entry + cb[pos:])
print("creaturebook.xml: +8158")

# ---------- 5) items.dat + the 8158 record ----------
items = bytearray(open(f"{REPO}/client-data/items.dat", "rb").read())

def parse_records(d):
    """The EXACT client parser layout (replica_parser_cliente.py)."""
    recs = []
    n = 2
    while n < len(d):
        start = n
        rid = struct.unpack_from("<H", d, n)[0]
        n += 2
        a, b, c = struct.unpack_from("<III", d, n)
        n += 12
        j = d.find(b"\x00", n)
        name = bytes(d[n:j])
        n = j + 1
        dd = struct.unpack_from("<I", d, n)[0]
        n += 4
        j = d.find(b"\x00", n)
        desc = bytes(d[n:j])
        n = j + 1
        j = d.find(b"\x00", n)
        model = bytes(d[n:j])
        n = j + 1
        n += 3 + 20 + 25 + 28 + 3  # bA..bC, u32x5, run25, u32x7, bD..bF
        n += 16                       # blk16 u16x8
        n += 12 + 2 + 4 + 1           # f1..f3, b1b2, f4, b3
        tails = []
        for _ in range(5):
            j = d.find(b"\x00", n)
            tails.append(bytes(d[n:j]))
            n = j + 1
        recs.append((start, n, rid, a, b, c, name, dd, desc, model, tails))
    return recs

recs = parse_records(items)
print("items.dat records:", len(recs))
r8156 = [r for r in recs if r[2] == 8156]
assert r8156, "8156 template not found"
r = r8156[0]
print("8156 record:", r[0], r[1], r[6], r[8][:40], r[9][:40], r[10][-1][:40])

def build_record(rid, a, b, c, name, dd, desc, model, tails):
    out = struct.pack("<HIII", rid, a, b, c)
    out += name + b"\x00" + struct.pack("<I", dd)
    out += desc + b"\x00" + model + b"\x00"
    out += bytes(3 + 20 + 25 + 28 + 3 + 16 + 12 + 2 + 4 + 1)
    for t in tails:
        out += t + b"\x00"
    return out

new_rec = build_record(
    8158, r[3], 8158, r[5],
    b"Demon Amelia",
    r[7],
    b"ModelsSV\\npc\\Amelia\\Demon\\Amelia_demon.SMC",
    r[9],
    [b"0", b"0", b"0", b"0", b"A fallen angel turned demon.|She fights with a dark wand|from the shadows of the arena."],
)
# clone the 8156 BINARY block verbatim (type 8 creature, class 63, all the flags)
# -> rebuild: take the 8156 record bytes and only swap the strings + ids
raw8156 = bytes(items[r[0]:r[1]])

def rebuild_from(rec_bytes, old, new, maxcount=1):
    out = rec_bytes.replace(old, new, maxcount)
    assert old not in out or old == new
    return out

nr = raw8156
nr = rebuild_from(nr, struct.pack("<HIII", 8156, r[3], 8156, r[5]),
                  struct.pack("<HIII", 8158, r[3], 8158, r[5]))
nr = rebuild_from(nr, b"Grand Paladin Angel\x00", b"Demon Amelia\x00")
nr = rebuild_from(nr, b"ModelsSV\\npc\\Angelknight\\Angelknight.SMC\x00",
                  b"ModelsSV\\npc\\Amelia\\Demon\\Amelia_demon.SMC\x00")
old_tail = r[10][4]
nr = rebuild_from(nr, old_tail + b"\x00",
                  b"A fallen angel turned demon.|She fights with a dark wand|from the shadows of the arena.\x00")
assert len(nr) != len(raw8156)  # variable-length strings -> size changes (ok, appended)

items.extend(nr)
open(f"{OUT}/items.dat", "wb").write(bytes(items))
# verify: the parser walks the whole file cleanly and finds 8158
recs2 = parse_records(items)
ids = [x[2] for x in recs2]
assert 8158 in ids and ids.count(8158) == 1, "8158 not registered cleanly"
r8158 = [x for x in recs2 if x[2] == 8158][0]
print("items.dat: records", len(recs2), "8158 ok:", r8158[6], r8158[8][:44], "tails ok")
print("items.dat md5:", hashlib.md5(bytes(items)).hexdigest())

# ---------- 6) tex icons ----------
for f in ("charged_142.tex", "uncharged_142.tex"):
    srcp = f"{REPO}/datos de rakion/texturessv/ui/cells/{f}"
    data = open(srcp, "rb").read()
    dst = f.replace("142", "158")
    open(f"{OUT}/{dst}", "wb").write(data)
    print(f"{dst}: {len(data)} bytes (from {f})")

# ---------- 7) the SQL ----------
sql = (
    "-- S101: Demon Amelia (creature slot 158, item 8158)\n"
    "-- Run in the Rakion DB (the same DB as `para la IA.sql`).\n"
    "INSERT INTO `iteminfo` (`id`, `type`, `Class`, `level`, `shop`, `gold`, `cash`,\n"
    "  `hit1`, `hit2`, `hit3`, `hit4`, `chit`, `ap`, `hp`, `maxcp`, `power`) VALUES\n"
    "\t(8158, 8, 63, 1, 2, 0, 4000, 0, 0, 0, 0, 0, 0, 0, 0, 0);\n"
)
open(f"{OUT}/iteminfo-8158.sql", "w").write(sql)
print("iteminfo-8158.sql written")
print("\nALL DATA FILES ->", OUT)
