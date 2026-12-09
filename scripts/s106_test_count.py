#!/usr/bin/env python3
"""Test whether unicorn 2.1.4 honors the instruction count when a code hook
modifies registers (my IAT stub pattern)."""
import struct
import time

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX, UC_X86_REG_EIP

uc = Uc(UC_ARCH_X86, UC_MODE_32)
uc.mem_map(0x30000000, 0x1000)
uc.mem_map(0x00200000, 0x100000)  # stack
MAGIC = 0x51510008
uc.mem_map(0x51510000, 0x2000)
n = [0]


def hk(uc, addr, size, ud):
    n[0] += 1
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = struct.unpack("<I", bytes(uc.mem_read(esp, 4)))[0]
    uc.reg_write(UC_X86_REG_EAX, 0x1234)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)  # pop ONLY the return (balanced loop)
    uc.reg_write(UC_X86_REG_EIP, retp)


uc.hook_add(UC_HOOK_CODE, hk, begin=MAGIC, end=MAGIC)

call_rel = MAGIC - (0x30000000 + 5)
code = b"\xe8" + struct.pack("<i", call_rel) + b"\xeb\xf9"  # call magic; jmp self
uc.mem_write(0x30000000, code)
uc.reg_write(UC_X86_REG_ESP, 0x002FF000)
t = time.time()
uc.emu_start(0x30000000, 0x10000000, count=1_000_000)
dt = time.time() - t
print(f"hook-loop 1M: {dt:.2f}s, hook fired {n[0]} times, eip={uc.reg_read(UC_X86_REG_EIP):#x}")
