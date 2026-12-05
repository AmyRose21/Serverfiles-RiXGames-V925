#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_deathblow_full.py — S70: (a) inicio de la funcion lectora Deathblow + sus
llamantes, (b) todos los accesos a [reg+0x2f14] y [reg+0x2f1c] en .text
(los campos SwingDraw/SwingShootSpeed del PLAYER) con contexto.
"""
import pefile, struct, re
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

TEXT = None
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".text":
        TEXT = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData, s.Misc_VirtualSize)
trva, toff, tsize, tvsz = TEXT
text = data[toff:toff+tsize]

def va2fileoff(va):
    rva = va - base
    return toff + (rva - trva)

def dis_at(va, back=0x10, fwd=0x40):
    off = va2fileoff(va)
    out = []
    for i in md.disasm(data[off:off+fwd], va):
        out.append(f"  0x{i.address:08x}: {i.mnemonic:8s} {i.op_str}")
    return "\n".join(out)

# (a) localizar inicio de la funcion que contiene 0x3528b423 (push "Deathblow" esta en 0x3528b423)
# buscar hacia atras el prologo tipico: push ebx/esi/edi; mov ebp,esp etc.
anchor = 0x3528b423 - 0
off = va2fileoff(0x3528b423)
# escanear hacia atras buscando 'sub esp, N' grande o push ebp; mov ebp,esp
best = None
for back in range(0x10, 0x400, 1):
    o = off - back
    if data[o:o+3] in (b"\x55\x8b\xec",) or (data[o] == 0x55 and data[o+1] == 0x8b and data[o+2] == 0xec):
        best = 0x3528b423 - back
        break
print(f"[a] posible inicio de funcion: 0x{best:08x}" if best else "[a] no encontre prologo cercano")

# llamada relativa a la funcion: call rel32 -> target = best
if best:
    tgt = best
    pat = b"\xe8"
    callers = []
    for m in re.finditer(re.escape(pat), text):
        o = m.start()
        rel = struct.unpack("<i", text[o+1:o+5])[0]
        if (trva + o + 5 + rel) + base == tgt:
            callers.append(trva + o + base)
    print(f"    llamantes de 0x{tgt:08x}: {[hex(c) for c in callers]}")

# (b) accesos a [reg+0x2f14] / [reg+0x2f1c]
# patrones modrm: opcodes con disp32: mov (8b /r), fld (d9 /0), fstp (d9 /3), add (03)...
# buscamos el byte de disp 14 2f 00 00 precedido de modrm con mod=10
print("\n[b] accesos a [reg+0x2f14] / [reg+0x2f1c] en .text:")
for field_off, label in ((0x2f14, "0x2f14 SwingDrawSpeed"), (0x2f1c, "0x2f1c SwingShootSpeed")):
    disp = struct.pack("<I", field_off)
    hits = []
    for m in re.finditer(re.escape(disp), text):
        o = m.start()
        # el byte anterior es modrm (mod=10 -> reg+disp32) y antes el opcode
        modrm = text[o-1]
        if (modrm >> 6) != 0b10:
            continue
        opcode = text[o-2]
        # decodificar con capstone en ese punto para filtro humano
        va = base + trva + o - 2
        hits.append((va, opcode, modrm))
    print(f"  {label}: {len(hits)} accesos")
    for va, opcode, modrm in hits:
        off = va2fileoff(va)
        ins = list(md.disasm(data[off:off+8], va, count=1))
        s = f"{ins[0].mnemonic} {ins[0].op_str}" if ins else "???"
        print(f"    0x{va:08x}: {s}")
