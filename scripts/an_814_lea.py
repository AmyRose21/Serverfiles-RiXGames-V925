#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_814_lea.py — S70: buscar lea [reg+0x814] y [reg+0x7dc] (escritura via
setter hopping 0x158f40 / lectura via getter 0x29af0). Desensamblar cada hit.
"""
import pefile, struct, re
from capstone import *

ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(ENT, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

TEXT = None
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".text":
        TEXT = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
trva, toff, tsize = TEXT
text = data[toff:toff+tsize]

def show(va, back, fwd, title):
    off = toff + (va - base - trva)
    print(f"===== {title} (0x{va:08x}) =====")
    for i in md.disasm(data[off-back:off+fwd], va-back):
        ann = ""
        if i.mnemonic == "call" and i.op_str.startswith("dword ptr ["):
            try:
                slot = int(i.op_str.split("[")[1].rstrip("]"), 16)
                for entry in pe.DIRECTORY_ENTRY_IMPORT:
                    for imp in entry.imports:
                        if imp.address == slot and imp.name:
                            ann = f"   ; {imp.name.decode()}"
            except Exception:
                pass
        elif i.mnemonic == "call" and i.op_str.startswith("0x"):
            t = int(i.op_str, 16)
            ann = f"   ; sub_{t - base:x}"
        m = " <<<" if i.address == va else ""
        print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    print()

print("=== lea [reg+0x814] ===")
for m in re.finditer(re.escape(struct.pack("<I", 0x814)), text):
    o = m.start()
    for back in range(2, 4):
        chunk = text[o-back:o]
        ins = list(md.disasm(chunk + text[o:o+6], 0, count=1))
        if ins and ins[0].mnemonic == "lea" and "0x814]" in ins[0].op_str:
            va = base + trva + o - back
            print(f"  @VA 0x{va:08x}: lea {ins[0].op_str}")

print("\n=== contexto: lectores [0x814] (los 6 fld) ===")
for va in (0x3516ad21, 0x351721b5, 0x3531e127, 0x3539916d, 0x3539ab67):
    show(va, 0x38, 0x48, f"lector [0x814]")
