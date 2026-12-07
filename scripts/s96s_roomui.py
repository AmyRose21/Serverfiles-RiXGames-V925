#!/usr/bin/env python3
"""s96s: map the room-UI option bytes in rix.exe. The room dialog object
= [0x6AA49C] (global) with the option/record area around +0x45A0..0x45B0
(known: +0x45A9 creature limit, +0x45A6 or +0x45AA forbid creature).
Scan .text for [reg+0x45A4..0x45B0] disp32 accesses where reg is loaded
from [0x6AA49C], plus [0x6AA49C] refs. Identify: Random Potion, No
Advanced Weapons, MinLevel/MaxLevel writes and the CreateRoom packet
builder layout."""
import capstone, struct, bisect

RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"
d = open(RIX, "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]
base = struct.unpack_from("<I", d, pe + 0x34)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]
optsz = struct.unpack_from("<H", d, pe + 20)[0]
secs = []
off = pe + 24 + optsz
for i in range(nsec):
    s = d[off:off+40]
    name = s[:8].rstrip(b"\0").decode()
    vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
    secs.append((name, base+va, vsz, ro, rsz))
    off += 40

def va2off(va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# byte-scan for disp32 A0 45 00 00 .. B0 45 00 00 (0x45A0..0x45B0)
hits = []
for disp in range(0x45A0, 0x45B1):
    pat = struct.pack("<I", disp)
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        for name, sva, vsz, ro, rsz in secs:
            if ro <= i < ro + rsz and name == ".text":
                va = sva + (i - ro)
                hits.append((va, disp))
        i += 1

print(f"disp 0x45A0..0x45B0 refs in .text: {len(hits)}")
# disassemble around each (need function context): print each with +/- bytes
for va, disp in sorted(hits):
    o = va2off(va - 8)
    code = d[o:o+40]
    lines = []
    for ins in md.disasm(code, va - 8):
        lines.append(f"{ins.mnemonic} {ins.op_str}")
        if ins.address > va + 12:
            break
    ctx = " ; ".join(lines)
    print(f"0x{va:08X} +0x{disp:04X}: {ctx[:150]}")
