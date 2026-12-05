#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s72_consumers.py — S72: los consumidores reales del speed x1.5 (que unicorn mockeo).

1. fnC (0x3516ab20, variante C): que hace con arg speed ([ebp+0x18]).
2. Wolf vtable slot 11 (AddAnimation, file 0x4e6b58): como consume su arg speed.
3. 0x359a9800: que es (unico codigo .exp2 llamado desde .text) + quienes lo llaman.
4. fn 0x3517fd80 (contenedora del site 3): la mecanica de "inicio de golpe".
Busqueda de fdiv/div/idiv/int3/asserts en los consumidores.
"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/rakion"
md = Cs(CS_ARCH_X86, CS_MODE_32)
d38 = open(f"{R}/work/s72/entitiesmp_v38.dll", "rb").read()
d40 = open(f"{R}/repo/entitiesmp.dll", "rb").read()
pe = pefile.PE(data=d38, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b"\0").decode(errors="replace"), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections]

def va2off(va):
    rva = va - BASE
    for name, vaddr, vsz, rptr, rsz in secs:
        if vaddr <= rva < vaddr + max(vsz, rsz):
            return rptr + (rva - vaddr)
    raise ValueError(hex(va))

def dis(va, nbytes, data=d38, cap=None):
    off = va2off(va)
    out = []
    for i in md.disasm(data[off:off + nbytes], va):
        out.append((i.address, i.bytes.hex(), i.mnemonic, i.op_str))
        if i.mnemonic == "ret" or (cap and len(out) >= cap):
            break
    return out

def show(title, ins, lo=0, hi=None):
    print(f"--- {title} ({len(ins)} instr mostradas) ---")
    for a, b, m, o in ins[lo:(hi or len(ins))]:
        print(f"  0x{a:08X}: {b:<16s} {m} {o}")

# ---------- 1. fnC ----------
insC = dis(0x3516AB20, 400)
show("fnC (variante C) @0x3516ab20", insC, hi=200)

# ---------- 2. wolf vtable slot 11 ----------
VT_FILE = 0x4E6B2C    # .rdata file offset del vtable del lobo
slot11, = struct.unpack_from("<I", d38, VT_FILE + 0x2C)
print(f"\n--- wolf vtable slot 11 (AddAnimation) = 0x{slot11:08X} ---")
insAA = dis(slot11, 600)
show("AddAnimation impl", insAA, hi=150)

# riesgo: divisiones en consumidores
for name, ins in [("fnC", insC), ("AddAnimation", insAA)]:
    risky = [(a, m, o) for a, b, m, o in ins if m in ("div", "idiv") or (m == "fdiv")
             or m.startswith("fdiv") or m.startswith("int")]
    print(f"  [{name}] ops riesgosas: {risky if risky else 'ninguna en el rango analizado'}")

# ---------- 3. 0x359a9800: que es + callers ----------
print("\n--- 0x359a9800 (.exp2, unico target E8 desde .text) ---")
ins98 = dis(0x359A9800, 120, d38, cap=40)
show("codigo @0x359a9800", ins98, hi=40)
# localizar callers
text = [s for s in secs if s[0] == ".text"][0]
_, t_va, t_vsz, t_rptr, t_rsz = text
tblob = d38[t_rptr:t_rptr + min(t_vsz, t_rsz)]
callers = []
for i in range(len(tblob) - 5):
    if tblob[i] == 0xE8:
        rel, = struct.unpack_from("<i", tblob, i + 1)
        tgt = BASE + t_va + i + 5 + rel
        if tgt == 0x359A9800:
            callers.append(BASE + t_va + i)
print(f"callers E8 a 0x359a9800: {[hex(c) for c in callers]}")
for c in callers:
    show(f"contexto caller 0x{c:08X}", dis(c - 16, 40, d38, cap=14))

# ---------- 4. fn 0x3517fd80 (site 3 contenedora) ----------
print("\n--- fn 0x3517fd80 (Attack_01 inicio de golpe; site 3 vive aca) ---")
insfd = dis(0x3517FD80, 260, cap=90)
show("fn 0x3517fd80", insfd, hi=90)
