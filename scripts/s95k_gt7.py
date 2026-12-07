#!/usr/bin/env python3
"""S95k - RE: 0x42BD03 (GAMETYPE=7) and 0x42C81B (GAMETYPE=al) with
correct function starts + find the room-record BUILDER (sender) to map
dlg+0x45A9 (creature limit) and the Kind field to record offsets.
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

def dis(start, end, marks=()):
    off = start - base - tva
    for ins in md.disasm(text[off:off+(end-start)], start):
        mark = "  <<<" if ins.address in marks else ""
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                tv = int(ins.op_str, 16)
                ann = f"  ; sub_{tv:08X}"
            except ValueError:
                pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}{mark}")

s2 = find_start(0x42BD03)
print(f"=== function at 0x{s2:08X} (contains GAMETYPE=7 @0x42BD03) ===")
dis(s2, 0x42BD60, marks=(0x42BD03,))

s3 = find_start(0x42C81B)
print(f"\n=== function at 0x{s3:08X} (contains GAMETYPE=al @0x42C81B) ===")
dis(s3, 0x42C880, marks=(0x42C81B,))
