#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D63e — Angel RD completo (0x176b10..ret) con formato limpio, y censo de
a quién llama en cada rama de weapon-type (0x72/0x7f/0x70/0x81/0x83...).
Propósito: entender la estructura COMPLETA del override de familia del angel
y localizar TODOS los caminos que llevan a pain/stagger.
"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/rix-server/entitiesmp.dll'
d = open(DLL,'rb').read()
BASE = 0x35000000
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs:
            return ro + (rva-va)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
off = rva2off(0x176b10)
code = d[off:off+0xd00]
out = []
for ins in md.disasm(code, BASE+0x176b10):
    out.append(ins)
    if ins.mnemonic == 'ret':
        break

print(f'angel RD: {len(out)} instrs, final {out[-1].address:#x}')
with open('/tmp/angel_clean.log','w') as f:
    for ins in out:
        f.write(f'{ins.address:#x}: {ins.mnemonic:8} {ins.op_str}\n')

# resumen: calls directos y branches a weapon-types
print('=== calls directos ===')
for ins in out:
    if ins.mnemonic=='call' and ins.op_str.startswith('0x'):
        print(f'  {ins.address:#x}: call {ins.op_str}')
print('=== cmp eax, imm (weapon dispatch) ===')
for i, ins in enumerate(out):
    if ins.mnemonic=='cmp' and ins.op_str.startswith('eax,'):
        print(f'  {ins.address:#x}: cmp {ins.op_str}')
