#!/usr/bin/env python3
"""S85h — find 0x43F2B0's real end + verdict: scan for E8 targets after
0x43F2B0 (next function starts), then disassemble the tail after the
vorbisfile entry block (0x4409F0..)."""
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

text = data[0x1000:0x1FD600]

# 1) E8/E9 call targets in (0x43F2B0, 0x441800] = candidate function starts
targets = set()
for i in range(len(text) - 5):
    if text[i] in (0xE8, 0xE9):
        rel = struct.unpack("<i", text[i+1:i+5])[0]
        tgt = BASE + 0x1000 + i + 5 + rel
        if 0x43F2B1 <= tgt < 0x441800:
            targets.add(tgt)
print("=== function starts (E8/E9 targets) in (0x43F2B0, 0x441800) ===")
for t in sorted(targets):
    print(f"  0x{t:08X}")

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
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0: pos += 1
        else: pos += got

# 2) raw epilogue search in 0x4409F0..0x441800
print("\n=== epilogue patterns in 0x4409F0..0x441800 ===")
for pat, name in [(b"\x8b\xe5\x5d\xc3", "mov esp,ebp; pop ebp; ret"),
                  (b"\x8b\xe5\x5d\xc2", "mov esp,ebp; pop ebp; ret N"),
                  (b"\xc9\xc3", "leave;ret")]:
    i = 0x409F0
    while True:
        i = data.find(pat, i, 0x41800)
        if i < 0: break
        extra = ""
        if name.endswith("N"):
            extra = f" N={data[i+4]:02X} {data[i+5]:02X}"
        print(f"  {name} at 0x{BASE+i:08X}{extra}")
        i += 1

# 3) disassemble the tail: from vorbisfile block onward
dis(0x409E0, 0x1A0, "TAIL of 0x43F2B0: after vorbisfile entry (0x4409E0..)")
