#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s74_fsm5.py — S74 parte 5: mapa completo de los 21 handlers de la FSM angel:
por cada handler: ChangeAnimation (cave 0x359bb600 u originales), getter id anim
(0x3515ef30), getter duracion (0x3515f8b0), SetTimerAfter ([0x354be278]),
strings de anim, y a que estados saltan (Jump con 0x45f00XX).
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

def read_str(va):
    try:
        o = va2off(va)
        s = data[o:o+64].split(b"\0")[0]
        return s.decode("latin1") if s else ""
    except Exception:
        return "?"

HANDLERS = [
    (0x045F0000, 0x35157320), (0x045F0001, 0x351573D0), (0x045F0002, 0x35157490),
    (0x045F0003, 0x35157560), (0x045F0004, 0x35157620), (0x045F0005, 0x351576E0),
    (0x045F0006, 0x351577A0), (0x045F0007, 0x35157820), (0x045F0008, 0x35158540),
    (0x045F0009, 0x35157890), (0x045F000A, 0x35157950), (0x045F000B, 0x35158670),
    (0x045F000C, 0x351579C0), (0x045F000D, 0x35157B10), (0x045F000E, 0x35157B80),
    (0x045F000F, 0x35157C10), (0x045F0010, 0x35157CC0), (0x045F0011, 0x35158120),
    (0x045F0012, 0x35157D30), (0x045F0013, 0x35157DE0), (0x045F0014, 0x35157E50),
]
SPECIALS = {
    0x359bb600: "CAVE_ANGEL(x1.35)",
    0x3516ac00: "ChangeAnimation_A", 0x3516ac70: "ChangeAnimation_B",
    0x3516ab20: "ChangeAnimation_C", 0x35172190: "ChangeAnimation_D",
    0x3515ef30: "GetAnimId", 0x3515f8b0: "GetAnimLength",
}

for ev, fn in HANDLERS:
    # extender hasta el siguiente handler conocido + 0x300 max
    nxt = min([f for e2, f in HANDLERS if f > fn] + [fn + 0x400])
    o = va2off(fn)
    n = nxt - fn
    code = data[o:o + n]
    tags = []
    strs = []
    jumps = []
    ins_list = list(md.disasm(code, fn))
    for ins in ins_list:
        # calls directos a funciones especiales
        if ins.mnemonic == "call":
            tgt = ins.op_str
            if tgt.startswith("0x"):
                t = int(tgt, 16)
                if t in SPECIALS:
                    tags.append(f"{SPECIALS[t]}@0x{ins.address:08X}")
        if ins.mnemonic == "call" and ins.op_str == "dword ptr [0x354be278]":
            tags.append(f"SetTimerAfter@0x{ins.address:08X}")
        if ins.mnemonic == "call" and ins.op_str == "dword ptr [0x354be050]":
            tags.append(f"Jump@0x{ins.address:08X}")
        # pushes de strings inmediatos (CTString ctor)
        if ins.mnemonic == "push" and ins.op_str.startswith("0x354"):
            v = int(ins.op_str, 16)
            if 0x354c6000 <= v <= 0x354c8000 or 0x354e4000 <= v <= 0x354e6000:
                s = read_str(v)
                if s and all(32 <= ord(c) < 127 for c in s) and len(s) > 2:
                    strs.append(f'"{s}"')
        # push de eventos 0x45f00XX (Jump)
        if ins.mnemonic == "push" and ins.op_str.startswith("0x45f"):
            jumps.append(ins.op_str)
        # seteo de campos de estado
        if ins.mnemonic == "mov" and ins.op_str.startswith("dword ptr [esi + 0x7"):
            tags.append(f"set {ins.op_str}")
    print(f"== ev 0x{ev:08X} handler 0x{fn:08X} ==")
    if tags: print("   calls: " + ", ".join(tags))
    if strs:  print("   strings: " + ", ".join(sorted(set(strs))))
    if jumps: print("   jumps(ev): " + ", ".join(sorted(set(jumps))))
    print()
