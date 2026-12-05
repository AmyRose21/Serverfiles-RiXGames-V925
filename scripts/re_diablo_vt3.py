#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_diablo_vt3.py — Vuelca las vtables REALES de la familia Diablo (estamps
verificados desde los New()) y las compara con CNpcBase. Detecta TODOS los
overrides. Guarda work/s65/diablo_vtables.txt
"""
import pefile, struct, os

DLL = "/home/z/my-project/repo/entitiesmp.dll"
OUT = "/home/z/my-project/repo/work/s65"
os.makedirs(OUT, exist_ok=True)
pe = pefile.PE(DLL)
ib = pe.OPTIONAL_HEADER.ImageBase
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[e.address] = e.name.decode(errors="replace")

raw = open(DLL, "rb").read()
SECTS = [(s.VirtualAddress, max(s.Misc_VirtualSize, s.SizeOfRawData),
          s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def rva2off(rva):
    for va, vsz, off, rsz in SECTS:
        if va <= rva < va + vsz:
            if rva - va < rsz:
                return off + (rva - va)
            return None
    return None

def read_dwords(va, n):
    o = rva2off(va - ib)
    return None if o is None else list(struct.unpack(f"<{n}I", raw[o:o + 4 * n]))

VT = {
    "CNpcBase":        0x354e5fe4,   # stamp verificado en CNpcBase::CNpcBase @0x1777d3
    "CNpcDiabloBase":  0x354ec3c4,   # stamp del ctor compartido 0x19b7f0
    "CNpcDiablo":      0x354ec654,
    "CNpcBlackDiablo": 0x354ec96c,
    "CNpcBlueDiablo":  0x354ecc34,
    "CNpcYellowDiablo":0x354ecef4,
}
print(f"CNpcBase vtable stamp = 0x{VT['CNpcBase']:08x}")

KEY = {68: "ReceiveDamage", 73: "Main", 104: "ShouldHit",
       130: "SetDefaultProperties", 157: "vt157", 158: "Fire?"}

NENT = 340
lines, tables = [], {}
for name, va in VT.items():
    ents = read_dwords(va, NENT)
    assert ents, f"vtable {name} ilegible"
    # cortar al final real: primera entrada 0 tras haber visto punteros .text
    last = 0
    for i, v in enumerate(ents):
        if v != 0:
            last = i
    ents = ents[: last + 1]
    tables[name] = ents
    lines.append(f"===== {name} vtable @0x{va:08x} ({len(ents)} entradas) =====")
    for i, v in enumerate(ents):
        ann = exp.get(v - ib, "") if v else ""
        tag = f"   << {KEY[i]}" if i in KEY else ""
        lines.append(f"  vt[{i:3d}] = 0x{v:08x}  {ann}{tag}")
    lines.append("")

# overrides vs CNpcBase
ref = tables["CNpcBase"]
lines.append("===== OVERRIDES vs CNpcBase =====")
for name in ("CNpcDiabloBase", "CNpcDiablo", "CNpcBlackDiablo", "CNpcBlueDiablo", "CNpcYellowDiablo"):
    t = tables[name]
    ov = [(i, t[i]) for i in range(min(len(t), len(ref))) if t[i] != ref[i]]
    lines.append(f"--- {name}: {len(ov)} overrides ---")
    for i, v in ov:
        lines.append(f"  vt[{i:3d}] = 0x{v:08x}  {exp.get(v - ib, '')}")
    lines.append("")

# diferencias ENTRE los 4 diablos
d0 = tables["CNpcDiablo"]
lines.append("===== DIFERENCIAS ENTRE LOS 4 DIABLOS (vs CNpcDiablo rojo) =====")
for name in ("CNpcBlackDiablo", "CNpcBlueDiablo", "CNpcYellowDiablo"):
    t = tables[name]
    dif = [(i, d0[i], t[i]) for i in range(min(len(t), len(d0))) if t[i] != d0[i]]
    lines.append(f"--- {name}: {len(dif)} slots difieren ---")
    for i, a, b in dif:
        lines.append(f"  vt[{i:3d}]: 0x{a:08x} -> 0x{b:08x}  ({exp.get(b - ib, '')})")
    lines.append("")

open(f"{OUT}/diablo_vtables.txt", "w").write("\n".join(lines))
print(f"[dump] {OUT}/diablo_vtables.txt")
print("\nRESUMEN overrides vs CNpcBase:")
for name in ("CNpcDiabloBase", "CNpcDiablo", "CNpcBlackDiablo", "CNpcBlueDiablo", "CNpcYellowDiablo"):
    t = tables[name]
    ov = [(i, t[i]) for i in range(min(len(t), len(ref))) if t[i] != ref[i]]
    print(f"  {name}: {len(ov)} overrides: " + ", ".join(f"vt[{i}]=0x{v:08x}" + (f"({exp.get(v - ib, '')})" if exp.get(v - ib) else "") for i, v in ov))
