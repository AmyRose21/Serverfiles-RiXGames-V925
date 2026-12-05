#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_wolf_vtables.py — S68: localiza la familia wolf del EntitiesMP.dll v37.
Objetivo: BerserkerWolf (slot 106) — clase, vtable, slot[68] (ReceiveDamage)
y comprobar si Golden/White Wolf comparten clase/vtable (NO deben tocarse).

Método (patrón Diablo S65):
  1. exports *_DLLClass → RVA de la ficha ECC.
  2. ficha ECC → New/factory → ctor ('mov [esi], imm32' instala vtable).
  3. vtable → slot[68] (ReceiveDamage), vt[73] Main, vt[130] InitializeVar.
"""
import pefile, struct

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase

exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[e.address] = e.name.decode(errors="replace")
exp_by_va = {ib + rva: n for rva, n in exp.items()}

print("=== EXPORTS con 'Wolf' ===")
wolf_exp = {}
for rva, n in exp.items():
    if "wolf" in n.lower():
        va = ib + rva
        print(f"  RVA 0x{rva:06x}  VA 0x{va:08x}  {n}")
        wolf_exp[n] = rva

def read(va, n):
    return pe.get_data(va - ib, n)

def cstr(va):
    d = pe.get_data(va - ib, 128)
    return d[: d.find(b"\x00")].decode("ascii", errors="replace")

def dump_dwords(rva, count=24, label=""):
    print(f"----- {label} @ RVA 0x{rva:08x} (VA 0x{ib+rva:08x}) -----")
    d = read(ib + rva, count * 4)
    for i in range(count):
        v = struct.unpack("<I", d[i*4:i*4+4])[0]
        ann = ""
        if 0x35000000 <= v < 0x35700000:
            if v in exp_by_va:
                ann = "  ; export " + exp_by_va[v]
            else:
                try:
                    s = cstr(v)
                    if 3 < len(s) < 90 and s.isprintable():
                        ann = f"  ; str {s!r}"
                except Exception:
                    pass
        print(f"  +0x{i*4:02x}: 0x{v:08x}{ann}")

# fichas de las clases wolf
for name in ("BerserkerWolf_DLLClass", "BerserkerWolfBase_DLLClass"):
    if name in wolf_exp:
        dump_dwords(wolf_exp[name], 24, name)

# tambien cualquier otro *_DLLClass con Wolf (Wolf, WolfBase)
print("\n=== FICHAS ECC OTRAS CLASES WOLF ===")
for rva, n in exp.items():
    if n.endswith("_DLLClass") and "wolf" in n.lower() and n not in ("BerserkerWolf_DLLClass", "BerserkerWolfBase_DLLClass"):
        dump_dwords(rva, 24, n)
