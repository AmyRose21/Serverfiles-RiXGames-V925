#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v47_static_verify.py — S77: bateria estatica compacta para v47.
v47 = v46 con SOLO el dword BETA_CLOCK 2.0 -> 1.10 (4 bytes). v46 ya paso
24/24; aqui se verifica que el cambio es EXACTAMENTE ese y que todo lo
demas sigue byte-identico, incluido el cave nuevo (2 fdiv, deltas, gate).
"""
import struct, hashlib, sys
import pefile, capstone

BASE = "/home/z/my-project/work/s76/entitiesmp_v46.dll"
V47 = "/home/z/my-project/work/s77/entitiesmp_v47.dll"
TIMER_A_FILE = 0x6EF400
BETA_FILE = 0x6EF450
MULT_FILE = 0x6EF268
WOLF_TIMER_FILE = 0x6EF600

base = open(BASE, "rb").read()
data = open(V47, "rb").read()

PASS = FAIL = 0
def check(cond, msg):
    global PASS, FAIL
    if cond: PASS += 1; print(f"  [PASS] {msg}")
    else: FAIL += 1; print(f"  [FAIL] {msg}")

print(f"v46 MD5 {hashlib.md5(base).hexdigest()} | v47 MD5 {hashlib.md5(data).hexdigest()}")

check(len(data) == len(base) == 0x6EFC00, "A mismo tamanio 0x6EFC00")
pe = pefile.PE(data=data)
exp2 = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".exp2"][0]
check(exp2.Misc_VirtualSize == 0x13000 and data[0x288:0x2A0] == base[0x288:0x2A0],
      "A header intacto")

regs = [i for i in range(len(base)) if data[i] != base[i]]
check(regs == [0x6EF450, 0x6EF451, 0x6EF452, 0x6EF453],
      f"B diff == exactamente el dword BETA ({len(regs)} bytes)")

bv = struct.unpack_from("<f", data, BETA_FILE)[0]
check(abs(bv - 1.10) < 1e-6, f"C BETA_CLOCK = {bv} (clock = len/(1.35x1.10) = 90.9% del anim)")
check(abs(struct.unpack_from('<f', data, MULT_FILE)[0] - 1.35) < 1e-6, "C MULT sigue 1.35")

cave = data[TIMER_A_FILE:TIMER_A_FILE + 63]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
ins = list(md.disasm(cave, 0x359BB800))
fdivs = [i for i in ins if i.mnemonic == "fdiv"]
check(len(ins) == 17 and len(fdivs) == 2, f"C cave intacto: 17 insns, 2 fdiv")
check(ins[0].mnemonic == "cmp" and "0x9c" in ins[0].op_str and "0x38ac" in ins[0].op_str,
      "C gate [ecx+0x38ac]==0x9C intacto")
check(ins[-1].mnemonic == "jmp" and int(ins[-1].op_str, 16) == 0x353FD4FA,
      "C tail-jmp al thunk SetTimerAfter intacto")
movs = [i for i in ins if i.mnemonic == "mov" and i.op_str.startswith("eax, dword ptr [eax")]
pops = [i for i in ins if i.mnemonic == "pop" and i.op_str == "eax"]
deltas = [struct.unpack("<i", cave[m.address - 0x359BB800 + 2:m.address - 0x359BB800 + 6])[0] for m in movs]
tgts = [pops[i].address + deltas[i] for i in range(2)]
check(tgts == [0x359BB668, 0x359BB850],
      f"C deltas EIP intactos: -> 0x{tgts[0]:08X} (MULT) y 0x{tgts[1]:08X} (BETA)")

check(data[WOLF_TIMER_FILE:WOLF_TIMER_FILE + 0x60] == base[WOLF_TIMER_FILE:WOLF_TIMER_FILE + 0x60],
      "D cave de timer del LOBO byte-identico")
check(data[0x6EF800:0x6EFC00] == base[0x6EF800:0x6EFC00],
      "D CAVE_C_NDEDUP + CAVE_D_ANGEL byte-identicos")
site_ok = True
for site, tgt in ((0x351A96C7, 0x359BBE00), (0x351A9940, 0x359BBE00),
                  (0x35158623, 0x359BB800), (0x35158AEA, 0x359BB800)):
    off = site - 0x35000C00
    t = site + 5 + struct.unpack("<i", data[off + 1:off + 5])[0]
    if data[off:off + 5] != base[off:off + 5] or t != tgt: site_ok = False
check(site_ok, "D los 4 sites (2 strike boss + 2 timer angel) intactos -> sus caves")

reloc = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".reloc"][0]
r, r_end, bad = reloc.PointerToRawData, reloc.PointerToRawData + reloc.SizeOfRawData, []
while r < r_end - 8:
    page, blk = struct.unpack_from("<II", data, r)
    if blk == 0: break
    for k in range(r + 8, r + blk, 2):
        e = struct.unpack_from("<H", data, k)[0]
        if e >> 12:
            rva = page + (e & 0xFFF)
            if 0x359BB800 <= 0x35000000 + rva <= 0x359BB854: bad.append(rva)
    r += blk
check(not bad, f"D 0 relocs en el rango ({len(bad)})")

print(f"\n===== TOTAL: {PASS} PASS / {FAIL} FAIL =====")
sys.exit(1 if FAIL else 0)
