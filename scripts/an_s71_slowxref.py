#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_slowxref.py — S71: seguir la ruta del slow.
(1) xrefs a los strings 'Slow' (0x354cbed3, 0x3551beaa/beb7/bec7, 0x3551c116/123/133,
    'slow' 0x3551c08b/c0a4/c0c4) y a 'SlowProbability'/'FreezeProbability'.
(2) Disensamblar funciones reales de CIceWind (IceBullet) y CBlackIceWind:
    slot10 (SetDefaultProperties), slot20, slot56 (0x3510fa60), slot73 (0x35110590).
(3) Buscar en esas funciones writes a [victim+0x814] / [victim+0x2f14/0x2f1c].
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

# (1) xrefs a strings
print("=== (1) xrefs a strings Slow ===")
for sva in (0x354cbed3, 0x3551beaa, 0x3551beb7, 0x3551bec7, 0x3551c116, 0x3551c123,
            0x3551c133, 0x3551c08b, 0x3551c0a4, 0x3551c0c4, 0x3550ccfc, 0x3550ccc4):
    pat = struct.pack("<I", sva)
    hits = []
    for m in re.finditer(re.escape(pat), data):
        va = off2va(m.start())
        if va and base <= va < base + 0x9a9000:  # .text/.rdata (code refs de .text)
            # contexto: es push/mov en .text?
            off = m.start()
            va_text = off2va(off)
            hits.append(va_text)
    if hits:
        print(f"  '0x{sva:08x}' refs desde: {['0x%08x' % h for h in hits[:12]]}")

# (2) disensamblar funciones IceWind
def dis_fn(va, title, length=0x200, stop_ret=True):
    off = va2off(va)
    print(f"===== {title} (0x{va:08x}) =====")
    count = 0
    for i in md.disasm(data[off:off+length], va):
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
                ann = f"   ; sub_{int(i.op_str,16)-base:x}"
        if i.mnemonic in ("push",) and i.op_str.startswith("0x"):
            try:
                v = int(i.op_str, 16)
                off2 = va2off(v)
                if off2:
                    raw = data[off2:off2+32].split(b"\x00")[0]
                    try:
                        t = raw.decode("ascii")
                        if t and all(32 <= ord(c) < 127 for c in t):
                            ann = f"   ; '{t}'"
                    except Exception:
                        pass
            except Exception:
                pass
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}")
        count += 1
        if stop_ret and i.mnemonic == "ret":
            break
    print()

dis_fn(0x35032750, "CBlackIceWind::SetDefaultProperties (slot10)", 0x180)
dis_fn(0x35110080, "CIceWind::SetDefaultProperties (slot10)", 0x180)
