#!/usr/bin/env python3
"""S99b: census of +0x26C (team slot on CMovableEntity) readers/writers
in entitiesmp.dll .text. Patterns: any [reg+0x26C] access = disp32 6C 02 00 00."""
import pefile, capstone, re, collections

DLL = '/home/z/my-project/repo/entitiesmp.dll'
pe = pefile.PE(DLL, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
text = None
for s in pe.sections:
    if s.Name.decode().strip('\0') == '.text':
        text = (s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData)
        break
data = open(DLL, 'rb').read()
rva, raw, size = text
code = data[raw:raw + size]

# find all occurrences of disp 6C 02 00 00 preceded by a modrm with mod=10
hits = []
i = 0
while True:
    j = code.find(b'\x6c\x02\x00\x00', i)
    if j < 0: break
    i = j + 1
    # look back up to 6 bytes for opcode
    ctx = code[max(0, j - 8):j + 8]
    hits.append((j, ctx))
print('raw disp-0x26C hits in .text:', len(hits))

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
# exports for naming
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
exp = pe.DIRECTORY_ENTRY_EXPORT.symbols
addr2name = {}
for e in exp:
    if e.name:
        addr2name[e.address] = e.name.decode()

def fn_of(rva_off):
    """nearest exported function start <= rva_off"""
    best = None
    for a, n in addr2name.items():
        if a <= rva_off and (best is None or a > best[0]):
            best = (a, n)
    return best

kinds = collections.Counter()
writers = []
for off, ctx in hits:
    # decode a window ending after the hit
    win = code[max(0, off - 10): off + 10]
    found = False
    for back in range(min(10, off), 0, -1):
        chunk = code[off - back: off + 6]
        for ins in md.disasm(chunk, rva + off - back):
            if ins.address <= rva + off < ins.address + len(ins.bytes):
                m = ins.mnemonic + ' ' + ins.op_str
                if '0x26c' in m:
                    found = True
                    fn = fn_of(off)
                    kind = 'WRITE' if re.match(r'mov|and|or|xor|sub|add|inc|dec|pop', ins.mnemonic) and ('[' in ins.op_str.split(',')[0] if ',' in ins.op_str else True) else 'read'
                    # crude write detect: dest operand contains [..+0x26c]
                    dest = ins.op_str.split(',')[0] if ',' in ins.op_str else ins.op_str
                    is_write = '[' in dest and '0x26c' in dest and ins.mnemonic not in ('cmp', 'test', 'push', 'lea')
                    kinds[(ins.mnemonic, is_write)] += 1
                    if is_write:
                        writers.append((rva + off, fn, ins.mnemonic, ins.op_str))
                    break
        if found: break

print('\nwrite-site count:', len(writers))
for va, fn, mn, ops in writers:
    nm = fn[1] if fn else '??'
    print(f'  {va + img:08X}  {mn} {ops}   <- {nm[:80]}')
