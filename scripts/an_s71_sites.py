#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_sites.py — S71: diseno del parche "solo ataque" para el berserker.
(a) Desensamblar las 4 variantes de ChangeAnimation (A 0x16ac00, B 0x16ac70,
    C 0x16ab20, D 0x172190) — ¿alguna recibe speed explicito como argumento?
(b) Desensamblar los 5 call sites del handler BerserkerWolfBase con contexto
    amplio: que variante llaman, que animID pasan, en que estado viven.
(c) Funcion contenedora de cada call site (limites de BerserkerWolfBase handler).
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def va2off(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

def dis(va, back, fwd, title, mark=None):
    off = va2off(va)
    print(f"===== {title} (0x{va:08x}) =====")
    for i in md.disasm(data[off-back:off+fwd], va-back):
        ann = ""
        if i.mnemonic == "call":
            if i.op_str.startswith("dword ptr ["):
                try:
                    slot = int(i.op_str.split("[")[1].rstrip("]"), 16)
                    for entry in pe.DIRECTORY_ENTRY_IMPORT:
                        for imp in entry.imports:
                            if imp.address == slot and imp.name:
                                ann = f"   ; {imp.name.decode()}"
                except Exception:
                    pass
            elif i.op_str.startswith("0x"):
                t = int(i.op_str, 16)
                ann = f"   ; sub_{t-base:x}"
        m = " <<<" if i.address == (mark or va) else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    print()

# (a) variantes
dis(0x3516ac00, 0x00, 0x80, "VARIANTE A: ChangeAnimation(J animID, K flags)")
dis(0x3516ac70, 0x00, 0x80, "VARIANTE B: ChangeAnimation(J, K, M float extra)")
dis(0x3516ab20, 0x00, 0x90, "VARIANTE C: ChangeAnimation(CTString, K, M, M, M)")
dis(0x35172190, 0x00, 0x60, "VARIANTE D: ChangeAnimation(CTString, K)")

# (b) los 5 call sites con contexto
SITES = [0x3517cb4d, 0x3517cf68, 0x3517d27b, 0x3517d62c, 0x3517dfdc]
for i, s in enumerate(SITES, 1):
    dis(s, 0x60, 0x30, f"SITE {i} BerserkerWolfBase+0x{s-0x3517c830:x} (call)")
