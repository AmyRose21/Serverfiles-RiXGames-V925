#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D63d — Diferencia estructural: ReceiveDamage Diablo vs Angel (familia).

A) 0x3515e850: qué es (llamada en la misma posición relativa donde el
   angel llama a 0x3515e850? verificar) — comparar bloques equivalentes.
B) ReceiveDamage Angel 0x35176b10: ¿llama stagger 0x35175690? ¿dónde?
C) Guard 0x3920/0x3948: el Diablo consulta [esi+0x3920] y [esi+0x3948]
   (NO 0x3920/0x391c como el angel) — mapear ambos guards.
D) Los calls vt[0x258] y vt[0x15c]: comparar qué funciones resuelven
   para Diablo vs Angel (¿mismo slot 0x258 = ApplyDamage?).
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

def disasm_range(rva_start, rva_end, label):
    off = rva2off(rva_start)
    code = d[off:off+(rva_end-rva_start)]
    out = list(md.disasm(code, BASE+rva_start))
    print(f'=== {label} RVA {rva_start:#x}..{rva_end:#x}: {len(out)} instrs ===')
    for ins in out:
        print(f'  {ins.address:#x}: {ins.mnemonic:8} {ins.op_str}')
    return out

print('### A) 0x3515e850 (llamada por Diablo en el punto donde angel hace otra cosa)')
disasm_range(0x15e850, 0x15e980, 'func 0x3515e850')

print('\n### B) ReceiveDamage ANGEL 0x35176b10: ubicar calls a stagger 0x35175690')
ins_angel = disasm_range(0x176b10, 0x176d00, 'angel RD')
# buscar call stagger
for ins in ins_angel:
    if ins.mnemonic=='call' and '35175690' in ins.op_str:
        print(f'>>> STAGGER CALL @ {ins.address:#x}')

print('\n### C) guard 0x3920/0x3948 en angel RD?')
for ins in ins_angel:
    if '0x3920' in ins.op_str or '0x3948' in ins.op_str or '0x391c' in ins.op_str:
        print(f'  angel: {ins.address:#x}: {ins.mnemonic} {ins.op_str}')
