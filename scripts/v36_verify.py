#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v36 unicorn verify — convención REAL de llamada (S64).

Para cada uno de los 5 sites se emula EXACTAMENTE lo que hace el RD del angel:
  [esp] = retaddr, [esp+4..] = args empujados por el caller (retail),
  ecx = this; luego se EJECUTA el hook `call stub`.
  caso BOSS: [this] = vtable clon -> stub: je -> ret N
             => PC==retaddr, ESP==esp_inicial + 4 + N  (call+retN cleanup)
  caso NPC : [this] = vtable retail -> stub: jmp stagger
             => PC==stagger (entrando con el stack EXACTO retail: retaddr del
                caller del hook en [esp]... NO: con el call del hook, [esp]
                = retaddr@hook+5 y debajo los args). Como el stagger retail
                hace ret N, verificamos PC==stagger al ENTRAR (emu_start hasta
                stagger_va) y que [esp]==retaddr_hook y [esp+4..] == args.
Relocs HIGHLOW aplicadas como el loader. 2 bases ASLR.
"""
import struct
from unicorn import *
from unicorn.x86_const import *
import pefile

DLL = '/home/z/my-project/work/v36/entitiesmp_v36.dll'
d = open(DLL,'rb').read()
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
RELOC = [s for s in secs if s[0]=='.reloc'][0]

SITES = [
    (0x176c10, 0x9a9a60, 0x175690, 0x00, 0x04),   # rama 0x72: caller empuja 1 float (4B)
    (0x176c54, 0x9a9a80, 0x167f80, 0x04, 0x04),   # rama 0x7f: 1 float
    (0x176ca4, 0x9a9a98, 0x168220, 0x7c, 0x7c),   # rama 0x70: push edx + 0x78 bytes
    (0x176ce5, 0x9a9ac0, 0x1680c0, 0x04, 0x04),   # rama 0x81: 1 float
    (0x176d2b, 0x9a9ae0, 0x175410, 0x00, 0x04),   # rama 0x83: 1 float
]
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
    for hook_rva, stub_rva, tgt_rva, cleanN, argsz in SITES:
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
            hook_va = base + hook_rva
            stub_va = base + stub_rva
            stagger_va = base + tgt_rva
            # stack: como el CALLER retail: [esp] ya NO tiene retaddr del hook
            # (el hook call lo empuja). Caller layout: args en [esp..], y
            # ejecutamos el call del hook => al entrar al stub:
            #   [esp]=retaddr(hook+5), [esp+4]=args...
            STACK = base + 0x50ff00
            esp0 = STACK - argsz - 0x40
            # args: rellenar con patrón reconocible
            for k in range(argsz//4):
                mu.mem_write(esp0 + 4*k, struct.pack('<I', 0xA0A0000+k))
            mu.reg_write(UC_X86_REG_ESP, esp0)
            mu.reg_write(UC_X86_REG_ECX, this_addr)
            mu.reg_write(UC_X86_REG_EAX, 0xdeadbeef)
            RETADDR = base + 0x50f000   # adonde 'volvería' el flujo del RD
            if case == 'boss':
                # ejecutamos el CALL del hook: retaddr = RETADDR ficticio.
                # tru: escribimos el call del hook tal cual está en la DLL y
                # ejecutamos desde el hook. PC final = RETADDR? NO: el call
                # real del hook retorna a hook+5. Para medir limpio:
                # emulamos hasta RETADDR escribiendo [esp]=RETADDR y
                # ejecutando el STUB directamente (como hace el call).
                mu.mem_write(esp0 - 4, struct.pack('<I', RETADDR))
                mu.reg_write(UC_X86_REG_ESP, esp0 - 4)
                try:
                    mu.emu_start(stub_va, RETADDR, timeout=2_000_000)
                except UcError:
                    pass
                pc = mu.reg_read(UC_X86_REG_EIP)
                esp = mu.reg_read(UC_X86_REG_ESP)
                eax = mu.reg_read(UC_X86_REG_EAX)
                ok = pc == RETADDR and esp == esp0 - 4 + 4 + cleanN and eax == 0xdeadbeef
                desc = f'boss: ret {cleanN:#x} -> PC retaddr, ESP restaurado (+{cleanN}), eax intacto'
            else:
                # npc: layout retail del caller ANTES del call:
                # [esp]=arg0.. (args ya en esp0); el call del hook empuja
                # retaddr => al ENTRAR al stagger: [esp]=hook+5, [esp+4]=arg0
                mu.reg_write(UC_X86_REG_ESP, esp0)
                try:
                    mu.emu_start(hook_va, stagger_va, timeout=2_000_000)
                except UcError:
                    pass
                pc = mu.reg_read(UC_X86_REG_EIP)
                esp = mu.reg_read(UC_X86_REG_ESP)
                ra = struct.unpack('<I', mu.mem_read(esp, 4))[0] if esp > base else 0
                arg0 = struct.unpack('<I', mu.mem_read(esp+4, 4))[0] if esp+4 > base else 0
                ok = pc == stagger_va and ra == hook_va + 5 and arg0 == 0xA0A0000
                desc = f'npc: PC stagger, [esp]==hook+5 ({ra:#x}), [esp+4]==arg0 ({arg0:#x})'
            results.append((base, stub_rva, case, ok))
            print(f'  [{"PASS" if ok else "FAIL"}] base {base:#x} site {hook_rva:#x} {case}: {desc}')

print()
npass = sum(1 for r in results if r[3])
print(f'RESULTADO: {npass}/{len(results)}')
for base in BASES:
    bs = [r for r in results if r[0]==base]
    print(f'  base {base:#x}: {sum(1 for r in bs if r[3])}/{len(bs)}')
assert npass == len(results), 'BATERÍA INCOMPLETA'
print('ALL PASS')
