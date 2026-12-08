#!/usr/bin/env python3
"""S99b: find all writes/reads of the TEAM byte at entity+0x26C in
entitiesmp.dll, and locate the ESpawnNpc Initialize handler that sets it."""
import capstone
import pefile

PATH = '/home/z/my-project/repo/entitiesmp.dll'
data = open(PATH, 'rb').read()
pe = pefile.PE(PATH, fast_load=True)
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().rstrip('\x00')) for s in pe.sections]
BASE = pe.OPTIONAL_HEADER.ImageBase
text = None
for (srva, vsz, raw, name) in secs:
    if name == '.text':
        text = (BASE + srva, raw, vsz)
tva, traw, tsz = text
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

# scan .text for instructions touching [reg + 0x26c]
hits = []
code = data[traw:traw + tsz]
for ins in md.disasm(code, tva):
    s = ins.op_str
    if ('0x26c' in s) and (ins.mnemonic.startswith('mov') or ins.mnemonic in ('cmp', 'movzx', 'movsx', 'push', 'xor')):
        # keep only memory operands like [esi + 0x26c]
        if '+ 0x26c]' in s or '0x26c]' in s:
            hits.append(ins)

print(f'{len(hits)} touches of +0x26C in .text:')
for ins in hits:
    kind = 'WRITE' if (ins.mnemonic == 'mov' and ins.op_str.split(',')[0].strip().startswith('byte ptr') or ins.op_str.split(',')[0].strip().startswith('dword ptr [') or ins.op_str.split(',')[0].strip().startswith('[')) else 'read'
    print(f'{ins.address:08X}  {ins.mnemonic:8s} {ins.op_str}   [{kind}]')
