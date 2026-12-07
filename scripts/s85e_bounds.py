#!/usr/bin/env python3
"""S85e — resolve function boundaries: xrefs to table path strings
(esp. Bin\\Buddy2.dll), prologues at 0x43EA10 vs 0x43F2B0, and where the
per-entry blocks + verdict live."""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
BASE = 0x400000
data = open(f"{R}/rix.exe", "rb").read()
pe = pefile.PE(f"{R}/rix.exe")
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

# table strings and their VAs (from the dump)
targets = {
    0x601334: "HASH amp11lib",   0x601358: "PATH Bin\\amp11lib.dll",
    0x601368: "HASH Buddy2",     0x60138C: "PATH Bin\\Buddy2.dll",
    0x60139C: "next",            0x6013C4: "PATH Bin\\BugTrap.dll",
    0x6013F8: "PATH dbghelp",    0x6015DC: "PATH Bin\\msvcr100.dll",
    0x601678: "PATH unicows",    0x6016E0: "PATH vorbisfile",
}
text = data[0x1000:0x1FD600]
print("=== xrefs (push imm / mov imm) to table strings ===")
for va, lbl in sorted(targets.items()):
    pat = struct.pack("<I", va)
    start = 0
    while True:
        i = text.find(pat, start)
        if i < 0:
            break
        print(f"  code 0x{BASE+0x1000+i:08X} -> {lbl} (0x{va:08X})")
        start = i + 1

# exact strings at those VAs
def rva_str(rva):
    end = data.find(b"\x00", rva)
    return data[rva:end].decode(errors="replace")
for va in (0x601368, 0x60138C, 0x60139C):
    print(f"string @0x{va:08X}: {rva_str(va-BASE)!r}")

# prologue comparison
def dis(off, length, title):
    print(f"\n=== {title} ===")
    pos = 0
    while pos < length:
        got = 0
        for insn in md.disasm(data[off+pos:off+length], BASE+off+pos):
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}")
            got += insn.size
        if got == 0: pos += 1
        else: pos += got

dis(0x3EA10, 0x60, "0x43EA10 prologue")
dis(0x3F2B0, 0x30, "0x43F2B0 prologue")
# bytes just before 0x43EA10 — is there a ret+padding?
print("\n=== raw bytes 0x43E9C0..0x43EA20 ===")
for row in range(0x3E9C0, 0x3EA20, 16):
    chunk = data[row:row+16]
    print(f"  0x{BASE+row:08X}  {chunk.hex(' ')}")
