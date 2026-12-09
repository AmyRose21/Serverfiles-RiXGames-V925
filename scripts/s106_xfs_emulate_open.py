#!/usr/bin/env python3
"""S106 (clean rewrite): emulate the 1085 engine.dll encrypted-device OPEN
method (0x361ca3d0) crypto section in unicorn; stop at 0x361ca804 and harvest
the derived key material.

Learnings baked in:
- helper entry points 0x3621be0e/-14/-26, 0x3621bfb2, 0x3621c0c4/-98c/-992/-998/-99e
  are plain `jmp dword ptr [iat]` thunks -> leave them alone, the IAT magic page
  + name dispatch handles them (a previous version hooked only some entry
  points and mid-function entries corrupted the stack).
- MSVCR100 functions are __cdecl: stubs must do ESP = retp+4 (caller cleans).
- kernel32 lstrlenA/W are stdcall ret 4.
- 0x3621bd78 = __security_check_cookie (real code, hook as ret)
- 0x3621c490 = _alloca_probe (real code, eax=size: ESP=retp-n, EIP=retp)
- fs:[0] read+write in the SEH prologue are patched out (0x361ca3da / 0x361ca3f8).
"""
import struct

import pefile
from unicorn import *
from unicorn.x86_const import *

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
BASE = 0x36000000
STACK, STACK_SZ = 0x00200000, 0x100000
HEAP, HEAP_SZ = 0x00400000, 0x1000000
SCR = 0x04000000
MAGIC = 0x51510000

pe = pefile.PE(ENG)
img = pe.get_memory_mapped_image(ImageBase=BASE)
uc = Uc(UC_ARCH_X86, UC_MODE_32)
uc.mem_map(BASE, pe.OPTIONAL_HEADER.SizeOfImage)
uc.mem_write(BASE, img)
uc.mem_map(STACK, STACK_SZ)
uc.mem_map(HEAP, HEAP_SZ)
uc.mem_map(SCR, 0x10000)
uc.mem_map(MAGIC, 0x1000)

# SEH prologue patches (fs:[0] unusable in uc-32)
uc.mem_write(0x361CA3DA, bytes.fromhex("31c090909090"))
uc.mem_write(0x361CA3F8, bytes.fromhex("909090909090"))

KEY16 = struct.pack("<4I", 0x56EE64F0, 0xDECDDA38, 0xC84CA2E5, 0x638D4C04)
KEYSTR240 = struct.pack("<60I",
    0x188EA752, 0xC1D8230C, 0x504AD223, 0x22F6A7BA, 0x822431BF, 0x27FA9731,
    0x11DE9F2D, 0x4CBF5344, 0x058B21F0, 0x1E073AB9, 0xD029EF60, 0x94316776,
    0x9EC1F445, 0xA6BF1D72, 0x0E04F5BD, 0x59BB1CFC, 0xDA8263EE, 0x90BEBE6F,
    0x365DBA0B, 0xEFD75C25, 0xFDAF0CEC, 0x35C5911E, 0xD38205A9, 0x80E53AE6,
    0xBAB178AC, 0xCDD49553, 0xB0EE9C0A, 0x58B6DA50, 0x45FC4A20, 0x77FC1540,
    0x08085036, 0x55741FE8, 0x28904A21, 0xF039F28C, 0xFB22A185, 0xFECF7EE5,
    0x71DF371B, 0x5EF815A7, 0xD0260AA8, 0xDAD41B26, 0xF41FE2DE, 0x9B1B1C50,
    0xC54D24F1, 0x7BF02B47, 0xA39779E2, 0x2AD41026, 0x36571BC3, 0x5B7A006C,
    0x6D3BD993, 0x94A5F0A7, 0x47C0446D, 0xBC03807F, 0x5AC4560D, 0xE5E9DBC7,
    0x19868ABD, 0xA7A3300B, 0xB1F0C7BA, 0xA5C217D7, 0xE7BC8A53, 0x1271D997)
uc.mem_write(SCR + 0x100, KEY16)
uc.mem_write(SCR + 0x200, KEYSTR240)
uc.mem_write(SCR + 0x1000, b"Rakion.xfs\x00")

# ---- IAT magic assignment
IDX_BY_MAGIC = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode().lower()
    for i, imp in enumerate(entry.imports):
        nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
        magic = MAGIC + len(IDX_BY_MAGIC) * 4
        IDX_BY_MAGIC[magic] = f"{dll}!{nm}".lower()
        uc.mem_write(imp.address, struct.pack("<I", magic))

hp = {"p": HEAP}


def alloc(n):
    hp["p"] = (hp["p"] + 15) & ~15
    p = hp["p"]
    hp["p"] += max(n, 16) + 16
    return p


def rd(uc, a, n=4):
    return struct.unpack("<I", bytes(uc.mem_read(a, n)))[0] if n == 4 else bytes(uc.mem_read(a, n))


def pop_ret(uc, cleanup):
    """cdecl helper: ESP -> retp, EIP=retp, ESP+=cleanup (0 for cdecl)."""
    retp = rd(uc, uc.reg_read(UC_X86_REG_ESP))
    esp = uc.reg_read(UC_X86_REG_ESP)
    return retp, esp


STUBS = {}
def regstub(names, fn):
    for n in names:
        STUBS[n] = fn


def stub_malloc(uc):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    size = rd(uc, esp + 4)
    uc.reg_write(UC_X86_REG_EAX, alloc(size))
    uc.reg_write(UC_X86_REG_ESP, esp + 4)  # cdecl
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_free(uc):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    uc.reg_write(UC_X86_REG_EAX, 0)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)  # cdecl
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_mem(uc):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    d, s, n = struct.unpack("<3I", bytes(uc.mem_read(esp + 4, 12)))
    uc.mem_write(d, bytes(uc.mem_read(s, n)))
    uc.reg_write(UC_X86_REG_EAX, d)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_memset(uc):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    d, v, n = struct.unpack("<3I", bytes(uc.mem_read(esp + 4, 12)))
    uc.mem_write(d, bytes([v & 0xFF]) * n)
    uc.reg_write(UC_X86_REG_EAX, d)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_strncpy(uc):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    d, s, n = struct.unpack("<3I", bytes(uc.mem_read(esp + 4, 12)))
    data = bytes(uc.mem_read(s, n))
    uc.mem_write(d, data)
    uc.reg_write(UC_X86_REG_EAX, d)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_strnlen(uc):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    p, n = struct.unpack("<2I", bytes(uc.mem_read(esp + 4, 8)))
    m = 0
    while m < n and uc.mem_read(p + m, 1)[0]:
        m += 1
    uc.reg_write(UC_X86_REG_EAX, m)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_lstrlen(uc):
    # kernel32 stdcall ret 4
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(uc, esp)
    p = rd(uc, esp + 4)
    m = 0
    while uc.mem_read(p + m, 1)[0]:
        m += 1
    uc.reg_write(UC_X86_REG_EAX, m)
    uc.reg_write(UC_X86_REG_ESP, esp + 8)
    uc.reg_write(UC_X86_REG_EIP, retp)


regstub(["msvcr100.dll!??2@yapaxi@z", "msvcr100.dll!??_u@yapaxi@z",
         "msvcrt.dll!??2@yapaxi@z", "msvcrt.dll!??_u@yapaxi@z",
         "msvcr100.dll!malloc", "msvcrt.dll!malloc",
         "msvcr100.dll!calloc", "msvcrt.dll!calloc"], stub_malloc)
regstub(["msvcr100.dll!??3@yaxpax@z", "msvcr100.dll!??_v@yaxpax@z",
         "msvcr100.dll!??3@yaxpaxi@z", "msvcr100.dll!??_v@yaxpaxi@z",
         "msvcrt.dll!??3@yaxpax@z", "msvcr100.dll!free", "msvcrt.dll!free"], stub_free)
regstub(["msvcr100.dll!memcpy", "msvcrt.dll!memcpy",
         "msvcr100.dll!memmove", "msvcrt.dll!memmove"], stub_mem)
regstub(["msvcr100.dll!memset", "msvcrt.dll!memset"], stub_memset)
regstub(["msvcr100.dll!strncpy", "msvcrt.dll!strncpy",
         "msvcr100.dll!strcpy", "msvcrt.dll!strcpy",
         "msvcr100.dll!wcsncpy", "msvcrt.dll!wcsncpy",
         "msvcr100.dll!wcscpy", "msvcrt.dll!wcscpy"], stub_strncpy)
regstub(["msvcr100.dll!strnlen", "msvcrt.dll!strnlen",
         "msvcr100.dll!wcsnlen", "msvcrt.dll!wcsnlen",
         "msvcr100.dll!strlen", "msvcrt.dll!strlen",
         "msvcr100.dll!wcslen", "msvcrt.dll!wcslen"], stub_strnlen)
regstub(["kernel32.dll!lstrlena", "kernel32.dll!lstrlenw"], stub_lstrlen)

HOOKED_INTERNAL = {0x3621BD78: "cookie", 0x3621C490: "alloca"}
STOP = 0x361CA804
state = {"open_ebp": None, "calls": [], "trace": []}


def hook_code(uc, address, size, ud):
    state["trace"].append(address)
    if len(state["trace"]) > 60:
        del state["trace"][:-40]
    if address == 0x51510466:
        esp = uc.reg_read(UC_X86_REG_ESP)
        import struct as _s
        slot = _s.unpack("<I", bytes(uc.mem_read(0x362E030C, 4)))[0]
        print(f"  [TRACE] hit 0x51510466; [0x362e030c]={slot:#x}; esp={esp:#x}; [esp]={_s.unpack('<I', bytes(uc.mem_read(esp,4)))[0]:#x}")
        print("  last:", " -> ".join(hex(a) for a in state["trace"][-25:]))
    if state["open_ebp"] is None and 0x361CA41E <= address <= 0x361CA804:
        state["open_ebp"] = uc.reg_read(UC_X86_REG_EBP)
    if address == STOP:
        uc.emu_stop()
        return
    if address in HOOKED_INTERNAL:
        kind = HOOKED_INTERNAL[address]
        esp = uc.reg_read(UC_X86_REG_ESP)
        retp = rd(uc, esp)
        if kind == "cookie":
            uc.reg_write(UC_X86_REG_ESP, esp + 4)
            uc.reg_write(UC_X86_REG_EIP, retp)
        elif kind == "alloca":
            n = uc.reg_read(UC_X86_REG_EAX)
            uc.reg_write(UC_X86_REG_ESP, retp - n)
            uc.reg_write(UC_X86_REG_EIP, retp)
        return
    if MAGIC <= address < MAGIC + 0x1000:
        name = IDX_BY_MAGIC.get(address)
        if name is None:
            caller = rd(uc, uc.reg_read(UC_X86_REG_ESP))
            print(f"  [IAT] unknown magic {address:#x} from {caller:#x} -> STOP")
            uc.emu_stop()
            return
        fn = STUBS.get(name.lower())
        state["calls"].append(name)
        if fn is None:
            print(f"  [IAT] UNHANDLED {name} -> STOP")
            uc.emu_stop()
            return
        fn(uc)


def hook_mem_write(uc, access, address, size, value, ud):
    if 0x362E0000 <= address < 0x362E1000:
        pc = uc.reg_read(UC_X86_REG_EIP)
        print(f"  [MEMWRITE] {address:#x} <- {value:#x} (size {size}) from PC {pc:#x}")
    return True

uc.hook_add(UC_HOOK_MEM_WRITE, hook_mem_write)
uc.hook_add(UC_HOOK_CODE, hook_code)

this_obj = SCR + 0x2000
uc.mem_write(this_obj, struct.pack("<3I", 0x36301C58, 0xFFFFFFFF, 0xFFFFFFFF))
sp = STACK + STACK_SZ - 0x1000
for a in reversed([SCR + 0x1000, 0, 0, 0, 0, 0]):
    sp -= 4
    uc.mem_write(sp, struct.pack("<I", a))
sp -= 4
uc.mem_write(sp, struct.pack("<I", 0xDEAD0000))
uc.reg_write(UC_X86_REG_ESP, sp)
uc.reg_write(UC_X86_REG_EBP, STACK + STACK_SZ)

try:
    uc.emu_start(0x361CA3D0, 0xDEAD0000, timeout=0, count=50_000_000)
except UcError as e:
    print("UC ERROR:", e, "eip=", hex(uc.reg_read(UC_X86_REG_EIP)))

print("STOP hit:", state["open_ebp"] is not None)
print("IAT calls seen:", state["calls"][:12])
ebp = state["open_ebp"] or uc.reg_read(UC_X86_REG_EBP)
print(f"open EBP = {ebp:#x}")


def rd32(a):
    return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0]


if state["open_ebp"]:
    ctx = ebp - 0x218
    strobj = ebp - 0x234
    final = ebp - 0x220
    sd, se = rd32(strobj), rd32(strobj + 4)
    print(f"str: data={sd:#x} end={se:#x} len={se - sd}")
    print("[ebp-0x21c] expand_out =", hex(rd32(ebp - 0x21c)))
    print("ctx(0x80):", bytes(uc.mem_read(ctx, 0x80)).hex())
    print("final_key(0x40):", bytes(uc.mem_read(final, 0x40)).hex())
    if HEAP <= sd < HEAP + HEAP_SZ and se > sd:
        blob = bytes(uc.mem_read(sd, min(se - sd, 0x400)))
        open("/home/z/my-project/rakion-work/s106_cipher/emul_keystring.bin", "wb").write(blob)
        print("keystring expanded:", blob[:64].hex(), "..." if len(blob) > 64 else "")
    frame = bytes(uc.mem_read(ebp - 0x400, 0x480))
    open("/home/z/my-project/rakion-work/s106_cipher/emul_frame.bin", "wb").write(frame)
    print("frame saved")
    g = bytes(uc.mem_read(0x364692F8, 0x60))
    open("/home/z/my-project/rakion-work/s106_cipher/emul_global_state.bin", "wb").write(g)
    print("GLOBAL 0x364692f8 (0x60):", g.hex())
    a = open("/home/z/my-project/rakion-work/s106_cipher/emul_keystring.bin", "rb").read()
    b = open("/home/z/my-project/rakion-work/key_string.bin", "rb").read()
    n = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), None)
    print("first divergence vs nyx keystring:", n, repr(a[max(0,n-8):n+8]) if n is not None else "IDENTICAL")
