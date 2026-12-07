#!/usr/bin/env python3
"""S88f — full gamemp.dll IAT map; identify slots 0x1003F1F8 and 0x1003F2E0;
then disassemble the target engine function (the REAL say/chat path).
"""
import os
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"

p = pefile.PE(os.path.join(REPO, "gamemp.dll"))
BASE = p.OPTIONAL_HEADER.ImageBase
data = open(os.path.join(REPO, "gamemp.dll"), "rb").read()
p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])

iat = {}
for entry in p.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode(errors="replace")
    for imp in entry.imports:
        if imp.name:
            iat[imp.address] = (dll, imp.name.decode(errors="replace"))

print(f"gamemp IAT: {len(iat)} entries")
for slot in (0x1003F1F8, 0x1003F2E0):
    info = iat.get(slot)
    print(f"  0x{slot:08X} -> {info}")

# neighbors for context
print("\ncontext around the two slots:")
for slot in range(0x1003F1E0, 0x1003F210, 4):
    if slot in iat:
        print(f"  0x{slot:08X}  {iat[slot][1]}")
print("  ...")
for slot in range(0x1003F2C0, 0x1003F300, 4):
    if slot in iat:
        print(f"  0x{slot:08X}  {iat[slot][1]}")
