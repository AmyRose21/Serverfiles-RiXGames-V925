#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S60 fix_v33_creatures — los BUFFS del Grand Paladin Angel (bloque 156 de
creatures.dat).  EJECUTAR SOBRE LAS COPIAS DE DATOS DEL SERVIDOR cuando el
usuario las suba.  Auto-detecta el layout, VERIFICA el linaje vivo (v12)
antes de tocar un byte, y aborta con diagnostico si algo no cuadra.

PEDIDO DEL USUARIO (v33):
  energia          1050 -> 3000        (serie s4, u16)  [escala la curva x3000/1050]
  daño             +65%                (serie s16 float x1.65)
  recovery time    = 1.5               (serie s10 flat 1.5 los 99 niveles)
  vision range     +40%                (serie s9 x1.4)
  speed dist base  +100%               (serie s7 x2)
  atack speed dist +100%               (serie s11 x2)
  velocidad de movimiento SIN CAMBIOS (s6 panel y s20 real INTACTAS)

LAYOUT (S30, decodificado del loader 0x3a9482..0x3a9974):
  bloque por slot = 8316 B = 25 series x 99 niveles, SERIE-MAJOR, ancho mixto:
  4B-float: s0 s1 s5 s6 s7 s8 s9 s10 s11 s12 s13 s15 s16 s20 s21 s23 s24
  2B-u16  : s2 s3 s4 s14 s17 s18 s19 s22
  offsets de serie dentro del bloque (acumulados por ancho x 99):
  s0@0 s1@396 s2@792 s3@990 s4@1188 s5@1386 s6@1782 s7@2178 s8@2574
  s9@2970 s10@3366 s11@3762 s12@4158 s13@4554 s14@4950 s15@5148 s16@5544
  s17@5940 s18@6138 s19@6336 s20@6534 s21@6930 s22@7326 s23@7524 s24@7920
  (fin @8316).  s4=s2@792+2*99... — todo verificado contra la suma exacta.

AUTO-DETECCION DEL HEADER H del archivo: buscamos la firma de s6 de la v12
(curva 3.5/8.4/13.2 nv1/50/99, IDENTICA en bloques 103 y 156); con los dos
hits resolvemos H = hit103 - 103*8316 - 1782 y CONFIRMAMOS con s4 (bloque
156 nv1/nv50/nv99 = 1050/3108/5166 y bloque 103 = 250/740/1230 retail) y
s10 nv1 = 1.0f.  Si algo no cuadra: NO SE ESCRIBE NADA.
"""
import hashlib, struct, sys

SLOT = 156
BLOCK = 8316
N = 99

WIDTH4 = [0,1,5,6,7,8,9,10,11,12,13,15,16,20,21,23,24]      # float32
WIDTH2 = [2,3,4,14,17,18,19,22]                            # u16
SERIES_OFF = {}
pos = 0
for s in range(25):
    SERIES_OFF[s] = pos
    pos += N * (4 if s in WIDTH4 else 2)
assert pos == BLOCK, pos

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
            b = struct.pack("<f", F(v))
            buf[off + 4*i:off + 4*i + 4] = b
        else:
            buf[off + 2*i:off + 2*i + 2] = struct.pack("<H", int(round(v)))

def process(path):
    print(f"\n===== {path} =====")
    data = open(path, "rb").read()
    print(f"MD5 actual: {hashlib.md5(data).hexdigest()}  ({len(data)} B)")

    # --- 1) firma s6 de la v12: 3.5 / 8.4 / 13.2 en nv1/50/99 ---
    sig = struct.pack("<fff", F(3.5), F(8.4), F(13.2))
    hits = []
    for i in range(0, len(data) - 12):
        if data[i:i+4] == sig[:4] and data[i+49*4:i+49*4+4] == sig[4:8] \
           and data[i+98*4:i+98*4+4] == sig[8:12]:
            hits.append(i)
    print(f"firmas s6 v12 encontradas: {[hex(h) for h in hits]}")
    if len(hits) < 2:
        print("[ABORT] no encuentro las dos firmas (103 y 156). "
              "Sube el creatures.dat del DataSetup RAIZ (el estado vivo).")
        return None
    # resolver H con la pareja 103/156 (distancia = 53 bloques)
    H = None
    for a in hits:
        for b in hits:
            if b - a == (156 - 103) * BLOCK:
                H = a - 103 * BLOCK - SERIES_OFF[6]
                s6_156 = b
    if H is None:
        print("[ABORT] ninguna pareja de firmas dista 53 bloques — layout distinto.")
        return None
    print(f"header H resuelto: {H} ({H:#x})  (firma 156 @ {s6_156:#x})")
    if not (0 <= H <= 4096):
        print("[ABORT] header absurdo")
        return None

    # --- 2) compuertas del linaje vivo (v12) ---
    g = lambda s, i: read_series(data, H, SLOT, s)[i]
    s4 = read_series(data, H, SLOT, 4); s6 = read_series(data, H, SLOT, 6)
    s7 = read_series(data, H, SLOT, 7); s9 = read_series(data, H, SLOT, 9)
    s10 = read_series(data, H, SLOT, 10); s11 = read_series(data, H, SLOT, 11)
    s16 = read_series(data, H, SLOT, 16); s20 = read_series(data, H, SLOT, 20)
    s4_103 = read_series(data, H, 103, 4)
    gates = [
        ("s4 HP   nv1/nv50/nv99 = 1050/3108/5166", (s4[0], s4[49], s4[98]) == (1050, 3108, 5166)),
        ("s4 del 103 retail = 250/740/1230",        (s4_103[0], s4_103[49], s4_103[98]) == (250, 740, 1230)),
        ("s6 speed nv1 = 3.5 (v12)",                s6[0] == F(3.5)),
        ("s7 nv1 = 432",                            s7[0] == F(432.0)),
        ("s9 vision nv1 = 216",                      s9[0] == F(216.0)),
        ("s10 recovery nv1 = 1.0 (curva king v10)",  s10[0] == F(1.0)),
        ("s11 nv1 = 504",                            s11[0] == F(504.0)),
        ("s16 mult daño nv1 = 3.0 (v9)",            s16[0] == F(3.0)),
        ("s20 movspeed real = 100",                 s20[0] == F(100.0)),
    ]
    allok = True
    for name, ok in gates:
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")
        allok &= ok
    if not allok:
        print("[ABORT] el archivo no es el linaje vivo v12 — NO TOCO NADA.")
        print("        valores actuales:", {k: v[0] for k, v in
              (("s4", s4), ("s6", s6), ("s7", s7), ("s9", s9), ("s10", s10),
               ("s11", s11), ("s16", s16), ("s20", s20))})
        return None

    # --- 3) los cambios v33 (SOLO bloque 156) ---
    buf = bytearray(data)
    write_series(buf, H, SLOT, 4,  [v * (3000.0 / 1050.0) for v in s4])   # energia -> 3000 nv1
    write_series(buf, H, SLOT, 16, [v * 1.65 for v in s16])               # daño +65%
    write_series(buf, H, SLOT, 10, [1.5] * N)                             # recovery 1.5
    write_series(buf, H, SLOT, 9,  [v * 1.4 for v in s9])                  # visión +40%
    write_series(buf, H, SLOT, 7,  [v * 2.0 for v in s7])                  # speed dist x2
    write_series(buf, H, SLOT, 11, [v * 2.0 for v in s11])                 # atk speed dist x2

    # --- 4) verificación post-escritura (réplica del loader) ---
    chk = [
        ("s4 nv1 == 3000",        read_series(buf, H, SLOT, 4)[0] == 3000),
        ("s16 nv1 == 4.95",       read_series(buf, H, SLOT, 16)[0] == F(4.95)),
        ("s10 nv1..nv99 == 1.5",  all(v == F(1.5) for v in read_series(buf, H, SLOT, 10))),
        ("s9 nv1 == 302.4",       read_series(buf, H, SLOT, 9)[0] == F(302.4)),
        ("s7 nv1 == 864",         read_series(buf, H, SLOT, 7)[0] == F(864.0)),
        ("s11 nv1 == 1008",       read_series(buf, H, SLOT, 11)[0] == F(1008.0)),
        ("s4 nv99 == 14760 (<65535)", read_series(buf, H, SLOT, 4)[98] == 14760),
        ("s6 SIN CAMBIOS",        read_series(buf, H, SLOT, 6) == s6),
        ("s20 SIN CAMBIOS",       read_series(buf, H, SLOT, 20) == s20),
        ("bloque 103 SIN CAMBIOS", bytes(buf[H+103*BLOCK:H+104*BLOCK]) == data[H+103*BLOCK:H+104*BLOCK]),
        ("solo cambia el bloque 156",
         sum(1 for a, b in zip(data, buf) if a != b) ==
         sum(1 for a, b in zip(data[H+156*BLOCK:H+157*BLOCK], buf[H+156*BLOCK:H+157*BLOCK]) if a != b)),
    ]
    okall = all(v for _, v in chk)
    for name, ok in chk:
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")
    if not okall:
        print("[ABORT] la verificación post-escritura falló — NO SE ENTREGA EL ARCHIVO")
        return None

    out = path + ".v33"
    open(out, "wb").write(buf)
    print(f"[LISTO] {out}\n  MD5 v33: {hashlib.md5(bytes(buf)).hexdigest()}")
    print("  resumen nv1: HP 1050->3000 | daño mult 3.0->4.95 (+65%) | recovery ->1.5 | "
          "visión 216->302.4 (+40%) | SpeedDist 432->864 (x2) | AtkSpeedDist 504->1008 (x2)")
    print("  INTACTOS: s6 speed panel (3.5) | s20 movspeed real (100) | bloque 103 | resto del archivo")
    return out

if __name__ == "__main__":
    paths = sys.argv[1:]
    if not paths:
        print("uso: fix_v33_creatures.py <creatures.dat> [copias...]")
        print("     (pásale TODAS las copias: DataSetup raíz, client-data, datos de rakion)")
        sys.exit(2)
    outs = [p for p in (process(x) for x in paths) if p]
    if len(outs) != len(paths):
        sys.exit(1)
    md5s = {hashlib.md5(open(o, 'rb').read()).hexdigest() for o in outs}
    print(f"\nCOPIAS: {len(outs)} escritas, MD5s idénticos: {'SÍ' if len(md5s)==1 else 'NO — REVISAR'}")
