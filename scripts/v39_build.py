#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v39_build.py — S69: REVERTIR RECOVERY TIME DEL BERSERKER A RETAIL (2.5 flat).

Motivo (reporte del usuario en juego con v38):
  "devuelvele su recovery time a como estaba ya note que si es menor entonses
   se bugea al atacar. osea hace 1 ataque bug o en si es como que hace el
   ataque (el 2 ataque) pero no sale."
  => Recovery Time (s15) por debajo del retail (1.9 < 2.5) BUGEA la cadena de
     ataque del berserker: el 2do golpe se anima pero no sale.

Entrada:
  repo/creatures.dat (v38, f0dd5fb0d2a239f3424981467e512197) — DLL NO CAMBIA.

Cambio creatures.dat v39 (UNA serie, bloque 106, 99 niveles):
    s15 Recovery Time  1.9 flat  ->  2.5 flat (EXACTAMENTE retail: verificado
    byte-identico contra retail cac239b4 y contra la base pre-v38 be1d0bd9)
  TODO lo demas de la v38 queda INTACTO (s4 385, s2 65, s8 1.2->0.5,
  s12 1.5->0.5, s10 3.0 + imparable Diablo en el DLL v38).
"""
import struct, hashlib, os

REPO = "/home/z/my-project/rakion/repo"
OUT = "/home/z/my-project/rakion/work/s69"
os.makedirs(OUT, exist_ok=True)

SRC_DAT = f"{REPO}/creatures.dat"
DST_DAT = f"{OUT}/creatures_v39.dat"
RETAIL = "/tmp/creatures_retail.dat"          # cac239b4 (git), solo lectura
PREV38 = "/tmp/creatures_prev38.dat"          # be1d0bd9 (git), solo lectura

dat = bytearray(open(SRC_DAT, "rb").read())
assert hashlib.md5(dat).hexdigest() == "f0dd5fb0d2a239f3424981467e512197", "base creatures.dat != v38"
assert len(dat) == 160 * 8316 + 160 * 363, "tamano inesperado"

SLOT = 106
BLK = SLOT * 8316
S15_OFF, S15_W = 5148, 4
N = 99

def read_s15(buf):
    return [struct.unpack("<f", buf[BLK+S15_OFF+lv*S15_W: BLK+S15_OFF+lv*S15_W+S15_W])[0]
            for lv in range(N)]

# gates ANTES de escribir (lecciones S63: verificar ANTES)
gates = {"s4_angel": (156, 1188, 2, 3000), "s10_angel": (156, 3366, 4, 0.5),
         "s16_angel": (156, 5544, 4, 4.95)}
for g, (slot, off, w, exp) in gates.items():
    raw = dat[slot*8316+off: slot*8316+off+w]
    v = struct.unpack("<f" if w == 4 else "<H", raw)[0]
    if w == 4:
        assert abs(v - exp) < 1e-4, f"gate {g}: {v} != {exp} (bloque angel corrupto?)"
    else:
        assert v == exp, f"gate {g}: {v} != {exp} (bloque angel corrupto?)"
print("[gates] angel OK (s4=3000 s10=0.5 s16=4.95)")

# a donde volvemos: serie retail EXACTA (leida del retail, no inventada)
retail = open(RETAIL, "rb").read()
s15_retail = read_s15(retail)
assert all(abs(v - 2.5) < 1e-6 for v in s15_retail), "retail s15 != 2.5 flat (revisar mapeo)"

before = read_s15(dat)
assert all(abs(v - 1.9) < 1e-6 for v in before), "base v38 s15 != 1.9 flat"

# escribir la serie retail byte a byte (identidad garantizada)
raw_retail = retail[BLK+S15_OFF: BLK+S15_OFF+N*S15_W]
dat[BLK+S15_OFF: BLK+S15_OFF+N*S15_W] = raw_retail

open(DST_DAT, "wb").write(dat)
md5_dat = hashlib.md5(dat).hexdigest()
print(f"[creatures] v39 escrito: {DST_DAT}")
print(f"      s15 bloque 106: 1.9 flat -> 2.5 flat (COPIA BYTE A BYTE del retail)")
print(f"      MD5 {md5_dat}")

# tabla antes/despues de TODAS las series bufeadas (control visual)
S = {"s2": (792, 2, "u", "Attack"), "s4": (1188, 2, "u", "Energy"),
     "s8": (2574, 4, "f", "Attack Speed"), "s10": (3366, 4, "f", "Speed (distance)"),
     "s12": (4158, 4, "f", "Attack Speed (d.)"), "s15": (5148, 4, "f", "Recovery Time")}
print(f"\n{'serie':5s} {'label panel':18s} {'v38 nv1':>9s} {'v39 nv1':>9s} {'v39 nv50':>9s} {'v39 nv99':>9s}")
for n, (off, w, t, lbl) in S.items():
    def rd(buf):
        return [struct.unpack(("<f" if t == "f" else "<H"), buf[BLK+off+lv*w: BLK+off+lv*w+w])[0] for lv in (0, 49, 98)]
    v38, v39 = rd(open(SRC_DAT, "rb").read()), rd(dat)
    print(f"{n:5s} {lbl:18s} {v38[0]:>9g} {v39[0]:>9g} {v39[1]:>9g} {v39[2]:>9g}")
