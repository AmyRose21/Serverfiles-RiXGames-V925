#!/usr/bin/env python3
"""S95o - disassemble the S93 patch site region 0x55B7C0..0x55B8C0 of
the ORIGINAL rix.exe (the dialog reset block: which fields get which
defaults) + the block around 0x559DB0 (a +0x45A5 reader).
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

def dis(start, end, title):
    print(f"\n=== {title} ===")
    off = start - base - tva
    for ins in md.disasm(text[off:off+(end-start)], start):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                ann = f"  ; sub_{int(ins.op_str,16):08X}"
            except ValueError:
                pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")

dis(0x55B7E0, 0x55B880, "S93 patch site region (dialog defaults reset)")
dis(0x559D90, 0x559E10, "the +0x45A5 reader @0x559DB0 (fn 0x5598B0)")
