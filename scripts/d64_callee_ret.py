#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D64 — Convención de las funciones de stagger del RD del angel.

Tesis del fallo v35: hooks #2-5 usaron jmp en vez de call. Los callees
hacen ret N (limpian args del stack del CALLER). Sin call => sin retaddr
=> ret N consume el primer arg como direccion de retorno => stack roto.
Aqui: enumerar TODOS los `ret` de cada funcion y sus N, y los args que
el RD empuja antes de cada call site.
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

d = open('/home/z/my-project/rix-server/entitiesmp.dll','rb').read()  # v35 instalada (mismas .text que v34/v23 en estas zonas)
BASE = 0x35000000
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro+(rva-va)
md = Cs(CS_ARCH_X86, CS_MODE_32)

def all_rets(func_rva, label, maxb=0x600):
    off = rva2off(func_rva)
    out = []
    for ins in md.disasm(d[off:off+maxb], BASE+func_rva):
        out.append(ins)
        if ins.mnemonic in ('ret','jmp') and (ins.mnemonic=='ret'):
            # no cortar: puede haber varios ret
            pass
    rets = [i for i in out if i.mnemonic == 'ret']
    print(f'=== {label} 0x{func_rva:x}: {len(rets)} rets ===')
    for r in rets:
        print(f'   ret @ {r.address:#x}: op_str={r.op_str!r} bytes={r.bytes.hex()}')
    return out

for rva, label in [(0x175690,'stagger A (rama 0x72)'),
                   (0x167f80,'stagger 0x7f'),
                   (0x168220,'stagger 0x70'),
                   (0x1680c0,'stagger 0x81'),
                   (0x175410,'stagger B (rama 0x83)')]:
    all_rets(rva, label)

print()
print('=== call sites: args empujados por el RD antes de cada call ===')
# desensamblar RD del angel 0x176b10..0x176d40 con foco en los 5 sites
off = rva2off(0x176b10)
out = list(md.disasm(d[off:off+0x2a0], BASE+0x176b10))
for ins in out:
    if ins.address in (0x35176bd0, 0x35176c48, 0x35176c95, 0x35176cdc, 0x35176d1b):
        print('   ...')
    if 0x35176bd0 <= ins.address <= 0x35176bd7 or \
       0x35176c48 <= ins.address <= 0x35176c59 or \
       0x35176c95 <= ins.address <= 0x35176caf or \
       0x35176cdc <= ins.address <= 0x35176cf0 or \
       0x35176d1b <= ins.address <= 0x35176d30:
        print(f'  {ins.address:#x}: {ins.mnemonic:8} {ins.op_str}')
