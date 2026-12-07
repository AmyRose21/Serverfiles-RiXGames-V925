#!/usr/bin/env python3
"""S88e — disassemble Say / SayFromTo in gamemp.dll (the shell chat commands)
and find the ChatWindow vtable + methods.
"""
import os
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
MOD = os.path.join(REPO, "gamemp.dll")

p = pefile.PE(MOD)
BASE = p.OPTIONAL_HEADER.ImageBase
data = open(MOD, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)


def rva2off(rva):
    for s in p.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def cstr(va, maxlen=90):
    off = rva2off(va - BASE)
    if off is None:
        return None
    out = []
    while off < len(data) and len(out) < maxlen:
        c = data[off]
        if c == 0:
            break
        out.append(chr(c) if 32 <= c < 127 else f"\\x{c:02x}")
        off += 1
    return "".join(out)


# IAT (engine.dll imports) for symbol annotations
iat = {}
p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
for entry in p.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode(errors="replace").lower()
    for imp in entry.imports:
        if imp.name:
            iat[imp.address] = imp.name.decode(errors="replace")

text = next(s for s in p.sections if s.Name.rstrip(b"\0") == b".text")
tdata = data[text.PointerToRawData:text.PointerToRawData + text.SizeOfRawData]
tva = BASE + text.VirtualAddress


def iat_name(va):
    return iat.get(va)


def disasm(va, size, label=""):
    print(f"\n--- {label} @ 0x{va:08X} ---")
    off = rva2off(va - BASE)
    if off is None:
        print("  <no section>")
        return
    for ins in md.disasm(data[off:off + size], va):
        extra = ""
        op = ins.op_str
        # annotate calls/jmps to IAT via call dword [0x...]
        if "dword ptr [" in op and "0x" in op:
            m = re.search(r"0x([0-9a-f]{8})", op)
            if m:
                nm = iat_name(int(m.group(1), 16))
                if nm:
                    extra = f"   ; {nm}"
        if ins.mnemonic in ("call", "jmp") and op.startswith("0x"):
            t = int(op, 16)
            s2 = cstr(t)
            if s2:
                extra += f"   ; str? {s2!r}"
        if ins.mnemonic == "push" and op.startswith("0x"):
            try:
                v = int(op, 16)
                s2 = cstr(v)
                if s2 and len(s2) > 2:
                    extra += f"   ; str {s2!r}"
            except ValueError:
                pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {op}{extra}")


def find_refs(target_va):
    """find absolute dword refs (push imm32 / mov imm) to target in .text"""
    needle = struct.pack("<I", target_va)
    refs = []
    start = 0
    while True:
        i = tdata.find(needle, start)
        if i < 0:
            break
        refs.append(tva + i)
        start = i + 1
    return refs


for name, sva in (("SayFromTo", 0x10042AF8), ("Say", 0x10042B28)):
    print(f"\n==================== refs to '{name}' decl string ====================")
    for r in find_refs(sva):
        disasm(r - 80, 130, f"decl context @0x{r:08X}")

# ChatWindow vtable: TD at 0x100577B8, find COL (RVA ref), then vtable
TD = 0x100577B8
td_rva = TD - BASE
print(f"\n=== ChatWindow TypeDescriptor 0x{TD:08X} (RVA 0x{td_rva:X}) ===")
rdata = next(s for s in p.sections if s.Name.rstrip(b"\0") == b".rdata")
rddata = data[rdata.PointerToRawData:rdata.PointerToRawData + rdata.SizeOfRawData]
rdva = BASE + rdata.VirtualAddress
needle = struct.pack("<I", td_rva)
i = 0
cols = []
while True:
    i = rddata.find(needle, i)
    if i < 0:
        break
    cols.append(rdva + i)
    i += 1
print(f"  COL candidates (ptr to TD): {[hex(c) for c in cols]}")
for c in cols:
    col_va = c - 12  # TD offset inside COL
    # find vtable: a dword in .rdata whose value == col_va
    needle2 = struct.pack("<I", col_va)
    j = rddata.find(needle2)
    if j >= 0:
        vt = rdva + j + 4
        print(f"  COL 0x{col_va:08X} -> vtable 0x{vt:08X}")
        # dump vtable entries (function VAs) until zeros/out of .text
        off = rva2off(vt - BASE)
        k = 0
        while k < 40:
            fva = struct.unpack("<I", data[off + k * 4:off + k * 4 + 4])[0]
            if not (BASE + text.VirtualAddress <= fva < BASE + text.VirtualAddress + text.SizeOfRawData):
                print(f"     [{k}] 0x{fva:08X}  <not .text>")
                break
            print(f"     [{k}] 0x{fva:08X}")
            k += 1
        break
