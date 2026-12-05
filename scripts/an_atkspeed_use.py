#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_atkspeed_use.py — S70: consumidores de [reg+0x588] (s8 Attack Speed) y
[reg+0x58c] (s12 AtkSpd d.): ¿timers de FSM o velocidad de animacion?
+ desensamblar un call site de ChangeAnimation en zona berserker (0x3517d62c).
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

TEXT = None
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".text":
        TEXT = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
trva, toff, tsize = TEXT
text = data[toff:toff+tsize]

exp_by_rva = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exp_by_rva[exp.address] = exp.name.decode()
def nearest_export(rva):
    best = None
    for r, n in exp_by_rva.items():
        if r <= rva and (best is None or r > best[0]):
            best = (r, n)
    return best

def find_field_access(field_off):
    out = []
    for m in re.finditer(re.escape(struct.pack("<I", field_off)), text):
        o = m.start()
        for back in (2, 3):
            chunk = text[o-back:o]
            ins = list(md.disasm(chunk + text[o:o+6], 0, count=1))
            if ins and "0x{:x}".format(field_off) in ins[0].op_str:
                out.append((base + trva + o - back, ins[0].mnemonic, ins[0].op_str))
                break
    return out

for f, lbl in ((0x588, "[0x588] s8 Attack Speed"), (0x58c, "[0x58c] s12 AtkSpd(d.)")):
    accs = find_field_access(f)
    print(f"=== accesos a {lbl}: {len(accs)} ===")
    for va, mn, op in accs[:30]:
        r = va - base
        rr, n = nearest_export(r)
        print(f"  0x{va:08x}  {mn:5s} {op:35s} (en {n}+0x{r-rr:x})")
    print()

# call site berserker: 0x3517d62c (BerserkerWolfBase+0xdfc) — contexto
print("===== contexto call ChangeAnimation en zona berserker 0x3517d62c =====")
off = toff + (0x3517d62c - base - trva)
for i in md.disasm(data[off-0x50:off+0x60], 0x3517d62c-0x50):
    ann = ""
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        t = int(i.op_str, 16) - base
        if t in exp_by_rva:
            ann = f"   ; {exp_by_rva[t]}"
    m = " <<<<" if i.address == 0x3517d62c else ""
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
