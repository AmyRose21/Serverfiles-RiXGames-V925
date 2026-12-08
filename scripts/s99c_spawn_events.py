#!/usr/bin/env python3
"""S99c: ESpawnNpc + ESpawnQstNpc ctors & handlers — the slot/team carried
when creatures spawn (retail player-cell chain vs stage chain)."""
import pefile, capstone

DLL = '/home/z/my-project/repo/entitiesmp.dll'
pe = pefile.PE(DLL, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(DLL, 'rb').read()

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis(va, nbytes=260, label='', stopret=True):
    print('=' * 72)
    print(f'{label} @ {hex(va)}')
    print('=' * 72)
    off = va2off(va)
    code = data[off:off + nbytes]
    rets = 0
    for ins in md.disasm(code, va):
        print(f'  {ins.address:08X}  {ins.bytes.hex():<22} {ins.mnemonic} {ins.op_str}')
        if ins.mnemonic == 'ret':
            rets += 1
            if stopret and rets >= 1:
                break

# 1. ESpawnNpc ctor 0x3515DAE0 (from S98 dict)
dis(0x3515DAE0, 200, 'ESpawnNpc ctor')
# 2. find ESpawnQstNpc ctor: MakeCopy at 0x352E2D6E writes [ecx+0x26C]=al
#    ctor should be near; exports lookup:
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name and b'SpawnQstNpc' in e.name:
        print('EXPORT:', e.name.decode(), hex(img + e.address))
