#!/usr/bin/env python3
"""S106: emulate the 1085 engine sponge (SHA-256-family custom mixer) and test
keystream hypotheses against Rakion.xfs.

Proven facts:
- init32 (0x361fafe0)(ctx): ctx[0]=ctx[4]=0; copy 32-byte global 0x364692f8 -> ctx+8
- absorb (0x361fc150)(data, len, ctx): copy data into ctx+0x28 ring (64B), rotate-permute,
  call mixer 0x361fb010 (SHA-256-like mixing with the K table at 0x36306c10)
- squeeze (0x361fc220)(arg1, ctx, out): permute, feed counter*8 into ctx+0x60/0x64,
  mixer, then extract 32 bytes from ctx+8 (the state) -> out
- global seed (harvested from the emulated OPEN): 67e6096a85ae67bb72f36e3c3af54fa57f520e518c68059babd9831f19cde05b
Hypothesis under test: file cipher = XOR with consecutive 32-byte sponge digests.
"""
import struct

import pefile
from unicorn import *
from unicorn.x86_const import *

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
BASE = 0x36000000
SCR = 0x04000000
MAGIC = 0x51510000
STACK, STACK_SZ = 0x00200000, 0x100000
HEAP, HEAP_SZ = 0x00400000, 0x1000000

SEED = bytes.fromhex("67e6096a85ae67bb72f36e3c3af54fa57f520e518c68059babd9831f19cde05b")

pe = pefile.PE(ENG)
img = pe.get_memory_mapped_image(ImageBase=BASE)
uc = Uc(UC_ARCH_X86, UC_MODE_32)
uc.mem_map(BASE, pe.OPTIONAL_HEADER.SizeOfImage)
uc.mem_write(BASE, img)
uc.mem_map(SCR, 0x20000)
uc.mem_map(STACK, STACK_SZ)
uc.mem_map(HEAP, HEAP_SZ)
uc.mem_map(MAGIC, 0x1000)

# IAT stubs (operator new/delete + mem*)
IDX_BY_MAGIC = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode().lower()
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
        magic = MAGIC + len(IDX_BY_MAGIC) * 4
        IDX_BY_MAGIC[magic] = f"{dll}!{nm}".lower()
        uc.mem_write(imp.address, struct.pack("<I", magic))

hp = {"p": HEAP}


def rd(a, n=4):
    return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0] if n == 4 else bytes(uc.mem_read(a, n))


state = {"stop": None}


def hook_code(uc, address, size, ud):
    if state["stop"] == address:
        uc.emu_stop()
        return
    if MAGIC <= address < MAGIC + 0x1000:
        name = IDX_BY_MAGIC.get(address, "?")
        esp = uc.reg_read(UC_X86_REG_ESP)
        retp = rd(esp)
        if "??2@" in name or "??_u" in name or "malloc" in name:
            size = rd(esp + 4)
            hp["p"] = (hp["p"] + 15) & ~15
            p = hp["p"]
            hp["p"] += max(size, 16) + 16
            uc.reg_write(UC_X86_REG_EAX, p)
            uc.reg_write(UC_X86_REG_ESP, esp + 4)
        else:
            uc.reg_write(UC_X86_REG_EAX, 0)
            uc.reg_write(UC_X86_REG_ESP, esp + 4)
        uc.reg_write(UC_X86_REG_EIP, retp)
        return


uc.hook_add(UC_HOOK_CODE, hook_code)


def hook_mem_invalid(uc, access, address, size, value, ud):
    from unicorn.x86_const import UC_X86_REG_EIP
    pc = uc.reg_read(UC_X86_REG_EIP)
    print(f"  [MEM-INVALID] access={access} addr={address:#x} size={size} pc={pc:#x}")
    return False


uc.hook_add(UC_HOOK_MEM_INVALID, hook_mem_invalid)


def call(func, args, stop_addr=0xDEAD0000):
    sp = STACK + STACK_SZ - 0x800
    for a in reversed(args):
        sp -= 4
        uc.mem_write(sp, struct.pack("<I", a))
    sp -= 4
    uc.mem_write(sp, struct.pack("<I", stop_addr))
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_EBP, STACK + STACK_SZ)
    state["stop"] = stop_addr
    uc.emu_start(func, stop_addr, count=10_000_000)
    return uc.reg_read(UC_X86_REG_EAX)


# 1) set the global seed and init the ctx
uc.mem_write(0x364692F8, SEED)
ctx = SCR + 0x1000
uc.mem_write(ctx, b"\x00" * 0x100)
call(0x361FAFE0, [ctx])

# 2) squeeze hypothesis A: keystream = consecutive 32-byte digests
out = SCR + 0x2000
ks = b""
for i in range(4):
    call(0x361FC220, [out, ctx])
    blk = rd(out, 32)
    ks += blk
    print(f"digest[{i}] = {blk.hex()}")

# 3) XOR with Rakion.xfs head
C = open("/home/z/my-project/rakion-work/Rakion.xfs", "rb").read(128)
P = bytes(c ^ k for c, k in zip(C, ks))
print("\nCiphertext :", C[:64].hex())
print("Keystream :", ks[:64].hex())
print("P (XOR)   :", P[:64].hex())
print("P as text :", repr(P[:40]))

# 4) hypothesis B: absorb the first 64 ciphertext bytes first, then squeeze
uc.mem_write(0x364692F8, SEED)
uc.mem_write(ctx, b"\x00" * 0x100)
call(0x361FAFE0, [ctx])
cin = SCR + 0x3000
uc.mem_write(cin, C[:64])
call(0x361FC150, [cin, 64, ctx])
call(0x361FC220, [out, ctx])
print("\nabsorb-then-squeeze digest:", rd(out, 32).hex())

# 5) hypothesis C: the ctx state (32B at +8) after init = direct key
print("\nctx after init (first 0x40):", rd(ctx, 0x40).hex())
