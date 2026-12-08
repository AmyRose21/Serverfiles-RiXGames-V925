#!/usr/bin/env python3
"""S100j: resolve the RED/BLUE-only path in CNpcBase main handlers:
IAT names, strings, target functions."""
import pefile, capstone

DLL = "/home/z/my-project/repo/entitiesmp.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# IAT resolution
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
            iat[imp.address] = f"{dll}!{nm}"

for slot in [0x354BE4C8, 0x354BE248, 0x354BE828, 0x354BE4EC, 0x354BE224]:
    print(f"IAT 0x{slot:08X} = {iat.get(slot, '??')}")

# strings
for va in [0x354E5F94, 0x354E5FBC]:
    off = va - ib
    raw = data[off:off+80]
    z = raw.split(b"\0")[0]
    print(f"str 0x{va:08X}: {z!r}")

# exports lookup
exps = {e.address: (e.name or b"?").decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address}
for fn in [0x26EDE0, 0x345550, 0x136CE0]:
    print(f"fn 0x{ib+fn:08X} = {exps.get(fn, '(not exported)')}")

# LocalEntityMain_01 - aligned window (find align by stepping back byte by byte)
print("\n===== LocalEntityMain_01 team branch =====")
target = 0x174456
for back in range(1, 0x60):
    start = target - back
    insns = list(md.disasm(data[start:target+0x60], start))
    addrs = [i.address for i in insns]
    if target in addrs:
        for i in insns:
            b = " ".join(f"{x:02X}" for x in i.bytes)
            print(f"0x{i.address:08X}: {b:<20} {i.mnemonic} {i.op_str}")
        break
