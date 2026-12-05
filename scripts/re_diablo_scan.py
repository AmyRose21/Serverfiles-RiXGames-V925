#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_diablo_scan.py — Escanea la región de código de la familia Diablo
(ca. RVA 0x19b400..0x1a3c00) buscando:
  a) writes inmediatos a [reg+0x828]  (elección de ataque 1..10)
  b) reads/writes de [reg+0x7e0]      (s15 -> [0x7e0])
  c) writes a [reg+0x82c]             (sub-paso del ataque)
  d) calls a GetDamageInfoParam / CreateEntity IAT / ChangeAnimation con strings
Guarda work/s65/diablo_scan.txt
"""
import pefile, re, os
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/repo/entitiesmp.dll"
OUT = "/home/z/my-project/repo/work/s65"
os.makedirs(OUT, exist_ok=True)
pe = pefile.PE(DLL)
ib = pe.OPTIONAL_HEADER.ImageBase
raw = open(DLL, "rb").read()
SECTS = [(s.VirtualAddress, max(s.Misc_VirtualSize, s.SizeOfRawData),
          s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[e.address] = e.name.decode(errors="replace")
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            iat[imp.address] = f"{dll}!{(imp.name or b'ord').decode(errors='replace')}"

def rva2off(rva):
    for va, vsz, off, rsz in SECTS:
        if va <= rva < va + vsz:
            if rva - va < rsz:
                return off + (rva - va)
            return None
    return None

def cstr(va):
    o = rva2off(va - ib)
    if o is None:
        return None
    d = raw[o:o + 64]
    z = d.find(b"\x00")
    s = d[:z]
    if 3 < len(s) < 60 and all(32 <= c < 127 for c in s):
        return s.decode()
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

START, END = 0x19b400, 0x1a3c00
lines = []
off = rva2off(START)
code = raw[off:off + (END - START)]
prev = []
for ins in md.disasm(code, START):
    txt = f"{ins.mnemonic} {ins.op_str}"
    hit = None
    m = re.match(r"^(?:dword ptr )?\[(?:e[a-z]{2} \+ )?0x828\]", ins.op_str.split(",")[0].strip()) if "," in ins.op_str else None
    if "0x828" in ins.op_str or "0x82c" in ins.op_str or "0x7e0]" in ins.op_str or "+ 0x7e0" in ins.op_str:
        hit = "STATE"
    if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
        t = int(ins.op_str, 16)
        if t in exp:
            hit = (hit or "") + " EXP:" + exp[t]
    # IAT calls
    if ins.mnemonic == "call" and "ptr [0x35" in ins.op_str:
        va = int(re.search(r"0x[0-9a-f]+", ins.op_str).group(0), 16)
        if va in iat:
            hit = (hit or "") + " IAT:" + iat[va]
    # pushes de strings (posibles nombres de anim)
    if ins.mnemonic == "push" and ins.op_str.startswith("0x354"):
        va = int(ins.op_str, 16)
        s = cstr(va)
        if s:
            hit = (hit or "") + f' STR"{s}"'
    if ins.mnemonic == "push" and ins.op_str.startswith("0x5"):
        hit = (hit or "") + f" EIDpush:{ins.op_str}"
    if hit:
        for p in prev[-2:]:
            lines.append(f"  {p}")
        lines.append(f"-> {ins.address:08X}  {txt}   ; {hit}")
    prev.append(f"{ins.address:08X}  {txt}")
    if len(prev) > 3:
        prev.pop(0)

open(f"{OUT}/diablo_scan.txt", "w").write("\n".join(lines))
print(f"[dump] {OUT}/diablo_scan.txt ({len(lines)} líneas)")
print("=== resumen writes 0x828 con inmediato ===")
for i, l in enumerate(lines):
    if "0x828" in l and "mov" in l:
        print(l)
