#!/usr/bin/env python3
"""
unicorn emulation of the v14 sword-hitbox stub at RVA 0x9a9900 (rebased base
0x606b0000 — ASLR-immune rel32) + the retail fall tick call-through.

Scenarios (fake engine fns at the IAT targets and internal fns):
 A) sword of OUR angel (owner slot 156), 1 victim in box -> DamageAround called
    with sword's CURRENT position, latch [0x3a4]=1 set, container cleared, then
    tail-jmp to fall tick (executed as a marker), stack balanced.
 B) same but FindEntitiesRange returns 0 victims -> NO DamageAround, NO latch,
    fall tick still runs (keeps trying next ticks).
 C) sword with latch already 1 -> straight retail, no IAT calls.
 D) sword with owner=NULL -> retail.
 E) sword of another knight (owner slot 103) -> retail.
Stack balance: at tail-jmp esp must equal entry esp (after our 3 pops), and
ebx/edi/ebp preserved; ecx=sword restored before the jmp.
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
GETPLACE_IAT = 0x354be070 - 0x35000000 + pe_base   # IAT slot VA (rebased)
FINDRANGE_IAT = 0x354be4b8 - 0x35000000 + pe_base
COUNT = 0xb0a0
CLEAR = 0x15b10

mu_calls = []

def make_mu(getplace_xyz, victims):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(pe_base, 0x2000000)
    for s in pe.sections:
        va = pe_base + s.VirtualAddress
        raw = dll[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
        mu.mem_write(va, raw)

    # simulate loader relocs for the stub's two absolute IAT derefs:
    for imm in (0x354be070, 0x354be4b8):
        pat = struct.pack('<I', imm)
        blob = mu.mem_read(pe_base + STUB, 304)
        idx = blob.find(pat)
        while idx != -1:
            mu.mem_write(pe_base + STUB + idx, struct.pack('<I', imm - 0x35000000 + pe_base))
            idx = blob.find(pat, idx+1)
    # fake GetPlacement: returns ptr to a static placement (x,y,z)
    pl = pe_base + 0x1900000
    mu.mem_write(pl, struct.pack('<fff', *getplace_xyz))
    mu.mem_write(GETPLACE_IAT, struct.pack('<I', pe_base + 0x1910000))
    mu.mem_write(pe_base + 0x1910000,
                 b'\xb8' + struct.pack('<I', pl) + b'\xc3')       # mov eax,pl; ret
    # fake FindEntitiesInRange: ret 0xC; fills container count = victims
    mu.mem_write(FINDRANGE_IAT, struct.pack('<I', pe_base + 0x1911000))
    # fake: mov eax,[esp+8](cont ptr); mov [eax+8],victims; mov eax,victims; ret 0xc
    mu.mem_write(pe_base + 0x1911000,
                 b'\x8b\x44\x24\x08' +                          # mov eax,[esp+8] cont
                 b'\xc7\x40\x08' + struct.pack('<I', victims) + # mov [eax+8],victims
                 b'\xb8' + struct.pack('<I', victims) + b'\xc2\x0c\x00')
    # fake count fn: mov eax,[ecx+8]; ret
    mu.mem_write(pe_base + COUNT, b'\x8b\x41\x08\xc3')
    # fake clear: ret
    mu.mem_write(pe_base + CLEAR, b'\xc3')
    # fake DamageAround: ret 0xC + record args
    mu.mem_write(pe_base + 0x1912000,
                 b'\x89\x0d' + struct.pack('<I', pe_base + 0x1913000) +   # mov [slot],ecx
                 b'\xa1' + struct.pack('<I', 0) + b'\xc2\x0c\x00')       # (pad) ret 0xc
    # hook DamageAround via tracing instead: write 'ret 0xC' only
    mu.mem_write(pe_base + DAMAGE_AR, b'\xc2\x0c\x00')
    # fall tick marker: int3-like 'ret 4'? fall tick is a thiscall no-args: make marker:
    mu.mem_write(pe_base + FALL, b'\xb8\x77\x00\x00\x00\xc3')   # mov eax,0x77; ret
    # trace hooks
    def hook_dm(uc, addr, size, ud):
        if addr == pe_base + DAMAGE_AR:
            ecx = uc.reg_read(UC_X86_REG_ECX)
            sp = uc.reg_read(UC_X86_REG_ESP)
            x,y,z = struct.unpack('<fff', uc.mem_read(sp+4, 12))
            mu_calls.append(('DamageAround', ecx, x, y, z))
    mu.hook_add(UC_HOOK_CODE, hook_dm)
    return mu

def run(name, owner_ptr_slot, latch, getplace_xyz, victims):
    mu_calls.clear()
    mu = make_mu(getplace_xyz, victims)
    sword = pe_base + 0x1000 + 0x100000
    # owner entity with slot field:
    if owner_ptr_slot is None:
        owner = 0
    else:
        owner = pe_base + 0x1000 + 0x110000
        mu.mem_write(owner + 0x38ac, struct.pack('<I', owner_ptr_slot))
    mu.mem_write(sword + 0x364, struct.pack('<I', owner))
    mu.mem_write(sword + 0x3a4, struct.pack('<I', latch))
    mu.mem_write(sword + 0x3b8, struct.pack('<f', 3.0))
    STACK = 0x70000000
    mu.mem_map(STACK-0x10000, 0x20000)
    sp = STACK
    mu.mem_write(sp, struct.pack('<I', 0x60000000))   # return addr marker
    mu.mem_map(0x60000000, 0x10000); mu.mem_write(0x60000000, b'\xcc')
    mu.reg_write(UC_X86_REG_ESP, sp)
    mu.reg_write(UC_X86_REG_ECX, sword)
    mu.reg_write(UC_X86_REG_EBX, 0x11111111)
    mu.reg_write(UC_X86_REG_EDI, 0x22222222)
    mu.reg_write(UC_X86_REG_EBP, 0x33333333)
    mu.emu_start(pe_base + STUB, 0x60000000)
    eax = mu.reg_read(UC_X86_REG_EAX)
    esp = mu.reg_read(UC_X86_REG_ESP)
    ecx = mu.reg_read(UC_X86_REG_ECX)
    ebx = mu.reg_read(UC_X86_REG_EBX)
    ebp = mu.reg_read(UC_X86_REG_EBP)
    latch_after = struct.unpack('<I', mu.mem_read(sword + 0x3a4, 4))[0]
    ok = (esp == sp + 4) and (ecx == sword) and ebx == 0x11111111 and ebp == 0x33333333
    print(f'{name}: fall-tick-eax={eax:#x} stack_ok={esp==sp+4} ecx_ok={ecx==sword} '
          f'ebx/ebp_ok={ebx==0x11111111 and ebp==0x33333333} latch={latch_after} '
          f'calls={mu_calls}')
    return eax, ok, latch_after

# A) our angel, victim present
r = run('A) angel+victim', 156, 0, (10.0, 7.5, -3.0), 2)
assert r[0] == 0x77 and r[1] and r[2] == 1 and mu_calls and mu_calls[0][2:] == (10.0, 7.5, -3.0), 'A FAIL'
# B) our angel, no victims
r = run('B) angel+no-victim', 156, 0, (10.0, 7.5, -3.0), 0)
assert r[0] == 0x77 and r[1] and r[2] == 0 and not mu_calls, 'B FAIL'
# C) latch set
r = run('C) latch', 156, 1, (10.0, 7.5, -3.0), 5)
assert r[0] == 0x77 and r[1] and not mu_calls, 'C FAIL'
# D) owner null
r = run('D) owner null', None, 0, (10.0, 7.5, -3.0), 5)
assert r[0] == 0x77 and r[1] and not mu_calls, 'D FAIL'
# E) other knight
r = run('E) other knight', 103, 0, (10.0, 7.5, -3.0), 5)
assert r[0] == 0x77 and r[1] and not mu_calls, 'E FAIL'
print('ALL V14 STUB SCENARIOS PASS')
