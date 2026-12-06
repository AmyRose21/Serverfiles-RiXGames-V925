#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm4.py — S74 parte 4: encontrar la tabla de estados del angel buscando
dwords que apunten a los handlers de ataque (0x35158543 / 0x35158670) y a
otros handlers cercanos; listar la tabla completa (event -> next -> fn).
"""
import pefile, struct

DLL = "/home/z/my-project/rakion/work/s73/entitiesmp_v42.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

def off2va(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return IMG + s.VirtualAddress + (off - s.PointerToRawData), s.Name.rstrip(b"\0").decode()
    return None, None

handlers = (0x35158543, 0x35158670)
refs = []
for off in range(0, len(data) - 4, 4):
    v = struct.unpack_from("<I", data, off)[0]
    if v in handlers:
        va, sec = off2va(off)
        refs.append((off, va, sec, v))
        print(f"ref a 0x{v:08X} @ file 0x{off:X} (VA 0x{va:08X}, sec {sec})")

# para cada ref, tratar de interpretar la estructura 16 bytes: (event, next, fn, tag)
print("\n=== contexto alrededor de cada ref (entradas 16B: event/next/fn/tag) ===")
for off, va, sec, v in refs:
    print(f"\n--- ref @VA 0x{va:08X} ---")
    base = off - (off % 16)  # alinear
    for a in range(base - 16 * 6, base + 16 * 8, 16):
        if a < 0 or a + 16 > len(data):
            continue
        ev, nxt, fn, tag = struct.unpack_from("<IIII", data, a)
        va2, _ = off2va(a)
        mark = "  <<<<< (contiene handler ataque)" if fn in handlers else ""
        print(f"  @VA 0x{va2:08X}: ev 0x{ev:08X} next {nxt if nxt < 0xffffffff else '-1':>10} "
              f"fn 0x{fn:08X} tag 0x{tag:08X}{mark}")
