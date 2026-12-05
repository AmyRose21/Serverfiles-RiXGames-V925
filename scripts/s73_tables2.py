#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_tables2.py — S73: xref the state-table bases + dump both tables fully, to
determine which family member runs each table (boss = AngelKnight1Exp clone).
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA = IMG + TXT.VirtualAddress
raw = data[TXT.PointerToRawData:TXT.PointerToRawData + TXT.SizeOfRawData]
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

def xrefs(target):
    out = []
    for s in pe.sections:
        sec = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
        base_va = IMG + s.VirtualAddress
        want = struct.pack("<I", target)
        pos = 0
        while True:
            pos = sec.find(want, pos)
            if pos < 0:
                break
            out.append(("dd", base_va + pos, s.Name.rstrip(b"\0").decode()))
            pos += 4
    for i in range(len(raw) - 5):
        if raw[i] in (0xE8, 0xE9):
            va = TXT_VA + i
            rel = struct.unpack_from("<i", raw, i + 1)[0]
            if va + 5 + rel == target:
                out.append(("call" if raw[i] == 0xE8 else "jmp", va, ".text"))
        # also: push imm32 / mov imm32 forms referencing the table
    # push imm32 (0x68) / mov r, imm32 (0xB8-0xBF) referencing target
    for i in range(len(raw) - 5):
        if raw[i] == 0x68 or 0xB8 <= raw[i] <= 0xBF:
            if struct.unpack_from("<I", raw, i + 1)[0] == target:
                kind = "push imm" if raw[i] == 0x68 else "mov imm"
                out.append((kind, TXT_VA + i, ".text"))
    return out

BASES = [0x356339C0, 0x356339C8, 0x35633C10, 0x35633C18,
         0x356338D8, 0x35633980, 0x35633B50, 0x35633BB0, 0x35633F70]
for b in BASES:
    xr = xrefs(b)
    print(f"table base 0x{b:08X}: {[(k, hex(a)) for k, a, s in xr] if xr else 'no refs'}")

# dump table A and B fully (stride 0x10, until implausible)
def dump_table(base, name, n=40):
    print(f"\n===== {name} @0x{base:08X} =====")
    off = va2off(base)
    for i in range(n):
        fn, flag = struct.unpack_from("<II", data, off + 8 * i)
        if fn == 0 and flag == 0:
            print(f"  [{i:2d}] 0x{fn:08X} 0x{flag:08X}  <== empty/end")
            break
        print(f"  [{i:2d}] fn 0x{fn:08X} flag 0x{flag:08X}")

dump_table(0x356339C8, "TABLE A (site2=entry0, Rise@4, Attack_01@8, Attack_02@11)")
dump_table(0x35633C18, "TABLE B (site7=entry0, Rise@4, Attack_01@8)")
