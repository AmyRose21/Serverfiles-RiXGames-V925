#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_dsite_fns.py — S71: ¿que funciones contienen los D-sites del lobo?
(1) limites de funcion de cada D-site (0x3517fd15, 0x3517fdd7, 0x3517fef5, 0x3517ffc5, y 'Die' 0x3517fba4)
(2) quien las referencia (vtable/state table .data 0x35635000+ / otra tabla)
(3) dump completo del que contiene 0x3517fdd7 (Attack_01-D) para ver su rol.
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

def off2va(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return base + s.VirtualAddress + (off - s.PointerToRawData)
    return None

IAT = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            IAT[imp.address] = imp.name.decode()

# (1) limites: retroceder desde cada site hasta 'push ebp; mov ebp, esp' tras int3s
def find_fn_start(va):
    off = va2off(va)
    best = None
    for back in range(0x3000):
        o = off - back
        if o < 1: break
        # patron: int3 (cc) antes de push ebp (55) mov ebp,esp (8b ec)
        if data[o-1] == 0xCC and data[o] == 0x55 and data[o+1] == 0x8B and data[o+2] == 0xEC:
            fva = off2va(o)
            if fva:
                best = fva
                break
    return best

SITES = [0x3517fba4, 0x3517fd15, 0x3517fdd7, 0x3517fef5, 0x3517ffc5]
print("=== (1) funciones contenedoras de los D-sites ===")
fns = {}
for s in SITES:
    st = find_fn_start(s)
    fns[s] = st
    print(f"  site 0x{s:08x} ({'Die' if s==0x3517fba4 else ('Idle00' if s in (0x3517fd15,0x3517ffc5) else 'Attack')}) -> fn 0x{st:08x} (+0x{s-st:x})")

# (2) referencias a esas funciones en .data/.rdata (tablas)
print("\n=== (2) referencias a esas funciones ===")
for s, st in fns.items():
    pat = struct.pack("<I", st)
    for m in re.finditer(re.escape(pat), data):
        va = off2va(m.start())
        if va:
            tag = ""
            if 0x35630000 <= va < 0x35650000: tag = " (tabla .data)"
            print(f"  fn 0x{st:08x} (site 0x{s:08x}) referenciado @ 0x{va:08x}{tag}")

# (3) dump de la funcion que contiene 0x3517fdd7
st = fns[0x3517fdd7]
print(f"\n=== (3) dump completo fn 0x{st:08x} (contiene Attack_01-D @0x3517fdd7) ===")
off = va2off(st)
for i in md.disasm(data[off:off+0x2a0], st):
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
    for tok in i.op_str.replace(",", " ").split():
        if tok.startswith("0x35") and len(tok) >= 10:
            try:
                v = int(tok, 16)
                o2 = va2off(v)
                if o2:
                    raw = data[o2:o2+24].split(b"\x00")[0]
                    try:
                        t = raw.decode("ascii")
                        if t and 2 < len(t) < 24 and all(32 <= ord(c) < 127 for c in t):
                            ann += f"   ; '{t}'"
                    except Exception:
                        pass
            except Exception:
                pass
    m = " <<<D-SITE" if i.address == 0x3517fdd7 else ""
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    if i.mnemonic == "ret" and i.address > 0x3517fe00:
        break
