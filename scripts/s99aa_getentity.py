#!/usr/bin/env python3
"""s99aa: GetEntity@CSessionState(EEntityClassType, uchar, uchar) — the
pool2d lookup; who calls it in the hit/damage path?"""
import pefile, capstone

ENG = '/home/z/my-project/repo/engine.dll'
ENT = '/home/z/my-project/repo/entitiesmp.dll'

def load(path):
    pe = pefile.PE(path, fast_load=True)
    img = pe.OPTIONAL_HEADER.ImageBase
    secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
    data = open(path, 'rb').read()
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
    return pe, img, secs, data, exp, iat

peE, imgE, secsE, dataE, expE, iatE = load(ENG)
peN, imgN, secsN, dataN, expN, iatN = load(ENT)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# find GetEntity export in engine
for a, n in expE.items():
    if '?GetEntity@CSessionState' in n:
        print('ENGINE EXPORT:', hex(a), n)
