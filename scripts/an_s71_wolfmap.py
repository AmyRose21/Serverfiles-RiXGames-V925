#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s71_wolfmap.py — S71: mapa completo de animaciones del handler del lobo.
(a) Resolver 0x354e4ff4 y escanear .rdata por nombres de anim (Attack_02 etc).
(b) Todas las llamadas a ChangeAnimation (4 variantes) + sub_15ef30 en la
    region BerserkerWolf (0x3517c000-0x35180000), con la cadena que precede.
(c) Escrituras de [reg+0x644] en la region (anim almacenado).
(d) RTTI de las funciones contenedoras de los 5 sites + SetDefaultProperties.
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

def rd_str(va, maxlen=32):
    off = va2off(va)
    if off is None:
        return None
    raw = data[off:off+maxlen].split(b"\x00")[0]
    try:
        t = raw.decode("ascii")
        return t if t and all(32 <= ord(c) < 127 for c in t) else None
    except Exception:
        return None

# (a) strings
print("=== (a) cadenas ===")
print(f"0x354e4ff4 -> {rd_str(0x354e4ff4)!r}")
print("\n-- barrido .rdata con nombres de anim tipicos --")
for m in re.finditer(rb"(Attack|Idle|Walk|Run|Death|Die|Rise|Jump|Born|Spawn|Hit|Groggy|Bite|Dash|Special|Howl)[A-Za-z0-9_]{0,20}\x00", data):
    off = m.start()
    va = None
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            va = base + s.VirtualAddress + (off - s.PointerToRawData)
            break
    if va and 0x354c0000 <= va < 0x35520000:
        print(f"  0x{va:08x}: {m.group(0)[:-1].decode()!r}")

# (b) llamadas en la region del lobo
print("\n=== (b) llamadas a variantes + sub_15ef30 en region 0x3517c000-0x35180000 ===")
TARGETS = {0x3516ac00: "ChangeAnim_A", 0x3516ac80: "ChangeAnim_B",
           0x3516ab20: "ChangeAnim_C", 0x35172190: "ChangeAnim_D",
           0x3515ef30: "str2animID"}
off_lo = va2off(0x3517c000); off_hi = va2off(0x35180000)
region = data[off_lo:off_hi]
ins_list = []
for i in md.disasm(region, 0x3517c000):
    ins_list.append(i)
prevs = {}
for idx, i in enumerate(ins_list):
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        t = int(i.op_str, 16)
        if t in TARGETS:
            # buscar hacia atras los push de constantes / lea+push
            ctx = []
            for j in ins_list[max(0, idx-12):idx]:
                if j.mnemonic == "push" and j.op_str.startswith("0x"):
                    v = int(j.op_str, 16)
                    s = rd_str(v)
                    if s and 2 <= len(s) <= 24 and s[0].isupper():
                        ctx.append(f"{s!r}")
                    else:
                        ctx.append(j.op_str)
                elif j.mnemonic in ("push", "mov"):
                    ctx.append(f"{j.mnemonic} {j.op_str}")
                elif j.mnemonic == "call":
                    if j.op_str.startswith("0x"):
                        ctx.append(f"call_{int(j.op_str,16)-base:x}")
                    else:
                        ctx.append(f"call {j.op_str}")
            print(f"  0x{i.address:08x}: call {TARGETS[t]:14s} <- {' | '.join(ctx[-6:])}")

# (c) escrituras [reg+0x644]
print("\n=== (c) escrituras de [reg+0x644] en region ===")
for m in re.finditer(re.escape(struct.pack("<I", 0x644)), region):
    o = m.start()
    for back in (2, 3):
        ins = list(md.disasm(region[o-back:o+6], 0, count=1))
        if ins and ins[0].mnemonic in ("mov", "push", "cmp") and "0x644]" in ins[0].op_str:
            va = 0x3517c000 + o - back
            print(f"  0x{va:08x}: {ins[0].mnemonic} {ins[0].op_str}")
            break

# (d) vtables que apuntan a las funciones de los sites
print("\n=== (d) vtables -> funciones contenedoras (RTTI) ===")
fns = {0x3517caf0: "site1_fn(Idle00/01/02)", 0x3517cf30: "site2_fn(replay 0x644)",
       0x3517d230: "site3_fn(Rise_Front)", 0x3517d5d0: "site4_fn(Attack_01)",
       0x3517df80: "site5_fn(0x354e4ff4)", 0x3517c2f0: "wolf_SetDefaultProperties",
       0x3517c830: "handler_base"}
# buscar punteros a estas VAs en .rdata
for s in pe.sections:
    if s.Name.decode().rstrip("\x00") in (".rdata", ".data"):
        so = s.PointerToRawData
        for m in re.finditer(rb"", b""):
            break
        buf = data[so:so+s.SizeOfRawData]
        for fnva, name in fns.items():
            pat = struct.pack("<I", fnva)
            for m in re.finditer(re.escape(pat), buf):
                ptr_va = base + s.VirtualAddress + m.start()
                # leer 4 bytes anteriores: vtable empieza 2 dword atras tipicamente; buscar RTTI col a partir del vtable
                print(f"  fn 0x{fnva:08x} ({name}) referenciado @ 0x{ptr_va:08x}")
