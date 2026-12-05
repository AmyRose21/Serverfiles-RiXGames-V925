#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v38_build.py — S68: BUFF BERSERKER WOLF + IMPARABLE DIABLO (patron v37).

Entrada:
  repo/entitiesmp.dll  (v37, d87e9d97a4237b16cfafcaa3c1f8c1b0 — verificado in-game)
  repo/creatures.dat   (raiz, be1d0bd9d9a2ddd1faf049d69481a0cb — linaje angel v33/v35)

DLL v38 (1 dword, patron v37 exacto):
  - vtable runtime CNpcBerserkerWolf = 0x354e6b2c (RVA 0x4e6b2c, instalada por
    su New 0x3517c560 y su ctor in-place 0x3517c6d0, EXCLUSIVA del berserker).
  - slot[68] @RVA 0x4e6c3c: 0x35176b10 (RD compartido, 5 rutas de dolor)
    -> 0x351a31d0 (CNpcDiablo::ReceiveDamage retail = imparable nativo).
  - .reloc del dword YA EXISTE (type 3, verificado) => ASLR-safe, 0 entries nuevas.
  - GoldenWolf (0x354f1c74+0x110), WhiteWolf (0x3550864c+0x110),
    BerserkerWolfBase (0x354e68b4+0x110) quedan 100% retail.

CREATURES.DAT v38 (bloque 106, series calibradas con el panel Dragon wiki):
  Label del panel -> serie:
    Attack=s2 | Energy=s4 | Attack Speed=s8 | Vision=s9 | Speed(distance)=s10
    Attack Speed(d.)=s12 | Recovery Time=s15
  Buff pedido por el usuario:
    s4  Energy          220->385 nv1  (shift +165 TODA la serie, nv99 1298->1463)
    s2  Attack           45->65  nv1  (shift +20 TODA la serie, nv99 241->261)
    s8  Attack Speed     -> 1.2 nv1 escalando a 0.5 nv99 (lineal; retail 2.0->0.5)
    s12 Attack Speed(d.) 2.0->1.5 nv1 escalando a 0.5 nv99 (lineal, delta retail -1.0)
    s10 Speed(distance)  4.0->3.0 nv1 (shift -1.0 TODA la serie, nv99 13.8->12.8)
    s15 Recovery Time    2.5->1.9 flat (constante, como el retail)
  El resto de series del bloque 106 NO SE TOCA (s0 NaN, s16=0, s20=90, ...).
"""
import struct, hashlib, os
import pefile

REPO = "/home/z/my-project/rakion/repo"
OUT = "/home/z/my-project/rakion/work/s68"
os.makedirs(OUT, exist_ok=True)

_pe = pefile.PE(f"{REPO}/entitiesmp.dll", fast_load=True)
def rva2off(rva):
    for s in _pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(f"RVA sin seccion: {rva:x}")

# ---------------- DLL ----------------
SRC = f"{REPO}/entitiesmp.dll"
DST = f"{OUT}/entitiesmp_v38.dll"
data = bytearray(open(SRC, "rb").read())
assert hashlib.md5(data).hexdigest() == "d87e9d97a4237b16cfafcaa3c1f8c1b0", "base DLL != v37"

SLOT68_RVA = 0x4e6c3c
off = rva2off(SLOT68_RVA)
cur = struct.unpack("<I", data[off:off+4])[0]
assert cur == 0x35176b10, f"slot[68] berserker inesperado: 0x{cur:08x}"
data[off:off+4] = struct.pack("<I", 0x351a31d0)
open(DST, "wb").write(data)
md5_dll = hashlib.md5(data).hexdigest()
print(f"[DLL] v38 escrito: {DST}")
print(f"      dword @RVA 0x{SLOT68_RVA:x}: 0x{cur:08x} -> 0x351a31d0")
print(f"      MD5 {md5_dll}")

# ---------------- CREATURES.DAT ----------------
SRC_DAT = f"{REPO}/creatures.dat"
DST_DAT = f"{OUT}/creatures_v38.dat"
dat = bytearray(open(SRC_DAT, "rb").read())
assert hashlib.md5(dat).hexdigest() == "be1d0bd9d9a2ddd1faf049d69481a0cb", "base creatures.dat != linaje esperado"
assert len(dat) == 160 * 8316 + 160 * 363

SLOT = 106
BLK = SLOT * 8316

# (nombre, offset-in-block, ancho, tipo)
S = {"s2":  (792, 2, "u"),  "s4":  (1188, 2, "u"),  "s8":  (2574, 4, "f"),
     "s10": (3366, 4, "f"), "s12": (4158, 4, "f"), "s15": (5148, 4, "f")}

def read_serie(name):
    off, w, t = S[name]
    vals = []
    for lv in range(99):
        raw = dat[BLK+off+lv*w: BLK+off+lv*w+w]
        vals.append(struct.unpack("<f" if t == "f" else "<H", raw)[0])
    return vals

def write_serie(name, vals):
    off, w, t = S[name]
    for lv in range(99):
        if t == "f":
            raw = struct.pack("<f", vals[lv])
        else:
            raw = struct.pack("<H", int(round(vals[lv])))
        dat[BLK+off+lv*w: BLK+off+lv*w+w] = raw

# gates ANTES de escribir (lecciones S63: verificar stats del angel intactos ANTES)
gates = {"s4_angel": (156, 1188, 2, 3000), "s10_angel": (156, 3366, 4, 0.5),
         "s16_angel": (156, 5544, 4, 4.95)}
for g, (slot, off, w, exp) in gates.items():
    raw = dat[slot*8316+off: slot*8316+off+w]
    v = struct.unpack("<f" if w == 4 else "<H", raw)[0]
    if w == 4:
        assert abs(v - exp) < 1e-4, f"gate {g}: {v} != {exp} (bloque angel corrupto?)"
    else:
        assert v == exp, f"gate {g}: {v} != {exp} (bloque angel corrupto?)"
print("[creatures] gates del angel OK (s4=3000 s10=0.5 s16=4.95)")

# series retail del berserker (dump antes)
before = {n: read_serie(n) for n in S}

# nuevos valores
new = {}
new["s4"]  = [v + 165 for v in before["s4"]]                       # 220->385 nv1
new["s2"]  = [v + 20 for v in before["s2"]]                        # 45->65 nv1
new["s8"]  = [1.2 - (1.2 - 0.5) * lv / 98.0 for lv in range(99)]   # 1.2 -> 0.5 lineal
new["s12"] = [1.5 - (1.5 - 0.5) * lv / 98.0 for lv in range(99)]  # 1.5 -> 0.5 lineal
new["s10"] = [v - 1.0 for v in before["s10"]]                      # 4.0->3.0 nv1, nv99 12.8
new["s15"] = [1.9] * 99                                            # flat

for n in S:
    write_serie(n, new[n])

open(DST_DAT, "wb").write(dat)
md5_dat = hashlib.md5(dat).hexdigest()
print(f"[creatures] v38 escrito: {DST_DAT}")
print(f"      MD5 {md5_dat}")

# tabla antes/despues
print(f"\n{'serie':5s} {'label panel':18s} {'nv1 antes':>10s} {'nv1 desp':>10s} {'nv50 desp':>10s} {'nv99 antes':>10s} {'nv99 desp':>10s}")
LBL = {"s2": "Attack", "s4": "Energy", "s8": "Attack Speed", "s10": "Speed (distance)",
       "s12": "Attack Speed (d.)", "s15": "Recovery Time"}
for n in ("s2", "s4", "s8", "s10", "s12", "s15"):
    b, a = before[n], new[n]
    print(f"{n:5s} {LBL[n]:18s} {b[0]:>10g} {a[0]:>10g} {a[49]:>10g} {b[98]:>10g} {a[98]:>10g}")
