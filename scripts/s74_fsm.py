#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm.py — S74: entender la salida del estado de ataque de la familia angel.
1) Funcion que contiene los 2 sites de anim de ataque (0x351585A7/0x351586F4):
   dump completo con contexto.
2) Consumidor de [reg+0x7e0] (s15 recovery -> FSM transition delay) alrededor
   de 0x3519d6a8: dump de la funcion que lo usa.
3) Lectores de [reg+0x5bc] (timer de cadencia FireOrHit) para ver quien expira
   el estado de ataque.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s73/entitiesmp_v42.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA, TXT_OFF, TXT_SZ = IMG + TXT.VirtualAddress, TXT.PointerToRawData, TXT.SizeOfRawData
raw = data[TXT_OFF:TXT_OFF + TXT_SZ]

def find_func_start(va, back=0x800):
    """Heuristica: retrocede hasta un prologo tipico (push ebx/esi/edi o sub esp)."""
    off = va2off(va)
    best = None
    for d in range(0, back, 1):
        o = off - d
        b = data[o:o+3]
        # prologos comunes: 53 56 57 (push ebx,esi,edi), 55 8B EC (push ebp;mov ebp,esp),
        # 56 8B F1 (push esi; mov esi,ecx), 6A FF 68 (push -1; push ...)
        if b[:3] == b"\x55\x8b\xec" or b[:2] == b"\x56\x8b" or b[:3] == b"\x53\x56\x57" \
           or b[:3] == b"\x6a\xff\x68" or b[:2] == b"\x57\x8b" or b[:2] == b"\x53\x8b":
            best = o
            break
    return best

def disasm_range(start_va, end_va, mark_addrs=()):
    o = va2off(start_va)
    for ins in md.disasm(data[o:va2off(end_va)], start_va):
        tag = ""
        if ins.address in mark_addrs:
            tag = "   <<<<<<"
        print(f"  0x{ins.address:08X}: {ins.mnemonic:<8s} {ins.op_str}{tag}")

print("===== [A] Funcion con los 2 sites de anim de ataque (0x351585A7 / 0x351586F4) =====")
fs = find_func_start(0x35158557)   # un poco antes del primer site
start_va = IMG + TXT.VirtualAddress + (fs - TXT_OFF)
print(f"(funcion detectada ~0x{start_va:08X}; dump 0x{start_va:08X}..0x35158800)")
disasm_range(start_va, 0x35158800, mark_addrs=(0x351585A7, 0x351586F4))
