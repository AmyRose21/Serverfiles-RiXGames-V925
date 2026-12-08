#!/usr/bin/env python3
"""S99l: find the engine RX counterpart of SendPacket_Reliable — the function
that parses (code, byteA, byteB, serializedEntity) and rebuilds the NPC."""
import pefile, capstone

path = '/home/z/my-project/repo/engine.dll'
pe = pefile.PE(path, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(path, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT'],
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name: exp[img + e.address] = e.name.decode()
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.address:
            iat[imp.address] = entry.dll.decode() + '!' + (imp.name.decode() if imp.name else f'ord{imp.ordinal}')

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

print('=== engine exports: Packet/Receive/InfoCreate ===')
for a, n in sorted(exp.items()):
    low = n.lower()
    if 'packet' in low or ('info' in low and 'create' in low) or 'recv' in low:
        print(f'  {hex(a)}  {n}')
