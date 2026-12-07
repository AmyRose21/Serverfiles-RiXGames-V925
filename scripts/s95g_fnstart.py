#!/usr/bin/env python3
"""S95g - RE: full op-65 room-record handler (rix.exe).
1. find the function start containing 0x42C3EF
2. disassemble from the start: map EVERY record byte -> FieldInfo/dialog
   offset (looking for record[260] Kind and record[261] creature limit)
3. census the FieldInfo offsets +0x130..+0x145 READERS in entitiesmp
   (who gates on ForbidCreature fi+0x136 / possible limit byte?)
"""
import capstone, struct, pefile

RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"
ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

def loadtxt(path):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    t = None
    for s in pe.sections:
        if s.Name.rstrip(b"\0") == b".text":
            t = s
    return pe, base, t.get_data(), t.VirtualAddress

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

pe, base, text, tva = loadtxt(RIX)
# 1. find function start: scan back from 0x42C3EF for 55 8B EC preceded
#    by int3/ret/nop padding
target_off = 0x42C3EF - base - tva
i = target_off
starts = []
while i > target_off - 0x3000:
    if text[i:i+3] == b"\x55\x8b\xec":
        prev = text[i-1]
        if prev in (0xCC, 0xC3, 0x90, 0xC2):
            starts.append(base + tva + i)
    i -= 1
print("candidate function starts (nearest first):")
for s in starts[:6]:
    print(f"  0x{s:08X} (distance 0x{0x42C3EF - s:X})")
