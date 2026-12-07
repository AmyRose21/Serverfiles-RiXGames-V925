#!/usr/bin/env python3
"""s96t: (1) refs to +0x45AA (No Advanced weapons candidate) and the
CreateRoom packet builder (reads 0x45A6/A7/A9/AA into a buffer);
(2) find the join-gate: code loading lang 1499 ('Advanced character
can't enter the beginner's room') or comparing my level vs MinLevel/
MaxLevel [258]/[259]."""
import capstone, struct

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

def scan_disp(disp, label):
    print(f"=== refs to +0x{disp:04X} ({label}) ===")
    pat = struct.pack("<I", disp)
    i = 0
    n = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        for name, sva, vsz, ro, rsz in secs:
            if ro <= i < ro + rsz and name == ".text":
                va = sva + (i - ro)
                o = va2off(va - 12)
                code = d[o:o+52]
                lines = []
                for ins in md.disasm(code, va - 12):
                    lines.append(f"{ins.mnemonic} {ins.op_str}")
                    if ins.address > va + 16:
                        break
                print(f"0x{va:08X}: {' ; '.join(lines)[:170]}")
                n += 1
        i += 1
    print()

scan_disp(0x45AA, "No Advanced weapons?")
scan_disp(0x45A9, "creature limit")

# find lang 1499 usage: how does the game load lang strings? The lang
# ids around 1499 -> look for push 0x5DB (1499) or a table. First check
# how lang 2039 is referenced (known: room UI uses it).
print("=== push 0x5DB (1499) sites ===")
pat = b"\x68\xDB\x05\x00\x00"
i = 0
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    for name, sva, vsz, ro, rsz in secs:
        if ro <= i < ro + rsz and name == ".text":
            va = sva + (i - ro)
            o = va2off(va - 20)
            code = d[o:o+60]
            lines = []
            for ins in md.disasm(code, va - 20):
                lines.append(f"{ins.mnemonic} {ins.op_str}")
                if ins.address > va + 24:
                    break
            print(f"0x{va:08X}: {' ; '.join(lines)[:180]}")
    i += 1
