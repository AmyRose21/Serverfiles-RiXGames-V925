#!/usr/bin/env python3
"""S99e: full SummonCreature@CNpcBase disasm + IAT name resolution +
the quest-NPC spawn chain (ESpawnQstNpc user)."""
import pefile, capstone

DLL = '/home/z/my-project/repo/entitiesmp.dll'
pe = pefile.PE(DLL, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(DLL, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# import resolution
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            nm = imp.name.decode() if imp.name else f'ord{imp.ordinal}'
            iat[imp.address] = f'{dll}!{nm}'
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exp[img + e.address] = e.name.decode()

def sym(va):
    if va in iat: return ' ; ' + iat[va]
    if va in exp: return ' ; ' + exp[va]
    return ''

def va2off(va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

def dis(va, nbytes=900, label='', maxret=3):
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

print('IAT checks:')
for a in (0x354BE4A0, 0x354BE49C, 0x354BE394, 0x354BE314, 0x354BE248, 0x354BE6E8, 0x354BE6E4, 0x354BEB98):
    print(f'  {hex(a)} -> {iat.get(a, "?")}')

dis(0x35165C30, 1400, 'SummonCreature@CNpcBase (full)', maxret=1)
