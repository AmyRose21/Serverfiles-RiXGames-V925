#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s73_classify.py — S73: classify the 10 angel-family ChangeAnimation sites.
For each: full containing-function disassembly, which vtables reference the
containing function (retail 0x354E4784 + clone 0x359A9000 + other family vtables),
and the anim/flags/event context to tag it (attack / idle / walk / die...).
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

SITES = [0x35156EC1, 0x35157358, 0x3515766B, 0x351585A7, 0x351586F4,
         0x351594A1, 0x351598C8, 0x35159BDB, 0x3515B346, 0x3515C04A]

def func_start(va):
    off = va - TXT_VA
    i = off
    while i > 0 and off - i < 0x8000:
        if raw[i - 1] == 0xCC and raw[i - 2] == 0xCC:
            j = i
            while raw[j - 1] == 0xCC:
                j -= 1
            return TXT_VA + j
        i -= 1
    return None

def dis(va, n=0x400):
    out = list(md.disasm(raw[va - TXT_VA:va - TXT_VA + n], va))
    return out

# who references each function? scan all vtable-like runs in .rdata/.data/.exp2
def vtable_refs(fn):
    refs = []
    for s in pe.sections:
        if s.Name.rstrip(b"\0") not in (b".rdata", b".data", b".exp2"):
            continue
        sec = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
        base_va = IMG + s.VirtualAddress
        want = struct.pack("<I", fn)
        pos = 0
        while True:
            pos = sec.find(want, pos)
            if pos < 0:
                break
            refs.append(base_va + pos)
            pos += 4
    return refs

def show_fn(fs, site, tag):
    print(f"\n===== {tag}: func 0x{fs:08X} (site 0x{site:08X}) =====")
    refs = vtable_refs(fs)
    print(f"  vtable refs: {['0x%x' % r for r in refs] if refs else 'NONE (called by code only)'}")
    d = dis(fs, 0x400)
    for ins in d:
        if ins.mnemonic in ("ret", "int3"):
            print(f"  0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}   <== end")
            break
        mark = "==>" if ins.address == site else "   "
        extra = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            if t == 0x3516AC00: extra = " <== ChangeAnimation A"
            elif t == 0x3515EF30: extra = " <== animID getter"
            elif t == 0x3515F8B0: extra = " <== ? (after A calls)"
        if "push 0x45f" in ins.mnemonic + " " + ins.op_str:
            extra += " <== ANGEL EVENT"
        print(f"  {mark} 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}{extra}")

for site in SITES:
    fs = func_start(site)
    show_fn(fs, site, f"site 0x{site:08X}")
