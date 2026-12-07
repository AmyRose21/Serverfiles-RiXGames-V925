#!/usr/bin/env python3
"""S91a — FASE 5 creature RE, pass 1 (rix.exe).

Goals:
 1. Locate the 'ReportUseInvalidCreature' string + its code xrefs -> the
    client summon-validation routine (to be neutralized from RiXGM).
 2. Find every caller of the engine import CreateEventCreature@CSessionState
    (IAT slot 0x5FE4E8, FF 15 call) -> the real summon path, its args and
    the gates (no-cell rounds, creature count limit).
 3. Inventory creature-related strings in rix.exe (cell/NPC keywords).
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


def off2rva(off):
    for name, raw, rsz, rva, vsz in secs:
        if raw <= off < raw + rsz:
            return name, rva + (off - raw)
    return None, None


def rva2off(rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None


# .text info
for name, raw, rsz, rva, vsz in secs:
    if name == ".text":
        TEXT_RAW, TEXT_RSZ, TEXT_RVA = raw, rsz, rva
tdata = data[TEXT_RAW:TEXT_RAW + TEXT_RSZ]

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

# ---------------------------------------------------- 1. the report string
print("=== 1. ReportUseInvalidCreature string + xrefs ===")
targets = {}
for m in re.finditer(rb"[\x20-\x7E]{6,}", data):
    s = m.group()
    off = m.start()
    if b"ReportUseInvalidCreature" in s or b"InvalidCreature" in s:
        sec, rva = off2rva(off)
        if rva:
            targets[BASE + rva] = (s, off, sec)
            print(f"  string @VA 0x{BASE + rva:08X} (file+0x{off:06X} {sec}): {s!r}")

for va in list(targets):
    pat = struct.pack("<I", va)
    start = 0
    while True:
        i = tdata.find(pat, start)
        if i < 0:
            break
        print(f"  xref: code @VA 0x{BASE + TEXT_RVA + i:08X} -> string 0x{va:08X}")
        start = i + 1

# --------------------------------------- 2. CreateEventCreature IAT callers
print("\n=== 2. callers of CreateEventCreature (IAT slot 0x5FE4E8) ===")
IAT_CEC = 0x5FE4E8
pat = b"\xFF\x15" + struct.pack("<I", IAT_CEC)
site = 0
cec_sites = []
while True:
    i = tdata.find(pat, site)
    if i < 0:
        break
    cec_sites.append(TEXT_RVA + i)
    site = i + 1
print(f"  {len(cec_sites)} direct FF15 call site(s): "
      + ", ".join(f"0x{BASE + v:08X}" for v in cec_sites))

# also mov eax,[slot] style references (indirect capture)
pat2 = struct.pack("<I", IAT_CEC)
refs = []
start = 0
while True:
    i = tdata.find(pat2, start)
    if i < 0:
        break
    refs.append(TEXT_RVA + i)
    start = i + 1
print(f"  ALL imm32 refs to the slot: "
      + ", ".join(f"0x{BASE + v:08X}" for v in refs))

# ------------------------------------------------- 3. creature strings
print("\n=== 3. creature/cell-related strings in rix.exe ===")
KW = [b"Creature", b"creature", b"NPC1", b"NPC2", b"NPC3", b"CellPoint",
      b"CreateCreature", b"Summon", b"summon", b"cellpoint", b"Cell"]
hits = []
for m in re.finditer(rb"[\x20-\x7E]{5,}", data):
    s = m.group()
    for kw in KW:
        if kw in s:
            sec, rva = off2rva(m.start())
            if rva and sec in (".text", ".rdata", ".data"):
                hits.append((BASE + rva, s, sec))
            break
for va, s, sec in hits[:80]:
    print(f"  @VA 0x{va:08X} ({sec}): {s[:76]!r}")
print(f"  ... total {len(hits)}")

# ------------------------------------------------- 4. disasm helper
def disasm_around(va, back=0x30, fwd=0xB0, title=""):
    print(f"\n  ---- {title} around VA 0x{va:08X} ----")
    off = va - BASE - TEXT_RVA + TEXT_RAW
    lo = max(0, off - back)
    code = data[lo:off + fwd]
    start_va = BASE + TEXT_RVA + (lo - TEXT_RAW)
    for insn in md.disasm(code, start_va):
        mark = ""
        if insn.address <= va < insn.address + insn.size:
            mark = "   <<<< SITE"
        print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}{mark}")
        if insn.address > va + fwd - 16:
            break

# disasm every CreateEventCreature call site (generous window)
for v in cec_sites:
    disasm_around(BASE + v, 0x60, 0x40, "CreateEventCreature caller")

print("\nDONE")
