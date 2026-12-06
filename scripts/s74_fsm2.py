#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm2.py — S74 parte 2: la FSM post-ataque del angel.
1) Dump alrededor de 0x3519d6a8 (consumidor de [0x7e0] = s15 recovery).
2) Funcion contenedora completa.
3) Census de lectores/escritores de [reg+0x7dc] (estado FSM) y [reg+0x5bc]
   (timer cadencia) en .text.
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

def find_func_start(va, back=0xA00):
    off = va2off(va)
    for d in range(0, back, 1):
        o = off - d
        b = data[o:o+3]
        if b[:3] == b"\x55\x8b\xec" or b[:2] == b"\x56\x8b" or b[:3] == b"\x53\x56\x57" \
           or b[:3] == b"\x6a\xff\x68" or b[:2] == b"\x57\x8b" or b[:2] == b"\x53\x8b" \
           or b[:3] == b"\x83\xec\x2c":
            return o
    return None

def disasm(start_va, n_bytes, mark=()):
    o = va2off(start_va)
    for ins in md.disasm(data[o:o + n_bytes], start_va):
        tag = "   <<<<<<<<<<" if ins.address in mark else ""
        if ins.address in mark or True:
            print(f"  0x{ins.address:08X}: {ins.mnemonic:<8s} {ins.op_str}{tag}")

print("===== [B] Zona 0x3519d6a8 — consumidor de [0x7e0] (recovery s15) =====")
fs = find_func_start(0x3519d6a8)
fva = IMG + TXT.VirtualAddress + (fs - TXT_OFF)
print(f"funcion contenedora detectada ~0x{fva:08X}")
print("--- desde el inicio de la funcion hasta +0x140 despues de 0x3519d6a8 ---")
disasm(fva, (0x3519d6a8 + 0x140) - fva, mark=(0x3519d6a8,))
