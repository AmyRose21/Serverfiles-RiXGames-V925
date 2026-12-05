#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_diablo_raw.py — Verificaciones raw de las series dudosas (S65).
1) s2: ¿pares (STR, STR+2) por nivel o u16 planos +2/nv?
2) s0/s21: decodificar como enteros (raw hex).
3) git history de creatures.dat: ¿qué bytes cambiaron en bloques 147-150 y cuándo?
"""
import struct, subprocess, sys

DAT = "/home/z/my-project/repo/creatures.dat"
data = open(DAT, "rb").read()

def ser(slot, off, w):
    base = slot * 8316 + off
    return [data[base + i * w: base + i * w + w] for i in range(99)]

print("=== 1) s2 (STR) estructura: primeros 12 u16 de angel(103) y diablo(147) ===")
for slot, lab in ((103, "angel"), (147, "diablo"), (52, "slot52")):
    raw = ser(slot, 792, 2)
    vals = [struct.unpack("<H", r)[0] for r in raw]
    print(f"{lab:8s}: {vals[:12]} ... nv50={vals[49]} nv99={vals[98]}")

print("\n=== 2) s0 y s21 raw (hex primeros 4 niveles + u32 nv1/nv50/nv99) ===")
for slot, lab in ((103, "angel"), (147, "diablo"), (148, "black"), (0, "nak0"), (52, "slot52")):
    for off, name in ((0, "s0"), (6930, "s21")):
        raw = ser(slot, off, 4)
        hexs = " ".join(r.hex() for r in raw[:4])
        u32 = [struct.unpack("<I", r)[0] for r in raw]
        print(f"{lab:8s} {name}: hex[nv1..4]={hexs}  u32 nv1={u32[0]} nv50={u32[49]} nv99={u32[98]}")

print("\n=== 3) git log de creatures.dat ===")
repo = "/home/z/my-project/repo"
log = subprocess.run(["git", "log", "--oneline", "--follow", "--", "creatures.dat"],
                     cwd=repo, capture_output=True, text=True).stdout
print(log)
