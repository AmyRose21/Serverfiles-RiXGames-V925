#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""D63b — Profundizar Diablo: vtable, ctor, ReceiveDamage override del Diablo.

Del censo salieron:
  CNpcDiablo   desc @RVA 0x636a20: id 0x566, factory 0x3519b770, parent 0x35637228
  CNpcDiabloBase desc @RVA 0x637248: id 0x565, factory 0x351a17f0, parent 0x35634a68
Objetivo:
  1) Seguir factory -> ctor -> vtable install (mov [reg], imm 0x35xxxxxx)
  2) Leer vtable del Diablo y comparar slot[68] (ReceiveDamage override)
     contra la del angel (0x35176b10) y las 135 NPC vtables.
  3) ¿Slot[68] del Diablo = RET INMEDIATO o función distinta?
"""
import struct, re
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

def off2rva(off):
    for n,va,vs,ro,rs in secs:
        if ro <= off < ro+rs:
            return va + (off-ro)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def disasm(rva, n=40, label=''):
    off = rva2off(rva)
    code = d[off:off+n*8]
    print(f'--- disasm {label} RVA {rva:#x} ---')
    for ins in md.disasm(code, BASE+rva):
        print(f'  {ins.address:#x}: {ins.mnemonic:8} {ins.op_str}')
        if ins.mnemonic in ('ret','jmp'):
            pass

# ---------------- 1) factory CNpcDiablo 0x3519b770 ----------------
print('=== 1) Factory CNpcDiablo (RVA 0x19b770) ===')
disasm(0x19b770, 20, 'factory CNpcDiablo')

# ---------------- 2) factory CNpcDiabloBase 0x351a17f0 ----------------
print('\n=== 2) Factory CNpcDiabloBase (RVA 0x1a17f0) ===')
disasm(0x1a17f0, 20, 'factory CNpcDiabloBase')

# ---------------- 3) Vtables: buscar mov [reg], imm y leer vtable ----------------
# Escanear un rango del ctor: encontrar "mov dword ptr [reg], imm32" con imm en .rdata
def find_vtable_install(rva, n=80):
    off = rva2off(rva)
    code = d[off:off+n*8]
    found = []
    for ins in md.disasm(code, BASE+rva):
        # mov [reg], imm  -> opcode C7 07 / C7 00
        if ins.mnemonic == 'mov' and ins.op_str.startswith('dword ptr ['):
            # parsear imm si existe al final
            try:
                imm = int(ins.op_str.split(',')[-1].strip(), 16)
            except Exception:
                continue
            if 0x35000000 <= imm < 0x36000000:
                found.append((ins.address-BASE, imm))
    return found

print('\n=== 3) vtable installs en factory CNpcDiablo ===')
vt = find_vtable_install(0x19b770, 30)
print(vt)
for rva_vt, imm in vt:
    print(f'  ctor instala vtable VA {imm:#x} (RVA {imm-BASE:#x})')

# leer vtable: slots
def read_vtable(va, count=90, label='vtable'):
    rva = va - BASE
    off = rva2off(rva)
    print(f'--- {label} @VA {va:#x} (RVA {rva:#x}) ---')
    slots = []
    for i in range(count):
        v = struct.unpack('<I', d[off+i*4:off+i*4+4])[0]
        slots.append(v)
    return slots

if vt:
    va_vt = vt[0][1]
    slots = read_vtable(va_vt, 90, 'vtable CNpcDiablo')
    print(f'slot[68] = {slots[68]:#x} (RVA {slots[68]-BASE:#x})' if slots[68] else 'slot68 null')
    # comparar con angel override 0x35176b10
    print(f'  angel-family slot[68] override = 0x35176b10')
    print(f'  DIABLO slot[68]                = {slots[68]:#x}')
    # ¿Es RET puro?
    rva68 = slots[68]-BASE
    off68 = rva2off(rva68)
    print(f'  bytes @slot68 func: {d[off68:off68+16].hex()}')

# ---------------- 4) vtable DiabloBase ----------------
print('\n=== 4) vtable de CNpcDiabloBase ===')
vtb = find_vtable_install(0x1a17f0, 30)
print(vtb)
if vtb:
    va_vtb = vtb[0][1]
    slots_b = read_vtable(va_vtb, 90, 'vtable CNpcDiabloBase')
    print(f'base slot[68] = {slots_b[68]:#x} (RVA {slots_b[68]-BASE:#x})' if slots_b[68] else 'base slot68 null')
    rva68b = slots_b[68]-BASE
    off68b = rva2off(rva68b)
    print(f'  bytes @base slot68 func: {d[off68b:off68b+16].hex()}')
