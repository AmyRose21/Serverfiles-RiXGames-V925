#!/usr/bin/env python3
"""S99p: dump the HandleMessage case table 0x36126D5C (codes 0x307..0x312) +
GetGeneralNpcSlotIndex + AddRemoteGeneralNpc disasm."""
import pefile, capstone, struct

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

def sym(va):
    if va in iat: return ' ; ' + iat[va]
    if va in exp: return ' ; ' + exp[va]
    return ''

print('=== HandleMessage jump table (code 0x307 + idx) ===')
off = va2off(0x36126D5C)
for i in range(12):
    tgt = struct.unpack('<I', data[off + i * 4:off + i * 4 + 4])[0]
    print(f'  code 0x{0x307 + i:X} -> {hex(tgt)}{sym(tgt)}')

def dis(va, nbytes=800, label='', maxret=2):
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

print()
dis(0x36121BC0, 700, 'GetGeneralNpcSlotIndex@CSessionState(uchar,uchar,long)')
print()
dis(0x36121A00 if 0x36121A00 in exp else 0x3612631D, 100, 'probe', maxret=1)
