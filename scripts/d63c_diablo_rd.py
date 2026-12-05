#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D63c — ReceiveDamage del DIABLO (0x351a31d0) completo, vs angel (0x35176b10).

El Diablo tiene override PROPIO: vtable CNpcDiablo @VA 0x354ec654 slot[68]=0x351a31d0.
El angel usa el override de familia 0x35176b10 (compartido con 135 NPCs).
Objetivo: desensamblar 0x351a31d0 COMPLETO (hasta ret) y catalogar:
  - ¿llama al stagger 0x35175690? ¿con qué condiciones?
  - ¿gates propios? ¿flags? ¿return temprano?
  - ¿Qué hace distinto que explica que NUNCA se interrumpe?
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

def disasm_full(rva_start, max_bytes=0x900, label=''):
    off = rva2off(rva_start)
    code = d[off:off+max_bytes]
    out = []
    depth_ret = 0
    for ins in md.disasm(code, BASE+rva_start):
        out.append(ins)
        if ins.mnemonic == 'ret':
            break
    print(f'=== {label} RVA {rva_start:#x}: {len(out)} instrs hasta primer ret ===')
    for ins in out:
        print(f'  {ins.address:#x}: {ins.bytes.hex():24} {ins.mnemonic:8} {ins.op_str}')
    return out

ins_diablo = disasm_full(0x1a31d0, 0x900, 'CNpcDiablo::ReceiveDamage')
print(f'\nTotal instrs: {len(ins_diablo)}')

# resumen: todas las llamadas directas e indirectas + refs a stagger
print('\n=== resumen llamadas directas (e8) ===')
for ins in ins_diablo:
    if ins.mnemonic == 'call' and ins.op_str.startswith('0x'):
        print(f'  {ins.address:#x}: call {ins.op_str}')
print('\n=== refs a 0x35175690 (stagger)? ===')
hit = any('35175690' in ins.op_str for ins in ins_diablo)
print('stagger llamado DIRECTAMENTE:', hit)
# vtable slots invocados
print('\n=== slots vtable invocados (mov edx,[eax+N*4]; call edx) ===')
import re
for i, ins in enumerate(ins_diablo):
    if ins.mnemonic == 'mov' and ins.op_str.startswith('edx, dword ptr [eax +'):
        print(f'  {ins.address:#x}: {ins.op_str}  (slot {int(ins.op_str.split("+")[-1].rstrip("]"),16)//4})')
