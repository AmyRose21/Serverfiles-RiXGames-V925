#!/usr/bin/env python3
"""
ASLR end-to-end emulation of the v14 sword hitbox (S27 lesson #12):
simulate the loader at base 0x606b0000 (the user's real crash-dump base):
 1) map sections, apply the page-0x9a9000 reloc block (all HIGHLOW entries)
 2) hook the rebased IAT slots with fake engine fns
 3) run the stub for all 5 scenarios + the call site (Main's 'call stub'):
    entry esp has the retaddr like a real 'call'.
"""
import struct
from unicorn import *
from unicorn.x86_const import *
import pefile

pe = pefile.PE('entitiesmp.dll', fast_load=False)
dll = open('entitiesmp.dll','rb').read()
pe_base = 0x606b0000
STUB = 0x9a9900
FALL = 0xfa2e0
DAMAGE_AR = 0xf9fe0
COUNT = 0xb0a0
CLEAR = 0x15b10
calls = []

def make_mu(xyz, victims):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(pe_base, 0x2000000)
    for s in pe.sections:
        mu.mem_write(pe_base + s.VirtualAddress, dll[s.PointerToRawData:s.PointerToRawData+s.SizeOfRawData])
    # loader relocs (page 0x9a9000 block only — our stub's page):
    i = 0x6da4f4
    page, size = struct.unpack_from('<II', dll, i)
    n = (size-8)//2
    for e in struct.unpack_from('<%dH' % n, dll, i+8):
        typ, off = e >> 12, e & 0xfff
        if typ == 3 and off:
            a = pe_base + page + off
            old = struct.unpack('<I', mu.mem_read(a,4))[0]
            mu.mem_write(a, struct.pack('<I', old - 0x35000000 + pe_base))
    # engine fns at the REBASED IAT targets:
    gp_slot = pe_base + 0x4be070
    fr_slot = pe_base + 0x4be4b8
    pl = pe_base + 0x1900000
    mu.mem_write(pl, struct.pack('<fff', *xyz))
    mu.mem_write(gp_slot, struct.pack('<I', pe_base + 0x1910000))
    mu.mem_write(pe_base + 0x1910000, b'\xb8' + struct.pack('<I', pl) + b'\xc3')
    mu.mem_write(fr_slot, struct.pack('<I', pe_base + 0x1911000))
    mu.mem_write(pe_base + 0x1911000,
                 b'\x8b\x44\x24\x08' + b'\xc7\x40\x08' + struct.pack('<I', victims) +
                 b'\xb8' + struct.pack('<I', victims) + b'\xc2\x0c\x00')
    mu.mem_write(pe_base + COUNT, b'\x8b\x41\x08\xc3')
    mu.mem_write(pe_base + CLEAR, b'\xc3')
    mu.mem_write(pe_base + DAMAGE_AR, b'\xc2\x0c\x00')
    mu.mem_write(pe_base + FALL, b'\xb8\x77\x00\x00\x00\xc3')
    def hk(uc, addr, sz, ud):
        if addr == pe_base + DAMAGE_AR:
            sp = uc.reg_read(UC_X86_REG_ESP)
            x, y, z = struct.unpack('<fff', uc.mem_read(sp+4, 12))
            calls.append((uc.reg_read(UC_X86_REG_ECX), x, y, z))
    mu.hook_add(UC_HOOK_CODE, hk)
    return mu

def run(name, slot, latch, xyz, victims):
    calls.clear()
    mu = make_mu(xyz, victims)
    sword = pe_base + 0x101000
    owner = pe_base + 0x110000 if slot is not None else 0
    if owner: mu.mem_write(owner+0x38ac, struct.pack('<I', slot))
    mu.mem_write(sword+0x364, struct.pack('<I', owner))
    mu.mem_write(sword+0x3a4, struct.pack('<I', latch))
    mu.mem_write(sword+0x3b8, struct.pack('<f', 3.0))
    STACK = 0x70000000
    mu.mem_map(STACK-0x10000, 0x20000)
    mu.mem_write(STACK, struct.pack('<I', 0x60000000))
    mu.mem_map(0x60000000, 0x10000); mu.mem_write(0x60000000, b'\xcc')
    mu.reg_write(UC_X86_REG_ESP, STACK)
    mu.reg_write(UC_X86_REG_ECX, sword)
    mu.reg_write(UC_X86_REG_EBX, 0x11111111)
    mu.reg_write(UC_X86_REG_EBP, 0x33333333)
    mu.emu_start(pe_base + STUB, 0x60000000)
    eax = mu.reg_read(UC_X86_REG_EAX)
    esp = mu.reg_read(UC_X86_REG_ESP)
    ecx = mu.reg_read(UC_X86_REG_ECX)
    latch2 = struct.unpack('<I', mu.mem_read(sword+0x3a4,4))[0]
    ok = eax == 0x77 and esp == STACK+4 and ecx == sword
    print(f'{name}: eax={eax:#x} esp={esp:#x} ecx_ok={ecx==sword} latch={latch2} calls={calls} -> {"PASS" if ok else "FAIL"}')
    return ok, latch2, calls[:]

r1 = run('A) angel+victim@aire(7.5)', 156, 0, (10.0,7.5,-3.0), 2)
assert r1[0] and r1[1] == 1 and r1[2] and r1[2][0][1:] == (10.0,7.5,-3.0)
r2 = run('B) angel sin victimas', 156, 0, (10.0,7.5,-3.0), 0)
assert r2[0] and r2[1] == 0 and not r2[2]
r3 = run('C) latch=1', 156, 1, (10.0,7.5,-3.0), 5)
assert r3[0] and not r3[2]
r4 = run('D) owner NULL', None, 0, (10.0,7.5,-3.0), 5)
assert r4[0] and not r4[2]
r5 = run('E) otro knight(103)', 103, 0, (10.0,7.5,-3.0), 5)
assert r5[0] and not r5[2]
print('V14 ASLR END-TO-END: 5/5 PASS')
