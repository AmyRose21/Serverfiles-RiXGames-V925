#!/usr/bin/env python3
"""S100q: CNpcAngelKnight1Exp / CNpcAngelKnightBase vtables - do they override
GetInitData (vt+0x134) / ApplyInitData (vt+0x138) / GetCreateInfo (vt+4)?
And what does the override serialize?"""
import pefile, capstone, struct

DLL = "/home/z/my-project/repo/entitiesmp.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"],
    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

exp_by_name = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp_by_name[e.name.decode()] = e.address

# find the DLLClass data for the angel knight classes
for nm in ["CNpcAngelKnight1Exp_DLLClass", "CNpcAngelKnight1_DLLClass", "CNpcAngelKnightBase_DLLClass"]:
    if nm in exp_by_name:
        rva = exp_by_name[nm]
        print(f"\n=== {nm} @0x{ib+rva:08X} ===")
        # the ECC struct: {ULONG ec_ulDataBaseOffset?...} - dump 16 dwords
        for k in range(10):
            v = struct.unpack("<I", data[rva+k*4:rva+k*4+4])[0]
            print(f"  +0x{k*4:02X}: 0x{v:08X}  ({'code' if 0x1000 <= v < 0x700000 else ''})")
