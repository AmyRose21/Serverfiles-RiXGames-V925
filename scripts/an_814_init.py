#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_814_init.py — S70: encontrar quien inicializa [this+0x814] (deberia ser
1.0). Buscar en engine.dll y entitiesmp.dll escrituras directas e indirectas,
incluido el ctor base (IAT 0x354be080 del ctor CNpcBase).
"""
import pefile, struct, re
from capstone import *

def load(path):
    pe = pefile.PE(path, fast_load=True)
    data = open(path, "rb").read()
    return pe, data

for path in ("/home/z/my-project/rakion/repo/entitiesmp.dll",
             "/home/z/my-project/rakion/repo/engine.dll"):
    pe, data = load(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    iat = {}
    try:
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            for imp in entry.imports:
                if imp.name:
                    iat[imp.address] = imp.name.decode()
    except Exception:
        pass
    if path.endswith("entitiesmp.dll"):
        print("IAT 0x354be080 =", iat.get(0x354be080, "(no importada)"))
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    TEXT = None
    for s in pe.sections:
        if s.Name.decode().rstrip("\x00") == ".text":
            TEXT = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
    trva, toff, tsize = TEXT
    text = data[toff:toff+tsize]
    print(f"\n=== {path.split('/')[-1]}: escrituras a [reg+0x814] ===")
    found = 0
    for m in re.finditer(re.escape(struct.pack("<I", 0x814)), text):
        o = m.start()
        for back in (2, 3, 6, 7):
            if o - back < 0:
                continue
            chunk = text[o-back:o]
            ins = list(md.disasm(chunk + text[o:o+8], 0, count=1))
            if ins and "0x814]" in ins[0].op_str:
                va = base + trva + o - back
                mn, op = ins[0].mnemonic, ins[0].op_str
                if mn.startswith("f") or mn in ("mov", "push", "lea", "cmp", "fld"):
                    print(f"  0x{va:08x}: {mn:6s} {op}")
                    found += 1
                break
    if not found:
        print("  (ninguna)")
