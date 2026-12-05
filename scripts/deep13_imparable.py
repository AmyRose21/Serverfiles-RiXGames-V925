#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deep13_imparable.py — v34 RE: censo CORRECTO de accesos [reg+disp32] sobre
campos del NPC en TODO .text + .exp2 (máscara modrm arreglada:
mod=10, rm!=4 (SIB) => modrm en disp-2; rm==4 (SIB) => modrm en disp-3).

Campos de interés (del disasm de ReceiveDamage 0x176b10 y stagger 0x175690):
  0x38ac  (gate v33 — sospecha de campo inexistente)
  0x390c  0x3914  0x391c  0x3920  0x3928  0x3934  0x39a0
"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rix-server/entitiesmp.dll"
data = open(DLL, "rb").read()
pe = pefile.PE(DLL, data=data)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = []
for s in pe.sections:
    secs.append((s.Name.decode(errors='replace').rstrip('\0'),
                 s.VirtualAddress, s.Misc_VirtualSize,
                 s.PointerToRawData, s.SizeOfRawData))

def rva2off(rva):
    for n, r0, vs, raw, rs in secs:
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

def census(disp, sections=('.text',)):
    hits = []
    want = struct.pack("<I", disp)
    for n, r0, vs, raw, rs in secs:
        if n not in sections: continue
        blob = data[raw:raw+rs]
        start = 0
        while True:
            i = blob.find(want, start)
            if i < 0: break
            start = i + 1
            if i < 3: continue
            modrm = blob[i-2]
            mod = modrm & 0xC0
            rm = modrm & 7
            if mod == 0x80 and rm != 4:          # [reg+disp32] sin SIB
                hits.append(r0 + i - 3)
            elif mod == 0x80 and rm == 4:         # SIB presente, modrm en disp-3
                if (blob[i-3] & 0xC0) == 0x80:
                    hits.append(r0 + i - 4)
    return sorted(hits)

def show(rva):
    o = rva2off(rva)
    try:
        ins = next(md.disasm(data[o:o+16], BASE + rva))
        return f"{ins.mnemonic} {ins.op_str}"
    except StopIteration:
        return "?"

for disp in (0x38ac, 0x390c, 0x3914, 0x391c, 0x3920, 0x3928, 0x3934, 0x39a0):
    print(f"\n===== [+{disp:#x}] =====")
    for secset in (('.text',), ('.exp2',)):
        hh = census(disp, secset)
        tag = secset[0]
        if hh:
            print(f"  [{tag}] {len(hh)} accesos:")
            for h in hh[:24]:
                print(f"    RVA {h:#010x}  {show(h)}")
        else:
            print(f"  [{tag}] 0 accesos")

print("\n[deep13] fin")
