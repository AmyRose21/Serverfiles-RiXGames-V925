#!/usr/bin/env python3
"""S95m - RE: the room-record BUILDER 0x5568F0 (this, &extra,
&ForbidCreature, &UsePotion) per DICCIONARIO-SUMMON §4 - map the create
dialog fields (Kind, CreatureLimit dlg+0x45A9, Forbid dlg+0x45A6,
Potion dlg+0x45A7) to the outgoing record offsets.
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

s = find_start(0x5568F0)
print(f"builder function starts at 0x{s:08X}")
off = s - base - tva
n = 0
for ins in md.disasm(text[off:off+0x400], s):
    ann = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        try:
            ann = f"  ; sub_{int(ins.op_str,16):08X}"
        except ValueError:
            pass
    # highlight dlg-field reads ([reg+0x45xx]) and record stores
    if "+ 0x45" in ins.op_str and ("mov" in ins.mnemonic or "cmp" in ins.mnemonic):
        ann += "   ; <<< dlg field"
    print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
    n += 1
    if ins.mnemonic == "ret" and n > 30:
        break
    if n > 170:
        print("...")
        break
