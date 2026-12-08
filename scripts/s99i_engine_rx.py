#!/usr/bin/env python3
"""S99i: engine.dll 0x307/0x309 RX dispatch — search .data/.rdata for the wire
code values (jump tables / comparison chains) + locate the entity-rebuild fn."""
import pefile, capstone, struct

path = '/home/z/my-project/repo/engine.dll'
pe = pefile.PE(path, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(path, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
exp = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name: exp[img + e.address] = e.name.decode()

print('=== dword/word 0x307/0x309 occurrences in engine .data/.rdata ===')
for r, vs, raw, nm in secs:
    if nm not in ('.data', '.rdata', '.data1'):
        continue
    blob = data[raw:raw + vs]
    for val in (0x307, 0x309):
        needle = struct.pack('<I', val)
        i = 0
        while True:
            j = blob.find(needle, i)
            if j < 0: break
            i = j + 1
            va = img + r + j
            # print surrounding dwords (table context)
            ctx = blob[max(0, j - 16):j + 20]
            print(f'{nm} {hex(va)}  val=0x{val:X}  ctx={ctx.hex()}')

print()
print('=== engine exports mentioning Npc/Message/Read ===')
for a, n in sorted(exp.items()):
    low = n.lower()
    if ('npc' in low or 'readpacket' in low or 'read_t' in low) and 'create' in low or 'createnpc' in low or 'createmapnpc' in low:
        print(f'  {hex(a)} {n}')
