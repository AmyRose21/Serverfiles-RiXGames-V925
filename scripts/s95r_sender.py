#!/usr/bin/env python3
"""S95r - RE: MakingRoom 0x55A25C / ChangeRule 0x55A497 senders (from
DICCIONARIO-SUMMON §4 the .rdata strings at 0x6237F8/0x623870) - find
the OUTGOING packet layout (which dialog fields travel: Kind, limit,
forbid, potion) and the message opcode.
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

def dis(start, fwd, title):
    print(f"\n=== {title} ===")
    off = start - base - tva
    n = 0
    for ins in md.disasm(text[off:off+fwd], start):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                ann = f"  ; sub_{int(ins.op_str,16):08X}"
            except ValueError:
                pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
        n += 1
        if n > 90:
            print("   ...")
            break

dis(0x55A25C, 0x140, "MakingRoom string site 0x55A25C")
dis(0x55A497, 0x140, "ChangeRule string site 0x55A497")
