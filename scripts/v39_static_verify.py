#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v39_static_verify.py — S69: bateria estatica de creatures.dat v39
(reversion del Recovery Time del berserker a retail 2.5 flat).

1.  s15 bloque 106 == flat 2.5 exacto
2.  s15 bloque 106 == BYTE-IDENTICO al retail (cac239b4) y a la base pre-v38 (be1d0bd9)
3.  las otras 5 series bufeadas de v38 quedan INTACTAS en v39 (byte a byte)
4.  gates del angel (s4=3000, s10=0.5, s16=4.95)
5.  bloque 156 (angel) v39 == v38 byte a byte
6.  bloques 137 (golden) y 138 (white) == retail byte a byte
7.  byte-diff v39 vs v38: EXACTAMENTE 99 dwords, todos dentro del rango
    s15 del bloque 106 (offsets 5148..5148+396)
8.  byte-diff v39 vs base pre-v38: solo las 6 series del bloque 106
9.  byte-diff v39 vs retail: solo bloque 106 (6 series) + bloque 156 (angel v33)
10. tamano de archivo y MD5 esperados
11. repo entitiesmp.dll sigue siendo v38 (cd9fe450...) — el DLL NO cambia en v39
"""
import struct, hashlib

V39 = "/home/z/my-project/rakion/work/s69/creatures_v39.dat"
V38 = "/home/z/my-project/rakion/work/s68/creatures_v38.dat"
RETAIL = "/tmp/creatures_retail.dat"      # e8540aa8 (git cac239b4)
PREV38 = "/tmp/creatures_prev38.dat"      # be1d0bd9 (git 099cefc7)
DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"

SLOT, BLK, N = 106, 106 * 8316, 99
S = {"s2": (792, 2, "u", "Attack"), "s4": (1188, 2, "u", "Energy"),
     "s8": (2574, 4, "f", "Attack Speed"), "s10": (3366, 4, "f", "Speed (distance)"),
     "s12": (4158, 4, "f", "Attack Speed (d.)"), "s15": (5148, 4, "f", "Recovery Time")}

v39 = open(V39, "rb").read()
v38 = open(V38, "rb").read()
retail = open(RETAIL, "rb").read()
prev38 = open(PREV38, "rb").read()

passed = failed = 0
def check(name, cond, extra=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  [PASS {passed:2d}] {name} {extra}")
    else:
        failed += 1
        print(f"  [FAIL !! ] {name} {extra}")

print("== creatures.dat v39 — verificacion estatica ==")
md5 = hashlib.md5(v39).hexdigest()

# 10. tamano + MD5
check("tamano archivo == 160*8316 + 160*363", len(v39) == 160 * 8316 + 160 * 363,
      f"({len(v39)} bytes)")
check("MD5 v39 == 6b176e86ebcb497b2d75e1fe4fc6e0d5", md5 == "6b176e86ebcb497b2d75e1fe4fc6e0d5", md5)

# 1. s15 flat 2.5
s15 = [struct.unpack("<f", v39[BLK+5148+lv*4: BLK+5148+lv*4+4])[0] for lv in range(N)]
check("s15 v39 == flat 2.5 (99 niveles)", all(abs(v - 2.5) < 1e-6 for v in s15),
      f"nv1={s15[0]} nv99={s15[98]}")

# 2. byte-identico al retail y pre-v38
check("s15 bloque106 v39 == retail BYTE A BYTE",
      v39[BLK+5148: BLK+5148+N*4] == retail[BLK+5148: BLK+5148+N*4])
check("s15 bloque106 v39 == base pre-v38 BYTE A BYTE",
      v39[BLK+5148: BLK+5148+N*4] == prev38[BLK+5148: BLK+5148+N*4])

# 3. otras 5 series intactas vs v38
for n, (off, w, t, lbl) in S.items():
    if n == "s15":
        continue
    rng = range(BLK+off, BLK+off+N*w)
    ok = all(v39[i] == v38[i] for i in rng)
    v0 = struct.unpack(("<f" if t == "f" else "<H"), v39[BLK+off: BLK+off+w])[0]
    check(f"serie {n} ({lbl}) intacta vs v38 (nv1={v0:g})", ok)

# 4. gates angel
for g, (slot, off, w, exp) in {"s4_angel": (156, 1188, 2, 3000),
                               "s10_angel": (156, 3366, 4, 0.5),
                               "s16_angel": (156, 5544, 4, 4.95)}.items():
    v = struct.unpack(("<f" if w == 4 else "<H"), v39[slot*8316+off: slot*8316+off+w])[0]
    if w == 4:
        check(f"gate {g} == {exp}", abs(v - exp) < 1e-4, f"({v})")
    else:
        check(f"gate {g} == {exp}", v == exp, f"({v})")

# 5. bloque angel completo == v38
check("bloque 156 (angel) v39 == v38 byte a byte",
      v39[156*8316: 157*8316] == v38[156*8316: 157*8316])

# 6. golden/white == retail
for slot, lbl in ((137, "golden"), (138, "white")):
    check(f"bloque {slot} ({lbl} wolf) == retail byte a byte",
          v39[slot*8316: (slot+1)*8316] == retail[slot*8316: (slot+1)*8316])

# 7. byte-diff v39 vs v38 == exactamente la serie s15 del bloque 106
diffs = [i for i in range(len(v39)) if v39[i] != v38[i]]
s15_rng = range(BLK+5148, BLK+5148+N*4)
check("diff v39 vs v38 confinado a s15 bloque 106",
      all(i in s15_rng for i in diffs), f"({len(diffs)} bytes distintos)")
dw_changed = set()
for i in diffs:
    dw_changed.add((i - (BLK+5148)) // 4)
check("diff v39 vs v38 == EXACTAMENTE 99 dwords (1 por nivel)",
      len(dw_changed) == N and dw_changed == set(range(N)), f"({len(dw_changed)} dwords)")

# 8. diff vs base pre-v38 == solo las 6 series del bloque 106
six_ranges = [range(BLK+off, BLK+off+N*w) for (off, w, t, l) in S.values()]
ok = all(any(i in r for r in six_ranges) for i in (i for i in range(len(v39)) if v39[i] != prev38[i]))
check("diff v39 vs base pre-v38 confinado a las 6 series del bloque 106", ok)

# 9. diff vs retail == solo bloque 106 (6 series) + bloque 156 (angel v33)
ok = all((106*8316 <= i < 107*8316) or (156*8316 <= i < 157*8316)
         for i in (i for i in range(len(v39)) if v39[i] != retail[i]))
check("diff v39 vs retail confinado a bloques 106 y 156", ok)

# 11. DLL sin cambios
dll_md5 = hashlib.md5(open(DLL, "rb").read()).hexdigest()
check("repo entitiesmp.dll sigue siendo v38 (sin cambios)",
      dll_md5 == "cd9fe450b68b78bade3293cc4e6c6844", dll_md5)

print(f"\n== RESULTADO: {passed} PASS / {failed} FAIL ==")
exit(1 if failed else 0)
