#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_deathblow_consumer.py — S70: encontrar quien consume los strings
SwingShootSpeed/SwingDrawSpeed/Deathblow (RVA 0x50bb6c/0x50bb7c/0x50bb8c)
en entitiesmp.dll y desensamblar el consumidor.
"""
import pefile, struct, re
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
print(f"image base: 0x{base:08x}")

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)

data = open(DLL, "rb").read()
strings = {"SwingShootSpeed": 0x50bb6c, "SwingDrawSpeed": 0x50bb7c, "Deathblow": 0x50bb8c}

# verificar los strings (deben ser NUL-terminados)
for name, rva in strings.items():
    off = rva2off(rva)
    end = data.find(b"\x00", off)
    print(f"  {name}: RVA 0x{rva:x} off 0x{off:x} -> {data[off:end].decode()!r}")

# buscar referencias: push imm32 (VA) o mov reg, imm32
for name, rva in strings.items():
    va = base + rva
    pat_push = b"\x68" + struct.pack("<I", va)
    pat_mov = []
    hits = []
    for m in re.finditer(re.escape(pat_push), data):
        hits.append(("push", m.start()))
    for opcode in (b"\xb8", b"\xb9", b"\xba", b"\xbb", b"\xbe", b"\xbf"):
        for m in re.finditer(re.escape(opcode + struct.pack("<I", va)), data):
            hits.append(("mov", m.start()))
    print(f"\n{name} (VA 0x{va:08x}): {len(hits)} refs")
    for kind, off in hits:
        # convertir file-offset -> RVA
        rva_ref = None
        for s in pe.sections:
            if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
                rva_ref = s.VirtualAddress + (off - s.PointerToRawData)
                break
        print(f"  {kind} @file 0x{off:x} RVA 0x{rva_ref:x} VA 0x{base+rva_ref:08x}")
