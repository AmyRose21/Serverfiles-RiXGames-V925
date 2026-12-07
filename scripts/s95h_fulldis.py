#!/usr/bin/env python3
"""S95h - RE: full disassembly of the op-65 handler candidate 0x42C090
(contains the 0x42C3EF GAMETYPE copy). Map all record->FieldInfo stores.
"""
import capstone, struct, pefile

RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"
pe = pefile.PE(RIX)
base = pe.OPTIONAL_HEADER.ImageBase
t = None
for s in pe.sections:
    if s.Name.rstrip(b"\0") == b".text":
        t = s
text = t.get_data(); tva = t.VirtualAddress

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
START, END = 0x42C090, 0x42C520
off = START - base - tva
prev = None
for ins in md.disasm(text[off:off+(END-START)], START):
    line = f"0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}"
    # annotate FieldInfo stores: [esi+0x1xx] where esi looks like FI
    if "esi + 0x1" in ins.op_str or "esi+0x1" in ins.op_str.replace(" ", ""):
        line += "   ; <== FieldInfo store"
    if "[0x6aa49c]" in ins.op_str:
        line += "   ; dlg obj [0x6aa49c]"
    print(line)
    if ins.address > END:
        break
