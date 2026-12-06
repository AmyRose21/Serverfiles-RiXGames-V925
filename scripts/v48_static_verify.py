#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v48_static_verify.py — S78: bateria estatica para v48 (BETA_WOLF aplicado).
Sobre los bytes REALES:
  A. base v47 MD5 + mismo tamanio 0x6EFC00 + header sin cambios (0x13000)
  B. diff v47->v48 == SOLO el bloque del cave de timer del LOBO + el dword
     BETA_WOLF (nada mas)
  C. el cave del lobo decodifica lineal: gate 0x6A, 2 fdiv, tail-jmp al
     thunk, 17 insns; los 2 deltas EIP resuelven EXACTO (MULT 0x359BB45C =
     1.25f; BETA_WOLF 0x359BBA50 = 1.10f); 0 absolutos
  D. lo intacto: cave de timer del ANGEL byte-identico (BETA angel sigue
     1.10), CAVE_C_NDEDUP, CAVE_D_ANGEL, los 2 sites del boss, los 2 sites
     de timer del angel (-> 0x359BB800), los 2 sites de timer del lobo
     (-> 0x359BBA00), 0 relocs
  E. el area tras el cave hasta BETA_WOLF en ceros; tras el dword, igual
"""
import struct, hashlib, sys
import pefile, capstone

BASE = "/home/z/my-project/work/s77/entitiesmp_v47.dll"
V48 = "/home/z/my-project/work/s78/entitiesmp_v48.dll"
TIMER_W_VA, TIMER_W_FILE = 0x359BBA00, 0x6EF600
TIMER_A_VA = 0x359BB800
MULT_W_VA, MULT_W_FILE = 0x359BB45C, 0x6EF05C
BETA_W_VA, BETA_W_FILE = 0x359BBA50, 0x6EF650
BETA_A_FILE = 0x6EF450

base = open(BASE, "rb").read()
data = open(V48, "rb").read()

PASS = FAIL = 0
def check(cond, msg):
    global PASS, FAIL
    if cond: PASS += 1; print(f"  [PASS] {msg}")
    else: FAIL += 1; print(f"  [FAIL] {msg}")

print(f"v47 MD5 {hashlib.md5(base).hexdigest()} | v48 MD5 {hashlib.md5(data).hexdigest()}")

check(len(data) == len(base) == 0x6EFC00, "A mismo tamanio 0x6EFC00")
pe = pefile.PE(data=data)
exp2 = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".exp2"][0]
check(exp2.Misc_VirtualSize == 0x13000 and data[0x288:0x2A0] == base[0x288:0x2A0],
      "A header intacto (.exp2 0x13000)")

regs = [i for i in range(len(base)) if data[i] != base[i]]
merged = []
for i in regs:
    if merged and i - merged[-1][1] <= 8:
        merged[-1] = (merged[-1][0], i + 1)
    else:
        merged.append((i, i + 1))
print(f"  diff regions: {[(hex(a), hex(b)) for a, b in merged]}")
check(all(a >= TIMER_W_FILE and b <= BETA_W_FILE + 4 for a, b in merged),
      "B diff == solo cave de timer del LOBO + dword BETA_WOLF")

cave = data[TIMER_W_FILE:TIMER_W_FILE + 63]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
ins = list(md.disasm(cave, TIMER_W_VA))
fdivs = [i for i in ins if i.mnemonic == "fdiv"]
check(len(ins) == 17 and len(fdivs) == 2, f"C1 decodifica lineal: {len(ins)} insns, 2 fdiv")
check(ins[0].mnemonic == "cmp" and "0x6a" in ins[0].op_str and "0x38ac" in ins[0].op_str,
      "C1 gate [ecx+0x38ac]==0x6A (solo BerserkerWolves)")
check(ins[-1].mnemonic == "jmp" and int(ins[-1].op_str, 16) == 0x353FD4FA,
      "C1 tail-jmp al thunk SetTimerAfter")
movs = [i for i in ins if i.mnemonic == "mov" and i.op_str.startswith("eax, dword ptr [eax")]
pops = [i for i in ins if i.mnemonic == "pop" and i.op_str == "eax"]
check(len(movs) == 2 and len(pops) == 2, "C2 dos lecturas EIP (pop eax + mov eax,[eax+d])")
deltas = [struct.unpack("<i", cave[m.address - TIMER_W_VA + 2:m.address - TIMER_W_VA + 6])[0] for m in movs]
tgts = [pops[i].address + deltas[i] for i in range(2)]
check(tgts == [MULT_W_VA, BETA_W_VA],
      f"C3 deltas EIP #1 -> 0x{tgts[0]:08X} (MULT lobo) y #2 -> 0x{tgts[1]:08X} (BETA_WOLF) EXACTOS")
mv = struct.unpack_from("<f", data, MULT_W_FILE)[0]
bv = struct.unpack_from("<f", data, BETA_W_FILE)[0]
check(abs(mv - 1.25) < 1e-6, f"C3 MULT lobo sigue = {mv}")
check(abs(bv - 1.10) < 1e-6, f"C3 BETA_WOLF = {bv} (clock lobo = 90.9% del anim)")
abs_hits = [struct.unpack_from("<I", cave, i)[0] for i in range(len(cave) - 3)
            if 0x35000000 <= struct.unpack_from("<I", cave, i)[0] < 0x35A00000]
check(not abs_hits, f"C 0 absolutos ({[hex(a) for a in abs_hits]})")

check(data[TIMER_A_VA - 0x359A9000 + 0x6DCC00:TIMER_A_VA - 0x359A9000 + 0x6DCC00 + 63] ==
      base[TIMER_A_VA - 0x359A9000 + 0x6DCC00:TIMER_A_VA - 0x359A9000 + 0x6DCC00 + 63],
      "D1 cave de timer del ANGEL byte-identico (BETA angel intacto)")
check(abs(struct.unpack_from("<f", data, BETA_A_FILE)[0] - 1.10) < 1e-6,
      "D1 BETA angel sigue 1.10 (confirmado por el usuario)")
check(data[0x6EF800:0x6EFC00] == base[0x6EF800:0x6EFC00],
      "D2 CAVE_C_NDEDUP + CAVE_D_ANGEL byte-identicos")
site_ok = True
for site, tgt in ((0x351A96C7, 0x359BBE00), (0x351A9940, 0x359BBE00),
                  (0x35158623, TIMER_A_VA), (0x35158AEA, TIMER_A_VA),
                  (0x3517D6A8, TIMER_W_VA), (0x3517E06D, TIMER_W_VA)):
    off = site - 0x35000C00
    t = site + 5 + struct.unpack("<i", data[off + 1:off + 5])[0]
    if data[off:off + 5] != base[off:off + 5] or t != tgt: site_ok = False
check(site_ok, "D3 los 6 sites (2 strike boss + 2 timer angel + 2 timer lobo) intactos -> sus caves")

reloc = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".reloc"][0]
r, r_end, bad = reloc.PointerToRawData, reloc.PointerToRawData + reloc.SizeOfRawData, []
while r < r_end - 8:
    page, blk = struct.unpack_from("<II", data, r)
    if blk == 0: break
    for k in range(r + 8, r + blk, 2):
        e = struct.unpack_from("<H", data, k)[0]
        if e >> 12:
            rva = page + (e & 0xFFF)
            if TIMER_W_VA <= 0x35000000 + rva <= BETA_W_VA + 4: bad.append(rva)
    r += blk
check(not bad, f"D4 0 relocs en el rango cambiado ({len(bad)})")

cave_end = TIMER_W_FILE + 63
check(all(b == 0 for b in data[cave_end:BETA_W_FILE]),
      "E zona tras el cave del lobo, antes de BETA_WOLF, en ceros")
check(data[BETA_W_FILE + 4:BETA_W_FILE + 0x40] == base[BETA_W_FILE + 4:BETA_W_FILE + 0x40],
      "E tras el dword BETA_WOLF todo igual que v47")

print(f"\n===== TOTAL: {PASS} PASS / {FAIL} FAIL =====")
sys.exit(1 if FAIL else 0)
