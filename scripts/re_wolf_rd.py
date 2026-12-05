#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_wolf_rd.py — S68 paso 3: desensamblar el ReceiveDamage del BerserkerWolf
(0x3517cd20) y ver QUE rutas de dolor tiene (el censo S66 no lo listaba como
caller directo — puede delegar en otro RD).

Tambien: referencias al VA de su vtable (0x354e694c) en todo el binario.
"""
import pefile, struct
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

PAIN = {0x35175690: "STAGGER-A (pain anim+knockdown)",
        0x35167f80: "TRIED",
        0x35168220: "ACIDPOISON",
        0x351680c0: "WEAKENING",
        0x35175410: "STUN-B"}

def disas(va, n_instr=400, label=""):
    off = rva2off(va - ib)
    print(f"===== {label} @ VA 0x{va:08x} (RVA 0x{va-ib:06x}, file 0x{off:06x}) =====")
    code = data[off: off + n_instr * 8]
    calls = {}
    rets = []
    count = 0
    for ins in md.disasm(code, va):
        count += 1
        if count > n_instr:
            break
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            tgt = int(ins.op_str, 16)
            calls.setdefault(tgt, []).append(f"{ins.mnemonic}@0x{ins.address:08x}")
        if ins.mnemonic == "ret":
            rets.append(f"ret@0x{ins.address:08x}" + (f" {ins.op_str}" if ins.op_str else ""))
        if ins.mnemonic in ("int3", "int1") or (ins.mnemonic == "ret" and len(rets) > 1):
            print(f"  [fin tras {count} instrs]")
            break
    print(f"  instrucciones: ~{count}, rets: {rets[:6]}")
    print("  calls/jmps directos:")
    for tgt, sites in sorted(calls.items()):
        tag = PAIN.get(tgt, "")
        if tag or len(sites) <= 4:
            print(f"    -> 0x{tgt:08x} {tag} x{len(sites)}: {', '.join(sites[:6])}")
        else:
            print(f"    -> 0x{tgt:08x} {tag} x{len(sites)}")
    return calls

# RD del berserker
calls_b = disas(0x3517cd20, 400, "CNpcBerserkerWolf::ReceiveDamage")

# RD del GoldenWolf y WhiteWolf (referencia para comparar)
disas(0x35169030, 400, "CNpcGoldenWolf::ReceiveDamage")
disas(0x35171dd0, 400, "CNpcWhiteWolf::ReceiveDamage")

print("\n===== REFERENCIAS AL VA DE LA VTABLE BERSERKER (0x354e694c) =====")
needle = struct.pack("<I", 0x354e694c)
pos = 0
while True:
    i = data.find(needle, pos)
    if i < 0:
        break
    for s in pe.sections:
        if s.PointerToRawData <= i < s.PointerToRawData + s.SizeOfRawData:
            rva = s.VirtualAddress + (i - s.PointerToRawData)
            print(f"  file 0x{i:06x} RVA 0x{rva:06x} seccion {s.Name.decode(errors='replace').rstrip(chr(0))}  (contexto dword: 0x{struct.unpack('<I', data[max(0,i-4):i])[0]:08x} / 0x{struct.unpack('<I', data[i+4:i+8])[0]:08x})")
    pos = i + 1

print("\n===== REFERENCIAS AL VA DEL RD BERSERKER (0x3517cd20) =====")
needle = struct.pack("<I", 0x3517cd20)
pos = 0
while True:
    i = data.find(needle, pos)
    if i < 0:
        break
    for s in pe.sections:
        if s.PointerToRawData <= i < s.PointerToRawData + s.SizeOfRawData:
            rva = s.VirtualAddress + (i - s.PointerToRawData)
            print(f"  file 0x{i:06x} RVA 0x{rva:06x} seccion {s.Name.decode(errors='replace').rstrip(chr(0))}")
    pos = i + 1
