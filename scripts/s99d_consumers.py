#!/usr/bin/env python3
"""S99d: find ESpawnNpc (0x44D000A) consumers + disasm around 0x352E2D6E
(the mystery [ecx+0x26C]=al writer) + ESpawnQstNpc ctor."""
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

def dis(va, nbytes=300, label='', maxret=2):
    print('=' * 72); print(f'{label} @ {hex(va)}'); print('=' * 72)
    off = va2off(va)
    code = data[off:off + nbytes]
    rets = 0
    for ins in md.disasm(code, va):
        print(f'  {ins.address:08X}  {ins.bytes.hex():<22} {ins.mnemonic} {ins.op_str}')
        if ins.mnemonic == 'ret':
            rets += 1
            if rets >= maxret: break

# scan .text for 0x44D000A immediate (push/compare) to find the FSM handler
text = None
for s in pe.sections:
    if s.Name.decode().strip('\0') == '.text':
        text = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
rva, raw, size = text
code = data[raw:raw + size]
needle = (0x044D000A).to_bytes(4, 'little')
i = 0
sites = []
while True:
    j = code.find(needle, i)
    if j < 0: break
    i = j + 1
    prev = code[j - 1]
    kind = 'push' if prev == 0x68 else ('cmp-imm32' if prev in (0x3d,) or code[j-2:j] == b'\x81\xf8' or code[j-2:j] in (b'\x81\xf9', b'\x81\xfe', b'\x81\xff') else f'ctx({prev:02x})')
    sites.append((rva + j, kind))
print('0x44D000A immediate sites:')
for va, k in sites: print(f'  {va + img:08X}  {k}')

# disassemble around the [ecx+0x26C]=al writer 0x352E2D6E (function start hunt)
print()
dis(0x352E2D00, 400, 'context of [ecx+0x26C]=al writer (0x352E2D6E)', maxret=99)
