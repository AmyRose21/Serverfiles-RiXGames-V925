#!/usr/bin/env python3
"""s99ab: GetEntity@CSessionState disasm + census of its callers in entitiesmp
(the IAT slot 0x354BE5AC)."""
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

def va2off(img, secs, va):
    rva = va - img
    for r, vs, raw, nm in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

def dis(path, img, secs, data, exp, iat, va, nbytes, label='', maxret=2):
    print('=' * 74); print(f'{label} @ {hex(va)}'); print('=' * 74)
    off = va2off(img, secs, va)
    code = data[off:off + nbytes]
    rets = 0
    for ins in md.disasm(code, va):
        extra = ''
        if ins.mnemonic in ('call', 'jmp') and ins.op_str.startswith('dword ptr ['):
            try:
                t = int(ins.op_str.split('[')[1].rstrip(']'), 16)
                extra = ' ; ' + (iat.get(t) or exp.get(t, ''))
            except Exception:
                pass
        elif ins.mnemonic in ('call', 'jmp') and ins.op_str.startswith('0x'):
            try:
                t = int(ins.op_str, 16)
                extra = ' ; ' + (iat.get(t) or exp.get(t, ''))
            except Exception:
                pass
        print(f'  {ins.address:08X}  {ins.bytes.hex():<24} {ins.mnemonic} {ins.op_str}{extra}')
        if ins.mnemonic == 'ret':
            rets += 1
            if rets >= maxret: break

dis(ENG, imgE, secsE, dataE, expE, iatE, 0x361217D0, 300, 'GetEntity@CSessionState(classType, a, b)')

# callers in entitiesmp: the IAT address for GetEntity
ge_iat = None
for a, n in iatN.items():
    if 'GetEntity@CSessionState' in n:
        ge_iat = a
        print('\nentitiesmp IAT slot for GetEntity:', hex(ge_iat))
# scan entitiesmp .text for call [ge_iat]
text = None
for r, vs, raw, nm in secsN:
    if nm == '.text':
        text = (r, raw, vs)
rva, raw, size = text
code = dataN[raw:raw + size]
needle = bytes([0xFF, 0x15]) + ge_iat.to_bytes(4, 'little')
i = 0
callers = []
while True:
    j = code.find(needle, i)
    if j < 0: break
    i = j + 1
    callers.append(rva + j)
print('call sites:', len(callers))
for c in callers:
    best = None
    for a, n in expN.items():
        if a <= imgN + c and (best is None or a > best[0]):
            best = (a, n)
    print(f'  {imgN + c:08X} <- {best[1][:90] if best else "?"}')
