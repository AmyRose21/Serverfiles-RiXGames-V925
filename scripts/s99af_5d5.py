#!/usr/bin/env python3
"""s99af: census of imul-by-0x5D5 (per-seat FieldInfo array indexing) in
entitiesmp + engine — find sites indexed by an ENTITY's +0x26C team byte."""
import pefile, capstone

def load(path):
    pe = pefile.PE(path, fast_load=True)
    img = pe.OPTIONAL_HEADER.ImageBase
    secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
    data = open(path, 'rb').read()
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    exp = {}
    try:
        for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if e.name: exp[img + e.address] = e.name.decode()
    except Exception:
        pass
    return pe, img, secs, data, exp

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

for path, name in (('/home/z/my-project/repo/entitiesmp.dll', 'ENTITIESMP'),
                   ('/home/z/my-project/repo/engine.dll', 'ENGINE')):
    pe, img, secs, data, exp = load(path)
    text = None
    for r, vs, raw, nm in secs:
        if nm == '.text':
            text = (r, raw, vs)
    rva, raw, size = text
    code = data[raw:raw + size]
    # imul r32, r32/m32, 0x5D5 = 69 /r ib-ish: opcode 69 (imul r32, r/m32, imm32) with imm 0x5D5
    needle = bytes([0xD5, 0x05, 0x00, 0x00])
    i = 0
    sites = []
    while True:
        j = code.find(needle, i)
        if j < 0: break
        i = j + 1
        if j >= 1 and code[j - 1] in (0x69, 0x6B) or (j >= 2 and code[j - 2] == 0x69):
            sites.append(j)
    print(f'--- {name}: {len(sites)} imul-0x5D5 sites ---')
    for j in sites:
        va = img + rva + j
        best = None
        for a, n in exp.items():
            if a <= va and (best is None or a > best[0]):
                best = (a, n)
        print(f'  {va:08X} <- {best[1][:95] if best else "?"}')
