#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_diablo_stats.py — Investigación NPC Diablo (slots 147-150) en creatures.dat.
Sesión S65. READ-ONLY: no modifica nada, solo vuelca y verifica.

Formato (CACHE.md §14e, decodificado del loader 0x3a9482..0x3a9974):
  - Región primaria: 160 bloques de 8316 B (slot*8316).
  - Cada bloque = 25 series serie-major, 99 niveles, anchos mixtos
    (17 series x 4B + 8 series x 2B = 84 B/nivel x 99 = 8316).
  - Región secundaria: registro de 363 B por slot @ 1330560 + slot*363
    (los Diablos van en CERO según S18 — se verifica aquí).
Salidas:
  - work/s65/diablo_series_<slot>.txt : dump completo por nivel
  - stdout : resumen + comparativa 147..150 + verificaciones
"""
import struct, sys, os, hashlib

DAT = "/home/z/my-project/repo/creatures.dat"
OUT = "/home/z/my-project/repo/work/s65"
os.makedirs(OUT, exist_ok=True)

# (nombre, offset-in-block, ancho por nivel, tipo)
SERIES = [
    ("s0 ", 0,    4, "f"),   # ? (0)
    ("s1 ", 396,  4, "u"),   # EXP curve (server CreatureCurve925)
    ("s2 ", 792,  2, "u"),   # STR
    ("s3 ", 990,  2, "u"),   # ? (0)
    ("s4 ", 1188, 2, "u"),   # HP (u16)
    ("s5 ", 1386, 4, "f"),   # -> [0x580] melee RANGE
    ("s6 ", 1782, 4, "f"),   # -> [0x56c] base stat (panel Speed/dmg = stat*0.65)
    ("s7 ", 2178, 4, "f"),   # -> [0x574]
    ("s8 ", 2574, 4, "f"),   # -> [0x588] timer
    ("s9 ", 2970, 4, "f"),   # -> [0x584] DETECT range
    ("s10", 3366, 4, "f"),   # -> [0x570] recovery time
    ("s11", 3762, 4, "f"),   # -> [0x578]
    ("s12", 4158, 4, "f"),   # -> [0x58c] timer
    ("s13", 4554, 4, "f"),   # row+0x44 -> watcher cone GRADOS (clamp 10)
    ("s14", 4950, 2, "u"),   # row+0x48 (ShouldHit bracket selector)
    ("s15", 5148, 4, "f"),   # -> [0x7e0] stat misc
    ("s16", 5544, 4, "f"),   # row+0x50 = damage multiplier
    ("s17", 5940, 2, "u"),   # row+0x54
    ("s18", 6138, 2, "u"),   # row+0x5c hitdex
    ("s19", 6336, 2, "u"),   # row+0x64
    ("s20", 6534, 4, "f"),   # row+0x6c movspeed
    ("s21", 6930, 4, "f"),   # row+0x70 (=1)
    ("s22", 7326, 2, "u"),   # row+0x78 FLYING flag
    ("s23", 7524, 4, "u"),   # row+0x7c ground-attack
    ("s24", 7920, 4, "u"),   # row+0x80 sky-attack
]

data = open(DAT, "rb").read()
print(f"creatures.dat: {len(data)} bytes  MD5 {hashlib.md5(data).hexdigest()}")
assert len(data) == 160 * 8316 + 160 * 363, "tamaño inesperado"

def read_series(slot, idx):
    name, off, w, typ = SERIES[idx]
    base = slot * 8316 + off
    vals = []
    for lv in range(99):
        raw = data[base + lv * w: base + lv * w + w]
        if typ == "f":
            vals.append(struct.unpack("<f", raw)[0])
        else:
            vals.append(struct.unpack("<H" if w == 2 else "<I", raw)[0])
    return vals

def fmt(v):
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)

def dump_slot(slot, label):
    lines = [f"# creatures.dat bloque {slot} = {label}", ""]
    for i, (name, off, w, typ) in enumerate(SERIES):
        vals = read_series(slot, i)
        uniq = []
        for v in vals:
            if v not in uniq:
                uniq.append(v)
        desc = "" if len(uniq) > 1 else "  (CONSTANTE)"
        lines.append(f"{name} @{off:4d} w{w} {typ}{desc}: " + " ".join(fmt(v) for v in vals))
    lines.append("")
    # secundaria
    sec = data[1330560 + slot * 363: 1330560 + slot * 363 + 363]
    nz = sum(1 for b in sec if b != 0)
    lines.append(f"registro secundario 363B @1330560+{slot}*363: {nz}/363 bytes no-cero")
    if nz:
        lines.append("  hex: " + sec.hex())
    lines.append("")
    fn = f"{OUT}/diablo_series_{slot}.txt"
    open(fn, "w").write("\n".join(lines))
    return lines

LABELS = {147: "Diablo (CNpcDiablo, item 8147)",
          148: "BlackDiablo (CNpcBlackDiablo, 8148)",
          149: "BlueDiablo (CNpcBlueDiablo, 8149)",
          150: "YellowDiablo (CNpcYellowDiablo, 8150)"}

for slot, lab in LABELS.items():
    dump_slot(slot, lab)
    print(f"[dump] work/s65/diablo_series_{slot}.txt")

print("\n===== RESUMEN nv1/nv50/nv99 (bloques 147-150) =====")
hdr = f"{'serie':6s} " + " ".join(f"{lab.split()[0]:>24s}" for lab in LABELS.values())
print(hdr)
for i, (name, off, w, typ) in enumerate(SERIES):
    row = f"{name:6s} "
    for slot in (147, 148, 149, 150):
        v = read_series(slot, i)
        row += f" {fmt(v[0]):>7s}/{fmt(v[49]):>7s}/{fmt(v[98]):>7s}"
    print(row + "   " + name.strip())

print("\n===== DIFERENCIAS ENTRE VARIANTES (147 vs 148/149/150) =====")
for slot in (148, 149, 150):
    diffs = []
    for i, (name, off, w, typ) in enumerate(SERIES):
        a = read_series(147, i)
        b = read_series(slot, i)
        if a != b:
            ndiff = sum(1 for x, y in zip(a, b) if x != y)
            diffs.append(f"{name.strip()} ({ndiff}/99 niveles difieren)")
    print(f"147 vs {slot}: " + ("; ".join(diffs) if diffs else "IDÉNTICOS en las 25 series"))

print("\n===== REFERENCIA CRUZADA (constantes por criatura en cada serie, nv1) =====")
REF = {0: "Nak?", 52: "MusketeerKing?", 103: "AngelKnight(8103)", 147: "Diablo"}
for i, (name, off, w, typ) in enumerate(SERIES):
    row = f"{name.strip():5s} "
    for slot, lab in REF.items():
        v = read_series(slot, i)
        row += f" {lab.split('(')[0].strip():>17s}={fmt(v[0]):>9s}"
    print(row)
