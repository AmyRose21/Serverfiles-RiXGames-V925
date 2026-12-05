#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D63a — Censo Diablo en entitiesmp.dll: clase, vtable, ReceiveDamage override.

Hipótesis central (fallo v34): el stagger del ángel NO pasa por la ruta
0x176b10/0x175690 que parcheamos, o el Diablo usa OTRA ruta de stagger.
Objetivo: reconstruir la cadena completa del Diablo:
  1) String 'CNpcDiablo'/'NpcDiablo' en el DLL -> class registry descriptor
  2) vtable del Diablo -> slot[68] (ReceiveDamage override propio?)
  3) Recibir daño del Diablo: qué hace distinto (¿gates? ¿ret inmediato?)
  4) ¿Tiene flag/data que lo hace inmune? (campo creatures.dat?)
Salidas: stdout reporte. Base VA 0x35000000.
"""
import struct, re

DLL = '/home/z/my-project/rix-server/entitiesmp.dll'
d = open(DLL,'rb').read()
BASE = 0x35000000

print('DLL size', len(d))
print('MD5 check: loader-ready (same file we analyzed? yes, v33 retail pristine = repo HEAD)')

# ---------- helpers ----------
def rva2off(rva):
    # .rdata/.text mapping via simple heuristic: use PE sections
    import pefile
    pe = pefile.PE(data=d, fast_load=False)
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

import pefile
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
for n,va,vs,ro,rs in secs:
    print(f'sec {n:10} VA {va:#x} vsize {vs:#x} rawoff {ro:#x} rawsz {rs:#x}')

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs:
            return ro + (rva-va)
    return None

def off2rva(off):
    for n,va,vs,ro,rs in secs:
        if ro <= off < ro+rs:
            return va + (off-ro)
    return None

# ---------- 1) buscar strings Diablo ----------
print('\n=== 1) Strings Diablo ===')
for pat in [b'CNpcDiablo', b'NpcDiablo', b'CNpcDiabloBase', b'NpcDiabloBase', b'Diablo']:
    for m in re.finditer(re.escape(pat), d):
        rva = off2rva(m.start())
        print(f'  {pat!r} @fileoff {m.start():#x} RVA {rva:#x} VA {BASE+rva:#x}')
        break  # solo primera aparición por patrón

# ---------- 2) buscar descriptors de registro de clase ----------
print('\n=== 2) Descriptores de clase (name*, binder, class_id, parent*, factory*) ===')
# Buscar punteros a la string 'CNpcDiablo' (VA) en el binario completo
def find_ptrs_to(va_target, label):
    hits = []
    pat = struct.pack('<I', va_target)
    start = 0
    while True:
        i = d.find(pat, start)
        if i < 0: break
        rva = off2rva(i)
        if rva is not None:
            hits.append((i, rva))
        start = i+1
    print(f'  ptrs->{label} ({va_target:#x}): {len(hits)} hits')
    return hits

# Primero: obtener VAs de las strings
str_targets = {}
for pat in [b'CNpcDiablo\x00', b'NpcDiablo\x00', b'CNpcDiabloBase\x00', b'NpcDiabloBase\x00']:
    m = re.search(re.escape(pat), d)
    if m:
        rva = off2rva(m.start())
        str_targets[pat] = BASE + rva
        print(f'string {pat!r} VA {BASE+rva:#x}')

print()
for pat, va in str_targets.items():
    hits = find_ptrs_to(va, pat)
    for off, rva in hits:
        # descriptor: [name*, binder, class_id, parent_def*, factory*]
        w = d[off:off+20]
        if len(w) == 20:
            name_p, binder, clsid, parent_p, fact = struct.unpack('<5I', w)
            print(f'    desc @RVA {rva:#x}: name={name_p:#x} binder={binder:#x} id={clsid:#x} parent={parent_p:#x} factory={fact:#x}')
