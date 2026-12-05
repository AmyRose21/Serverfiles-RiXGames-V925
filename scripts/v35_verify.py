#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v35 verify — batería unicorn de los 5 stubs en 2 bases reubicadas.

Enfoque PC-final (S63): emu_start(stub, until) y comparar el PC resultante.
  caso BOSS: [this] = vtable del clon (reubicada)  -> hasta RET_MARK
             => pc==RET_MARK, esp==STACK+4 (ret consumió retaddr), eax intacto.
  caso NPC : [this] = vtable retail angel          -> hasta stagger_va
             => pc==stagger_va (jmp al stagger original).
Los imm32 de los stubs se reubican aplicando las relocs HIGHLOW del .reloc
(como hace el loader de Windows) antes de ejecutar.
"""
import struct
from unicorn import *
from unicorn.x86_const import *
import pefile

DLL = '/home/z/my-project/work/v35/entitiesmp_v35.dll'
d = open(DLL,'rb').read()
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
RELOC = [s for s in secs if s[0]=='.reloc'][0]

STUBS = [(0x9a9a60, 0x175690),
         (0x9a9a70, 0x167f80),
         (0x9a9a7e, 0x168220),
         (0x9a9a8c, 0x1680c0),
         (0x9a9a9a, 0x175410)]
VTC = 0x359a9000
BASES = [0x35000000, 0x37000000]

def load_image(mu, base):
    for n_,va_,vs_,ro_,rs_ in secs:
        mu.mem_write(base+va_, d[ro_:ro_+rs_])

def apply_relocs(mu, base, delta):
    p = RELOC[3]; end = p + RELOC[4]
    while p < end:
        pg, sz = struct.unpack('<II', d[p:p+8])
        if pg == 0 and sz == 0: break
        for i in range((sz-8)//2):
            e = struct.unpack('<H', d[p+8+2*i:p+8+2*i+2])[0]
            if (e >> 12) == 3:
                va = base + pg + (e & 0xfff)
                v = struct.unpack('<I', mu.mem_read(va, 4))[0]
                mu.mem_write(va, struct.pack('<I', v + delta))
        p += sz

results = []
for base in BASES:
    delta = base - 0x35000000
    for stub_rva, tgt_rva in STUBS:
        for case in ('boss', 'npc'):
            mu = Uc(UC_ARCH_X86, UC_MODE_32)
            mu.mem_map(base, 0x9c0000)
            load_image(mu, base)
            apply_relocs(mu, base, delta)
            this_addr = base + 0x500000
            if case == 'boss':
                mu.mem_write(this_addr, struct.pack('<I', VTC + delta))
            else:
                mu.mem_write(this_addr, struct.pack('<I', 0x354e5fe4 + delta))
            stub_va = base + stub_rva
            stagger_va = base + tgt_rva
            RET_MARK = base + 0x50f000
            STACK = base + 0x50ff00
            mu.mem_write(STACK, struct.pack('<I', RET_MARK))
            mu.reg_write(UC_X86_REG_ESP, STACK)
            mu.reg_write(UC_X86_REG_ECX, this_addr)
            mu.reg_write(UC_X86_REG_EAX, 0xdeadbeef)
            until = RET_MARK if case == 'boss' else stagger_va
            try:
                mu.emu_start(stub_va, until, timeout=2_000_000)
            except UcError:
                pass
            pc = mu.reg_read(UC_X86_REG_EIP)
            esp = mu.reg_read(UC_X86_REG_ESP)
            eax = mu.reg_read(UC_X86_REG_EAX)
            if case == 'boss':
                ok = pc == RET_MARK and esp == STACK + 4 and eax == 0xdeadbeef
                desc = f'boss RET directo (pc {pc:#x}, esp+4, eax intacto)'
            else:
                ok = pc == stagger_va
                desc = f'npc jmp stagger ({pc:#x}=={stagger_va:#x})'
            results.append((base, stub_rva, case, ok))
            print(f'  [{"PASS" if ok else "FAIL"}] base {base:#x} stub {stub_rva:#x} {case}: {desc}')

print()
npass = sum(1 for r in results if r[3])
print(f'RESULTADO: {npass}/{len(results)}')
for base in BASES:
    bs = [r for r in results if r[0]==base]
    print(f'  base {base:#x}: {sum(1 for r in bs if r[3])}/{len(bs)}')
assert npass == len(results), 'BATERÍA INCOMPLETA'
print('ALL PASS')
