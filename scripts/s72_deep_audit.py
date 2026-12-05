#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s72_deep_audit.py — S72: diff INDEPENDIENTE clones vs originales + liveness de .exp2.

1. Desensambla ORIGINAL A (0x3516ac00) y ORIGINAL D (0x35172190) desde el v38.
2. Desensambla CAVE_A (0x359a9b00, 129B) y CAVE_D (0x359a9b90, 80B) desde el v40.
3. Alinea instruccion a instruccion (los clones = original + inserciones documentadas).
4. Liveness de .exp2: cuantos E8/E9 desde .text apuntan a .exp2; punteros desde
   .rdata/.data; muestreo de codigo post-hueco.
5. Contexto de los 4 sites (±bytes alrededor).
6. Sanity: getter 0x35029af0 y thunks 0x353fd5cc / 0x354bd8b5 (forma jmp [IAT]).
"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

V38 = "/home/z/my-project/rakion/work/s72/entitiesmp_v38.dll"
V40 = "/home/z/my-project/rakion/repo/entitiesmp.dll"
OUT = "/home/z/my-project/rakion/work/s72/deep_audit.txt"

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False
d38 = open(V38, "rb").read()
d40 = open(V40, "rb").read()
pe = pefile.PE(V38, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b"\0").decode(errors="replace"), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Characteristics)
        for s in pe.sections]

lines = []
def P(s=""):
    print(s); lines.append(s)

def va2off(va):
    rva = va - BASE
    for name, vaddr, vsz, rptr, rsz, ch in secs:
        if vaddr <= rva < vaddr + max(vsz, rsz):
            return rptr + (rva - vaddr)
    raise ValueError(hex(va))

def dis(va, nbytes, data, stop_ret=None):
    """desensambla linealmente; si stop_ret, corta tras ese mnemonic+op."""
    off = va2off(va)
    blob = data[off:off + nbytes]
    out = []
    for i in md.disasm(blob, va):
        out.append((i.address, i.bytes.hex(), i.mnemonic, i.op_str, i.size))
        if stop_ret and i.mnemonic == "ret":
            break
    return out

def show(title, ins):
    P(f"--- {title} ({len(ins)} instr) ---")
    for a, b, m, o, sz in ins:
        P(f"  0x{a:08X}: {b:<16s} {m} {o}")

# ---------- 1+2. originales y caves ----------
P("=== S72 DEEP AUDIT: clones vs originales ===\n")
origA = dis(0x3516AC00, 200, d38, stop_ret=True)
origD = dis(0x35172190, 200, d38, stop_ret=True)
caveA = dis(0x359A9B00, 129, d40)
caveD = dis(0x359A9B90, 80, d40)
show("ORIGINAL A @0x3516ac00 (v38)", origA)
P()
show("CAVE A @0x359a9b00 (v40)", caveA)
P()
show("ORIGINAL D @0x35172190 (v38)", origD)
P()
show("CAVE D @0x359a9b90 (v40)", caveD)
P()

# ---------- 3. alineacion semantica ----------
P("=== alineacion A: original vs cave (normalizada) ===")
def norm(m, o):
    return f"{m} {o}"
# insert esperadas en cave A: push imm32(0.05) + fld [esp] + add esp,4 (reemplaza fld [abs 0.354c145c])
# y en rama spd814: push imm32(1.5) + fmul [esp] + add esp,4
iA = 0
inserts_A = []
for ca in caveA:
    if iA < len(origA):
        oa = origA[iA]
        if norm(ca[2], ca[3]) == norm(oa[2], oa[3]) and ca[1] == oa[1]:
            iA += 1
            continue
        # tolerancia de mnemonico igual con operandos distintos? marcar
    inserts_A.append((ca, origA[iA] if iA < len(origA) else None))
P(f"  instrucciones original A consumidas: {iA}/{len(origA)}")
P(f"  instrucciones cave A sin match: {len(inserts_A)}")
for ca, oa in inserts_A:
    P(f"    cave 0x{ca[0]:08X}: {ca[2]} {ca[3]}   <-vs->   "
      f"{('orig 0x%08X: %s %s' % (oa[0], oa[2], oa[3])) if oa else 'FIN'}")
P(f"  original A restantes sin consumir: {len(origA) - iA}")
for oa in origA[iA:]:
    P(f"    orig 0x{oa[0]:08X}: {oa[2]} {oa[3]}")

P("\n=== alineacion D: original vs cave ===")
iD = 0
inserts_D = []
for cd in caveD:
    if iD < len(origD):
        od = origD[iD]
        if norm(cd[2], cd[3]) == norm(od[2], od[3]) and cd[1] == od[1]:
            iD += 1
            continue
    inserts_D.append((cd, origD[iD] if iD < len(origD) else None))
P(f"  instrucciones original D consumidas: {iD}/{len(origD)}")
P(f"  instrucciones cave D sin match: {len(inserts_D)}")
for cd, od in inserts_D:
    P(f"    cave 0x{cd[0]:08X}: {cd[2]} {cd[3]}   <-vs->   "
      f"{('orig 0x%08X: %s %s' % (od[0], od[2], od[3])) if od else 'FIN'}")
P(f"  original D restantes sin consumir: {len(origD) - iD}")
for od in origD[iD:]:
    P(f"    orig 0x{od[0]:08X}: {od[2]} {od[3]}")

# ---------- 4. liveness .exp2 ----------
P("\n=== liveness de .exp2 ===")
EXP2 = ("exp2", None)
exp2 = [s for s in secs if s[0] == ".exp2"][0]
_, e_va, e_vsz, e_rptr, e_rsz, e_ch = exp2
e_lo, e_hi = BASE + e_va, BASE + e_va + e_vsz
P(f"  .exp2 VA 0x{e_lo:08X}..0x{e_hi:08X}")
text = [s for s in secs if s[0] == ".text"][0]
_, t_va, t_vsz, t_rptr, t_rsz, t_ch = text
tblob = d38[t_rptr:t_rptr + min(t_vsz, t_rsz)]
calls = 0
jmps = 0
tgt_samples = []
for i in range(len(tblob) - 5):
    op = tblob[i]
    if op in (0xE8, 0xE9):
        rel, = struct.unpack_from("<i", tblob, i + 1)
        tgt = BASE + t_va + i + 5 + rel
        if e_lo <= tgt < e_hi:
            if op == 0xE8: calls += 1
            else: jmps += 1
            if len(tgt_samples) < 10:
                tgt_samples.append(hex(tgt))
P(f"  E8 (call) desde .text a .exp2: {calls}   E9 (jmp): {jmps}")
P(f"  primeros targets: {tgt_samples}")
# punteros absolutos a .exp2 en .rdata/.data (posibles vtables/fp)
ptrs = 0
for sname in (".rdata", ".data"):
    s = [x for x in secs if x[0] == sname][0]
    _, sv, svsz, srp, srs, _ = s
    n = min(svsz, srs)
    blob = d38[srp:srp + n]
    for i in range(0, n - 4, 4):
        v, = struct.unpack_from("<I", blob, i)
        if e_lo <= v < e_hi:
            ptrs += 1
P(f"  punteros (dwords alineados) a .exp2 desde .rdata/.data: {ptrs}")
# muestra de codigo post-hueco: .exp2+0x1000 (justo despues del hueco)
P("  muestra codigo .exp2 @0x359AB000 (tras el hueco):")
for a, b, m, o, sz in dis(0x359AB000, 96, d38)[:12]:
    P(f"    0x{a:08X}: {b:<14s} {m} {o}")
P("  muestra codigo .exp2 @0x359A9000 (inicio seccion):")
for a, b, m, o, sz in dis(0x359A9000, 96, d38)[:12]:
    P(f"    0x{a:08X}: {b:<14s} {m} {o}")

# ---------- 5. contexto de los 4 sites ----------
P("\n=== contexto de los 4 sites (v40) ===")
for sv in (0x3517D62C, 0x3517DFDC, 0x3517FDD7, 0x3517FEF5):
    P(f"  site 0x{sv:08X}:")
    off = va2off(sv - 24)
    for a, b, m, o, sz in dis(sv - 24, 44, d40):
        mark = " <<< SITE" if a == sv else (" <<< (dentro del call)" if sv < a < sv + 5 else "")
        P(f"    0x{a:08X}: {b:<14s} {m} {o}{mark}")

# ---------- 6. sanity: getter y thunks ----------
P("\n=== sanity: getter 0x35029af0 + thunks ===")
P("  getter 0x35029af0 (v38):")
for a, b, m, o, sz in dis(0x35029AF0, 40, d38)[:8]:
    P(f"    0x{a:08X}: {b:<14s} {m} {o}")
for name, va in [("ctor thunk 0x353fd5cc", 0x353FD5CC), ("dtor thunk 0x354bd8b5", 0x354BD8B5)]:
    P(f"  {name}:")
    for a, b, m, o, sz in dis(va, 8, d38)[:2]:
        P(f"    0x{a:08X}: {b:<14s} {m} {o}")

open(OUT, "w").write("\n".join(lines) + "\n")
print(f"\n[guardado] {OUT}")
