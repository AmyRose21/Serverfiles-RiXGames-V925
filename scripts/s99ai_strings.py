#!/usr/bin/env python3
"""s99ai: strings at 0x36289D50/D60/D68/D70 (TestSkaModel class gates)."""
import pefile
ENG = '/home/z/my-project/repo/engine.dll'
pe = pefile.PE(ENG, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(ENG, 'rb').read()

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

for va in (0x36289D50, 0x36289D60, 0x36289D68, 0x36289D70, 0x3628EBBC, 0x3628EBC4):
    off = va2off(va)
    end = data.find(b'\0', off)
    s = data[off:end].decode('latin1', 'replace')
    print(f'{hex(va)}: "{s}"')
