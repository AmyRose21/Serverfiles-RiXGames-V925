#!/usr/bin/env python3
"""S85b — full body of the second check 0x43F2B0 + its strings + IAT data
imports + the expected-fingerprint getter 0x433850 + global 0x672720 init."""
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
        for insn in md.disasm(data[off + pos: off + length], BASE + off + pos):
            ann = ""
            # call/jmp [IAT]
            if insn.mnemonic in ("call", "jmp") and "dword ptr [0x" in insn.op_str:
                try:
                    va = int(insn.op_str.split("[")[1].rstrip("]"), 16)
                    if va in iat:
                        ann = f"   ; {iat[va]}"
                except Exception:
                    pass
            # push imm that is an rdata string
            if insn.mnemonic == "push" and insn.op_str.startswith("0x"):
                try:
                    v = int(insn.op_str, 16)
                    if 0x601000 <= v < 0x690000:
                        s = rva_str(v - BASE)
                        if s and all(32 <= ord(c) < 127 for c in s[:40]) and len(s) >= 2:
                            ann = f'   ; "{s[:48]}"'
                except Exception:
                    pass
            # mov reg, [IAT data]
            if "dword ptr [0x" in insn.op_str and insn.mnemonic in ("mov", "lea"):
                try:
                    va = int(insn.op_str.split("[")[1].split("]")[0].split("+")[0], 16)
                    if va in iat:
                        ann += f"   ; DATA {iat[va]}"
                except Exception:
                    pass
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0:
            pos += 1
        else:
            pos += got

print("IAT 0x5FE428 ->", iat.get(0x5FE428))
print("IAT 0x5FE568 ->", iat.get(0x5FE568))
print("string @0x6010A2:", repr(rva_str(0x2010A2)))

# full 0x43F2B0 (until we see a ret, max 0x600 bytes)
dis(0x3F2B0, 0x600, "fn 0x43F2B0 FULL (second check)")

# the expected getter
dis(0x33850, 0xC0, "fn 0x433850 (expected-string getter, ecx=0x672720)")

print("\n=== refs to global 0x672720 (who writes the expected fingerprint?) ===")
text = data[0x1000:0x1FD600]
pat = struct.pack("<I", 0x672720)
start = 0
while True:
    i = text.find(pat, start)
    if i < 0:
        break
    print(f"  ref at 0x{BASE+0x1000+i:08X}")
    start = i + 1

print("\n=== string 0x6010A2 region dump (0x201060..0x2010C0) ===")
for row in range(0x201060, 0x2010C0, 16):
    chunk = data[row:row+16]
    print(f"  0x{row:06X}  {chunk.hex(' ')}  {''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}")
