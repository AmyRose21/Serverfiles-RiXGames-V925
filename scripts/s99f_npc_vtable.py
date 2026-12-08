#!/usr/bin/env python3
"""S99f: CNpcBase vtable -> slot 0x204 (the ESpawnNpc handler) + read it."""
import pefile, capstone

DLL = '/home/z/my-project/repo/entitiesmp.dll'
pe = pefile.PE(DLL, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(DLL, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT'],
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[img + e.address] = e.name.decode()
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in entry.imports:
        if imp.address:
            iat[imp.address] = entry.dll.decode() + '!' + (imp.name.decode() if imp.name else f'ord{imp.ordinal}')

# 1. find CNpcBase vtable export
vt = None
for a, n in exp.items():
    if n == '??_7CNpcBase@@6B@':
        vt = a
        print('CNpcBase vtable @', hex(a))
if not vt:
    # search raw for the name string then the RVA reference — try common: exports may not include vtable
    print('vtable export not found; searching .data for candidate...')
    # fallback: use ESpawnNpc consumer approach below
    import sys

def rd(va, n):
    off = va2off(va)
    return data[off:off + n]

def sym(va):
    if va in iat: return iat[va]
    if va in exp: return exp[va]
    return ''

if vt:
    # dump slot 0x204
    import struct
    slot = struct.unpack('<I', rd(vt + 0x204, 4))[0]
    print('slot 0x204 ->', hex(slot), sym(slot))
    # also dump 0x200 and 0x208 for context
    for s in (0x1FC, 0x200, 0x204, 0x208, 0x20C):
        v = struct.unpack('<I', rd(vt + s, 4))[0]
        print(f'  vt+{hex(s)} -> {hex(v)}  {sym(v)[:90]}')
