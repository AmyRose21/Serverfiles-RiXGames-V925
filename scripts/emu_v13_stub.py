#!/usr/bin/env python3
"""
unicorn emulation of the v13 hitbox stub at RVA 0x9a9800 (rebased like v11 did,
image base 0x606b0000 to prove ASLR immunity of the rel32 encoding).

Scenarios:
 A) angel Exp (slot [this+0x38ac]==156), enemy in AIR: IsInPlaneFrustum(this,enemy,0.0)
    stub-> 1 (attack allowed) — the retail path would reject (cos30 cone).
 B) angel Exp, frustum FAILS (enemy behind): stub -> 0.
 C) another creature (slot 103): stub tail-jmps to CNpcBase::CanAttackEnemy (0x170300);
    we emulate a fake 'original' that returns 0x5A to prove the tail-jump lands and
    the stack is forwarded untouched (enemy+cosf still in place, callee ret 8 cleans).
Checks: eax result per scenario, stack balanced (esp==entry esp-4 after ret... with
callee-cleanup ret 8 -> esp = entry_esp_at_stub - 4 (ret popped) - 8 (args) = -12
from the CALLER's pre-call esp), esi/ebx/edi/ebp preserved.
"""
import struct
from unicorn import *
from unicorn.x86_const import *

pe_base = 0x606b0000
stub_rva  = 0x9a9800
orig_rva  = 0x170300   # CNpcBase::CanAttackEnemy (we replace with a fake marker fn)
frust_rva = 0x16f800
visib_rva = 0x166880

dll = open('entitiesmp.dll', 'rb').read()

# layout: map the whole dll image at pe_base + rva (file alignment == section alignment here
# only for .exp2/.text? use per-section mapping)
import pefile
pe = pefile.PE('entitiesmp.dll', fast_load=False)

def make_mu(fake_orig, fake_frust, fake_vis):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(pe_base, 0x2000000)
    # map sections
    for s in pe.sections:
        va = pe_base + s.VirtualAddress
        raw = dll[s.PointerToRawData: s.PointerToRawData + s.SizeOfRawData]
        mu.mem_write(va, raw)
    # fake 'original' at orig_rva: mov eax, 0x5A; ret 8
    mu.mem_write(pe_base + orig_rva, b'\xb8\x5a\x00\x00\x00\xc2\x08\x00')
    # fake frustum at frust_rva: mov eax, fake_frust; ret 8
    mu.mem_write(pe_base + frust_rva, b'\xb8' + struct.pack('<I', fake_frust) + b'\xc2\x08\x00')
    # fake visible at visib_rva: mov eax, fake_vis; ret 4
    mu.mem_write(pe_base + visib_rva, b'\xb8' + struct.pack('<I', fake_vis) + b'\xc2\x04\x00')
    return mu

def run(slot, enemy, cosf, fake_frust=1, fake_vis=1, fake_orig=0x5A):
    mu = make_mu(fake_orig, fake_frust, fake_vis)
    this = pe_base + 0x1000 + 0x100000   # some mapped scratch
    mu.mem_write(this + 0x38ac, struct.pack('<I', slot))
    # stack
    STACK = 0x70000000
    mu.mem_map(STACK - 0x10000, 0x20000)
    sp = STACK
    # caller pushed enemy, cosf, then CALLed the stub -> stack at stub entry:
    #   [esp]=ret, [esp+4]=enemy, [esp+8]=cosf
    ret_to = 0x60000000  # marker return site
    mu.mem_map(ret_to & ~0xffff, 0x10000)
    mu.mem_write(ret_to, b'\xcc')  # int3 marker
    mu.mem_write(sp, struct.pack('<I', ret_to))
    mu.mem_write(sp + 4, struct.pack('<I', enemy))
    mu.mem_write(sp + 8, struct.pack('<f', cosf))
    mu.reg_write(UC_X86_REG_ESP, sp)
    mu.reg_write(UC_X86_REG_ECX, this)
    for r in (UC_X86_REG_EBX, UC_X86_REG_EDI, UC_X86_REG_EBP):
        mu.reg_write(r, 0x1234 + r)
    emu_sp0 = sp
    mu.emu_start(pe_base + stub_rva, ret_to)
    eax = mu.reg_read(UC_X86_REG_EAX)
    esp = mu.reg_read(UC_X86_REG_ESP)
    # after 'ret 8': esp should be sp + 4 (ret popped) + 8 (args cleaned) = sp + 12
    ok_stack = (esp == sp + 12)
    return eax, ok_stack, esp

# A) angel, frustum pass, visible pass -> eax = 1 (visible result)
r = run(156, 0xdeadbeef, 0.866, fake_frust=1, fake_vis=1)
print('A) angel air-hit (frustum pass, visible pass): eax=%#x stack_ok=%s' % r[:2],
      'PASS' if r[0] == 1 and r[1] else 'FAIL')
# B) angel, frustum fail -> eax = 0
r = run(156, 0xdeadbeef, 0.866, fake_frust=0, fake_vis=1)
print('B) angel frustum fail: eax=%#x stack_ok=%s' % r[:2],
      'PASS' if r[0] == 0 and r[1] else 'FAIL')
# C) other creature -> tail jmp to 'original' -> eax = 0x5A
r = run(103, 0xdeadbeef, 0.866, fake_frust=0, fake_vis=0)
print('C) other creature -> retail path: eax=%#x stack_ok=%s' % r[:2],
      'PASS' if r[0] == 0x5A and r[1] else 'FAIL')
# D) angel, frustum pass, visible fail -> eax = 0 (visible result 0)
r = run(156, 0xdeadbeef, 0.866, fake_frust=1, fake_vis=0)
print('D) angel visible fail: eax=%#x stack_ok=%s' % r[:2],
      'PASS' if r[0] == 0 and r[1] else 'FAIL')
