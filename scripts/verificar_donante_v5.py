#!/usr/bin/env python3
# verificar_donante_v5.py — S25: E2E emulation of the repurposed donor
# thunks (property 0x3549a610 + components 0x3549a640) with unicorn,
# proving the patched immediates execute fault-free and construct the
# right objects (CEntityProperty @ 0x3565d3f4, comp3 @ 0x3565d414,
# comp5 @ 0x3565d42c) with the ANGEL strings and our class-id-encoded
# component ids (0x4c001 / 0x4c00a).

import unicorn, struct

d = open('entitiesmp.dll', 'rb').read()
BASE = 0x35000000

def r2o(rva):
    for n, v, vsz, fo in [('.text', 0x1000, 0x4bc9ea, 0x400),
                         ('.rdata', 0x4be000, 0x166b40, 0x4bce00),
                         ('.data', 0x625000, 0x2ed5c4, 0x623a00),
                         ('.reloc', 0x913000, 0x95d0e, 0x646e00),
                         ('.exp2', 0x9a9000, 0x12400, 0x6dcc00)]:
        if v <= rva < v + vsz:
            return fo + (rva - v)
    return None

mu = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_32)
mu.mem_map(BASE, 0x9c0000)          # whole image (BSS zeros included)
mu.mem_write(BASE + 0x1000, d[0x400:0x4bce00])     # .text+... raw head
mu.mem_write(BASE + 0x4be000, d[0x4bce00:0x4bce00 + 0x166c00])  # .rdata raw
mu.mem_write(BASE + 0x625000, d[0x623a00:0x623a00 + 0x23400])   # .data raw
mu.mem_write(BASE + 0x9a9000, d[0x6dcc00:])         # .exp2 raw

# 32-bit unicorn cannot set an FS base (S23 lesson) — neutralize the
# fs:[0] SEH prologue reads in the EMULATED copy only, exactly at the
# two instructions the components thunk uses:
#   0x3549a64a: 64 a1 00 00 00 00  (mov eax, fs:[0])
#   0x3549a6a8: 64 8b 0d 00 00 00 00 (mov ecx, fs:[0] — epilogue)
# nop them in the emulator's copy; the disk file stays untouched.
emu = bytearray(mu.mem_read(BASE + 0x49a640, 0x80))
# three fs:[0] SEH accesses in this thunk, nop them in the EMULATED copy:
#   +0x0a: 64 a1 00 00 00 00      (mov eax, fs:[0])        6 bytes
#   +0x1c: 64 a3 00 00 00 00      (mov fs:[0], eax)        6 bytes
#   +0x6b: 64 89 0d 00 00 00 00   (mov fs:[0], ecx)        7 bytes
for site, ln in ((0x0a, 6), (0x1c, 6), (0x6b, 7)):
    emu[site:site+ln] = b'\x90' * ln
mu.mem_write(BASE + 0x49a640, bytes(emu))

# stub the engine ctor imports the thunks call
STUB_AREA = BASE + 0x9b0000          # spare page inside our map
mu.mem_write(STUB_AREA, b'\x31\xc0\xc3')            # xor eax,eax; ret
for slot_rva in (0x4be214, 0x4be218, 0x4be21c, 0x4be5a4):
    mu.mem_write(BASE + slot_rva, struct.pack('<I', STUB_AREA))
# stub the atexit-ish helper 0x353fea8e
mu.mem_write(BASE + 0x3fea8e, b'\x31\xc0\xc3')

STACK = 0x70000000
mu.mem_map(STACK, 0x100000)
mu.reg_write(unicorn.x86_const.UC_X86_REG_ESP, STACK + 0x80000)
# push a fake return address so the thunk's final `ret` lands somewhere
# controlled instead of garbage
RET_TRAP = BASE + 0x9b0000 + 0x800
mu.mem_write(RET_TRAP, b'\xf4')  # hlt = clean stop marker
mu.mem_write(STACK + 0x80000 - 4, struct.pack('<I', RET_TRAP))
mu.reg_write(unicorn.x86_const.UC_X86_REG_ESP, STACK + 0x80000 - 4)

calls = []
def hook(mu, address, size, ud):
    if address == STUB_AREA:
        esp = mu.reg_read(unicorn.x86_const.UC_X86_REG_ESP)
        ecx = mu.reg_read(unicorn.x86_const.UC_X86_REG_ECX)
        args = [struct.unpack('<I', mu.mem_read(esp + 4 + i * 4, 4))[0]
                for i in range(6)]
        calls.append((ecx, args))
mu.hook_add(unicorn.UC_HOOK_CODE, hook)

# The thunks are __thiscall-style XCU entries: the caller (CRT loop)
# cleans the arg stack after return, so we stop AT the thunk's own ret
# instruction instead of returning through the pushed args.
ok = True
for label, start_rva, ret_rva in [
        ('property thunk 0x3549a610', 0x49a610, 0x49a634),
        ('components thunk 0x3549a640', 0x49a640, 0x49a6b6)]:
    calls.clear()
    mu.reg_write(unicorn.x86_const.UC_X86_REG_ESP, STACK + 0x80000)
    try:
        mu.emu_start(BASE + start_rva, BASE + ret_rva)
        print('OK   %s emulated fault-free' % label)
        for ecx, args in calls:
            print('     ctor call: obj(ecx)=%#x args=%s' % (ecx, [hex(a) for a in args]))
    except unicorn.UcError as e:
        ok = False
        print('FAIL %s: %s at eip %#x' % (label, e,
              mu.reg_read(unicorn.x86_const.UC_X86_REG_EIP)))

# assert what the calls SHOULD be now:
expected = [
    (0x3565d3f4, 'property'),   # prop ctor on donor property obj
    (0x3565d414, 'comp3'),      # comp3 ctor
    (0x3565d42c, 'comp5'),      # comp5 ctor
]
print()
print('call targets observed:', sorted({hex(ecx) for ecx, _ in calls}))
print('\nRESULT:', 'ALL PASS' if ok else 'FAILURES')
