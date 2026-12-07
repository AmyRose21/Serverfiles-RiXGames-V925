#!/usr/bin/env python3
"""S95l - RE: (a) jump table at 0x42CBA8 (4 cases of the 0x42C780
dispatcher - the game-mode switch?); (b) the room-record builder
0x5568F0 (dialog fields -> record offsets: Kind, creature limit,
forbid, potion).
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

def rd(va, n):
    off = va - base - tva
    return text[off:off+n]

# (a) the jump table
print("=== jump table @0x42CBA8 (cases of 0x42C780 dispatcher) ===")
for i in range(4):
    tgt = struct.unpack("<I", rd(0x42CBA8 + 4*i, 4))[0]
    print(f"  case {i}: -> 0x{tgt:08X}")

# disassemble each case briefly (first 30 insns)
def dis(start, n=34, marks=()):
    off = start - base - tva
    k = 0
    for ins in md.disasm(text[off:off+0x200], start):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                ann = f"  ; sub_{int(ins.op_str,16):08X}"
            except ValueError:
                pass
        mk = "  <<<" if ins.address in marks else ""
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}{mk}")
        k += 1
        if k >= n or ins.mnemonic == "ret":
            break

# find which case contains 0x42C81B
for i in range(4):
    tgt = struct.unpack("<I", rd(0x42CBA8 + 4*i, 4))[0]
    print(f"\n--- case {i} @0x{tgt:08X} ---")
    dis(tgt, 26, marks=(0x42C81B,))
