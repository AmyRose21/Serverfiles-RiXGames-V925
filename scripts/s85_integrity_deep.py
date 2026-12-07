#!/usr/bin/env python3
"""S85 — deep dive with the NEW evidence from the user's RiXGM.log:

  [18:45:34] integrity-guard: exit(1) intercepted, caller 0x00426AAE
             (self-check failed -> continuing anyway)
  ... and the game STILL closed ("me saco apenas entre a la seleccion").

Questions this script answers:
  Q1. What is the full flow at the kill zone 0x426A30..0x426AC0 (both kills)?
      What code follows `call exit` at 0x426AA8 (i.e. what "continues" after
      our guard returns)?  Does the zone reach ExitProcess/TerminateProcess?
  Q2. What does the second check 0x43F2B0 actually verify?
  Q3. Exact layout of the .rdata hash table (0x201274..0x201704): hash form,
      entry stride, the Bin\\Buddy2.dll slot address.
  Q4. All process-kill imports of rix.exe (ExitProcess? TerminateProcess?)
      and their IAT slots.
  Q5. Does the swallowed-exit continuation lead to a further kill?
"""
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


def dis(off, length, title, mark=()):
    print(f"\n=== {title} ===")
    pos = 0
    while pos < length:
        got = 0
        for insn in md.disasm(data[off + pos: off + length], BASE + off + pos):
            ann = ""
            if insn.mnemonic in ("call", "jmp") and "dword ptr [0x" in insn.op_str:
                try:
                    va = int(insn.op_str.split("[")[1].rstrip("]"), 16)
                    if va in iat:
                        ann = f"   ; {iat[va]}"
                except Exception:
                    pass
            if insn.mnemonic in ("call", "jmp") and insn.op_str.startswith("0x"):
                try:
                    t = int(insn.op_str, 16)
                    if 0x5FED00 <= t < 0x5FF500 and t in iat:
                        ann = f"   ; {iat[t]}"
                except Exception:
                    pass
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0:
            pos += 1
        else:
            pos += got


# ---------------- Q1: the kill zone -----------------------------------------
dis(0x269C0, 0x140, "KILL ZONE 0x4269C0..0x426B00 (login/broker check flow)",
    mark=(0x426A4D, 0x426A8B, 0x426A91, 0x426AA6, 0x426AA8, 0x426AAE))

# ---------------- Q2: the second check 0x43F2B0 -----------------------------
dis(0x3F2B0, 0x180, "SECOND CHECK fn 0x43F2B0 (the one that failed)")

# what calls 0x43F2B0?
print("\n=== callers of 0x43F2B0 ===")
text = data[0x1000:0x1FD600]
for i in range(len(text) - 5):
    if text[i] in (0xE8, 0xE9):
        rel = struct.unpack("<i", text[i + 1:i + 5])[0]
        tgt = BASE + 0x1000 + i + 5 + rel
        if tgt == 0x43F2B0:
            print(f"  {'call' if text[i]==0xE8 else 'jmp '} at 0x{BASE+0x1000+i:08X}")

# ---------------- Q3: the .rdata hash table ---------------------------------
print("\n=== .rdata hash table raw dump (0x201274..0x201340) ===")
tbl = data[0x201274:0x201704]
# hexdump first 0x100 bytes
for row in range(0, 0x100, 16):
    chunk = tbl[row:row + 16]
    print(f"  0x{0x201274+row:06X}  {chunk.hex(' ')}  {''.join(chr(c) if 32<=c<127 else '.' for c in chunk)}")

print("\n=== table entry scan (find 'Bin\\' path strings + preceding 0x2C data) ===")
off = 0
entries = []
while off < len(tbl):
    j = tbl.find(b"Bin\\", off)
    if j < 0:
        j = tbl.find(b"classes.xfs", off)
        if j < 0:
            j = tbl.find(b"datasetup.xfs", off)
            if j < 0:
                break
    end = tbl.find(b"\x00", j)
    if end < 0:
        break
    path = tbl[j:end].decode(errors="replace")
    # hash data = 0x2C bytes before the path string
    hstart = j - 0x2C
    hbytes = tbl[hstart:j] if hstart >= 0 else b""
    printable = "".join(chr(c) if 32 <= c < 127 else f"\\x{c:02x}" for c in hbytes)
    entries.append((0x201274 + hstart, 0x201274 + j, path, printable))
    off = end + 1
for haddr, paddr, path, hstr in entries:
    print(f"  hash@0x{haddr:06X}  path@0x{paddr:06X}  {path!r}")
    print(f"      0x2C bytes: {hstr}")

# ---------------- Q4: all kill-ish imports ----------------------------------
print("\n=== process-kill / quit imports of rix.exe ===")
for va, name in sorted(iat.items()):
    if any(k in name for k in ("ExitProcess", "TerminateProcess", "exit",
                               "Exit", "PostQuitMessage", "terminate")):
        print(f"  IAT 0x{va:08X}  {name}")

# ---------------- Q5: xrefs to TerminateProcess / ExitProcess slots ---------
for slot, nm in [(0x5FEA98, "TerminateProcess"), (0x5FEE98, "exit"),
                 (0x5FED04, "_exit")]:
    pat = struct.pack("<I", slot)
    print(f"\n=== code refs to IAT slot {nm} (0x{slot:08X}) ===")
    start = 0
    while True:
        i = text.find(pat, start)
        if i < 0:
            break
        print(f"  ref at 0x{BASE+0x1000+i:08X}")
        start = i + 1

# ExitProcess slot if it exists
for va, name in iat.items():
    if "ExitProcess" in name:
        pat = struct.pack("<I", va)
        print(f"\n=== code refs to IAT slot ExitProcess (0x{va:08X}) ===")
        start = 0
        while True:
            i = text.find(pat, start)
            if i < 0:
                break
            print(f"  ref at 0x{BASE+0x1000+i:08X}")
            start = i + 1

print("\nDONE")
