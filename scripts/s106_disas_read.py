#!/usr/bin/env python3
"""S106: disassemble the 1085 engine.dll encrypted-device READ path.
Targets: OPEN 0x361CA3D0 (full), vtable slots 2..13, load 0x361C9960,
block-cache 0x361FAE70 / 0x36200440, and the AES cluster 0x361b9f00..0x361bb200.
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
BASE = 0x36000000

pe = pefile.PE(ENG)
img = pe.get_memory_mapped_image(ImageBase=BASE)
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False


def disas(start_va, end_va, label):
    print(f"\n==== {label} @ VA {start_va:#x}..{end_va:#x} ====")
    off = start_va - BASE
    code = img[off:end_va - BASE]
    for ins in md.disasm(code, start_va):
        print(f"{ins.address:x}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
        if ins.mnemonic in ("ret", "int3"):
            pass


import sys
which = sys.argv[1] if len(sys.argv) > 1 else "open"

if which == "open":
    disas(0x361CA3D0, 0x361CA860, "OPEN full")
elif which == "open2":
    disas(0x361CA860, 0x361CAD00, "OPEN cont + slot11/12/13")
elif which == "slots":
    for a, b, lbl in [(0x361C96B0, 0x361C96E0, "slot2"), (0x361C96E0, 0x361C96F0, "slot3"),
                      (0x361C96F0, 0x361C98D0, "slot4"), (0x361C98D0, 0x361C9900, "slot5"),
                      (0x361C9900, 0x361C9910, "slot6"), (0x361C9910, 0x361C9920, "slot7"),
                      (0x361C9920, 0x361C9940, "slot8"), (0x361C9940, 0x361C9960, "slot9"),
                      (0x361C9960, 0x361C99A0, "slot10-load"), (0x361C99A0, 0x361C99E0, "slot11"),
                      (0x361C99E0, 0x361C9A00, "slot12"), (0x361C9A00, 0x361C9A90, "slot13+factory")]:
        disas(a, b, lbl)
elif which == "load":
    disas(0x361C9960, 0x361C99A0, "slot10-load")
    disas(0x361FAE70, 0x361FB010, "0x361FAE70")
elif which == "block":
    disas(0x36200440, 0x36200A00, "block-reader 0x36200440")
elif which == "aes":
    disas(0x361B9E00, 0x361BA120, "aes cluster A")
