#!/usr/bin/env python3
"""S95p - aligned disassembly around the S93 reset site 0x55B800..0x55B890."""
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

off = 0x55B800 - base - tva
for ins in md.disasm(text[off:off+0x90], 0x55B800):
    ann = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        try:
            ann = f"  ; sub_{int(ins.op_str,16):08X}"
        except ValueError:
            pass
    print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
