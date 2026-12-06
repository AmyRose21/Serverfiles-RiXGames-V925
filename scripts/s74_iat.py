#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s74_iat.py — S74: resolver slots IAT usados por el handler de ataque del angel
y la cadena de timers, contra entitiesmp_v42.dll."""
import pefile

DLL = "/home/z/my-project/rakion/work/s73/entitiesmp_v42.dll"
d = open(DLL, "rb").read()
pe = pefile.PE(data=d)
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            iat[imp.address] = f"{dll}!{imp.name.decode() if imp.name else '#' + str(imp.ordinal)}"

SLOTS = [
    0x354be050,  # usado para postear eventos (0x45f0008/9, 0x5650002/3)
    0x354be264,  # AddAnimation-like en handler ataque
    0x354be268, 0x354be26c, 0x354be270,
    0x354be274,  # get time sobre local (CTimer?)
    0x354be278,  # RECIBE la duracion de anim / el recovery 3.0  <<<< CLAVE
    0x354be074,  # constructor desde string en handler ataque
    0x354be078,
    0x354be3d0,  # dentro de 0x3515f8b0
    0x354be96c,  # dentro de 0x3515f8b0 (retorna float = duracion?)
    0x354be04c,  # dentro de 0x3515f8b0 / 0x3515ef30
    0x354be2a8,  # dentro de 0x3515f8b0 (path 9/0xa)
    0x354be55c, 0x354be560,  # dentro de 0x3515ef30 (getter id anim)
    0x354be4c8,  # en handler ataque (string -> ?)
    0x354be524,  # en handler ataque (PlaySound?)
    0x354be44c,  # en Attack_02 (random?)
    0x354be9d0,  # en Attack_02
    0x354be2a4,  # en timer chain
    0x354be248,
]
for s in SLOTS:
    print(f"  [{s:#x}] = {iat.get(s, '?? (no es import / tabla runtime)')}")
