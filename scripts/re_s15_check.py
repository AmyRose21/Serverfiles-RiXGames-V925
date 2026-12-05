#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_s15_check.py — S69: verificar s15 (Recovery Time) bloque 106 (BerserkerWolf)
en las 3 lineas: retail, base pre-v38, v38 actual. Confirma a que hay que volver.
"""
import struct

FILES = {
    "retail (cac239b4)":       "/tmp/creatures_retail.dat",
    "base pre-v38 (be1d0bd9)": "/tmp/creatures_prev38.dat",
    "v38 actual (repo)":       "/home/z/my-project/rakion/repo/creatures.dat",
}
SLOT = 106
BLK = SLOT * 8316
S15_OFF, S15_W = 5148, 4

for name, path in FILES.items():
    dat = open(path, "rb").read()
    vals = [struct.unpack("<f", dat[BLK+S15_OFF+lv*S15_W: BLK+S15_OFF+lv*S15_W+S15_W])[0]
            for lv in range(99)]
    uniq = sorted(set(round(v, 4) for v in vals))
    print(f"{name:26s} s15 nv1={vals[0]:.6g} nv50={vals[49]:.6g} nv99={vals[98]:.6g} "
          f"unicos={uniq if len(uniq) <= 5 else str(len(uniq)) + ' valores'}")

# ademas: s15 de golden (137) y white (138) retail, por contexto
print()
for slot, lbl in ((137, "GoldenWolf"), (138, "WhiteWolf")):
    dat = open("/tmp/creatures_retail.dat", "rb").read()
    vals = [struct.unpack("<f", dat[slot*8316+S15_OFF+lv*S15_W: slot*8316+S15_OFF+lv*S15_W+S15_W])[0]
            for lv in range(99)]
    uniq = sorted(set(round(v, 4) for v in vals))
    print(f"retail {lbl:12s} s15 nv1={vals[0]:.6g} unicos={uniq if len(uniq) <= 5 else str(len(uniq))}")
