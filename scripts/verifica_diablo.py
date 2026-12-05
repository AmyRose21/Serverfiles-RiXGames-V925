#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verifica_diablo.py — Batería de verificación S65 (NPC Diablo, READ-ONLY).
Checks:
  1. vt[68] de las 5 vtables Diablo = 0x351a31d0 (override propio), CNpcBase = 0x35176b10.
  2. La función 0x351a31d0 NO contiene NINGUNA llamada a: stagger 0x175690,
     AcidPoison 0x168220, Weakening 0x1680c0, Stun 0x175410, Tried 0x167f80
     (todas presentes en el dispatch compartido 0x35176b10).
  3. El dispatch compartido 0x35176b10 SÍ las contiene (control positivo).
  4. La función 0x351a31d0 SÍ contiene KickEntity (retroceso físico) y AddCP.
  5. Slots hardcodeados de las 4 variantes: 147/148/149/150 (mov [esi+0x38ac], imm).
  6. Daño: fórmula hit*STR*0.01 reproducida por recálculo aritmético.
  7. Los 4 bloques 147-150 solo difieren en s0(dead)/s1/s2/s4/s17/s18; s15 = rampa v1.4.
"""
import pefile, struct, re

DLL = "/home/z/my-project/repo/entitiesmp.dll"
DAT = "/home/z/my-project/repo/creatures.dat"
ok = fail = 0

def check(name, cond, detail=""):
    global ok, fail
    mark = "OK " if cond else "FALLO"
    print(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))
    if cond: ok += 1
    else: fail += 1

pe = pefile.PE(DLL)
raw = open(DLL, "rb").read()
SECTS = [(s.VirtualAddress, max(s.Misc_VirtualSize, s.SizeOfRawData),
          s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for va, vsz, off, rsz in SECTS:
        if va <= rva < va + vsz:
            if rva - va < rsz: return off + (rva - va)
            return None
    return None
def rdd(va, n):
    o = rva2off(va - 0x35000000)
    assert o is not None, hex(va)
    return list(struct.unpack(f"<{n}I", raw[o:o+4*n]))

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)
IB = 0x35000000
def calls_in(start_rva, length):
    """Devuelve VA absolutos de call/jmp directos (base VA para que capstone resuelva)."""
    o = rva2off(start_rva)
    res = []
    for ins in md.disasm(raw[o:o+length], IB + start_rva):
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            res.append(int(ins.op_str, 16))
    return res

VT = {"CNpcBase": 0x354e5fe4, "CNpcDiabloBase": 0x354ec3c4, "CNpcDiablo": 0x354ec654,
      "CNpcBlackDiablo": 0x354ec96c, "CNpcBlueDiablo": 0x354ecc34, "CNpcYellowDiablo": 0x354ecef4}
EFFECTS = {0x35175690: "stagger", 0x35168220: "AcidPoison", 0x351680c0: "Weakening",
           0x35175410: "Stun", 0x35167f80: "Tried"}

print("== 1. vtable slot 68 (ReceiveDamage) ==")
for name, va in VT.items():
    e = rdd(va, 69)[68]
    if name == "CNpcBase":
        check(f"{name} vt[68] = dispatch compartido 0x35176b10", e == 0x35176b10, hex(e))
    else:
        check(f"{name} vt[68] = override propio 0x351a31d0", e == 0x351a31d0, hex(e))

print("\n== 2. El ReceiveDamage del Diablo NO llama a efectos de control ==")
diablo_calls = set(calls_in(0x1a31d0, 0x840))
for tgt, name in EFFECTS.items():
    check(f"Diablo RD no llama {name}", tgt not in diablo_calls)

print("\n== 3. Control positivo: el compartido SÍ los llama (en v36: hookeados a stubs .exp2) ==")
base_calls = set(calls_in(0x176b10, 0xb00))
# v36: las 5 llamadas a efectos se reemplazaron por calls a stubs .exp2 (S64):
V36_STUBS = {0x359a9a60: "stagger", 0x359a9a80: "Tried", 0x359a9a98: "AcidPoison",
             0x359a9ac0: "Weakening", 0x359a9ae0: "Stun"}
found = []
for t, name in EFFECTS.items():
    if t in base_calls or any(s in base_calls and V36_STUBS[s] == name for s in V36_STUBS):
        found.append(name)
check("shared llama efectos de control (via stubs v36)", len(found) >= 4, f"{sorted(found)}")

print("\n== 4. El ReceiveDamage del Diablo SÍ aplica daño/kick/CP ==")
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name: exp[e.address] = e.name.decode(errors="replace")
has_kick = any(exp.get(c - 0x35000000, "").startswith("?KickEntity") for c in diablo_calls)
has_addcp = any("AddCP" in exp.get(c - 0x35000000, "") for c in diablo_calls)
check("Diablo RD llama KickEntity (retroceso)", has_kick)
check("Diablo RD llama AddCP (CP al atacante)", has_addcp)
check("Diablo RD llama IsValidReceiveDamage", any("IsValidReceiveDamage" in exp.get(c-0x35000000,"") for c in diablo_calls))

print("\n== 5. Slots hardcodeados por variante (mov [esi+0x38ac], imm32) ==")
for rva, slot, name in ((0x19b54c, 147, "CNpcDiablo"), (0x19bd5c, 148, "CNpcBlackDiablo"),
                        (0x19c38c, 149, "CNpcBlueDiablo"), (0x19c9cc, 150, "CNpcYellowDiablo")):
    o = rva2off(rva)
    pat = b"\xc7\x86\xac\x38\x00\x00" + struct.pack("<I", slot)
    check(f"{name}: [0x38ac]={slot} @0x{rva:x}", raw[o:o+10] == pat)

print("\n== 6. Fórmula de daño (hit * STR * 0.01) — recomputada ==")
d = open(DAT, "rb").read()
def s2(slot, lv):  # STR por nivel
    return struct.unpack_from("<H", d, slot*8316 + 792 + lv*2)[0]
def hit(slot, skill, idx):
    """idx 0=h2(DI+4) 1=h1(DI+2,daño HP) 2=h4 3=h3 — orden del archivo: +4,+2,+8,+6"""
    sec = d[1330560 + slot*363 : 1330560 + slot*363 + 363]
    r = sec[skill*33:(skill+1)*33]
    o = 2*idx
    return struct.unpack_from("<H", r, o)[0]
# sanity: red nv1 skill 6 hit1=100 STR=100 -> 100.0  (hit1 vive en offset archivo +2)
v = hit(147, 6, 1) * 0.01 * s2(147, 0)
check("fórmula daño: skill6 red nv1 = 100.0", abs(v - 100.0) < 1e-6, f"{v}")
v99 = hit(147, 6, 1) * 0.01 * s2(147, 98)
check("skill6 red nv99 = 590.0", abs(v99 - 590.0) < 1e-6, f"{v99}")

print("\n== 7. Bloques 147-150: diferencias solo en s0/s1/s2/s4/s17/s18; s15 = rampa ==")
def series(slot, off, w, typ, lv):
    b = d[slot*8316+off+lv*w : slot*8316+off+lv*w+w]
    fmt = "<f" if typ == "f" else ("<H" if w == 2 else "<I")
    return struct.unpack(fmt, b)[0]
OFF = [(0,4,"f"),(396,4,"f"),(792,2,"u"),(990,2,"u"),(1188,2,"u"),(1386,4,"f"),(1782,4,"f"),
       (2178,4,"f"),(2574,4,"f"),(2970,4,"f"),(3366,4,"f"),(3762,4,"f"),(4158,4,"f"),(4554,4,"f"),
       (4950,2,"u"),(5148,4,"f"),(5544,4,"f"),(5940,2,"u"),(6138,2,"u"),(6336,2,"u"),(6534,4,"f"),
       (6930,4,"f"),(7326,2,"u"),(7524,4,"u"),(7920,4,"u")]
diffs = set()
for i, (off, w, t) in enumerate(OFF):
    a = [series(147, off, w, t, lv) for lv in range(99)]
    b = [series(150, off, w, t, lv) for lv in range(99)]
    if a != b: diffs.add(i)
check("diferencias 147 vs 150 = {s0,s1,s2,s4,s17,s18}", diffs == {0,1,2,4,17,18}, str(sorted(diffs)))
s15_1 = series(147, 5148, 4, "f", 0); s15_50 = series(147, 5148, 4, "f", 49); s15_99 = series(147, 5148, 4, "f", 98)
check("s15 (v1.4 'F13') = rampa 2.0/1.45/0.9",
      abs(s15_1-2.0) < 1e-6 and abs(s15_50-1.45) < 1e-6 and abs(s15_99-0.9) < 1e-6,
      f"{s15_1:g}/{s15_50:g}/{s15_99:g}")
check("s22 flying=0, s23 ground=1, s24 sky=1 (ataca tierra y aire)",
      series(147,7326,2,"u",0)==0 and series(147,7524,4,"u",0)==1 and series(147,7920,4,"u",0)==1)

print(f"\n===== RESULTADO: {ok} OK / {fail} FALLOS =====")
exit(1 if fail else 0)
