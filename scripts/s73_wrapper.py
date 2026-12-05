#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_wrapper.py — S73: (1) disassemble 0x35172220 (name-based anim wrapper);
(2) census its call sites in the angel region; (3) dump table A fully to its end;
(4) verify sites 4/5's fns are reached ONLY via table A (state events 9/C).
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

def dis(va, n=0x100):
    return list(md.disasm(raw[va - TXT_VA:va - TXT_VA + n], va))

def rdstr(va):
    off = va2off(va)
    end = data.find(b"\0", off)
    return data[off:end].decode("latin1")

print("===== 0x35172220 (name-based anim wrapper?) =====")
for ins in dis(0x35172220, 0x120):
    extra = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        t = int(ins.op_str, 16)
        if t == 0x3516AC00: extra = " <== ChangeAnimation A"
        elif t == 0x3515EF30: extra = " <== GetAnimID"
    print(f"  0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}{extra}")
    if ins.mnemonic == "ret":
        break

# census E8 to 0x35172220 in angel region
print("\n===== call sites of 0x35172220 in 0x35150000-0x35164000 =====")
cnt = 0
for i in range(len(raw) - 5):
    if raw[i] == 0xE8:
        va = TXT_VA + i
        if not (0x35150000 <= va < 0x35164000):
            continue
        rel = struct.unpack_from("<i", raw, i + 1)[0]
        if va + 5 + rel == 0x35172220:
            # find the string pushed just before
            s = "?"
            for j in md.disasm(raw[i - 0x40:va - TXT_VA], va - 0x40):
                if j.mnemonic == "push" and j.op_str.startswith("0x35"):
                    try:
                        cand = rdstr(int(j.op_str, 16))
                        if cand.isprintable() and len(cand) > 1:
                            s = cand
                    except Exception:
                        pass
            print(f"  site 0x{va:08X} (anim {s!r})")
            cnt += 1
print(f"  total: {cnt}")

# dump table A until end
print("\n===== TABLE A full dump (16-byte entries: fn, tag, event, next) =====")
off = va2off(0x356339C8)
i = 0
while True:
    fn, tag, ev, nxt = struct.unpack_from("<IIII", data, off + 16 * i)
    if fn == 0:
        print(f"  [end at entry {i}]")
        break
    print(f"  [{i:2d}] fn 0x{fn:08X} tag 0x{tag:08X} event 0x{ev:08X} next 0x{nxt:08X}")
    i += 1
    if i > 60:
        print("  ... (stopping at 60)")
        break
