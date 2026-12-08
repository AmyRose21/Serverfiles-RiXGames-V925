#!/usr/bin/env python3
"""S99j: dump the engine .rdata table @ 0x3628E600 (wire-code <-> entity class
map?) + SendInfoCreateNpcTo/SendInfoCreateMapNpcTo disasm (0x307/0x309 senders
inside the ENGINE!) + CreateNpc_t arg semantics."""
import pefile, capstone, struct

path = '/home/z/my-project/repo/engine.dll'
pe = pefile.PE(path, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(path, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

# 1. dump the region as dwords + ASCII
print('=== .rdata dump 0x3628E540..0x3628E720 ===')
off = va2off(0x3628E540)
blob = data[off:off + 0x1E0]
for i in range(0, len(blob), 16):
    chunk = blob[i:i + 16]
    va = 0x3628E540 + i
    hexs = ' '.join(f'{b:02x}' for b in chunk)
    asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
    print(f'{va:08X}  {hexs}  {asc}')
