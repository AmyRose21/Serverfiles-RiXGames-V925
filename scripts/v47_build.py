#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v47_build.py — S77: v47 = v46 con BETA_CLOCK de 2.0 -> 1.10 (test 2 del usuario).

CONTEXTO: el usuario probo v46-beta (BETA=2.0) y el ataque termino EXACTAMENTE
a la mitad del anim — confirmacion in-game de que el estado obedece al clock
al milimetro (no espera al anim). Su pedido: volver al tiempo de antes (clock
= anim, v45) pero "un poquitin antes" para que nunca haya ventana muerta
(estado vivo con anim ya acabado). 

v47: BETA_CLOCK = 1.10f => clock = len/(1.35 x 1.10) = 90.9% del anim x1.35
(margen ~9% = ~3 frames a 30fps). Todo lo demas = byte-identico a v46.

El UNICO cambio v46 -> v47: el dword BETA @ file 0x6EF450 (2.0 -> 1.10).
"""
import struct, hashlib, sys

SRC = "/home/z/my-project/work/s76/entitiesmp_v46.dll"
OUT = "/home/z/my-project/work/s77"
V46_MD5 = "24f591da46a078e756bf39bf862e600a"
BETA_FILE = 0x6EF450
NEW_BETA = 1.10          # el margen "poquitin antes"

def build(dst):
    base = open(SRC, "rb").read()
    assert hashlib.md5(base).hexdigest() == V46_MD5, "base != v46"
    data = bytearray(base)
    old = struct.unpack_from("<f", data, BETA_FILE)[0]
    assert abs(old - 2.0) < 1e-6, f"BETA viejo inesperado: {old}"
    data[BETA_FILE:BETA_FILE + 4] = struct.pack("<f", NEW_BETA)

    open(dst, "wb").write(bytes(data))
    m = hashlib.md5(bytes(data)).hexdigest()
    print(f"[OK] v47 MD5 {m} ({len(data)} bytes — mismo tamanio)")
    print(f"  BETA_CLOCK @ 0x{BETA_FILE:X}: {old} -> {struct.unpack_from('<f', data, BETA_FILE)[0]}")
    print(f"  bytes: {struct.pack('<f', NEW_BETA).hex(' ')}")
    print(f"  clock = 100/{1.10:.2f} = {100/1.10:.1f}% del anim x1.35 (margen {(1-1/1.10)*100:.1f}%)")

    # auditoria: diff v46 -> v47 == SOLO el dword BETA
    regs = [i for i in range(len(base)) if data[i] != base[i]]
    ok = all(BETA_FILE <= i < BETA_FILE + 4 for i in regs)
    print(f"[AUDIT] bytes cambiados: {len(regs)} @ {[hex(i) for i in regs[:8]]} "
          f"=> {'OK (solo el dword BETA)' if ok else 'FAIL'}")
    assert ok
    # tabla de tuneo (hex exacto para el LEEME)
    print("\n[tabla BETA float LE]")
    for v in (1.00, 1.05, 1.10, 1.25, 1.50, 2.00):
        b = struct.pack("<f", v)
        print(f"  BETA={v:.2f} -> {b.hex(' ')} | clock = {100/v:.1f}% del anim x1.35 "
              f"(margen {100-100/v:.1f}%)")
    return bytes(data)

if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    build(f"{OUT}/entitiesmp_v47.dll")
