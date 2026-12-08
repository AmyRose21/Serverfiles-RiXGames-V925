#!/usr/bin/env python3
"""S100s: find HandleMessage export + disassemble the 0x309 case thunk chain."""
import pefile, capstone

ENG = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(ENG)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

cands = [(e.address, e.name.decode()) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols
         if e.name and b"HandleMessage" in e.name]
for a, n in cands:
    print(f"0x{ib+a:08X} {n}")

# disassemble the case chain region around 0x26D5C
print("\n=== case chain @0x26D40..0x26E60 ===")
for i in md.disasm(data[0x26D40:0x26E80], 0x26D40):
    b = " ".join(f"{x:02X}" for x in i.bytes)
    print(f"0x{i.address:08X}: {b:<20} {i.mnemonic} {i.op_str}")
