#!/usr/bin/env python3
"""S106: FULL emulation of the 1085 encrypted-device OPEN + READ pipeline.

Goal: capture DECRYPTED bytes of Rakion.xfs by running the REAL engine code
in unicorn, with a virtual-file IAT layer that serves the local encrypted file.

Pipeline (all proven by the S106 static RE):
  OPEN   = vt 0x36301C58 slot[1] = 0x361CA3D0:
           cipher_init(2,2,0,&ctx) + key_sched(KEY16,16,&ctx)
           + keystring_expand -> 272B keystring + derive + validate
           + W2A(filename) -> 0x361f9680 open -> handle at this+8
  READ   = slot[10] = 0x361c9960(this, dst, len): eax=[this+4] cachemgr
           -> 0x361fae70 -> 0x36200440 block-cache reader (locks via
              0x36201730/0x36201760, fetch via 0x36206570, decrypt inside)
Iterative: unknown IAT imports print their name and stop; add stubs, rerun.
"""
import struct
import sys

import pefile
from unicorn import *
from unicorn.x86_const import *

ENG = "/home/z/my-project/rakion-work/game1085/Bin/engine.dll"
XFS = "/home/z/my-project/rakion-work/game1085/Rakion.xfs"
BASE = 0x36000000
STACK, STACK_SZ = 0x00200000, 0x100000
HEAP, HEAP_SZ = 0x00400000, 0x2000000
SCR = 0x04000000
MAGIC = 0x51510000
TUN = 0x06000000  # return trampoline


def rd(a, n=4):
    return struct.unpack("<I", bytes(uc.mem_read(a, 4)))[0] if n == 4 else bytes(uc.mem_read(a, n))


pe = pefile.PE(ENG)
img = pe.get_memory_mapped_image(ImageBase=BASE)
uc = Uc(UC_ARCH_X86, UC_MODE_32)
uc.mem_map(BASE, ((pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) // 0x1000) * 0x1000)
uc.mem_write(BASE, img)
uc.mem_map(STACK, STACK_SZ)
uc.mem_map(HEAP, HEAP_SZ)
uc.mem_map(SCR, 0x20000)
uc.mem_map(MAGIC, 0x1000)
uc.mem_map(TUN, 0x1000)

# SEH prologue patches (same as the known-good OPEN emulation) + teardown
uc.mem_write(0x361CA3DA, bytes.fromhex("31c090909090"))
uc.mem_write(0x361CA3F8, bytes.fromhex("909090909090"))
uc.mem_write(0x361CAA5A, bytes.fromhex("90909090909090"))  # mov fs:[0], ecx (7 B) -> nops

# virtual file layer
vfs = {"next_handle": 0x7000, "files": {}}
xfs = open(XFS, "rb")


def vfs_open(path):
    h = vfs["next_handle"]
    vfs["next_handle"] += 4
    vfs["files"][h] = {"pos": 0}
    print(f"  [VFS] open({bytes(uc.mem_read(path, 256).split(b'\\x00')[0])!r}) -> handle {h:#x}")
    return h


hp = {"p": HEAP}


def alloc(n):
    hp["p"] = (hp["p"] + 31) & ~31
    p = hp["p"]
    hp["p"] += max(n, 32) + 64
    return p


IDX = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode().lower()
    for imp in entry.imports:
        nm = (imp.name.decode() if imp.name else f"ord{imp.ordinal}")
        magic = MAGIC + len(IDX) * 4
        IDX[magic] = f"{dll}!{nm}".lower()
        uc.mem_write(imp.address, struct.pack("<I", magic))

calls = []


def STUB(name):  # decorator registering a stub
    def deco(fn):
        STUBS[name] = fn
        return fn
    return deco


STUBS = {}


def cdecl_ret(uc, n_args, retval):
    # cdecl: the CALLER cleans the args; we only pop the return address.
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(esp)
    uc.reg_write(UC_X86_REG_EAX, retval & 0xFFFFFFFF)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)
    uc.reg_write(UC_X86_REG_EIP, retp)


def stdcall_ret(uc, n_args, retval):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(esp)
    uc.reg_write(UC_X86_REG_EAX, retval & 0xFFFFFFFF)
    uc.reg_write(UC_X86_REG_ESP, esp + 4 + 4 * n_args)
    uc.reg_write(UC_X86_REG_EIP, retp)


def pop_args(n):
    esp = uc.reg_read(UC_X86_REG_ESP)
    a = struct.unpack(f"<{n}I", bytes(uc.mem_read(esp + 4, 4 * n)))
    return a


def stub_malloc(uc):
    (size,) = pop_args(1)
    cdecl_ret(uc, 1, alloc(size))


def stub_free(uc):
    cdecl_ret(uc, 1, 0)


def stub_memcpy(uc):
    d, s, n = pop_args(3)
    if n > 0 and d > 0x1000 and s > 0x1000:
        uc.mem_write(d, bytes(uc.mem_read(s, n)))
    cdecl_ret(uc, 3, d)


def stub_memset(uc):
    d, v, n = pop_args(3)
    uc.mem_write(d, bytes([v & 0xFF]) * n)
    cdecl_ret(uc, 3, d)


def stub_memmove(uc):
    d, s, n = pop_args(3)
    if n > 0 and d > 0x1000 and s > 0x1000:
        b = bytes(uc.mem_read(s, n))
        uc.mem_write(d, b)
    cdecl_ret(uc, 3, d)


def stub_strncpy(uc):
    d, s, n = pop_args(3)
    if n > 0 and d > 0x1000 and s > 0x1000:
        data = bytes(uc.mem_read(s, n))
        uc.mem_write(d, data)
    cdecl_ret(uc, 3, d)


def stub_strlen(uc):
    (p,) = pop_args(1)
    m = 0
    while m < MAXSTR and uc.mem_read(p + m, 1)[0]:
        m += 1
    cdecl_ret(uc, 1, m)


MAXSTR = 0x400000  # 4MB cap for any string scan — never walk a whole heap page region


def stub_lstrlenA(uc):  # stdcall
    (p,) = pop_args(1)
    m = 0
    while m < MAXSTR and uc.mem_read(p + m, 1)[0]:
        m += 1
    stdcall_ret(uc, 1, m)


def stub_lstrlenW(uc):  # stdcall
    (p,) = pop_args(1)
    m = 0
    while rd(p + 2 * m, 2) if False else uc.mem_read(p + 2 * m, 2)[0] or uc.mem_read(p + 2 * m + 1, 2):
        pass
    stdcall_ret(uc, 1, m)


def stub_multiByteToWideChar(uc):  # stdcall cp, flags, src, srcLen, dst, dstLen
    cp, fl, src, srclen, dst, dstlen = pop_args(6)
    if srclen == 0 or srclen >= 0xFFFFFFF0:  # -1: NUL-terminated
        m = 0
        while m < MAXSTR and uc.mem_read(src + m, 1)[0]:
            m += 1
        srclen = m + 1
    srclen = min(srclen, MAXSTR)
    out = b""
    for i in range(srclen):
        c = uc.mem_read(src + i, 1)[0]
        out += bytes([c, 0])
    if dst and dstlen:
        n = min(dstlen, len(out) // 2)
        uc.mem_write(dst, out[:n * 2])
    stdcall_ret(uc, 6, len(out) // 2)


def stub_wideCharToMultiByte(uc):
    # The 1085 file layer calls W2M with EIGHT stack slots and expects the
    # callee to clean all 8 (its own IAT shim convention — the engine's
    # post-call [esp+0x228] reads and the 0x20c epilogue prove it). Popping
    # only the standard 6 drifts ESP by 8 and the next ret lands on garbage.
    cp, fl, src, srclen, dst, dstlen, _x7, _x8 = pop_args(8)
    if srclen == 0 or srclen >= 0xFFFFFFF0:  # 0/-1: NUL-terminated wide string
        m = 0
        while m < MAXSTR and (uc.mem_read(src + 2 * m, 1)[0] or uc.mem_read(src + 2 * m + 1, 1)[0]):
            m += 1
        srclen = m + 1
    srclen = min(srclen, MAXSTR)
    out = bytearray()
    for i in range(srclen):
        out += bytes([uc.mem_read(src + 2 * i, 1)[0]])
        if len(out) >= 65536:
            break
    if dst and out:
        n = min(dstlen, len(out)) if dstlen else len(out)
        uc.mem_write(dst, bytes(out[:n]))
    stdcall_ret(uc, 8, len(out))


def stub_CreateFileA(uc):
    (path, acc, share, sa, disp, flags, tpl) = pop_args(7)
    stdcall_ret(uc, 7, vfs_open(path))


def stub_CreateFileW(uc):
    (path, acc, share, sa, disp, flags, tpl) = pop_args(7)
    p = path
    s = b""
    while True:
        c = bytes(uc.mem_read(p, 2))
        if c == b"\x00\x00":
            break
        s += bytes([c[0]])
        p += 2
    stdcall_ret(uc, 7, vfs_open(path))


def stub_CloseHandle(uc):
    (h,) = pop_args(1)
    stdcall_ret(uc, 1, 1)


LASTREAD = {"addr": 0, "pos": 0, "n": 0}

def stub_ReadFile(uc):
    h, buf, size, pread, overlap = pop_args(5)
    f = vfs["files"].get(h)
    n = 0
    if f:
        xfs.seek(f["pos"])
        data = xfs.read(size)
        uc.mem_write(buf, data)
        n = len(data)
        f["pos"] += n
        LASTREAD["addr"], LASTREAD["pos"], LASTREAD["n"] = buf, f["pos"] - n, n
    if pread:
        uc.mem_write(pread, struct.pack("<I", n))
    print(f"  [VFS] ReadFile(h={h:#x}, size={size}) at pos={f['pos'] - n if f else '?':#x} -> {n} bytes | first 16: {data[:16].hex() if f else ''}", flush=True)
    stdcall_ret(uc, 5, 1)


def stub_SetFilePointer(uc):
    h, lo, phi, whence = pop_args(4)
    f = vfs["files"].get(h)
    if f:
        pos = lo
        if whence == 1:
            pos = f["pos"] + lo
        elif whence == 2:
            pos = 2039824384 + lo
        print(f"  [VFS] SetFilePointer(h={h:#x}, lo={lo:#x}, whence={whence}) {f['pos']:#x} -> {pos:#x}", flush=True)
        f["pos"] = pos
    stdcall_ret(uc, 4, lo)


def stub_GetFileSize(uc):
    (h, phi) = pop_args(2)
    if phi:
        uc.mem_write(phi, struct.pack("<I", 0))
    stdcall_ret(uc, 2, 2039824384 & 0xFFFFFFFF)


def stub_GetFileSizeEx(uc):
    h, out = pop_args(2)
    uc.mem_write(out, struct.pack("<Q", 2039824384))
    stdcall_ret(uc, 2, 1)


def stub_GetLastError(uc):
    stdcall_ret(uc, 0, 0)


def stub_SetLastError(uc):
    cdecl_none(uc, 1)


def cdecl_none(uc, n):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(esp)
    uc.reg_write(UC_X86_REG_EAX, 0)
    uc.reg_write(UC_X86_REG_ESP, esp + 4 + 4 * n)
    uc.reg_write(UC_X86_REG_EIP, retp)


def stub_EnterCS(uc):
    (cs,) = pop_args(1)
    stdcall_ret(uc, 1, 0)


def stub_LeaveCS(uc):
    (cs,) = pop_args(1)
    stdcall_ret(uc, 1, 0)


def stub_InitCS(uc):
    (cs,) = pop_args(1)
    uc.mem_write(cs, b"\x00" * 24)
    stdcall_ret(uc, 1, 0)


def stub_DeleteCS(uc):
    (cs,) = pop_args(1)
    stdcall_ret(uc, 1, 0)


def stub_TryEnterCS(uc):
    (cs,) = pop_args(1)
    stdcall_ret(uc, 1, 1)


def stub_GetCurrentThreadId(uc):
    stdcall_ret(uc, 0, 1)


def stub_QueryPerformanceCounter(uc):
    (out,) = pop_args(1)
    uc.mem_write(out, struct.pack("<Q", 0x1122334455667788))
    stdcall_ret(uc, 1, 1)


def stub_GetTickCount(uc):
    stdcall_ret(uc, 0, 100)


def stub_GetCurrentDirectoryA(uc):
    (n, buf) = pop_args(2)
    s = b"C:\\Rakion"
    if buf:
        uc.mem_write(buf, s[:n - 1] + b"\x00")
    stdcall_ret(uc, 2, len(s))


def stub_GetModuleFileNameA(uc):
    (h, buf, n) = pop_args(3)
    s = b"C:\\Rakion\\Bin\\Rakion.bin"
    uc.mem_write(buf, s[:n - 1] + b"\x00")
    stdcall_ret(uc, 3, len(s))


def stub_HeapAlloc(uc):
    h, flags, size = pop_args(3)
    stdcall_ret(uc, 3, alloc(size))


def stub_HeapReAlloc(uc):
    h, flags, p, size = pop_args(4)
    stdcall_ret(uc, 4, alloc(size))


def stub_HeapFree(uc):
    h, flags, p = pop_args(3)
    stdcall_ret(uc, 3, 1)


def stub_GetProcessHeap(uc):
    stdcall_ret(uc, 0, 0x10000)


for n in ["msvcr100.dll!??2@yapaxi@z", "msvcr100.dll!??_u@yapaxi@z",
          "msvcrt.dll!??2@yapaxi@z", "msvcrt.dll!??_u@yapaxi@z",
          "msvcr100.dll!malloc", "msvcrt.dll!malloc",
          "msvcr100.dll!calloc", "msvcrt.dll!calloc",
          "kernel32.dll!localalloc", "kernel32.dll!localrealloc"]:
    STUBS[n] = stub_malloc
for n in ["msvcr100.dll!??3@yaxpax@z", "msvcr100.dll!??_v@yaxpax@z",
          "msvcr100.dll!??3@yaxpaxi@z", "msvcr100.dll!??_v@yaxpaxi@z",
          "msvcrt.dll!??3@yaxpax@z", "msvcr100.dll!free", "msvcrt.dll!free",
          "kernel32.dll!localfree"]:
    STUBS[n] = stub_free
for n in ["msvcr100.dll!memcpy", "msvcrt.dll!memcpy"]:
    STUBS[n] = stub_memcpy
for n in ["msvcr100.dll!memmove", "msvcrt.dll!memmove"]:
    STUBS[n] = stub_memmove
for n in ["msvcr100.dll!memset", "msvcrt.dll!memset"]:
    STUBS[n] = stub_memset
for n in ["msvcr100.dll!strncpy", "msvcrt.dll!strncpy",
          "msvcr100.dll!strcpy", "msvcrt.dll!strcpy"]:
    STUBS[n] = stub_strncpy
for n in ["msvcr100.dll!strnlen", "msvcrt.dll!strnlen", "msvcr100.dll!strlen",
          "msvcrt.dll!strlen"]:
    STUBS[n] = stub_strlen
STUBS["kernel32.dll!lstrlena"] = stub_lstrlenA
STUBS["kernel32.dll!lstrlenw"] = stub_lstrlenA
STUBS["kernel32.dll!multibytetowidechar"] = stub_multiByteToWideChar
STUBS["kernel32.dll!widechartomultibyte"] = stub_wideCharToMultiByte
STUBS["kernel32.dll!createfilea"] = stub_CreateFileA
STUBS["kernel32.dll!createfilew"] = stub_CreateFileW
STUBS["kernel32.dll!closehandle"] = stub_CloseHandle
STUBS["kernel32.dll!readfile"] = stub_ReadFile
STUBS["kernel32.dll!setfilepointer"] = stub_SetFilePointer
STUBS["kernel32.dll!getfilesize"] = stub_GetFileSize
STUBS["kernel32.dll!getfilesizeex"] = stub_GetFileSizeEx
STUBS["kernel32.dll!getlasterror"] = stub_GetLastError
STUBS["kernel32.dll!setlasterror"] = stub_SetLastError
STUBS["kernel32.dll!entercriticalsection"] = stub_EnterCS
STUBS["kernel32.dll!leavecriticalsection"] = stub_LeaveCS
STUBS["kernel32.dll!initializecriticalsection"] = stub_InitCS
STUBS["kernel32.dll!initializecriticalsectionandspincount"] = stub_InitCS
STUBS["kernel32.dll!deletecriticalsection"] = stub_DeleteCS
STUBS["kernel32.dll!tryentercriticalsection"] = stub_TryEnterCS
STUBS["kernel32.dll!getcurrentthreadid"] = stub_GetCurrentThreadId
STUBS["kernel32.dll!queryperformancecounter"] = stub_QueryPerformanceCounter
STUBS["kernel32.dll!gettickcount"] = stub_GetTickCount
STUBS["kernel32.dll!getcurrentdirectorya"] = stub_GetCurrentDirectoryA
STUBS["kernel32.dll!getcurrentdirectoryw"] = stub_GetCurrentDirectoryA
STUBS["kernel32.dll!getmodulefilenamea"] = stub_GetModuleFileNameA
STUBS["kernel32.dll!heapalloc"] = stub_HeapAlloc
STUBS["kernel32.dll!heaprealloc"] = stub_HeapReAlloc
STUBS["kernel32.dll!heapfree"] = stub_HeapFree
STUBS["kernel32.dll!getprocessheap"] = stub_GetProcessHeap

def stub_GetSystemTime(uc):
    (out,) = pop_args(1)
    if out:
        st = struct.pack("<8H", 2026, 12, 3, 10, 12, 30, 15, 0)  # wYear..wMilliseconds
        uc.mem_write(out, st)
    stdcall_ret(uc, 1, 0)


def stub_GetSystemTimeAsFileTime(uc):
    (out,) = pop_args(1)
    if out:
        uc.mem_write(out, struct.pack("<Q", 0x01D8000000000000))
    stdcall_ret(uc, 1, 0)


STUBS["kernel32.dll!getsystemtime"] = stub_GetSystemTime
STUBS["kernel32.dll!getsystemtimeasfiletime"] = stub_GetSystemTimeAsFileTime


def stub_srand(uc):
    (seed,) = pop_args(1)
    cdecl_ret(uc, 1, 0)


def stub_rand(uc):
    global _rand_state
    _rand_state = (_rand_state * 1103515245 + 12345) & 0x7FFFFFFF
    cdecl_ret(uc, 0, _rand_state)


_rand_state = 0x12345


def stub_time(uc):
    (t,) = pop_args(1)
    if t:
        uc.mem_write(t, struct.pack("<I", 1765000000))
    cdecl_ret(uc, 1, 1765000000)


def stub_GetTempFileNameA(uc):
    (path, prefix, uniq, out) = pop_args(4)
    name = b"~rk" + b"1" * 8
    if out:
        uc.mem_write(out, name + b"\x00")
    stdcall_ret(uc, 4, 1)


def stub_GetTempPathA(uc):
    (n, buf) = pop_args(2)
    s = b"C:\\Rakion\\Bin\\"
    if buf:
        uc.mem_write(buf, s[:n - 1] + b"\x00")
    stdcall_ret(uc, 2, len(s))


def stub_GetWindowsDirectoryA(uc):
    (buf, n) = pop_args(2)
    s = b"C:\\WINDOWS"
    if buf:
        uc.mem_write(buf, s[:n - 1] + b"\x00")
    stdcall_ret(uc, 2, len(s))


def stub_GetFileAttributesA(uc):
    (path,) = pop_args(1)
    stdcall_ret(uc, 1, 0x80)  # FILE_ATTRIBUTE_NORMAL


def stub_GetFileAttributesW(uc):
    (path,) = pop_args(1)
    stdcall_ret(uc, 1, 0x80)


def stub_SetFilePointerEx(uc):
    h, dist, newpos, whence = pop_args(4)
    f = vfs["files"].get(h)
    if f:
        d = struct.unpack("<q", bytes(uc.mem_read(dist, 8)))[0]
        if whence == 1:
            f["pos"] += d
        elif whence == 2:
            f["pos"] = 2039824384 + d
        else:
            f["pos"] = d
        if newpos:
            uc.mem_write(newpos, struct.pack("<Q", f["pos"]))
    stdcall_ret(uc, 4, 1)


def stub_FlushFileBuffers(uc):
    (h,) = pop_args(1)
    stdcall_ret(uc, 1, 1)


def stub_WriteFile(uc):
    h, buf, size, pw, ov = pop_args(5)
    if pw:
        uc.mem_write(pw, struct.pack("<I", size))
    stdcall_ret(uc, 5, 1)


STUBS["msvcr100.dll!srand"] = stub_srand
STUBS["msvcrt.dll!srand"] = stub_srand
STUBS["msvcr100.dll!rand"] = stub_rand
STUBS["msvcrt.dll!rand"] = stub_rand
STUBS["msvcr100.dll!time"] = stub_time
STUBS["msvcrt.dll!time"] = stub_time
STUBS["msvcr100.dll!_time64"] = stub_time
STUBS["msvcr100.dll!_time32"] = stub_time
STUBS["kernel32.dll!gettempfilenamea"] = stub_GetTempFileNameA
STUBS["kernel32.dll!gettemppatha"] = stub_GetTempPathA
STUBS["kernel32.dll!getwindowsdirectorya"] = stub_GetWindowsDirectoryA
STUBS["kernel32.dll!getwindowsdirectoryw"] = stub_GetWindowsDirectoryA
STUBS["kernel32.dll!getfileattributesa"] = stub_GetFileAttributesA
STUBS["kernel32.dll!getfileattributesw"] = stub_GetFileAttributesW
STUBS["kernel32.dll!setfilepointerex"] = stub_SetFilePointerEx
STUBS["kernel32.dll!flushfilebuffers"] = stub_FlushFileBuffers
STUBS["kernel32.dll!writefile"] = stub_WriteFile


def stub_wcslen(uc):
    (p,) = pop_args(1)
    m = 0
    while m < MAXSTR and (uc.mem_read(p + 2 * m, 1)[0] or uc.mem_read(p + 2 * m + 1, 1)[0]):
        m += 1
    cdecl_ret(uc, 1, m)


def stub_wcscpy(uc):
    d, s = pop_args(2)
    m = 0
    while m < MAXSTR and (uc.mem_read(s + 2 * m, 1)[0] or uc.mem_read(s + 2 * m + 1, 1)[0]):
        m += 1
    uc.mem_write(d, bytes(uc.mem_read(s, 2 * (m + 1))))
    cdecl_ret(uc, 2, d)


def stub_wcsncpy(uc):
    d, s, n = pop_args(3)
    if n > 0 and d > 0x1000 and s > 0x1000:
        uc.mem_write(d, bytes(uc.mem_read(s, 2 * n)))
    cdecl_ret(uc, 3, d)


def stub_strcmp(uc):
    a, b = pop_args(2)
    i = 0
    while i < MAXSTR:
        ca, cb = uc.mem_read(a + i, 1)[0], uc.mem_read(b + i, 1)[0]
        if ca != cb or ca == 0:
            break
        i += 1
    else:
        ca, cb = 0, 0
    cdecl_ret(uc, 2, (ca > cb) - (ca < cb))


def stub_wcscmp(uc):
    a, b = pop_args(2)
    i = 0
    while i < MAXSTR:
        ca, cb = rd(a + 2 * i, 2), rd(b + 2 * i, 2)
        if ca != cb or ca == 0:
            break
        i += 1
    else:
        ca, cb = 0, 0
    cdecl_ret(uc, 2, (ca > cb) - (ca < cb))


def stub_strncmp(uc):
    a, b, n = pop_args(3)
    r = 0
    for i in range(min(n, MAXSTR)):
        ca, cb = uc.mem_read(a + i, 1)[0], uc.mem_read(b + i, 1)[0]
        if ca != cb:
            r = (ca > cb) - (ca < cb)
            break
        if ca == 0:
            break
    cdecl_ret(uc, 3, r)


def stub_stricmp(uc):
    a, b = pop_args(2)
    r = 0
    for i in range(4096):
        ca, cb = uc.mem_read(a + i, 1)[0], uc.mem_read(b + i, 1)[0]
        ca = ca | 32 if 65 <= ca <= 90 else ca
        cb = cb | 32 if 65 <= cb <= 90 else cb
        if ca != cb:
            r = (ca > cb) - (ca < cb)
            break
        if ca == 0:
            break
    cdecl_ret(uc, 2, r)


def stub_strchr(uc):
    p, c = pop_args(2)
    i = 0
    while i < MAXSTR:
        ch = uc.mem_read(p + i, 1)[0]
        if ch == (c & 0xFF):
            cdecl_ret(uc, 2, p + i)
            return
        if ch == 0:
            cdecl_ret(uc, 2, 0)
            return
        i += 1
    cdecl_ret(uc, 2, 0)


def stub_strrchr(uc):
    p, c = pop_args(2)
    last = 0
    i = 0
    while i < MAXSTR and uc.mem_read(p + i, 1)[0]:
        if uc.mem_read(p + i, 1)[0] == (c & 0xFF):
            last = p + i
        i += 1
    cdecl_ret(uc, 2, last)


def stub_wcschr(uc):
    p, c = pop_args(2)
    i = 0
    while i < MAXSTR and rd(p + 2 * i, 2):
        if rd(p + 2 * i, 2) == (c & 0xFFFF):
            cdecl_ret(uc, 2, p + 2 * i)
            return
        i += 1
    cdecl_ret(uc, 2, 0)


def stub_strcat(uc):
    d, s = pop_args(2)
    m = 0
    while m < MAXSTR and uc.mem_read(d + m, 1)[0]:
        m += 1
    n = 0
    while n < MAXSTR and uc.mem_read(s + n, 1)[0]:
        n += 1
    uc.mem_write(d + m, bytes(uc.mem_read(s, n + 1)))
    cdecl_ret(uc, 2, d)


def stub_sprintf_class(uc):  # minimal %s/%d/%c/%x sprintf — hard caps everywhere
    esp = uc.reg_read(UC_X86_REG_ESP)
    dstp = rd(esp + 4)
    fmt_ptr = rd(esp + 8)
    args_base = esp + 12
    fmt = b""
    i = 0
    while i < 4096 and uc.mem_read(fmt_ptr + i, 1)[0]:
        fmt += bytes([uc.mem_read(fmt_ptr + i, 1)[0]])
        i += 1
    out = bytearray()
    ai = 0
    i = 0
    while i < len(fmt):
        c = fmt[i:i + 1]
        if c == b"%" and i + 1 < len(fmt):
            spec = fmt[i + 1:i + 2]
            if spec == b"s":
                p = rd(args_base + 4 * ai); ai += 1
                q = 0
                while q < 4096 and uc.mem_read(p + q, 1)[0]:
                    out += bytes([uc.mem_read(p + q, 1)[0]]); q += 1
            elif spec in (b"d", b"i", b"u"):
                v = struct.unpack("<i", bytes(uc.mem_read(args_base + 4 * ai, 4)))[0] if spec == b"d" else rd(args_base + 4 * ai)
                out += str(v).encode()
                ai += 1
            elif spec in (b"x", b"X"):
                out += (f"{rd(args_base + 4 * ai):x}" if spec == b"x" else f"{rd(args_base + 4 * ai):X}").encode()
                ai += 1
            elif spec == b"c":
                out += bytes([rd(args_base + 4 * ai) & 0xFF]); ai += 1
            elif spec == b"%":
                out += b"%"
            else:
                out += c + spec
            i += 2
        else:
            out += c
            i += 1
    uc.mem_write(dstp, bytes(out[:65536]) + b"\x00")
    cdecl_ret(uc, 0, len(out))


def stub_FindFirstFileA(uc):
    (pat, data) = pop_args(2)
    uc.mem_write(data, b"\x00" * 0x140)
    stdcall_ret(uc, 2, 0xFFFFFFFF)


def stub_FindClose(uc):
    (h,) = pop_args(1)
    stdcall_ret(uc, 1, 1)


for _n in ["msvcr100.dll!wcslen", "msvcrt.dll!wcslen"]:
    STUBS[_n] = stub_wcslen
for _n in ["msvcr100.dll!wcscpy", "msvcrt.dll!wcscpy"]:
    STUBS[_n] = stub_wcscpy
for _n in ["msvcr100.dll!wcsncpy", "msvcrt.dll!wcsncpy"]:
    STUBS[_n] = stub_wcsncpy
for _n in ["msvcr100.dll!strcmp", "msvcrt.dll!strcmp"]:
    STUBS[_n] = stub_strcmp
for _n in ["msvcr100.dll!wcscmp", "msvcrt.dll!wcscmp"]:
    STUBS[_n] = stub_wcscmp
for _n in ["msvcr100.dll!strncmp", "msvcrt.dll!strncmp"]:
    STUBS[_n] = stub_strncmp
for _n in ["msvcr100.dll!_stricmp", "msvcr100.dll!stricmp", "msvcrt.dll!stricmp"]:
    STUBS[_n] = stub_stricmp
for _n in ["msvcr100.dll!_wcsicmp", "msvcr100.dll!wcsicmp"]:
    STUBS[_n] = stub_stricmp
for _n in ["msvcr100.dll!strchr", "msvcrt.dll!strchr"]:
    STUBS[_n] = stub_strchr
for _n in ["msvcr100.dll!strrchr", "msvcrt.dll!strrchr"]:
    STUBS[_n] = stub_strrchr
STUBS["msvcr100.dll!wcschr"] = stub_wcschr
for _n in ["msvcr100.dll!strcat", "msvcrt.dll!strcat"]:
    STUBS[_n] = stub_strcat
for _n in ["msvcr100.dll!sprintf", "msvcrt.dll!sprintf"]:
    STUBS[_n] = stub_sprintf_class
for _n in ["msvcr100.dll!_snprintf", "msvcr100.dll!snprintf"]:
    STUBS[_n] = stub_sprintf_class
STUBS["kernel32.dll!findfirstfilea"] = stub_FindFirstFileA
STUBS["kernel32.dll!findclose"] = stub_FindClose


def stub_GetVersionExA(uc):
    (osvi,) = pop_args(1)
    if osvi:
        # engine never sets dwOSVersionInfoSize; write EXACTLY the classic
        # OSVERSIONINFOA (0x94 B) starting at the buffer — writing more would
        # smash the caller's stack (proven the hard way).
        base = struct.pack("<5I", 0x94, 5, 1, 2600, 2) + b"Service Pack 3\x00" + b"\x00" * (0x94 - 20 - 15)
        assert len(base) == 0x94
        uc.mem_write(osvi, base)
    stdcall_ret(uc, 1, 1)


STUBS["kernel32.dll!getversionexa"] = stub_GetVersionExA
STUBS["kernel32.dll!getversion"] = lambda uc: stdcall_ret(uc, 0, 0xA280105)


STUBPAGE = 0x51600000
uc.mem_map(STUBPAGE, 0x1000)
# IsWow64Process(hProcess, Wow64Process*) -> stdcall: *(BOOL*)arg2=FALSE, return TRUE
uc.mem_write(STUBPAGE, bytes.fromhex("c644240800" + "b801000000" + "c20800"))


def stub_GetModuleHandleA(uc):
    (name,) = pop_args(1)
    stdcall_ret(uc, 1, 0x10000000)  # kernel32 etc always loaded


def stub_GetProcAddress(uc):
    # XP-RTM semantics: IsWow64Process does not exist yet -> NULL.
    # (Returning a fn ptr makes the engine take the wow64 file-layer path,
    #  which spins forever in emulation. Proven the hard way.)
    (mod, name) = pop_args(2)
    stdcall_ret(uc, 2, 0)


def stub_LoadLibraryA(uc):
    (name,) = pop_args(1)
    stdcall_ret(uc, 1, 0x10000000)


def stub_IsWow64Process(uc):
    (ptr,) = pop_args(1)
    if ptr:
        uc.mem_write(ptr, b"\x00")
    stdcall_ret(uc, 1, 1)


STUBS["kernel32.dll!getmodulehandlea"] = stub_GetModuleHandleA
STUBS["kernel32.dll!getmodulehandlew"] = stub_GetModuleHandleA
STUBS["kernel32.dll!getprocaddress"] = stub_GetProcAddress
STUBS["kernel32.dll!loadlibrarya"] = stub_LoadLibraryA
STUBS["kernel32.dll!loadlibraryw"] = stub_LoadLibraryA


STUBS["kernel32.dll!iswow64process"] = stub_IsWow64Process


def stub_InterlockedIncrement(uc):  # stdcall LONG InterlockedIncrement(LPLONG)
    (p,) = pop_args(1)
    v = 0
    if p:
        v = struct.unpack("<i", bytes(uc.mem_read(p, 4)))[0] + 1
        uc.mem_write(p, struct.pack("<i", v))
    stdcall_ret(uc, 1, v)


def stub_InterlockedDecrement(uc):
    (p,) = pop_args(1)
    v = 0
    if p:
        v = struct.unpack("<i", bytes(uc.mem_read(p, 4)))[0] - 1
        uc.mem_write(p, struct.pack("<i", v))
    stdcall_ret(uc, 1, v)


def stub_InterlockedExchange(uc):
    (p, val) = pop_args(2)
    old = 0
    if p:
        old = struct.unpack("<i", bytes(uc.mem_read(p, 4)))[0]
        uc.mem_write(p, struct.pack("<i", val))
    stdcall_ret(uc, 2, old)


def stub_InterlockedCompareExchange(uc):
    (dest, exchange, comparand) = pop_args(3)
    old = 0
    if dest:
        old = struct.unpack("<i", bytes(uc.mem_read(dest, 4)))[0]
        if old == comparand:
            uc.mem_write(dest, struct.pack("<i", exchange))
    stdcall_ret(uc, 3, old)


STUBS["kernel32.dll!interlockedincrement"] = stub_InterlockedIncrement
STUBS["kernel32.dll!interlockeddecrement"] = stub_InterlockedDecrement
STUBS["kernel32.dll!interlockedexchange"] = stub_InterlockedExchange
STUBS["kernel32.dll!interlockedcompareexchange"] = stub_InterlockedCompareExchange


HOOKED_INTERNAL = {0x3621BD78: "cookie", 0x3621C490: "alloca"}
STOP = {"addr": None}
trace = []
TRACE_ON = {"on": False}  # per-instruction Python tracing kills perf; enable only to debug
LOG = open("/home/z/my-project/rakion-work/s106_cipher/fullread_trace.log", "w")


def hook_magic(uc, address, size, ud):
    name = IDX.get(address)
    if name is None:
        caller = rd(uc.reg_read(UC_X86_REG_ESP))
        print(f"[IAT] unknown magic {address:#x} from {caller:#x}", flush=True)
        STOP["addr"] = address
        uc.emu_stop()
        return
    calls.append(name)
    fn = STUBS.get(name)
    if fn is None:
        print(f"[IAT] UNHANDLED {name} -> STOP (add a stub)", flush=True)
        STOP["addr"] = address
        uc.emu_stop()
        return
    if len(calls) < 4000:
        LOG.write(f"{len(calls):5d} {name}\n")
        LOG.flush()
    fn(uc)


def hook_cookie(uc, address, size, ud):
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(esp)
    uc.reg_write(UC_X86_REG_ESP, esp + 4)
    uc.reg_write(UC_X86_REG_EIP, retp)


def hook_alloca(uc, address, size, ud):
    # _alloca_probe(EAX=n): at the hook [esp]=return address; the stack pointer
    # BEFORE the call was esp+4. New ESP = (esp+4) - n.  (Using retp-n lands the
    # stack inside the engine .text — cost us a whole debugging session.)
    esp = uc.reg_read(UC_X86_REG_ESP)
    retp = rd(esp)
    n = uc.reg_read(UC_X86_REG_EAX)
    uc.reg_write(UC_X86_REG_ESP, (esp + 4 - n) & 0xFFFFFFFF)
    uc.reg_write(UC_X86_REG_EIP, retp)


def hook_stop(uc, address, size, ud):
    uc.emu_stop()


# rolling block trace over the FILE-LAYER zone only (cheap: fires per block)
fl_blocks = []


def hook_flblocks(uc, address, size, ud):
    fl_blocks.append(address)
    if len(fl_blocks) > 300:
        del fl_blocks[:-150]


uc.hook_add(UC_HOOK_BLOCK, hook_flblocks, begin=0x361f0000, end=0x36220000)


crashprobe = [0]


def hook_crashprobe(uc, address, size, ud):
    # first time we reach the ctx-creator region: dump live state
    if crashprobe[0] == 0:
        crashprobe[0] = 1
        esp = uc.reg_read(UC_X86_REG_ESP)
        print(f"[CTXFN] reached {address:#x} esi={uc.reg_read(UC_X86_REG_ESI):#x} esp={esp:#x}", flush=True)
        for k in range(0, 0x40, 4):
            print(f"   [esp+{k:#x}] = {rd(esp + k):#x}", flush=True)


uc.hook_add(UC_HOOK_CODE, hook_crashprobe, begin=0x36209530, end=0x36209530)

ctxprobe = {"n": 0, "entry": 0, "str1": None, "str2": None}


def hook_ctx_entry(uc, address, size, ud):
    # ctx creator entry 0x36209510(this@ecx? no: args on stack): dump args
    ctxprobe["n"] += 1
    esp = uc.reg_read(UC_X86_REG_ESP)
    if ctxprobe["n"] <= 2:
        a1 = rd(esp + 4)   # object
        flag = bytes(uc.mem_read(esp + 8, 1))[0]
        s1 = rd(esp + 12)
        s2 = rd(esp + 16)
        print(f"[CTX-ENTRY #{ctxprobe['n']}] obj={a1:#x} flag={flag} str1={s1:#x} str2={s2:#x} esi={uc.reg_read(UC_X86_REG_ESI):#x}", flush=True)
        for lbl, p in (("str1", s1), ("str2", s2)):
            if p and p > 0x1000:
                raw = bytes(uc.mem_read(p, 96))
                print(f"   {lbl}@{p:#x}: {raw[:48].hex()} | {raw.split(b'\x00')[0][:40]!r}", flush=True)


def hook_ctx_done(uc, address, size, ud):
    # first write [esi+0x58] at 0x3620957c: both ctxs are ready — harvest
    if ctxprobe.get("harvested"):
        return
    ctxprobe["harvested"] = True
    esi = uc.reg_read(UC_X86_REG_ESI)
    eax = uc.reg_read(UC_X86_REG_EAX)
    print(f"[CTX-DONE] esi(config obj)={esi:#x} ctx2={eax:#x}", flush=True)
    if esi:
        obj = bytes(uc.mem_read(esi, 0x80))
        print("config obj:", obj.hex(), flush=True)
        c1 = rd(esi + 0x54)
        c2 = rd(esi + 0x58)
        print(f"ctx1={c1:#x} ctx2={c2:#x}", flush=True)
        for lbl, p in (("ctx1", c1), ("ctx2", c2)):
            if p and p > 0x1000:
                blob = bytes(uc.mem_read(p, 0x100))
                open(f"/home/z/my-project/rakion-work/s106_cipher/ctx_{lbl}.bin", "wb").write(blob)
                print(f"   {lbl}@{p:#x} (0x100): {blob[:96].hex()}", flush=True)


uc.hook_add(UC_HOOK_CODE, hook_ctx_entry, begin=0x36209510, end=0x36209510)
uc.hook_add(UC_HOOK_CODE, hook_ctx_done, begin=0x3620957c, end=0x3620957c)


asyncprobe = {"n": 0}


def hook_async_entry(uc, address, size, ud):
    asyncprobe["n"] += 1
    esp = uc.reg_read(UC_X86_REG_ESP)
    retv = rd(esp)
    print(f"[ASYNC-ENTRY #{asyncprobe['n']}] 0x361fc6e0 esp={esp:#x} retaddr={retv:#x} args={[rd(esp+4+i*4) for i in range(4)]}", flush=True)


def hook_async_epi(uc, address, size, ud):
    esp = uc.reg_read(UC_X86_REG_ESP)
    # at 0x361fc790: pop edi is first; ret target lives at [esp+4*4+0x20c]
    print(f"[ASYNC-EPI] esp={esp:#x} retslot={rd(esp + 0x21c):#x}", flush=True)


ff20probe=[0]
def hook_ff20_ret(uc, address, size, ud):
    ff20probe[0]+=1
    print(f"[FF20-RET #{ff20probe[0]}] eax={uc.reg_read(UC_X86_REG_EAX):#x}", flush=True)
uc.hook_add(UC_HOOK_CODE, hook_ff20_ret, begin=0x362127de, end=0x362127de)
uc.hook_add(UC_HOOK_CODE, hook_async_entry, begin=0x361fc6e0, end=0x361fc6e0)
uc.hook_add(UC_HOOK_CODE, hook_async_epi, begin=0x361fc790, end=0x361fc790)

# S107: page-buffer probe. After each ReadFile of a 4096 page, dump the buffer
# content again at parser entry (0x3621288b) to see the DECRYPTED state.
PAGEPROBE = {"n": 0}

def hook_page_at_parser(uc, address, size, ud):
    PAGEPROBE["n"] += 1
    a = LASTREAD.get("addr", 0)
    if a and LASTREAD.get("pos", 0) == 0x3000 and PAGEPROBE["n"] <= 6:
        cur = bytes(uc.mem_read(a, 0xA0))
        print(f"[PAGE-AT-PARSER #{PAGEPROBE['n']}] buf={a:#x} (read from pos {LASTREAD['pos']:#x}) now:\n   {cur.hex()}", flush=True)
        uc_mem = bytes(uc.mem_read(a + 0xA0, 0x60))
        print(f"   +0xA0: {uc_mem.hex()}", flush=True)

uc.hook_add(UC_HOOK_CODE, hook_page_at_parser, begin=0x3621288b, end=0x3621288b)


def hook_mem_invalid(uc, access, address, size, value, ud):
    pc = uc.reg_read(UC_X86_REG_EIP)
    print(f"[MEM-INVALID] access={access} addr={address:#x} size={size} pc={pc:#x}", flush=True)
    print("file-layer blocks:", " -> ".join(hex(a) for a in fl_blocks[-150:]), flush=True)
    uc.emu_stop()
    return False


# RANGE-SCOPED hooks (a global UC_HOOK_CODE fires per instruction and kills perf)
uc.hook_add(UC_HOOK_CODE, hook_magic, begin=MAGIC, end=MAGIC + 0x2000)
uc.hook_add(UC_HOOK_CODE, hook_cookie, begin=0x3621BD78, end=0x3621BD78)
uc.hook_add(UC_HOOK_CODE, hook_alloca, begin=0x3621C490, end=0x3621C490)
uc.hook_add(UC_HOOK_MEM_INVALID, hook_mem_invalid)

# block-progress probe: prints every 2M basic blocks so we can see loops/hangs
blk = {"n": 0}


def hook_block(uc, address, size, ud):
    blk["n"] += 1
    if blk["n"] % 2_000_000 == 0:
        print(f"    [blk {blk['n']}] at {address:#x}", flush=True)
        if blk["n"] % 20_000_000 == 0:
            import collections
            global _block_hist
            _block_hist[address] = _block_hist.get(address, 0) + 1


_block_hist = {}
uc.hook_add(UC_HOOK_BLOCK, hook_block)

# rep-string detector DISABLED (its global code hook costs too much; the
# alloca fix was the real bug)
rep_trace = []
REP_ON = {"on": False}


def hook_repfind(uc, address, size, ud):
    return


# repfind disabled — do not register the global code hook

# self-write probe DISABLED after finding the alloca bug
wcount = [0]


def hook_selfwrite(uc, access, address, size, value, ud):
    return


# selfwrite probe disabled


def call_this(func, this, args, maxcount=80_000_000, timeout_us=60_000_000):
    sp = STACK + STACK_SZ - 0x1000
    for a in reversed(args):
        sp -= 4
        uc.mem_write(sp, struct.pack("<I", a))
    sp -= 4
    uc.mem_write(sp, struct.pack("<I", TUN))
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_EBP, STACK + STACK_SZ)
    uc.reg_write(UC_X86_REG_ECX, this)
    uc.reg_write(UC_X86_REG_EAX, 0)
    STOP["addr"] = TUN
    print(f"  [emu] start {func:#x} count={maxcount} timeout={timeout_us/1e6:.0f}s", flush=True)
    uc.emu_start(func, TUN, timeout=timeout_us, count=maxcount)
    print(f"  [emu] returned; eip={uc.reg_read(UC_X86_REG_EIP):#x} esp={uc.reg_read(UC_X86_REG_ESP):#x}", flush=True)
    return uc.reg_read(UC_X86_REG_EAX)


# ---- build the device object: {vtable, cachemgr@+4, handle@+8}
this_obj = SCR + 0x2000
cachemgr = SCR + 0x4000
uc.mem_write(this_obj, struct.pack("<3I", 0x36301C58, cachemgr, 0xFFFFFFFF))
uc.mem_write(cachemgr, b"\x00" * 0x80)
fname = SCR + 0x1000
uc.mem_write(fname, b"rakion.xfs\x00")

# S107c: harvest the DERIVED KEY at install time + the read-path cipher ctx
KEYHARVEST = {}
def hook_key_install(uc, address, size, ud):
    if "key" in KEYHARVEST:
        return
    esi = uc.reg_read(UC_X86_REG_ESI)
    try:
        key = bytes(uc.mem_read(esi, 48))
        KEYHARVEST["key"] = key.hex()
        print(f"[KEY-INSTALL] derived key @ {esi:#x}: {key.hex()}", flush=True)
    except Exception as ex:
        print("[KEY-INSTALL] unreadable", ex, flush=True)
uc.hook_add(UC_HOOK_CODE, hook_key_install, begin=0x361f8e0a, end=0x361f8e0a)

def hook_readctx(uc, address, size, ud):
    esp = uc.reg_read(UC_X86_REG_ESP)
    args = [rd(esp + 4 + i * 4) for i in range(6)]
    print(f"[READ-CTX 0x361fcb10] args: {[hex(a) for a in args]}", flush=True)
uc.hook_add(UC_HOOK_CODE, hook_readctx, begin=0x361fcb10, end=0x361fcb10)

def hook_decrypt_entry(uc, address, size, ud):
    esp = uc.reg_read(UC_X86_REG_ESP)
    args = [rd(esp + 4 + i * 4) for i in range(4)]
    KEYHARVEST.setdefault("dec_calls", []).append((address, args))
    if len(KEYHARVEST["dec_calls"]) <= 3:
        print(f"[DEC {address:#x}] args: {[hex(a) for a in args]}", flush=True)
for addr in (0x36215b00, 0x36215b60, 0x36215b90, 0x36215c40):
    uc.hook_add(UC_HOOK_CODE, hook_decrypt_entry, begin=addr, end=addr)

# S107c2: watch ALL writes to the key global range
def hook_keyglobal_write(uc, access, address, size, value, ud):
    pc = uc.reg_read(UC_X86_REG_EIP)
    print(f"[KEYGLOBAL-WRITE] addr={address:#x} size={size} value={value:#x} pc={pc:#x}", flush=True)
uc.hook_add(UC_HOOK_MEM_WRITE, hook_keyglobal_write, begin=0x364692f8, end=0x36469318)


print("== calling OPEN slot[1] ==", flush=True)
# selftest: measure emulation speed with current hooks
import time
uc.mem_write(SCR + 0x18000, bytes.fromhex("ebfe"))
t = time.time()
uc.emu_start(SCR + 0x18000, TUN, count=2_000_000)
dt = time.time() - t
print(f"selftest: 2M instr in {dt:.2f}s ({2_000_000/dt/1e6:.1f}M/s)", flush=True)
uc.reg_write(UC_X86_REG_ESP, 0)  # reset scratch regs
r = call_this(0x361CA3D0, this_obj, [fname, 0, 0, 0, 0], maxcount=int(__import__("os").environ.get("S106_MAXCOUNT", "60000000")))
eip = uc.reg_read(UC_X86_REG_EIP)
print("STOPPED: eax ret =", hex(r), "eip =", hex(eip), "esp =", hex(uc.reg_read(UC_X86_REG_ESP)))
print("last trace:", " -> ".join(hex(a) for a in trace[-25:]))
print("object after OPEN:", bytes(uc.mem_read(this_obj, 0x40)).hex())
# S107 probe: the runtime key pointer global
KEYPTR = 0x364692f8
kval = rd(KEYPTR)
print(f"[KEYPTR after slot1] [0x364692f8] = {kval:#x}")
if kval and kval != 0xFFFFFFFF and kval > 0x10000:
    try:
        blob = bytes(uc.mem_read(kval, 64))
        print(f"  -> key obj @ {kval:#x}: {blob.hex()}")
    except Exception as ex:
        print("  -> unreadable:", ex)
try:
    inline = bytes(uc.mem_read(KEYPTR, 64))
    print(f"  inline global bytes: {inline.hex()}")
except Exception as ex:
    print("  inline unreadable:", ex)

# S107: mount-core trace: record (pc, eax) across ALL mount sub-functions
MOUNTTRACE = []
MOUNT_ZONES = [
    (0x3620ff20, 0x3620ffb6),  # parser
    (0x36214d00, 0x36215000),  # real parse
    (0x36200f20, 0x36201000),  # node alloc?
    (0x362115a0, 0x36211600),
    (0x362109c0, 0x36210a00),
    (0x362102a0, 0x36210300),
    (0x362067a0, 0x36206800),
    (0x36201800, 0x362018a0),
    (0x36212ad0, 0x36212c20),  # mount core
]
def hook_mount_trace(uc, address, size, ud):
    MOUNTTRACE.append((address, uc.reg_read(UC_X86_REG_EAX)))
    if len(MOUNTTRACE) > 60000:
        del MOUNTTRACE[:20000]
for z0, z1 in MOUNT_ZONES:
    uc.hook_add(UC_HOOK_CODE, hook_mount_trace, begin=z0, end=z1)

# S107b: returns of the parser and the mount core
RETPROBE = []
def hook_parser_ret(uc, address, size, ud):
    RETPROBE.append(("parser_ret", uc.reg_read(UC_X86_REG_EAX)))
uc.hook_add(UC_HOOK_CODE, hook_parser_ret, begin=0x3620ffb6, end=0x3620ffb6)
def hook_mount_ret_a(uc, address, size, ud):
    RETPROBE.append(("mount_ret_0x212b67", uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_ESI)))
uc.hook_add(UC_HOOK_CODE, hook_mount_ret_a, begin=0x36212b67, end=0x36212b67)
def hook_mount_ret_b(uc, address, size, ud):
    RETPROBE.append(("mount_ret_0x36212c19", uc.reg_read(UC_X86_REG_EAX), uc.reg_read(UC_X86_REG_ESI)))
uc.hook_add(UC_HOOK_CODE, hook_mount_ret_b, begin=0x36212c19, end=0x36212c19)
def hook_mount_parsercall(uc, address, size, ud):
    RETPROBE.append(("mount_calls_parser", uc.reg_read(UC_X86_REG_EDI)))
uc.hook_add(UC_HOOK_CODE, hook_mount_parsercall, begin=0x36212af8, end=0x36212af8)

# ---- slot4 = the REAL open: creates the file object + the cache manager
calls.clear()
fl_blocks.clear()
print("\n== calling slot4 (real open + cache mgr) ==", flush=True)
r = call_this(0x361C96F0, this_obj, [fname, 0, 0, fname, 16, 1], maxcount=int(__import__("os").environ.get("S106_MAXCOUNT", "60000000")))
eip = uc.reg_read(UC_X86_REG_EIP)
print("slot4 ret =", hex(r), "eip =", hex(eip))
print("RETPROBE:", RETPROBE[:40], flush=True)
# find the first point where eax becomes the failure value seen in slot4 ret
bad = r & 0xFFFFFFFF
first_bad = None
for idx, (pc, eax) in enumerate(MOUNTTRACE):
    if eax == bad and idx > 0 and MOUNTTRACE[idx-1][1] != bad:
        first_bad = idx
        break
print(f"MOUNTTRACE entries: {len(MOUNTTRACE)}; first eax=={hex(bad)} at index {first_bad}")
if first_bad:
    for pc, eax in MOUNTTRACE[max(0, first_bad-45):first_bad+6]:
        print(f"   {pc:#x}  eax={eax:#x}")
print("fl_blocks (file-layer) tail:", " -> ".join(hex(a) for a in fl_blocks[-220:]), flush=True)
print("object after slot4:", bytes(uc.mem_read(this_obj, 0x40)).hex())
cm2 = rd(this_obj + 4)
if cm2 and cm2 != 0xFFFFFFFF:
    print("cachemgr obj:", hex(cm2))
    print("cachemgr bytes:", bytes(uc.mem_read(cm2, 0xC0)).hex())
print("IAT calls (slot4):", len(calls), sorted(set(calls))[:20])
seen = sorted(set(calls))
for s in seen:
    print("  ", s)
LOG.close()

# ---- attempt the READ
if input_want := True:
    dst = SCR + 0x8000
    uc.mem_write(dst, b"\x00" * 0x4000)
    ln_slot = SCR + 0x7800
    uc.mem_write(ln_slot, struct.pack("<I", 0x1000))
    calls.clear()
    trace.clear()
    print("\n== calling READ slot[10] ==")
    r = call_this(0x361C9960, this_obj, [dst, 0x1000, ln_slot], maxcount=40_000_000)
    print("READ ret:", hex(r))
    print("out len:", rd(ln_slot))
    data = bytes(uc.mem_read(dst, 0x100))
    print("decrypted head:", data.hex())
    print("as text:", repr(data[:64]))
    open("/home/z/my-project/rakion-work/s106_cipher/decrypted_head.bin", "wb").write(
        bytes(uc.mem_read(dst, 0x1000)))
    print("IAT calls (read):", sorted(set(calls)))
