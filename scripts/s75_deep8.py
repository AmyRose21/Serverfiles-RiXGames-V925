#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep8.py — S75 build-prep: (1) full raw+disasm of the RETAIL D wrapper
0x35172190 (clone source for CAVE_D_ANGEL) — exact bytes, the speed const,
the internal C call; (2) the boss Exp strike block: the fn containing
0x351a96c7 ('Attack_01') — find its fn start, its sound (PlaySoundA), its
call-site bytes; (3) same for 0x351a9940 ('Attack_02'); (4) the wolf CAVE_D's
internal C-call offset (to retarget); (5) the exact bytes at the wolf strike
[0x39d0] stores (0x3517fdfc, 0x3517ff34) for the CAVE_STRIKELEN hooks.
"""
import capstone, pefile, struct

DLL = "/home/z/my-project/work/s74/entitiesmp_v44.dll"
data = open(DLL, "rb").read()
pe = pefile.PE(data=data)
IB = pe.OPTIONAL_HEADER.ImageBase

def va2off(va):
    for s in pe.sections:
        base = s.VirtualAddress + IB
        if base <= va < base + max(s.Misc_VirtualSize, s.SizeOfRawData):
            if va - base < s.SizeOfRawData:
                return s.PointerToRawData + (va - base)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
IAT = {0x354be308: "CTString::CTString(copy)", 0x354be5c4: "IsAnimationPlaying",
       0x354be5c0: "NewClearState", 0x354be248: "CTString::dtor",
       0x354be584: "xHoppingMemory::get", 0x354be074: "CTString(char*)",
       0x354be524: "PlaySoundA", 0x354be264: "Set3DParameters",
       0x354be634: "?check634", 0x354be278: "SetTimerAfter", 0x354be050: "Jump"}

def disasm(start, end, note=""):
    print("=" * 74)
    print(f"DISASM {hex(start)}..{hex(end)} {note}")
    print("=" * 74)
    o = va2off(start)
    for ins in md.disasm(data[o:o + (end - start)], start):
        t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "call":
            op = ins.op_str
            if op.startswith("dword ptr [0x"):
                try:
                    slot = int(op.split("[")[1].rstrip("]"), 16)
                    if slot in IAT: t += f"   < {IAT[slot]}"
                except ValueError: pass
            else:
                try:
                    tgt = int(op, 16)
                    if tgt == 0x3516ab20: t += "   <<< variant C"
                    elif tgt == 0x3516ac00: t += "   <<< variant A"
                    elif tgt == 0x3515ef30: t += "   <<< GetAnimID"
                    elif 0x359bb400 <= tgt <= 0x359bbd00: t += "   <<< CAVE"
                except ValueError: pass
        if ins.mnemonic == "push":
            try:
                v = int(ins.op_str, 16)
                oo = va2off(v)
                if oo and 0x35400000 <= v < 0x35600000:
                    s = data[oo:oo+24].split(b"\x00")[0]
                    if 3 <= len(s) <= 23 and all(32 <= c < 127 for c in s):
                        t += f'   ; "{s.decode()}"'
            except ValueError: pass
        print(t)

def fn_start2(va):
    o = va2off(va)
    for back in range(0, 0x3000):
        p = o - back
        if p <= 0x400: return None
        if data[p-1] == 0xCC and data[p] != 0xCC:
            q = p
            while data[q] == 0x90: q += 1
            return q + 0x35000C00
    return None

# 1) retail D wrapper full
o = va2off(0x35172190)
print("--- RAW retail D wrapper 0x35172190 ---")
for i in range(0, 0x70, 16):
    print(f"  {hex(0x35172190+i)}: {data[o+i:o+i+16].hex(' ')}")
disasm(0x35172190, 0x35172200, "RETAIL D WRAPPER (clone source)")

# 2+3) boss strike fns
for site, name in ((0x351a96c7, "boss 'Attack_01' D-site"), (0x351a9940, "boss 'Attack_02' D-site")):
    fs = fn_start2(site)
    print(f"\n### {name} {hex(site)}: containing fn start = {hex(fs) if fs else None}")
    if fs:
        disasm(fs, site + 0x40, f"boss strike fn ({name})")

# 4) wolf CAVE_D internal C call
print("\n--- CAVE_D (wolf) internal calls ---")
o = va2off(0x359bb490)
for ins in md.disasm(data[o:o+0x80], 0x359bb490):
    t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
    if ins.mnemonic == "call" and not ins.op_str.startswith("dword"):
        tgt = int(ins.op_str, 16)
        t += f"   (cave+0x{ins.address-0x359bb490:02x})" + ("  <<< variant C" if tgt == 0x3516ab20 else "")
    print(t)

# 5) strike [0x39d0] store bytes
for site in (0x3517fdfc, 0x3517ff34):
    o = va2off(site - 8)
    print(f"\n--- bytes around {hex(site)} ---")
    print(f"  {data[o:o+20].hex(' ')}")
