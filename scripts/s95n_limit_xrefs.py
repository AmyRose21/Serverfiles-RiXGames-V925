#!/usr/bin/env python3
"""S95n - find every reader/writer of the creature-limit dialog field
(+0x45A9) in rix.exe -> locate the OUTGOING room-record builder and map
the limit + Kind to outgoing record offsets. Also map +0x45A5..0x45B0
uses (the dialog's rule block).
"""
import capstone, pefile, struct

RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"
pe = pefile.PE(RIX)
base = pe.OPTIONAL_HEADER.ImageBase
t = None
for s in pe.sections:
    if s.Name.rstrip(b"\0") == b".text":
        t = s
text = t.get_data(); tva = t.VirtualAddress
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def find_start(va):
    i = va - base - tva
    while i > 0:
        if text[i:i+3] == b"\x55\x8b\xec" and text[i-1] in (0xCC, 0xC3, 0x90, 0xC2):
            return base + tva + i
        i -= 1
    return None

hits = []
for disp in (0x45A5, 0x45A9, 0x45AA, 0x45AB):
    needle = struct.pack("<I", disp)
    i = 0
    while True:
        i = text.find(needle, i)
        if i < 0:
            break
        va = base + tva + i
        win = text[max(0, i-12):i+12]
        winva = va - min(12, i)
        for ins in md.disasm(win, winva):
            if ins.address <= va and va + 4 <= ins.address + ins.size:
                hits.append((va, disp, f"{ins.mnemonic} {ins.op_str}"))
                break
        i += 1

for va, disp, op in hits:
    fn = find_start(va)
    print(f"0x{va:08X}  (+0x{disp:X})  {op}    in 0x{fn:08X}+0x{va-fn:X}")
