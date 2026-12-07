#!/usr/bin/env python3
"""S95s - full field map of the op-65 room-record parser (rix fn at
0x417B62-area): every [edi+0xXX] (record) -> [esi+0xYY] (FieldInfo)
store, in order. Gives the definitive received-record layout.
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

s = find_start(0x417BD2)
print(f"op-65 parser fn = 0x{s:08X}")
off = s - base - tva
stores = []
cur_rec = None
for ins in md.disasm(text[off:off+0x500], s):
    o = ins.op_str
    # track record reads: [edi + 0xNN] or [edi + 0xNNNN]
    if ins.mnemonic == "movzx" and o.startswith("word ptr [edi +"):
        cur_rec = ("word", o)
    elif ins.mnemonic == "movzx" and o.startswith("byte ptr [edi +"):
        cur_rec = ("byte", o)
    elif ins.mnemonic == "mov" and o.startswith("word ptr [edi +"):
        cur_rec = ("word", o)
    elif ins.mnemonic == "mov" and o.startswith("byte ptr [edi +"):
        cur_rec = ("byte", o)
    elif ins.mnemonic == "mov" and o.startswith("dword ptr [edi +"):
        cur_rec = ("dword", o)
    # FieldInfo stores: [esi + 0xNN]
    elif ins.mnemonic == "mov" and o.startswith(("byte ptr [esi +", "word ptr [esi +", "dword ptr [esi +")):
        dst = o.split(",")[0]
        stores.append((ins.address, cur_rec, dst))
    elif ins.mnemonic == "call":
        cur_rec = None
    if ins.mnemonic == "ret":
        break

for va, src, dst in stores:
    print(f"  0x{va:08X}  {src[0] if src else '(const/other)'} {src[1] if src else ''}  ->  {dst}")
