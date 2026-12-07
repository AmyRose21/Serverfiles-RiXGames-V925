#!/usr/bin/env python3
"""S91c — FASE 5 creature RE, pass 3 (rix.exe).

1. Full disasm of fn1 0x4127D0 (event creature handler) and fn2 0x412B10
   (player creature handler) - the message layouts.
2. Find all callers of SendToOtherClientReliable (IAT 0x5FE4EC) and the
   CNetMessage operator<< family - to locate the SEND side of the summon.
3. Check fn2's tail for the relay/broadcast.
"""
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
RIX = f"{R}/rix.exe"

pe = pefile.PE(RIX)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = []
for s in pe.sections:
    name = s.Name.decode().rstrip("\x00")
    secs.append((name, s.PointerToRawData, s.SizeOfRawData,
                 s.VirtualAddress, s.Misc_VirtualSize))
data = open(RIX, "rb").read()


def rva2off(rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None


iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    thunk = entry.struct.FirstThunk
    for i, imp in enumerate(entry.imports):
        slot = BASE + thunk + 4 * i
        nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
        iat[slot] = f"{dll}!{nm}"

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False
TEXT = None
for name, raw, rsz, rva, vsz in secs:
    if name == ".text":
        TEXT = (raw, rsz, rva)
TEXT_RAW, TEXT_RSZ, TEXT_RVA = TEXT
tdata = data[TEXT_RAW:TEXT_RAW + TEXT_RSZ]

calls_to_slot = {}


def disasm_range(va_start, va_end, title=""):
    print(f"\n  ---- {title} 0x{va_start:08X}..0x{va_end:08X} ----")
    off = rva2off(va_start - BASE)
    end = rva2off(va_end - BASE)
    code = data[off:end]
    for insn in md.disasm(code, va_start):
        note = ""
        m = re.match(r"^dword ptr \[(0x[0-9a-f]+)\]$", insn.op_str)
        if m and insn.mnemonic in ("call", "jmp"):
            s = int(m.group(1), 16)
            if s in iat:
                note = f"   ; {iat[s]}"
        print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}{note}")


print("=== 1. fn1 0x4127D0 FULL (event-creature handler) ===")
disasm_range(0x4128E6, 0x412B10, "fn1 tail (message build + send?)")

print("\n=== 2. fn2 0x412B10 FULL (player-creature handler) ===")
disasm_range(0x412B97, 0x412D10, "fn2 body 1")
disasm_range(0x412DD0, 0x412F60, "fn2 tail")

print("\n=== 3. all callers of SendToOtherClientReliable 0x5FE4EC ===")
pat = b"\xFF\x15" + struct.pack("<I", 0x5FE4EC)
site = 0
sends = []
while True:
    i = tdata.find(pat, site)
    if i < 0:
        break
    sends.append(BASE + TEXT_RVA + i)
    site = i + 1
print(f"  {len(sends)} sites: " + ", ".join(f"0x{v:08X}" for v in sends))
for v in sends:
    disasm_range(v - 0x50, v + 0x18, f"SendToOtherClientReliable caller @0x{v:08X}")

print("\n=== 4. CNetMessage operator<< users near creature code (0x412xxx) ===")
# find operator<< slot values (0x5FE574 = << byte) usage in 0x412600..0x413000
for m in re.finditer(rb"\xFF\x15\xEC\xFE\x5F\x00", tdata):
    pass

print("\nDONE")
