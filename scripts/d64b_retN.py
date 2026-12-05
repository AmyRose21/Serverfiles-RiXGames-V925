#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D64b — ret N exacto de cada función de stagger (firma de cleanup).

El cleanup es consistente dentro de cada función (si no, el retail estaría
roto). Extraigo el PRIMER ret del flujo lineal de cada función y lo
cross-checkeo contra los args que el call site empuja:
  site 0x72: fstp [esp] (1 float)   -> callee A debe limpiar 0 (c3) o 4
  site 0x7f: fstp [esp] (1 float)   -> 0 o 4
  site 0x70: push edx + sub esp 0x78 -> 0x7c
  site 0x81: fstp [esp] (1 float)   -> 0 o 4
  site 0x83: fstp [esp] (1 float)   -> 0 o 4
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

d = open('/home/z/my-project/rix-server/entitiesmp.dll','rb').read()
BASE = 0x35000000
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro+(rva-va)
md = Cs(CS_ARCH_X86, CS_MODE_32)

FUNCS = [
    (0x175690, 'A rama 0x72'),
    (0x167f80, 'rama 0x7f'),
    (0x168220, 'rama 0x70'),
    (0x1680c0, 'rama 0x81'),
    (0x175410, 'B rama 0x83'),
]
for rva, label in FUNCS:
    off = rva2off(rva)
    first_ret = None
    n_ins = 0
    for ins in md.disasm(d[off:off+0x400], BASE+rva):
        n_ins += 1
        if ins.mnemonic == 'ret':
            first_ret = ins
            break
    if first_ret:
        print(f'{label:14} 0x{rva:x}: primer ret @ {first_ret.address:#x} op={first_ret.op_str!r} bytes={first_ret.bytes.hex()} ({n_ins} instrs)')
    else:
        print(f'{label:14} 0x{rva:x}: SIN ret en 0x400 bytes ({n_ins} instrs)')

print()
print('Cross-check call sites (args empujados):')
off = rva2off(0x176b10)
out = list(md.disasm(d[off:off+0x2a0], BASE+0x176b10))
for ins in out:
    if ins.mnemonic in ('push','sub','fstp','call','jmp') and 0x35176bc1 <= ins.address <= 0x35176d30:
        print(f'  {ins.address:#x}: {ins.mnemonic:6} {ins.op_str}')
