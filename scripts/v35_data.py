#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v35 data — Grand Paladin Angel: REACCIÓN (recovery) 1.5 -> 0.5 en creatures.dat.

Pedido del usuario (S63): "su reacción debe pasar de 1.5 a 0.5".
El único valor 1.5 del bloque 156 (serie/slot v33) es s10 (recovery time),
fijado flat 1.5 en v33. El Diablo retail tiene s10 = 5.0 (curva nv1..99).
Cambio: s10 del bloque 156 -> 0.5 flat en los 99 niveles. NADA MÁS.

Layout (S30, ya decodificado y verificado): bloque 8316 B = 25 series x 99
niveles, H=0 en el linaje vivo actual (verificado en S63 con firma s6 v12).
"""
import hashlib, struct, sys

SLOT = 156
BLOCK = 8316
N = 99
WIDTH4 = [0,1,5,6,7,8,9,10,11,12,13,15,16,20,21,23,24]
WIDTH2 = [2,3,4,14,17,18,19,22]
SERIES_OFF = {}
pos = 0
for s in range(25):
    SERIES_OFF[s] = pos
    pos += N * (4 if s in WIDTH4 else 2)
assert pos == BLOCK

F = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]

def read_series(buf, H, slot, s):
    off = H + slot * BLOCK + SERIES_OFF[s]
    if s in WIDTH4:
        return [struct.unpack("<f", buf[off + 4*i:off + 4*i + 4])[0] for i in range(N)]
    return [struct.unpack("<H", buf[off + 2*i:off + 2*i + 2])[0] for i in range(N)]

def write_series(buf, H, slot, s, vals):
    off = H + slot * BLOCK + SERIES_OFF[s]
    for i, v in enumerate(vals):
        if s in WIDTH4:
            buf[off + 4*i:off + 4*i + 4] = struct.pack("<f", F(v))
        else:
            buf[off + 2*i:off + 2*i + 2] = struct.pack("<H", int(round(v)))

def process(path):
    print(f"\n===== {path} =====")
    data = open(path, "rb").read()
    print(f"MD5 actual: {hashlib.md5(data).hexdigest()}  ({len(data)} B)")
    H = 0  # verificado S63: el linaje vivo actual tiene header 0

    s10 = read_series(data, H, SLOT, 10)
    s4 = read_series(data, H, SLOT, 4)
    s16 = read_series(data, H, SLOT, 16)
    # compuertas del linaje vivo v33/v34 (ya aplicados en v33-COMPLETA)
    gates = [
        ("s10 recovery actual == 1.5 flat (v33)", all(v == F(1.5) for v in s10)),
        ("s4 energia nv1 == 3000 (v33)", s4[0] == 3000),
        ("s16 mult daño nv1 == 4.95 (v33)", s16[0] == F(4.95)),
    ]
    allok = all(ok for _, ok in gates)
    for name, ok in gates:
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")
    if not allok:
        print("[ABORT] el archivo no es el linaje vivo v33 — NO TOCO NADA.")
        print("        valores actuales: s10 nv1=%r s4 nv1=%r s16 nv1=%r" % (s10[0], s4[0], s16[0]))
        return None

    buf = bytearray(data)
    write_series(buf, H, SLOT, 10, [0.5] * N)   # reacción 1.5 -> 0.5

    chk = [
        ("s10 nv1..nv99 == 0.5", all(v == F(0.5) for v in read_series(buf, H, SLOT, 10))),
        ("s4 SIN cambios", read_series(buf, H, SLOT, 4) == s4),
        ("s16 SIN cambios", read_series(buf, H, SLOT, 16) == s16),
        ("solo cambia s10 del bloque 156",
         sum(1 for a, b in zip(data, buf) if a != b) ==
         sum(1 for a, b in zip(data[H+156*BLOCK:H+157*BLOCK], buf[H+156*BLOCK:H+157*BLOCK]) if a != b)),
    ]
    okall = all(v for _, v in chk)
    for name, ok in chk:
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")
    if not okall:
        print("[ABORT] verificación post-escritura falló — NO SE ENTREGA")
        return None

    open(path, "wb").write(buf)
    print(f"[LISTO] {path} reescrito in-situ (copias de trabajo)")
    print(f"  MD5 nuevo: {hashlib.md5(bytes(buf)).hexdigest()}")
    print("  resumen: reacción (recovery) 1.5 -> 0.5 | TODO lo demás intacto")
    return path

if __name__ == "__main__":
    paths = sys.argv[1:]
    outs = [p for p in (process(x) for x in paths) if p]
    if len(outs) != len(paths):
        sys.exit(1)
    md5s = {hashlib.md5(open(o,'rb').read()).hexdigest() for o in outs}
    print(f"\nCOPIAS: {len(outs)} escritas, MD5s idénticos: {'SÍ' if len(md5s)==1 else 'NO — REVISAR'}")
