#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_npc_anim.py — S70: lado NPC.
(a) exports de engine.dll con 'anim' o 'speed' (buscar SetAnimSpeed).
(b) desensamblar entitiesmp ChangeAnimation RVA 0x16AC00 — firma y llamadas.
(c) buscar en engine.dll el/los funciones de velocidad de animacion y sus
    llamadas desde entitiesmp (IAT).
"""
import pefile, struct, re
from capstone import *

ENG = "/home/z/my-project/rakion/repo/engine.dll"
ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"

pe_eng = pefile.PE(ENG)
print("=== (a) engine.dll exports anim/speed/animset ===")
exp_hits = {}
if hasattr(pe_eng, "DIRECTORY_ENTRY_EXPORT"):
    for exp in pe_eng.DIRECTORY_ENTRY_EXPORT.symbols:
        if not exp.name:
            continue
        n = exp.name.decode()
        if re.search(r"anim", n, re.I) and re.search(r"speed|time|frame", n, re.I):
            print(f"  {n}  RVA 0x{exp.address:x}")
            exp_hits[n] = exp.address
if not exp_hits:
    print("  (sin exports que combinen anim+speed/time/frame)")

# todos los anim*
anim_exports = {}
for exp in pe_eng.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name and re.search(r"anim", exp.name.decode(), re.I):
        anim_exports[exp.name.decode()] = exp.address
print(f"\nexports con 'anim' (total {len(anim_exports)}):")
for n, a in sorted(anim_exports.items(), key=lambda kv: kv[1]):
    print(f"  0x{a:06x}  {n}")
