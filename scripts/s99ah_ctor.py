#!/usr/bin/env python3
"""s99ah: CMovableEntity ctor — the exact +0x26C default (ebx value at 0x361C8ED3)."""
import pefile, capstone

ENG = '/home/z/my-project/repo/engine.dll'
pe = pefile.PE(ENG, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(ENG, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

off = va2off(0x361C8EB0)
code = data[off:off + 0x140]
print('CMovableEntity ctor window 0x361C8EB0..+0x140:')
for ins in md.disasm(code, 0x361C8EB0):
    mark = '   <<< +0x26C' if '0x26c' in ins.op_str else ''
    print(f'  {ins.address:08X}  {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}{mark}')
