#!/usr/bin/env python3
"""s98y: find references to lang id 659 (0x293, 'Cannot start the game
alone') and lang 1756 (0x6DC 'Not enough party members') in rix.exe —
locate the stage min-player gate."""
import capstone, struct

d = open("/home/z/my-project/work/s98/rix.exe","rb").read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# .text raw 0x1000 = RVA 0x1000 (VA 0x401000)
TEXT_OFF, TEXT_VA, TEXT_SZ = 0x1000, 0x401000, 0x1FC600

def dis_at(va, back=0x30, fwd=0x40):
    off = va - 0x400000
    for ins in md.disasm(d[off-back:off+fwd], va-back):
        print(f"    0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")

for langid in (659, 1756, 436, 1859):
    print(f"\n=== push {langid} (0x{langid:X}) sites in .text ===")
    for pat in (b"\x68" + struct.pack("<i", langid),):
        i = TEXT_OFF
        while True:
            j = d.find(pat, i, TEXT_OFF+TEXT_SZ)
            if j < 0: break
            i = j+1
            va = 0x400000 + j
            print(f"  site 0x{va:08X}:")
            dis_at(va)
    # also mov reg, imm
    for regop in (b"\xb8", b"\xb9", b"\xba", b"\xbb", b"\xbe", b"\xbf"):
        pat = regop + struct.pack("<i", langid)
        i = TEXT_OFF
        while True:
            j = d.find(pat, i, TEXT_OFF+TEXT_SZ)
            if j < 0: break
            i = j+1
            va = 0x400000 + j
            print(f"  mov site 0x{va:08X}:")
            dis_at(va)
