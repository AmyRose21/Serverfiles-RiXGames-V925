#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_inquiry.py — S74: indagar la pausa post-ataque del Grand Paladin Angel.
1) Dump de TODAS las series del bloque 156 (boss) en creatures.dat v39 (actual)
   y v38, con foco en las de timing: s8 (Attack Speed), s12 (Attack Spd d.),
   s10 (Speed dist), s15 (Recovery Time).
2) Localizar en el DLL v42 la FSM de la familia angel alrededor de los 2 sites
   de ataque (0x351585A7 / 0x351586F4): que funcion los contiene, que timer
   gobierna la salida del estado de ataque.
"""
import struct

V39 = "/home/z/my-project/rakion/work/s69/creatures_v39.dat"
V38 = "/home/z/my-project/rakion/work/s68/zipout/creatures.dat"
SLOT = 156
BLK = SLOT * 8316

# mapa de offsets (serie-major, 99 valores c/u) — DICCIONARIO-HEX
SERIES = {
    "s0": 0, "s1": 396, "s2": 792, "s3": 990, "s4": 1188, "s5": 1386,
    "s6": 1782, "s7": 2178, "s8": 2574, "s9": 2970, "s10": 3366,
    "s11": 3762, "s12": 4158, "s13": 4554, "s14": 4950, "s15": 5148,
    "s16": 5544, "s17": 5940, "s18": 6138, "s19": 6336, "s20": 6534,
    "s21": 6930, "s22": 7326, "s23": 7524, "s24": 7920,
}
U16 = {"s2", "s3", "s4", "s14", "s17", "s18", "s19", "s22"}
FOCUS = ("s8", "s10", "s11", "s12", "s15")

for label, path in (("v39 (ACTUAL)", V39), ("v38", V38)):
    dat = open(path, "rb").read()
    print(f"===== {label} — bloque 156 (Grand Paladin Angel) =====")
    for i, (name, off) in enumerate(SERIES.items()):
        end = list(SERIES.values())[i + 1] if i + 1 < len(SERIES) else 8316
        width = end - off
        raw = dat[BLK + off: BLK + end]
        if width == 198:
            vals = [float(v) for v in struct.unpack("<99H", raw)]
        else:
            vals = list(struct.unpack("<99f", raw))
        u = sorted(set(round(v, 4) for v in vals))
        mark = "  <== FOCO" if name in FOCUS else ""
        us = u if len(u) <= 6 else f"{len(u)} valores"
        print(f"  {name:4s} nv1={vals[0]:<10.6g} nv50={vals[49]:<10.6g} "
              f"nv99={vals[98]:<10.6g} unicos={us}{mark}")
    print()

# diff rapido v38 vs v39 del bloque 156
d39 = open(V39, "rb").read()
d38 = open(V38, "rb").read()
b39 = d39[BLK:BLK + 8316]
b38 = d38[BLK:BLK + 8316]
print("bloque 156: v39 == v38 ?", "SI" if b39 == b38 else "NO (diff!)")
