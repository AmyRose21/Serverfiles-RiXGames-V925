#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_setspeed.py — S70: (a) IAT de entitiesmp: slot de SetSpeed@CAnimData y
otros anim-exports; (b) todos los call sites de SetSpeed dentro de entitiesmp;
(c) desensamblar ChangeAnimation (RVA 0x16AC00) y ver que llama.
"""
import pefile, struct, re
from capstone import *

ENG = "/home/z/my-project/rakion/repo/engine.dll"
ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"

pe = pefile.PE(ENT)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENT, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

# IAT: thunks de engine.dll
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.name:
            iat[imp.address] = imp.name.decode()   # address = VA del thunk
print(f"IAT thunks: {len(iat)}")

anim_slots = {va: n for va, n in iat.items() if "Anim" in n or "Speed" in n}
print(f"slots anim/speed: {len(anim_slots)}")
for va, n in sorted(anim_slots.items()):
    print(f"  IAT 0x{va:08x}  {n}")

# buscar SetSpeed especificamente
set_speed = {va: n for va, n in iat.items() if "SetSpeed" in n}
print(f"\n=== SetSpeed slots: {set_speed} ===")

# call dword ptr [iat] = FF 35/15/25 ... para call: ff 15 <addr>
print("\n=== call sites de SetSpeed en entitiesmp ===")
for va_slot, name in set_speed.items():
    pat = b"\xff\x15" + struct.pack("<I", va_slot)
    for m in re.finditer(re.escape(pat), data):
        off = m.start()
        # file-off -> VA
        va = None
        for s in pe.sections:
            if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
                va = base + s.VirtualAddress + (off - s.PointerToRawData)
                break
        print(f"  call [0x{va_slot:08x}] ({name}) @VA 0x{va:08x}")

# tambien si StartAnim/SwitchToAnim/PlayAnim estan importados
for key in ("StartAnim", "SwitchToAnim", "PlayAnim", "OffsetPhase"):
    hits = {va: n for va, n in iat.items() if key in n}
    print(f"\n{key}: {[(hex(va), n) for va, n in hits.items()]}")

# (c) ChangeAnimation RVA 0x16AC00
print("\n=== ChangeAnimation (entitiesmp RVA 0x16AC00, VA 0x3516AC00) ===")
rva = 0x16AC00
off = None
for s in pe.sections:
    if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
        off = s.PointerToRawData + (rva - s.VirtualAddress)
        break
for i in md.disasm(data[off:off+0x1a0], base + rva):
    tgt = ""
    if i.mnemonic == "call" and i.op_str.startswith("dword ptr ["):
        try:
            slot = int(i.op_str.split("[")[1].rstrip("]"), 16)
            if slot in iat:
                tgt = f"   ; {iat[slot]}"
        except Exception:
            pass
    if i.mnemonic == "call" and i.op_str.startswith("0x"):
        try:
            t = int(i.op_str, 16)
            tgt = f"   ; sub_{t:x}"
        except Exception:
            pass
    print(f"  0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}{tgt}")
    if i.mnemonic == "ret":
        break
