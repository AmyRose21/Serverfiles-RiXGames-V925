#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_slow4.py — S71: donde se APLICA el slow a la victima.
(1) contexto de los consumidores: 0x352c325d, 0x352efcf9, 0x350ba240.
(2) CIceWind slot104 0x35110860 / slot105 0x35110160 / slot106 0x3510fae0.
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT)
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
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            IAT[imp.address] = imp.name.decode()

def dis(va, back, fwd, title):
    off = va2off(va)
    print(f"===== {title} =====")
    for i in md.disasm(data[off-back:off+fwd], va-back):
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
        # strings inline
        for tok in i.op_str.replace(",", " ").split():
            if tok.startswith("0x35") and not tok.startswith("0x354be") and len(tok) >= 10:
                try:
                    v = int(tok, 16)
                    off2 = va2off(v)
                    if off2:
                        raw = data[off2:off2+24].split(b"\x00")[0]
                        try:
                            t = raw.decode("ascii")
                            if t and 2 < len(t) < 24 and all(32 <= ord(c) < 127 for c in t):
                                ann += f"   ; '{t}'"
                        except Exception:
                            pass
                except Exception:
                    pass
        m = " <<<" if i.address == va else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    print()

dis(0x352c325d, 0xa0, 0x90, "CONSUMIDOR A: 0x352c325d (lee [attacker+0x2ec8])")
dis(0x352efcf9, 0xa0, 0x90, "CONSUMIDOR B: 0x352efcf9 (lee [attacker+0x2ec8])")
dis(0x350ba240, 0x50, 0x60, "CONSUMIDOR C: 0x350ba240")
dis(0x35110860, 0x00, 0x120, "CIceWind slot104 (0x35110860)")
dis(0x35110160, 0x00, 0x100, "CIceWind slot105 (0x35110160)")
dis(0x3510fae0, 0x00, 0x100, "CIceWind slot106 (0x3510fae0)")
