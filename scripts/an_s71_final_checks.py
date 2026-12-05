#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_final_checks.py — S71: verificaciones previas al diseno del v40.
(1) contexto de 0x3517c934 (handler base escribe [npc+0x644]) — ¿guarda un ataque?
(2) llamada a ChangeAnimation/str2anim en 0x35180000-0x35184000 (¿mas codigo wolf?)
(3) tabla de estados 0x35635180-0x35635400 (¿mas alla del evento 0x0f?)
(4) .exp2: contenido actual y espacio libre (runs de ceros).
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

IAT = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            IAT[imp.address] = imp.name.decode()

def rd_str(va, maxlen=28):
    off = va2off(va)
    if off is None: return None
    raw = data[off:off+maxlen].split(b"\x00")[0]
    try:
        t = raw.decode("ascii")
        return t if t and all(32 <= ord(c) < 127 for c in t) else None
    except: return None

# (1) contexto 0x3517c934
print("=== (1) contexto [edi+0x644] en handler base (0x3517c934) ===")
off = va2off(0x3517c8e0)
for i in md.disasm(data[off:off+0x100], 0x3517c8e0):
    ann = ""
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        ann = f"  ; sub_{int(i.op_str,16)-base:x}"
    if i.mnemonic in ("push","mov","lea") and "0x354" in i.op_str:
        for tok in i.op_str.replace(",", " ").split():
            if tok.startswith("0x354"):
                try:
                    v = int(tok, 16)
                    s = rd_str(v)
                    if s: ann = f"  ; '{s}'"
                except: pass
    m = " <<<" if i.address == 0x3517c934 else ""
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{ann}{m}")
    if i.mnemonic == "ret" and i.address > 0x3517c934:
        break

# (2) llamadas anim en 0x35180000-0x35184000
print("\n=== (2) llamadas ChangeAnimation/str2animID en 0x35180000-0x35184000 ===")
TARGETS = {0x3516ac00: "A", 0x3516ac80: "B", 0x3516ab20: "C", 0x35172190: "D", 0x3515ef30: "str2animID"}
off_lo, off_hi = va2off(0x35180000), va2off(0x35184000)
region = data[off_lo:off_hi]
ins_list = list(md.disasm(region, 0x35180000))
for idx, i in enumerate(ins_list):
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        t = int(i.op_str, 16)
        if t in TARGETS:
            ctx = []
            for j in ins_list[max(0, idx-10):idx]:
                if j.mnemonic == "push" and j.op_str.startswith("0x35"):
                    try:
                        v = int(j.op_str, 16)
                        s = rd_str(v)
                        ctx.append(repr(s) if s else j.op_str)
                    except:
                        ctx.append(j.op_str)
            print(f"  0x{i.address:08x}: call {TARGETS[t]} <- {' | '.join(ctx[-4:])}")

# (3) tabla de estados extendida
print("\n=== (3) tabla .data 0x35635188-0x35635460 ===")
off = va2off(0x35635188)
for i in range(0, 0x2d8, 8):
    ev, fn = struct.unpack("<II", data[off+i:off+i+8])
    va = 0x35635188 + i
    tag = " (wolf fn)" if 0x3517c000 <= fn < 0x35184000 else f" ({rd_str(fn) or hex(fn)})"
    print(f"  [0x{va:08x}] evento 0x{ev:08x} -> fn 0x{fn:08x}{tag}")

# (4) .exp2: contenido y espacio libre
print("\n=== (4) .exp2 (VA 0x359a9000, VSize 0x12400) ===")
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") == ".exp2":
        raw = data[s.PointerToRawData:s.PointerToRawData+s.SizeOfRawData]
        nz = [i for i, b in enumerate(raw) if b != 0]
        print(f"  bytes no-cero: {len(nz)} de {len(raw)}")
        if nz:
            print(f"  primer no-cero @raw+0x{nz[0]:x} (VA 0x{base+s.VirtualAddress+nz[0]:08x}), ultimo @raw+0x{nz[-1]:x} (VA 0x{base+s.VirtualAddress+nz[-1]:08x})")
            # primer y ultimo bloque
            runs = []
            start = nz[0]; prev = nz[0]
            for b in nz[1:]:
                if b - prev > 0x40:
                    runs.append((start, prev)); start = b
                prev = b
            runs.append((start, prev))
            for a, b in runs[:10]:
                print(f"    bloque no-cero raw 0x{a:x}-0x{b:x} (VA 0x{base+s.VirtualAddress+a:08x}-0x{base+s.VirtualAddress+b:08x})")
        # run de ceros maximo despues del ultimo no-cero
        last = nz[-1] if nz else 0
        print(f"  espacio libre tras ultimo no-cero: 0x{len(raw)-last-1:x} bytes (VA 0x{base+s.VirtualAddress+last+1:08x}+)")
