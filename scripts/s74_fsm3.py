#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm3.py — S74 parte 3:
1) 0x3515f8b0 — presunto getter de DURACION de animacion (retail).
2) 0x3515ef30 — getter de id de animacion.
3) Resolver thunks [0x354be278], [0x354be274], [0x354be050], [0x354be264],
   [0x354be26c], [0x354be4c8], [0x354be524] (a que funcion saltan).
4) Census de lectores de [reg+0x5bc] (timer cadencia) en .text.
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

def disasm(start_va, n_bytes, title=""):
    print(f"--- {title} 0x{start_va:08X}..0x{start_va+n_bytes:08X} ---")
    o = va2off(start_va)
    for ins in md.disasm(data[o:o + n_bytes], start_va):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:<8s} {ins.op_str}")

# [1] resolver thunks: dword en 0x354be2xx apunta a un jmp/call thunk
print("===== [1] Resolucion de thunks =====")
for thunk in (0x354be050, 0x354be264, 0x354be268, 0x354be26c, 0x354be270,
              0x354be274, 0x354be278, 0x354be4c8, 0x354be524, 0x354be074,
              0x354be078, 0x354be2a4):
    off = va2off(thunk)
    target = struct.unpack_from("<I", data, off)[0]
    # disas the target (usually a jmp to real fn or the real fn)
    try:
        t2 = va2off(target)
        first = data[t2:t2+16]
        ins_list = list(md.disasm(first, target))
        if ins_list and ins_list[0].mnemonic == "jmp":
            real = int(ins_list[0].op_str, 16)
            print(f"  [{thunk:08X}] -> 0x{target:08X} -> jmp 0x{real:08X} (fn real)")
        else:
            print(f"  [{thunk:08X}] -> 0x{target:08X} (fn directa: "
                  f"{ins_list[0].mnemonic} {ins_list[0].op_str if ins_list else ''})")
    except Exception as e:
        print(f"  [{thunk:08X}] -> 0x{target:08X} ({e})")

# [2] getter de duracion de animacion
disasm(0x3515f8b0, 0xC0, "[2] 0x3515f8b0 getter DURACION de animacion")
print()
disasm(0x3515ef30, 0x80, "[3] 0x3515ef30 getter ID de animacion")

# [4] census lectores de [reg+0x5bc]
print("\n===== [4] Lectores de [reg+0x5bc] (timer cadencia FireOrHit) en .text =====")
raw = data[TXT_OFF:TXT_OFF + TXT_SZ]
cnt = 0
for ins in md.disasm(raw, TXT_VA):
    if "0x5bc" in ins.op_str and ins.mnemonic in ("fld", "mov", "fcomp", "fcom", "fsub", "fadd", "cmp", "push"):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:<8s} {ins.op_str}")
        cnt += 1
print(f"  total: {cnt}")
