#!/usr/bin/env python3
"""S95j - RE: the other GAMETYPE/+0x135 writers in rix.exe.

0x417BD2: mov [esi+0x131], dl  AND 0x417BDF: mov [esi+0x135], al
0x42BD03: mov [esi+0x131], 7   (GAMETYPE = 7 ??)
0x42C81B: mov [esi+0x131], al

Goal: identify what +0x135 is (creature limit?) and what mode 7 is
(stage modes? super mode?), i.e. how STAGE difficulty/kind is chosen.
"""
import capstone, pefile

RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"
pe = pefile.PE(RIX)
base = pe.OPTIONAL_HEADER.ImageBase
t = None
for s in pe.sections:
    if s.Name.rstrip(b"\0") == b".text":
        t = s
text = t.get_data(); tva = t.VirtualAddress
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis(va, back, fwd, title):
    print(f"\n=== {title} ===")
    start = va - back
    off = start - base - tva
    for ins in md.disasm(text[off:off+back+fwd], start):
        mark = "  <<<" if abs(ins.address - va) < 8 else ""
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{mark}")
        if ins.address > va + fwd:
            break

dis(0x417BD2, 0x70, 0x50, "0x417BD2 GAMETYPE(+0x131)=dl, +0x135=al writer")
dis(0x42BD03, 0x60, 0x40, "0x42BD03 GAMETYPE(+0x131)=7 writer")
dis(0x42C81B, 0x60, 0x40, "0x42C81B GAMETYPE(+0x131)=al writer")
