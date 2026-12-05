#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_deathblow_consumer2.py — S70 (fix): strings en FILE offsets ->
RVA real (delta seccion) -> VA -> buscar refs push/mov + desensamblar.
"""
import pefile, struct, re
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()

def off2rva(off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return s.VirtualAddress + (off - s.PointerToRawData), s.Name.decode().rstrip("\x00")
    return None, None

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)

targets = {}
for name in ("SwingShootSpeed", "SwingDrawSpeed", "Deathblow"):
    fo = data.find(name.encode())
    rva, sec = off2rva(fo)
    va = base + rva
    targets[name] = (fo, rva, va, sec)
    print(f"{name}: file 0x{fo:x} RVA 0x{rva:x} VA 0x{va:08x} [{sec}]")

# refs a las VAs
print("\n=== referencias ===")
refs = {}
for name, (fo, rva, va, sec) in targets.items():
    hits = []
    for m in re.finditer(re.escape(b"\x68" + struct.pack("<I", va)), data):
        hits.append(("push", m.start()))
    for opcode in (b"\xb8", b"\xb9", b"\xba", b"\xbb", b"\xbe", b"\xbf", b"\x05"):
        for m in re.finditer(re.escape(opcode + struct.pack("<I", va)), data):
            hits.append(("mov/add", m.start()))
    # lea reg, [imm32] = 8d 05 xx xx xx xx
    for m in re.finditer(re.escape(b"\x8d\x05" + struct.pack("<I", va)), data):
        hits.append(("lea", m.start()))
    refs[name] = hits
    rr, _ = off2rva(hits[0][1]) if hits else (0, 0)
    print(f"{name} (VA 0x{va:08x}): {len(hits)} refs -> {[(k, hex(o)) for k, o in hits[:8]]}")

# desensamblar entorno de cada ref
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False
for name, hits in refs.items():
    for kind, off in hits[:4]:
        rva_ref, sec = off2rva(off)
        if sec != ".text":
            continue
        start = off - 0x60
        print(f"\n===== {name} ref {kind} @RVA 0x{rva_ref:x} (VA 0x{base+rva_ref:08x}) =====")
        code = data[start:off + 0x80]
        for i in md.disasm(code, base + off2rva(start)[0]):
            marker = " <<<" if i.address == base + rva_ref else ""
            print(f"  0x{i.address:08x}: {i.mnemonic:8s} {i.op_str}{marker}")
        break
