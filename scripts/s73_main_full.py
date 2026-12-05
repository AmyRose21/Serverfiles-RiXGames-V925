#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_main_full.py — S73: full disassembly (no early stop) of clone Main 0x359A9700
and retail Main 0x35158520; identify what the clone Main calls (esp. ChangeAnimation
variants A/B/C/D and the attack handlers) and the event-code remapping.
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

md = Cs(CS_ARCH_X86, CS_MODE_32)

CA_VARIANTS = {
    0x3516AC00: "ChangeAnimation A (J,K)",
    0x3516AC70: "ChangeAnimation B (J,K,M)",
    0x3516AB20: "ChangeAnimation C (CTString,1.0,M,M,speed)",
    0x35172190: "ChangeAnimation D (CTString,M)",
}

def dis_full(va, maxlen=0x900):
    off = va2off(va)
    out = []
    for ins in md.disasm(data[off:off + maxlen], va):
        out.append(ins)
    return out

def show(va, tag, maxlen=0x900):
    print(f"===== {tag} @0x{va:08X} =====")
    calls = []
    for ins in dis_full(va, maxlen):
        extra = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            tgt = int(ins.op_str, 16)
            extra = "   <== " + CA_VARIANTS.get(tgt, "")
            calls.append((ins.address, tgt))
        print(f"  0x{ins.address:08X}: {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}{extra}")
    print(f"\n  -- call targets --")
    seen = {}
    for a, t in calls:
        seen.setdefault(t, []).append(a)
    for t, lst in sorted(seen.items()):
        print(f"    0x{t:08X} x{len(lst)} from {['0x%x'%x for x in lst[:6]]}"
              f"{'...' if len(lst)>6 else ''}  {CA_VARIANTS.get(t,'')}")
    print()

show(0x35158520, "RETAIL Main vt[73] of CNpcAngelKnight1", 0x200)
show(0x359A9700, "CLONE Main vt[73] of NpcAngelKnight1Exp (boss)", 0x900)
