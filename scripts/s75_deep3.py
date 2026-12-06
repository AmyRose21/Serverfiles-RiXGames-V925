#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep3.py — S75: resolve IAT import names (unlock semantics), full disasm
of the STRIKE fn 0x3517fd80, dump the wolf runtime vtable 0x354e6b2c to find
Main, and find who calls the strike dispatcher region (0x3518108d) and the
Run player (0x35180a00).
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

# ---- 1) IAT resolution ----
iat_name = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            iat_name[imp.address] = f"{dll}!{imp.name.decode() if imp.name else imp.ordinal}"

print("=== IAT slots of interest ===")
for slot in (0x354be584, 0x354be5c4, 0x354be5c0, 0x354be308, 0x354be248,
             0x354be2a4, 0x354be28c, 0x354be288, 0x354be284, 0x354be354,
             0x354be07c, 0x354be074, 0x354be050, 0x354be268, 0x354be26c,
             0x354be270, 0x354be274, 0x354be278):
    print(f"  [{hex(slot)}] = {iat_name.get(slot, '???')}")

# ---- 2) full disasm of STRIKE fn 0x3517fd80 ----
print("\n=== STRIKE fn 0x3517fd80 (D-fn1) ===")
o = va2off(0x3517fd80)
for ins in md.disasm(data[o:o+0xE0], 0x3517fd80):
    t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
    if ins.mnemonic == "call":
        op = ins.op_str
        if op.startswith("dword ptr ["):
            try:
                slot = int(op.split("[")[1].rstrip("]"), 16)
                if slot in iat_name: t += f"   < {iat_name[slot]}"
            except ValueError: pass
        else:
            try:
                tgt = int(op, 16)
                if tgt == 0x35172190: t += "  <<< variant D wrapper"
                elif tgt == 0x3516ab20: t += "  <<< variant C worker"
                elif tgt == 0x3517fd80: t += "  <<< itself"
                else: t += f"  -> {hex(tgt)}"
            except ValueError: pass
    if ins.mnemonic == "push":
        try:
            v = int(ins.op_str, 16)
            # printable string?
            oo = va2off(v)
            if oo and 0x35000000 <= v < 0x35A00000:
                s = data[oo:oo+24].split(b"\x00")[0]
                if 3 <= len(s) <= 23 and all(32 <= c < 127 for c in s):
                    t += f'   ; "{s.decode()}"'
        except ValueError: pass
    print(t)

# ---- 3) wolf runtime vtable @ 0x354e6b2c ----
print("\n=== WOLF runtime vtable @0x354e6b2c (slots with wolf-region fns) ===")
o = va2off(0x354e6b2c)
for i in range(0, 0x150):
    fn = struct.unpack_from("<I", data, o + i*4)[0]
    if 0x3517c000 <= fn < 0x35184000:
        print(f"  vt[{i}] (0x354e6b2c+0x{i*4:X}) = {hex(fn)}")

# ---- 4) who calls 0x35180a00 (run player) / references strike dispatcher? ----
print("\n=== xrefs: E8 calls TO 0x35180a00 and vtable region 0x351809xx-0x351812xx ===")
for target in (0x35180a00,):
    callers = []
    tsec = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".text"][0]
    T_VA, T_RAW, T_SZ = tsec.VirtualAddress + IB, tsec.PointerToRawData, tsec.SizeOfRawData
    blob = data[T_RAW:T_RAW+T_SZ]
    for j in range(len(blob) - 5):
        if blob[j] == 0xE8:
            rel = struct.unpack_from("<i", blob, j+1)[0]
            if T_VA + j + 5 + rel == target:
                callers.append(T_VA + j)
    print(f"  call {hex(target)} from: {[hex(c) for c in callers]}")
