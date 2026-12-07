#!/usr/bin/env python3
"""S85d — clean disassembly: end/verdict of 0x43F2B0, hash fn 0x43C780,
transform 0x43E4B0, and the Buddy2.dll entry block with full context."""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
BASE = 0x400000
data = open(f"{R}/rix.exe", "rb").read()
pe = pefile.PE(f"{R}/rix.exe")
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else f"ORD{imp.ordinal}"
        iat[imp.address] = f"{dll}!{nm}"

def rva_str(rva):
    end = data.find(b"\x00", rva)
    if end < 0: end = rva + 64
    return data[rva:end].decode(errors="replace")

def annotate(insn):
    ann = ""
    if insn.mnemonic in ("call", "jmp") and "dword ptr [0x" in insn.op_str:
        try:
            va = int(insn.op_str.split("[")[1].rstrip("]"), 16)
            if va in iat: ann = f"   ; {iat[va]}"
        except Exception: pass
    for tok in insn.op_str.replace(",", " ").split():
        if tok.startswith("0x"):
            try:
                v = int(tok, 16)
                if 0x601000 <= v < 0x601760:
                    s = rva_str(v - BASE)
                    if s and len(s) >= 3 and all(32 <= ord(c) < 127 for c in s[:44]):
                        ann += f'   ; "{s[:44]}"'
            except Exception: pass
    return ann

def dis(off, length, title, mark=()):
    print(f"\n=== {title} ===")
    pos = 0
    while pos < length:
        got = 0
        for insn in md.disasm(data[off + pos: off + length], BASE + off + pos):
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{annotate(insn)}{m}")
            got += insn.size
        if got == 0: pos += 1
        else: pos += got

# 1) find function end: scan for ret instructions after 0x43F2B0
print("=== ret positions in 0x43F2B0..0x440600 ===")
pos = 0x3F2B0
while pos < 0x40600:
    got = 0
    for insn in md.disasm(data[pos:pos+0x40], BASE + pos):
        if insn.mnemonic in ("ret", "retf"):
            print(f"  ret at 0x{insn.address:08X}")
        got += insn.size
    if got == 0: pos += 1
    else: pos += got

# 2) the hash function and the transform (full)
dis(0x3C780, 0x1E0, "fn 0x43C780 (per-file hash compute)")
dis(0x3E4B0, 0xE0, "fn 0x43E4B0 (expected transform)")
