#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_slow2.py — S71: la aplicacion del slow.
(1) Region CPlayer 0x3528a500-0x3528af00 (lecturas SlowProbability/FreezeProbability):
    identificar la funcion y que campos escribe en el player.
(2) CIceWind::slot20 (0x35033540) y CBlackIceWind::slot20 (0x350337c0) — hit handler.
(3) shared slot56 0x3510fa60 y slot73 0x35110590.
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

IAT = {}
try:
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        for imp in entry.imports:
            if imp.name:
                IAT[imp.address] = imp.name.decode()
except Exception:
    pass

def dis_fn(va, title, length=0x300, stop_ret=True):
    off = va2off(va)
    print(f"===== {title} (0x{va:08x}) =====")
    for i in md.disasm(data[off:off+length], va):
        ann = ""
        if i.mnemonic == "call":
            if i.op_str.startswith("dword ptr ["):
                try:
                    slot = int(i.op_str.split("[")[1].rstrip("]"), 16)
                    if slot in IAT:
                        ann = f"   ; {IAT[slot]}"
                except Exception:
                    pass
            elif i.op_str.startswith("0x"):
                ann = f"   ; sub_{int(i.op_str,16)-base:x}"
        if i.mnemonic in ("push", "mov", "lea") and i.op_str.startswith("0x3"):
            try:
                v = int(i.op_str.split(", ")[-1], 16) if "," in i.op_str else int(i.op_str, 16)
                off2 = va2off(v)
                if off2:
                    raw = data[off2:off2+28].split(b"\x00")[0]
                    try:
                        t = raw.decode("ascii")
                        if t and 2 < len(t) < 26 and all(32 <= ord(c) < 127 for c in t):
                            ann = f"   ; '{t}'"
                    except Exception:
                        pass
            except Exception:
                pass
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}")
        if stop_ret and i.mnemonic in ("ret", "ret 4", "ret 8"):
            break
    print()

# (1) funciones player con SlowProbability — limites de la funcion contenedora
# buscar inicio de funcion: retrocediendo hasta int3s o push ebp estandar
print("=== (1) contexto CPlayer: lectores SlowProbability/FreezeProbability ===")
for va in (0x3528a5ea, 0x3528a96a, 0x3528ae20, 0x3528af80):
    off = va2off(va)
    print(f"\n--- alrededor de 0x{va:08x} ---")
    for i in md.disasm(data[off-0x30:off+0x50], va-0x30):
        ann = ""
        if i.mnemonic in ("push","mov","lea") and "0x355" in i.op_str:
            try:
                v = int(i.op_str.split(", ")[-1].replace("dword ptr [","").rstrip("]"),16)
            except Exception:
                v = 0
        m = " <<<" if i.address == va else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{m}")
    print()

dis_fn(0x35033540, "CIceWind::slot20 (0x35033540)", 0x260)
dis_fn(0x350337c0, "CBlackIceWind::slot20 (0x350337c0)", 0x260)
