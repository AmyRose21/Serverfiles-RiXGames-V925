#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_main_diff.py — S73: disassemble the clone Main (0x359A9700) vs retail Main
(0x35158520) and the clone vt[130] (0x359A9270) vs retail (0x35156280), and diff
them instruction-by-instruction to understand what the clone-creator changed
(probably event-code remapping 1120 -> 1216).
"""
import pefile, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rakion/work/s72/entitiesmp_v41.dll"
IMG = 0x35000000
data = open(DLL, "rb").read()
pe = pefile.PE(data=data, fast_load=True)
EXP2 = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".exp2"][0]
EXP2_VA = IMG + EXP2.VirtualAddress

def va2off(va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def dis(va, maxlen=0x800):
    """Disassemble until ret-and-plausible-end; return list of (va, bytes, text)."""
    off = va2off(va)
    out = []
    for ins in md.disasm(data[off:off + maxlen], va):
        out.append((ins.address, ins.bytes.hex(), ins.mnemonic + " " + ins.op_str))
        # stop at a ret followed by common padding (int3/0) that ends a function
        if ins.mnemonic == "ret" or (ins.mnemonic.startswith("ret")):
            nxt = data[off + (ins.address - va) + len(ins.bytes): off + (ins.address - va) + len(ins.bytes) + 1]
            if nxt in (b"\xcc", b"\x00"):
                break
    return out

def show(va, tag, maxn=400):
    print(f"===== {tag} @0x{va:08X} =====")
    for i, (a, b, t) in enumerate(dis(va)[:maxn]):
        print(f"  0x{a:08X}: {b:<24} {t}")
    print()

# quick: how far does each run
for va, tag in ((0x359A9700, "CLONE Main vt73"), (0x359A9270, "CLONE vt130")):
    d = dis(va)
    print(f"[{tag}] 0x{va:08X}: {len(d)} instrs until first ret+pad; ends at 0x{d[-1][0]:08X}")

for va, tag in ((0x35158520, "RETAIL Main vt73"), (0x35156280, "RETAIL vt130")):
    d = dis(va)
    print(f"[{tag}] 0x{va:08X}: {len(d)} instrs until first ret+pad; ends at 0x{d[-1][0]:08X}")

# diff clone Main vs retail Main (semantic: same bytes except immediates?)
def dump_raw(va, n):
    off = va2off(va)
    return data[off:off + n]

c, r = dump_raw(0x359A9700, 0x600), dump_raw(0x35158520, 0x600)
same = sum(1 for a, b in zip(c, r) if a == b)
print(f"\n[diff] first 0x600 bytes of clone-Main vs retail-Main: {same}/0x600 equal")
# find where they diverge
for i in range(min(len(c), len(r))):
    if c[i] != r[i]:
        print(f"  first diff at +0x{i:X} (clone {c[i:i+8].hex()} vs retail {r[i:i+8].hex()})")
        break
c, r = dump_raw(0x359A9270, 0x200), dump_raw(0x35156280, 0x200)
same = sum(1 for a, b in zip(c, r) if a == b)
print(f"[diff] first 0x200 bytes of clone-vt130 vs retail-vt130: {same}/0x200 equal")
for i in range(min(len(c), len(r))):
    if c[i] != r[i]:
        print(f"  first diff at +0x{i:X} (clone {c[i:i+8].hex()} vs retail {r[i:i+8].hex()})")
        break
