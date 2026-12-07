#!/usr/bin/env python3
"""S88i — gamemp.dll: locate 'ETRSsay: ' / 'ETRSno messages' / CON_GetLastLine
users and disassemble them -> the ChatWindow renderer.
"""
import os
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
md = Cs(CS_ARCH_X86, CS_MODE_32)

p = pefile.PE(os.path.join(REPO, "gamemp.dll"))
BASE = p.OPTIONAL_HEADER.ImageBase
d = open(os.path.join(REPO, "gamemp.dll"), "rb").read()
p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
iat = {}
for entry in p.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.name:
            iat[imp.address] = imp.name.decode(errors="replace")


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
    while off < len(d) and len(out) < maxlen:
        c = d[off]
        if c == 0:
            break
        out.append(chr(c) if 32 <= c < 127 else f"\\x{c:02x}")
        off += 1
    return "".join(out)


# find the strings' VAs
targets = {}
for s in (b"ETRSsay: ", b"ETRSno messages", b"-> NOTICE: %s"):
    i = d.find(s)
    while i >= 0:
        # which section?
        for sec in p.sections:
            if sec.PointerToRawData <= i < sec.PointerToRawData + sec.SizeOfRawData:
                va = BASE + sec.VirtualAddress + (i - sec.PointerToRawData)
                targets[va] = s.decode(errors="replace")
        i = d.find(s, i + 1)
        if len(targets) > 8:
            break
print("string VAs:")
for va, s in targets.items():
    print(f"  0x{va:08X}  {s!r}")

text = next(s for s in p.sections if s.Name.rstrip(b"\0") == b".text")
tdata = d[text.PointerToRawData:text.PointerToRawData + text.SizeOfRawData]
tva = BASE + text.VirtualAddress


def find_refs(target_va):
    needle = struct.pack("<I", target_va)
    refs, i = [], 0
    while True:
        i = tdata.find(needle, i)
        if i < 0:
            break
        refs.append(tva + i)
        i += 1
    return refs


def disasm(va, size, label):
    print(f"\n--- {label} @ 0x{va:08X} ---")
    off = rva2off(va - BASE)
    for ins in md.disasm(d[off:off + size], va):
        extra = ""
        op = ins.op_str
        m = re.search(r"0x([0-9a-f]{8})", op)
        if m:
            v = int(m.group(1), 16)
            if v in iat:
                extra = f"   ; {iat[v]}"
            else:
                s2 = cstr(v)
                if s2 and len(s2) >= 3 and sum(ch.isalnum() for ch in s2) >= 2:
                    extra = f"   ; str {s2!r}"
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {op}{extra}")


for va, s in targets.items():
    refs = find_refs(va)
    print(f"\nxrefs to {s!r} (0x{va:08X}): {[hex(r) for r in refs]}")
    for r in refs:
        # walk back to function start (CC padding + 55 8B EC)
        off = rva2off(r - BASE)
        back = 0
        while back < 2000:
            if d[off - back - 1] == 0xCC and d[off - back] == 0x55 and d[off - back + 1] == 0x8B:
                break
            back += 1
        fstart = r - back if back < 2000 else r - 0x40
        print(f"  enclosing function ~0x{fstart:08X}")
        disasm(fstart, 700, f"func for {s!r}")
        break  # one function per string is enough
