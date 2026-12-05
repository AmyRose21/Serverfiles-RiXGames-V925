#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_icewind.py — S71: ¿como ralentiza el Black Icewind las animaciones
de jugadores Y criaturas? Buscar la ruta del slow.
(1) strings 'slow'/'Slow'/'ice' en entitiesmp.
(2) vtables de la familia IceWind -> funciones; buscar en cada una:
    - writes a [reg+0x814] (anim speed NPC)
    - writes a [reg+0x2f14]/[reg+0x2f1c] (swing speed player)
    - float slow constants (0.5/0.6667/0.75/0.8/0.9)
    - writes tipo status en el victim
(3) ctor de CBlackIceWind (0x35032d60) y CIceWind (0x35110b20).
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def off2va(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return base + s.VirtualAddress + (off - s.PointerToRawData)
    return None

def rd_str(va, maxlen=48):
    off = va2off(va)
    if off is None: return None
    raw = data[off:off+maxlen].split(b"\x00")[0]
    try:
        t = raw.decode("ascii")
        return t if t and all(32 <= ord(c) < 127 for c in t) else None
    except: return None

# (1) strings
print("=== (1) strings slow/ice ===")
for pat in (rb"[Ss]low[A-Za-z_]{0,24}\x00", rb"[Ii]ce[ A-Za-z_]{0,20}\x00", rb"[Ff]reez[A-Za-z_]{0,20}\x00"):
    for m in re.finditer(pat, data):
        va = off2va(m.start())
        if va:
            print(f"  0x{va:08x}: {m.group(0)[:-1].decode()!r}")

# (2) vtables IceWind
VT = {
    "CBlackIceWind": 0x354c8c84,
    "CIceWind":      0x354c8ad4,
}
SLOWF = {0.5: "0.5", 0.6666666865: "0.667", 0.75: "0.75", 0.8000000119: "0.8",
         0.8999999762: "0.9", 0.25: "0.25", 0.6000000238: "0.6"}
print("\n=== (2) funciones de las vtables IceWind ===")
for cls, vt in VT.items():
    off = va2off(vt)
    print(f"\n--- {cls} vtable 0x{vt:08x} ---")
    for i in range(96):
        p = struct.unpack("<I", data[off+i*4:off+i*4+4])[0]
        if not (base <= p < base + 0xa00000):
            break
        print(f"  slot[{i}] = 0x{p:08x}")

# escanear TODA la region .text del binario: writers [reg+0x2f14]/[reg+0x2f1c]
print("\n=== (3) writers de [reg+0x2f14]/[reg+0x2f1c] (player swing speed) en TODO .text ===")
for target in (0x2f14, 0x2f1c):
    print(f"--- offset 0x{target:x} ---")
    for m in re.finditer(re.escape(struct.pack("<I", target)), data):
        va = off2va(m.start())
        if va is None: continue
        o = m.start()
        for back in (2, 3):
            ins = list(md.disasm(data[o-back:o+6], 0, count=1))
            if ins and "0x%x]" % target in ins[0].op_str and ins[0].mnemonic in ("mov","fld","fstp","add","sub","lea","push","cmp","fadd"):
                print(f"  0x{va-back if back else va:08x}: {ins[0].mnemonic} {ins[0].op_str}")
                break
