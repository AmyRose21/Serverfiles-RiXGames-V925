#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_berserker_stats.py — Investigación NPC BerserkerWolf (slot 106) en creatures.dat.
Sesión S68. READ-ONLY: no modifica nada, solo vuelca y verifica.

Formato (idéntico a re_diablo_stats.py, loader 0x3a9482..0x3a9974):
  - Región primaria: 160 bloques de 8316 B (slot*8316).
  - Cada bloque = 25 series serie-major, 99 niveles, anchos mixtos
    (17 series x 4B + 8 series x 2B = 84 B/nivel x 99 = 8316).
  - Región secundaria: registro de 363 B por slot @ 1330560 + slot*363.

Objetivos:
  1. Volcar el bloque 106 completo (BerserkerWolf) — valores nv1..nv99.
  2. Verificar los valores citados por el usuario: energía 220, ataque 45,
     ranged-atk-speed 2.0, speed-distance 4.0, recovery 2.5.
  3. Diferenciar raíz vs DataSetup/copias (¿difieren solo en el bloque del angel 156?).
  4. Referencia cruzada con GoldenWolf (137) y WhiteWolf (138).
Salidas:
  - work/s68/berserker_series_106.txt (+ 137/138 referencia)
  - stdout: resumen + diffs entre copias.
"""
import struct, os, hashlib

REPO = "/home/z/my-project/rakion/repo"
COPIES = [
    ("raiz",           f"{REPO}/creatures.dat"),
    ("DataSetup",      f"{REPO}/DataSetup/creatures.dat"),
    ("datos-rakion",   f"{REPO}/datos de rakion/datasetup/creatures.dat"),
    ("client-data",    f"{REPO}/client-data/creatures.dat"),
]
OUT = "/home/z/my-project/rakion/work/s68"
os.makedirs(OUT, exist_ok=True)

SERIES = [
    ("s0 ", 0,    4, "f"),   # ? (0)
    ("s1 ", 396,  4, "u"),   # EXP curve
    ("s2 ", 792,  2, "u"),   # STR
    ("s3 ", 990,  2, "u"),   # ? (0)
    ("s4 ", 1188, 2, "u"),   # HP (u16)
    ("s5 ", 1386, 4, "f"),   # -> [0x580] melee RANGE
    ("s6 ", 1782, 4, "f"),   # -> [0x56c] base stat (panel Speed/dmg = stat*0.65)
    ("s7 ", 2178, 4, "f"),   # -> [0x574] SpeedDist
    ("s8 ", 2574, 4, "f"),   # -> [0x588] timer
    ("s9 ", 2970, 4, "f"),   # -> [0x584] DETECT range
    ("s10", 3366, 4, "f"),   # -> [0x570] recovery time
    ("s11", 3762, 4, "f"),   # -> [0x578] AttackSpeedDist
    ("s12", 4158, 4, "f"),   # -> [0x58c] timer
    ("s13", 4554, 4, "f"),   # row+0x44 -> watcher cone GRADOS
    ("s14", 4950, 2, "u"),   # row+0x48 (ShouldHit bracket selector)
    ("s15", 5148, 4, "f"),   # -> [0x7e0] FSM cycle delay (attack-speed knob v1.4)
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

blobs = {}
for tag, path in COPIES:
    d = open(path, "rb").read()
    assert len(d) == 160 * 8316 + 160 * 363, f"tamaño inesperado en {path}: {len(d)}"
    blobs[tag] = d
    print(f"[copia] {tag:14s} {len(d)} B  MD5 {hashlib.md5(d).hexdigest()}")

root = blobs["raiz"]

def read_series(data, slot, idx):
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
    return f"{v:g}" if isinstance(v, float) else str(v)

def dump_slot(slot, label):
    lines = [f"# creatures.dat bloque {slot} = {label}", ""]
    for i, (name, off, w, typ) in enumerate(SERIES):
        vals = read_series(root, slot, i)
        uniq = []
        for v in vals:
            if v not in uniq:
                uniq.append(v)
        desc = "" if len(uniq) > 1 else "  (CONSTANTE)"
        lines.append(f"{name} @{off:4d} w{w} {typ}{desc}: " + " ".join(fmt(v) for v in vals))
    lines.append("")
    sec = root[1330560 + slot * 363: 1330560 + slot * 363 + 363]
    nz = sum(1 for b in sec if b != 0)
    lines.append(f"registro secundario 363B @1330560+{slot}*363: {nz}/363 bytes no-cero")
    if nz:
        lines.append("  hex: " + sec.hex())
    lines.append("")
    fn = f"{OUT}/berserker_series_{slot}.txt"
    open(fn, "w").write("\n".join(lines))
    return lines

LAB = {106: "BerserkerWolf (NpcBerserkerWolf.ecl, item lineal 111)",
       137: "GoldenWolf (referencia)",
       138: "WhiteWolf (referencia)"}
for slot, lab in LAB.items():
    dump_slot(slot, lab)
    print(f"[dump] work/s68/berserker_series_{slot}.txt")

print("\n===== BERSERKER (106) nv1/nv2/nv50/nv99 + comparativa lobos =====")
hdr = f"{'serie':6s} {'106 nv1':>9s} {'106 nv2':>9s} {'106 nv50':>9s} {'106 nv99':>9s} | {'137 nv1':>9s} {'138 nv1':>9s}"
print(hdr)
for i, (name, off, w, typ) in enumerate(SERIES):
    b = read_series(root, 106, i)
    g = read_series(root, 137, i)
    w_ = read_series(root, 138, i)
    print(f"{name:6s} {fmt(b[0]):>9s} {fmt(b[1]):>9s} {fmt(b[49]):>9s} {fmt(b[98]):>9s} | {fmt(g[0]):>9s} {fmt(w_[0]):>9s}")

print("\n===== ¿DÓNDE DIFIEREN LAS COPIAS? (raíz vs DataSetup) =====")
ds = blobs["DataSetup"]
diffs = [i for i in range(len(root)) if root[i] != ds[i]]
if diffs:
    # agrupar por bloque primario/secundario
    blocks = {}
    for i in diffs:
        if i < 1330560:
            blk = i // 8316
            region = f"primario bloque {blk}"
        else:
            blk = (i - 1330560) // 363
            region = f"secundario slot {blk}"
        blocks[region] = blocks.get(region, 0) + 1
    for region, n in sorted(blocks.items()):
        print(f"  {region}: {n} bytes difieren")
    # ¿las otras 3 son idénticas entre sí?
    same3 = blobs["DataSetup"] == blobs["datos-rakion"] == blobs["client-data"]
    print(f"  DataSetUp == datos-rakion == client-data: {same3}")
    # detalle: ¿la diferencia del bloque 156 es s4=3000/s16/stats del angel?
    print("  detalle bloque 156 (angel) raíz vs DataSetup, serie nv1:")
    for i, (name, off, w, typ) in enumerate(SERIES):
        a = read_series(root, 156, i)
        b = read_series(ds, 156, i)
        if a != b:
            nd = sum(1 for x, y in zip(a, b) if x != y)
            print(f"    {name.strip()}: raíz nv1={fmt(a[0])} nv99={fmt(a[98])} vs DS nv1={fmt(b[0])} nv99={fmt(b[98])} ({nd}/99 difieren)")
    # bloque 106 en las 4 copias
    print("  bloque 106 (berserker) igual en raíz y DataSetup:",
          root[106*8316:(106+1)*8316] == ds[106*8316:(106+1)*8316])
else:
    print("  IDÉNTICAS byte a byte")

print("\n===== VERIFICACIÓN DE LOS VALORES CITADOS POR EL USUARIO (bloque 106) =====")
checks = []
for i, (name, off, w, typ) in enumerate(SERIES):
    vals = read_series(root, 106, i)
    for target, desc in [(220, "energía"), (45, "ataque"), (2.0, "ranged atk speed"),
                          (4.0, "speed distance"), (2.5, "recovery"), (1.2, "attack speed?")]:
        if vals[0] == target:
            checks.append(f"  {name.strip()} nv1 == {target} ({desc})  [serie completa: nv1={fmt(vals[0])} nv50={fmt(vals[49])} nv99={fmt(vals[98])}]")
print("\n".join(checks) if checks else "  NINGUNA serie nv1 coincide exactamente con los valores citados — revisar dump completo")
