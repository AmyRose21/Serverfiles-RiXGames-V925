#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_dispatch.py — S73: close the dispatch chain. (1) xref the table-A
registration record @0x35633B28 to find the FSM code that walks it;
(2) disassemble the dispatcher around 0x3516f140/0x351581e0 (retail Main flow)
to see the state lookup + state-fn call; (3) verify the 2 site bytes.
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

# raw record bytes around the table A end
print("[1] raw bytes 0x35633B20-0x35633B50 (table A end + registration):")
off = va2off(0x35633B20)
for va in range(0x35633B20, 0x35633B50, 4):
    print(f"    0x{va:08X}: 0x{struct.unpack_from('<I', data, off + (va-0x35633B20))[0]:08X}")

# xrefs to the registration record (dd or push/mov imm)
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
        if raw[i] in (0x68, 0xB8, 0xB9, 0xBA, 0xBB, 0xBE, 0xBF):
            if struct.unpack_from("<I", raw, i + 1)[0] == target:
                out.append(("imm", TXT_VA + i, ".text"))
        if raw[i] in (0xE8, 0xE9):
            va = TXT_VA + i
            rel = struct.unpack_from("<i", raw, i + 1)[0]
            if va + 5 + rel == target:
                out.append(("rel32", va, ".text"))
    return out

for t in (0x35633B28, 0x35633B30, 0x356339C0, 0x3565BBE8, 0x3565BBF0):
    print(f"\n[2] xrefs of 0x{t:08X}: {[(k, hex(a)) for k, a, s in xrefs(t)] or 'none'}")

# disassemble the likely dispatcher: find code referencing 0x35633B30 area
def show(va, n=0x100, tag=""):
    print(f"\n===== {tag} @0x{va:08X} =====")
    for ins in md.disasm(data[va2off(va):va2off(va) + n], va):
        extra = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            if t == 0x3516AC00: extra = " <== ChangeAnimation A"
            elif t == 0x3516F140 or t == 0x351581E0: extra = " <== Main-flow"
        print(f"  0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}{extra}")

show(0x3516F140, 0x60, "fn called by retail Main (0x3515852A)")
show(0x351581E0, 0xB0, "Main continuation (jmp target 0x35158536)")

# verify site bytes
print("\n[3] the 2 angel ATTACK site bytes (current, should be E8 -> 0x3516ac00):")
for site in (0x351585A7, 0x351586F4):
    o = va2off(site)
    b = data[o:o + 5]
    tgt = site + 5 + struct.unpack("<i", b[1:5])[0]
    print(f"    0x{site:08X} (file 0x{o:X}): {b.hex()} -> target 0x{tgt:08X} "
          f"{'OK variant A' if tgt == 0x3516AC00 else 'UNEXPECTED!'}")
