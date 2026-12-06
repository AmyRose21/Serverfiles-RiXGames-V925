#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm6.py — S74 parte 6:
1) Todos los call [0x354be278] (SetTimerAfter) en la region angel
   0x35157300-0x3515A000, con contexto de donde viene el argumento.
2) Dump del final del handler Attack_02 (0x35158670..) para ver su SetTimerAfter
   y donde lanza las espadas.
3) Census global de readers de [reg+0x5bc] (timer FireOrHit).
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s73/entitiesmp_v42.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA, TXT_OFF, TXT_SZ = IMG + TXT.VirtualAddress, TXT.PointerToRawData, TXT.SizeOfRawData

# [1] census SetTimerAfter en region angel (saltando padding int3)
print("===== [1] SetTimerAfter ([0x354be278]) en region angel 0x35157300-0x3515A000 =====")
o, n = va2off(0x35157300), 0x3515A000 - 0x35157300
blob = data[o:o+n]
ins_list = []
pos, base = 0, 0x35157300
while pos < len(blob):
    got = list(md.disasm(blob[pos:], base + pos))
    if not got:
        # avanzar hasta la siguiente zona decodificable (saltar padding 0xCC/0x90)
        pos += 1
        continue
    ins_list.extend(got)
    pos += sum(len(g.bytes) for g in got)
sites = []
for i, ins in enumerate(ins_list):
    if ins.mnemonic == "call" and ins.op_str == "dword ptr [0x354be278]":
        sites.append(ins.address)
        ctx = ins_list[max(0, i-8):i]
        print(f"  SetTimerAfter @0x{ins.address:08X}:")
        for c in ctx:
            print(f"      0x{c.address:08X}: {c.mnemonic:<8s} {c.op_str}")

# [2] census readers [reg+0x5bc] en TODO .text
print("\n===== [2] instrucciones con [reg+0x5bc] en .text =====")
raw = data[TXT_OFF:TXT_OFF + TXT_SZ]
cnt = 0
for ins in md.disasm(raw, TXT_VA):
    if "0x5bc" in ins.op_str:
        print(f"  0x{ins.address:08X}: {ins.mnemonic:<8s} {ins.op_str}")
        cnt += 1
print(f"  total: {cnt}")

# [3] todos los call a 0x3515f8b0 (GetAnimLength wrapper) en region angel
print("\n===== [3] llamadas a GetAnimLength(0x3515f8b0) en region angel =====")
for i, ins in enumerate(ins_list):
    if ins.mnemonic == "call" and ins.op_str == "0x3515f8b0":
        print(f"  @0x{ins.address:08X}")
