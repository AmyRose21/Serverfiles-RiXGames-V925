#!/usr/bin/env python3
"""S99u: CNpcBase vt+4 (WritePacket) & vt+0x138 (ReadPacket) — does the team
byte +0x26C travel in the serialized payload?"""
import pefile, capstone, struct

DLL = '/home/z/my-project/repo/entitiesmp.dll'
pe = pefile.PE(DLL, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(DLL, 'rb').read()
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

def sym(va):
    if va in iat: return ' ; ' + iat[va]
    if va in exp: return ' ; ' + exp[va]
    return ''

def dis(va, nbytes=1500, label='', maxret=2):
    print('=' * 74); print(f'{label} @ {hex(va)}'); print('=' * 74)
    off = va2off(va)
    code = data[off:off + nbytes]
    rets = 0
    for ins in md.disasm(code, va):
        extra = ''
        if ins.mnemonic in ('call', 'jmp') and ins.op_str.startswith('dword ptr ['):
            try:
                t = int(ins.op_str.split('[')[1].rstrip(']'), 16)
                extra = sym(t)
            except Exception:
                pass
        elif ins.mnemonic in ('call', 'jmp') and ins.op_str.startswith('0x'):
            try:
                t = int(ins.op_str, 16)
                extra = sym(t)
            except Exception:
                pass
        print(f'  {ins.address:08X}  {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}{extra}')
        if ins.mnemonic == 'ret':
            rets += 1
            if rets >= maxret: break

vt = 0x354E5FE4  # CNpcBase vtable
def rdslothex(slot):
    off = va2off(vt + slot)
    return struct.unpack('<I', data[off:off + 4])[0]

for s in (0x4, 0x138, 0x13C, 0x140):
    v = rdslothex(s)
    print(f'CNpcBase vt+{hex(s)} -> {hex(v)} {sym(v)}')
print()
w = rdslothex(0x4)
r = rdslothex(0x138)
dis(w, 1600, 'CNpcBase WritePacket (vt+4)')
