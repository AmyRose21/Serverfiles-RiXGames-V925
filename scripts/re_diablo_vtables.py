#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_diablo_vtables.py — Localiza las vtables de la familia Diablo via los
_DLLClass (0x636A00..) y vuelca las entradas virtuales clave:
vt[68]=ReceiveDamage, vt[73]+0x124=Main, vt[104]=ShouldHit, vt[130]=SetDefaultProperties,
+ el nombre de clase (CTString) y el EID de la clase.
"""
import pefile, struct

DLL = "/home/z/my-project/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase

exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[e.address] = e.name.decode(errors="replace")
exp_by_va = {ib + rva: n for rva, n in exp.items()}

def read(va, n):
    return pe.get_data(va - ib, n)

def cstr(va):
    d = pe.get_data(va - ib, 128)
    return d[: d.find(b"\x00")].decode("ascii", errors="replace")

DLLCLASSES = {
    "CNpcDiablo_DLLClass": 0x636A00,
    "CNpcBlackDiablo_DLLClass": 0x636AF8,
    "CNpcBlueDiablo_DLLClass": 0x636B78,
    "CNpcYellowDiablo_DLLClass": 0x636BF8,
    "CNpcDiabloBase_DLLClass": 0x637228,
}

SLOTS = {68: "ReceiveDamage?", 104: "ShouldHit?", 130: "SetDefaultProperties",
         157: "?", 158: "?", 0: "vdtor"}

for name, rva in DLLCLASSES.items():
    print(f"===== {name} @ RVA 0x{rva:08x} (VA 0x{ib + rva:08x}) =====")
    d = read(ib + rva, 0x60)
    # dump primeros 16 dwords anotados
    for i in range(min(16, len(d) // 4)):
        v = struct.unpack("<I", d[i * 4: i * 4 + 4])[0]
        ann = ""
        if 0x35000000 <= v < 0x35700000:
            if v in exp_by_va:
                ann = "  ; " + exp_by_va[v]
            else:
                # probrar string
                try:
                    s = cstr(v)
                    if 4 < len(s) < 80 and s.isprintable():
                        ann = f"  ; CTString({s!r})"
                except Exception:
                    pass
        print(f"  +0x{i*4:02x}: 0x{v:08x}{ann}")
    print()
