#!/usr/bin/env python3
"""S95q - find correct alignment before 0x55B800 by brute force, then
show 0x55B7A0..0x55B860 fully decoded (what 'al' is for dlg+0x45A9)."""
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

best = None
for start in range(0x55B7A0, 0x55B816):
    off = start - base - tva
    chain = list(md.disasm(text[off:off+0x100], start))
    addrs = [i.address for i in chain]
    if 0x55B816 in addrs and 0x55B823 in addrs:
        best = (start, chain)
        break

if best:
    start, chain = best
    print(f"aligned chain from 0x{start:08X}:")
    for ins in chain:
        if ins.address > 0x55B860:
            break
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                ann = f"  ; sub_{int(ins.op_str,16):08X}"
            except ValueError:
                pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
else:
    print("no aligned chain found")
