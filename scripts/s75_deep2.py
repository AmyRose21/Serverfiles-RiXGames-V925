#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep2.py — S75 ghost-attack: raw dump of the guard fn 0x35029af0,
variant C worker 0x3516ab20 (all bail paths), strike-state fn 0x3517d7c0
(ev 0x052C000D) and the full strike/run DISPATCHER fn (find real start).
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

def dump_raw(va, n):
    o = va2off(va)
    print(f"--- RAW {hex(va)}..{hex(va+n)} ---")
    blob = data[o:o+n]
    for i in range(0, len(blob), 16):
        chunk = blob[i:i+16]
        print(f"  {hex(va+i)}: {chunk.hex(' ')}")
    return blob

def disasm(start, end, note=""):
    print("=" * 76)
    print(f"DISASM {hex(start)}..{hex(end)} {note}")
    print("=" * 76)
    o = va2off(start)
    for ins in md.disasm(data[o:o + (end - start)], start):
        t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "call":
            try:
                tgt = int(ins.op_str, 16)
                if tgt == 0x3517fd80: t += "  <<< STRIKE 1 (sound+animD+hit)"
                elif tgt == 0x3517fec0: t += "  <<< STRIKE 2"
                elif tgt == 0x35180a00: t += "  <<< RUN/WALK player"
                elif tgt == 0x35172190: t += "  <<< variant D wrapper"
                elif tgt == 0x3516ab20: t += "  <<< variant C worker"
                elif tgt == 0x3515f8b0: t += "  <<< GetAnimLength"
                elif tgt == 0x3515ef30: t += "  <<< GetAnimID"
            except ValueError:
                pass
        print(t)

# 1) raw bytes of the guard fn
dump_raw(0x35029af0, 0x30)
disasm(0x35029af8, 0x35029b08, "guard fn body (post-jump)")
disasm(0x35029b10, 0x35029b20, "next fn (getter with fallback)")

# 2) variant C worker — all bail paths
disasm(0x3516ab20, 0x3516ac00, "variant C worker 0x3516ab20")
dump_raw(0x3516abf0, 0x20)

# 3) strike-state fn 0x3517d7c0 (ev 0x052C000D)
disasm(0x3517d7c0, 0x3517d860, "wolf strike state (ev 0x052C000D)")

# 4) find the real start of the strike/run dispatcher (contains 0x3518108d)
# walk back looking for the SEH prologue 'push ebp; mov ebp,esp; push -1; push <handler>'
o = va2off(0x3518108d)
pat = bytes.fromhex("558bec6aff")
start = None
for back in range(0, 0x1000):
    p = o - back
    if data[p:p+6] == pat:
        start = 0x3518108d - back
        break
print(f"\n[dispatcher] SEH-prologue start found: {hex(start) if start else 'NONE'}")
if start:
    disasm(start, start + 0x80, "dispatcher prologue")
