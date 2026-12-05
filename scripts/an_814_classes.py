#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_814_classes.py — S70: identificar las clases dueñas de los setters
[0x814] (0x35175bb0, 0x350d3880, 0x350d38e0?) y del helper sumatorio
0x3514bfd0; resolver IAT 0x354be5c0; y enumerar callers de ChangeAnimation
(0x3516ac00 y 0x3516ac70).
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

# mapa export RVA -> nombre (para identificar funciones)
exp_by_rva = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exp_by_rva[exp.address] = exp.name.decode()

# IAT completa
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            iat[imp.address] = imp.name.decode()

print("IAT 0x354be5c0 =", iat.get(0x354be5c0, "???"))
print("IAT 0x354be0a0 =", iat.get(0x354be0a0, "???"))
print("IAT 0x354be044 =", iat.get(0x354be044, "???"))

# localizar export mas cercano por debajo de un RVA dado
def nearest_export(rva):
    best = None
    for r, n in exp_by_rva.items():
        if r <= rva and (best is None or r > best[0]):
            best = (r, n)
    return best

print("\n=== funcion contenedora (export mas cercano por debajo) ===")
for rva, label in ((0x175bb0, "setter NPC-region 0x35175bb0"),
                   (0xd3880, "setter 0x350d3880"),
                   (0xd3940, "setter 0x350d3940-area"),
                   (0xcedc0, "setter 0x350cedc0"),
                   (0x14bfd0, "helper sumatorio 0x3514bfd0"),
                   (0x16ac00, "ChangeAnimation A"),
                   (0x16ac70, "ChangeAnimation B"),
                   (0x172190, "lector FSM 0x35172190")):
    r, n = nearest_export(rva)
    print(f"  {label}: export mas cercano RVA 0x{r:x} = {n}")

# callers de ChangeAnimation A y B (call rel32 = e8 xx xx xx xx)
TEXT = None
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".text":
        TEXT = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
trva, toff, tsize = TEXT
text = data[toff:toff+tsize]

for target, label in ((0x16ac00, "ChangeAnimation A (ret 8)"), (0x16ac70, "ChangeAnimation B (ret 0xc)")):
    callers = []
    for m in re.finditer(b"\xe8", text):
        o = m.start()
        if o + 5 > len(text):
            continue
        rel = struct.unpack("<i", text[o+1:o+5])[0]
        if trva + o + 5 + rel == target:
            callers.append(base + trva + o)
    # clasificar por export mas cercano
    print(f"\n=== callers de {label}: {len(callers)} ===")
    for c in callers:
        r = c - base
        rr, n = nearest_export(rr if False else r)
        print(f"  0x{c:08x} (en {n} + 0x{r-rr:x})")
