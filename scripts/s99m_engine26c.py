#!/usr/bin/env python3
"""S99m: engine.dll +0x26C access census (the RX side writes the team byte)."""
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

text = None
for r, vs, raw, nm in secs:
    if nm == '.text':
        text = (r, raw, vs)
rva, raw, size = text
code = data[raw:raw + size]

needle = bytes([0x6C, 0x02, 0x00, 0x00])
i = 0
sites = []
while True:
    j = code.find(needle, i)
    if j < 0: break
    i = j + 1
    # decode back
    for back in range(1, 12):
        chunk = code[j - back:j + 6]
        ok = False
        for ins in md.disasm(chunk, img + rva + j - back):
            if ins.address <= img + rva + j < ins.address + len(ins.bytes) and '0x26c' in ins.op_str:
                sites.append((rva + j - back, ins.mnemonic, ins.op_str))
                ok = True
                break
        if ok: break

print('engine .text +0x26C sites:', len(sites))

def fn_of(off_va):
    best = None
    for a, n in exp.items():
        if a <= off_va and (best is None or a > best[0]):
            best = (a, n)
    return best

for va, mn, ops in sites:
    fn = fn_of(img + va)
    print(f'  {img + va:08X}  {mn:6} {ops}   <- {fn[1][:95] if fn else "?"}')
