#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_strings.py — S73: read the anim-name strings pushed near each of the 10
angel ChangeAnimation sites + full context for sites 4..10. Classification:
the site's anim NAME string (Attack_XX / IdleXX / Walk / Run / Die...).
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

def rdstr(va):
    off = va2off(va)
    end = data.find(b"\0", off)
    return data[off:end].decode("latin1")

TXT = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".text"][0]
TXT_VA = IMG + TXT.VirtualAddress
raw = data[TXT.PointerToRawData:TXT.PointerToRawData + TXT.SizeOfRawData]
md = Cs(CS_ARCH_X86, CS_MODE_32)

STRINGS = [0x354e4e80, 0x354e4e88, 0x354e4e98, 0x354e4f60, 0x354c6e90,
           0x354e4ff4, 0x354cca24]
print("[+] anim-name strings:")
for s in STRINGS:
    print(f"    0x{s:08X}: {rdstr(s)!r}")

def show(va, tag, before=0x70, after=0x40):
    print(f"\n===== {tag}: around 0x{va:08X} =====")
    start = va - TXT_VA - before
    for ins in md.disasm(raw[start:va - TXT_VA + after], va - before):
        mark = "==>" if ins.address == va else "   "
        extra = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            if t == 0x3516AC00: extra = " <== ChangeAnimation A"
            elif t == 0x3515EF30: extra = " <== GetAnimID(name)"
        if ins.mnemonic == "push" and ins.op_str.startswith("0x35"):
            try:
                s = rdstr(int(ins.op_str, 16))
                if s.isprintable() and len(s) > 2:
                    extra += f"   <== string {s!r}"
            except Exception:
                pass
        print(f"  {mark} 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}{extra}")

for va, tag in [(0x351585A7, "site 4"), (0x351586F4, "site 5"), (0x351594A1, "site 6"),
                (0x351598C8, "site 7"), (0x35159BDB, "site 8"), (0x3515B346, "site 9"),
                (0x3515C04A, "site 10")]:
    show(va, tag)
