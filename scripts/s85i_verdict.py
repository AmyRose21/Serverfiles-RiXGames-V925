#!/usr/bin/env python3
"""S85i — THE VERDICT fn 0x43DF00 (checker obj + pair list -> bool) +
pair fns 0x4416F0 / 0x441D20. This decides pass/fail of the second check."""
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

def dis(off, length, title, mark=()):
    print(f"\n=== {title} ===")
    pos = 0
    while pos < length:
        got = 0
        for insn in md.disasm(data[off+pos:off+length], BASE+off+pos):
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
                        if 0x5D1000 <= v < 0x5D3000 or 0x601000 <= v < 0x602000:
                            s = rva_str(v - BASE)
                            if s and len(s) >= 3 and all(32 <= ord(c) < 127 for c in s[:44]):
                                ann += f'   ; "{s[:44]}"'
                    except Exception: pass
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0: pos += 1
        else: pos += got

dis(0x3DF00, 0x140, "VERDICT fn 0x43DF00 FULL")
dis(0x416F0, 0x60, "fn 0x4416F0 (pair make/compare?)")
dis(0x41D20, 0x60, "fn 0x441D20 (list push?)")
