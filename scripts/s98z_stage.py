#!/usr/bin/env python3
"""s98z: full disasm of the functions containing the stage-player gates:
- 0x578E12 (lang 1756 'Not enough party members', reads [ebx+0x116] vs shell idx)
- 0x539BB4's parent (lang 659 'Cannot start the game alone' popup)
Find both function starts (scan back for 55 8B EC after CC padding)."""
import capstone, struct

d = open("/home/z/my-project/work/s98/rix.exe","rb").read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def fnstart(va):
    off = va - 0x400000
    j = off
    while j > 0x1000 and d[j-1] == 0xCC:
        j -= 1
    # now scan forward for prologue
    for k in range(j, off):
        if d[k] == 0x55 and d[k+1] == 0x8B and d[k+2] == 0xEC:
            return 0x400000 + k
    return None

def dis(va, n, label):
    print(f"===== {label} 0x{va:08X} =====")
    off = va - 0x400000
    for ins in md.disasm(d[off:off+n], va):
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")

fs1 = fnstart(0x578E12)
print("fn containing 0x578E12 starts at", hex(fs1) if fs1 else None)
if fs1: dis(fs1, 0x120, "party-members gate fn")

fs2 = fnstart(0x539BB4)
print("\nfn containing 0x539BB4 starts at", hex(fs2) if fs2 else None)
if fs2: dis(fs2, 0x100, "cannot-start-alone popup fn")
