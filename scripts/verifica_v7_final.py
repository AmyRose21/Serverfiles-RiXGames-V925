#!/usr/bin/env python3
"""S28: verificacion FINAL del fix v7 (emulacion con args correctos).

Errores previos corregidos:
 - stack de args: hay que poner [esp]=retaddr FALSO + args detras (x86
   stdcall): esp -> ret, arg1.. en esp+4.. (el push ebp del prologo
   desplaza ebp+8 a esp+4 al entrar, que es arg1 SOLO si [esp]=ret).
 - IAT resuelta contra engine exports ANTES de neutralizar fs.
 - nodos BSS: .data VA 0x625000 rawsize 0x23400 => RVA 0x65d414 es BSS
   (zeros en la imagen virtual, ya mapeada en la emulacion completa).

Escenario: mini-loader (rebase + IAT resuelta + fs neutralizado), luego:
 1. emular ctor engine CEntityComponent(5, 0x4600a, 0, file) para nodo2
    y (3, 0x4c001, 0, file) para nodo1 en los BSS del donante.
 2. emular ComponentForTypeAndID(5, 0x4600a) sobre registro Exp
    {+0x18=array donante, +0x1c=2} -> debe devolver nodo2.
 3. mismo con count=1 (v6) -> NULL (crash reproducido).
"""
import struct

from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_ESP, UC_X86_REG_ECX, UC_X86_REG_EAX)

XBASE = 0x606b0000
EBASE = 0x60220000
STUB = 0x70000000
STACK = 0x00190000

def parse_secs(d):
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    secs = []
    p = pe + 24 + optsz
    for i in range(nsec):
        nm = d[p:p + 8].rstrip(b"\x00").decode()
        vs, va, rs, ro = struct.unpack_from("<IIII", d, p + 8)
        secs.append((nm, va, vs, ro, rs))
        p += 40
    return secs

def rva2off(secs, rva):
    for nm, va, vs, ro, rs in secs:
        if va <= rva < va + max(vs, rs):
            return ro + (rva - va)
    return None

def load_rebased(path, base_new):
    d = bytearray(open(path, "rb").read())
    secs = parse_secs(d)
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    ib = struct.unpack_from("<I", d, pe + 24 + 28)[0]
    soi = struct.unpack_from("<I", d, pe + 24 + 56)[0]
    ddoff = pe + 24 + 96
    reloc_rva, reloc_sz = struct.unpack_from("<II", d, ddoff + 5 * 8)
    rsec = next(s for s in secs if s[0] == ".reloc")
    image = bytearray(soi)
    for nm, va, vs, ro, rs in secs:
        image[va:va + rs] = d[ro:ro + rs]
    delta = base_new - ib
    ro = rsec[3] + (reloc_rva - rsec[1])
    end = ro + reloc_sz
    while ro < end:
        page, blksz = struct.unpack_from("<II", d, ro)
        if blksz == 0:
            break
        for i in range((blksz - 8) // 2):
            e = struct.unpack_from("<H", d, ro + 8 + i * 2)[0]
            if e >> 12 == 3:
                rva = page + (e & 0xFFF)
                v = struct.unpack_from("<I", image, rva)[0]
                struct.pack_into("<I", image, rva, (v + delta) & 0xFFFFFFFF)
        ro += blksz
    return bytes(image), secs, ib, soi, bytes(d)

def engine_exports(e_file, e_secs):
    pe = struct.unpack_from("<I", e_file, 0x3c)[0]
    exp_rva = struct.unpack_from("<I", e_file, pe + 24 + 96)[0]
    eo = rva2off(e_secs, exp_rva)
    funcs_rva = struct.unpack_from("<I", e_file, eo + 28)[0]
    names_rva = struct.unpack_from("<I", e_file, eo + 32)[0]
    ords_rva = struct.unpack_from("<I", e_file, eo + 36)[0]
    out = {}
    for j in range(struct.unpack_from("<I", e_file, eo + 20)[0]):
        nptr = struct.unpack_from("<I", e_file, rva2off(e_secs, names_rva) + j * 4)[0]
        o = struct.unpack_from("<H", e_file, rva2off(e_secs, ords_rva) + j * 2)[0]
        nm_off = rva2off(e_secs, nptr)
        nm = e_file[nm_off:e_file.find(b"\x00", nm_off)].decode("latin1")
        frva = struct.unpack_from("<I", e_file, rva2off(e_secs, funcs_rva) + o * 4)[0]
        out[nm] = frva
    return out

def resolve_iat(x_img, x_secs, x_file, exp_map):
    pe = struct.unpack_from("<I", x_file, 0x3c)[0]
    imp_rva = struct.unpack_from("<I", x_file, pe + 24 + 96 + 8)[0]
    io = rva2off(x_secs, imp_rva)
    img = bytearray(x_img)
    p = io
    while True:
        oft, ts, fchain, name_rva, fthunk = struct.unpack_from("<IIIII", x_file, p)
        if oft == 0 and name_rva == 0:
            break
        dll = x_file[rva2off(x_secs, name_rva):].split(b"\x00")[0].decode()
        is_engine = "engine" in dll.lower()
        q = rva2off(x_secs, oft)
        n = 0
        while True:
            fn_rva = struct.unpack_from("<I", x_file, q)[0]
            if fn_rva == 0:
                break
            cell = fthunk + n * 4
            if is_engine:
                nm_off = rva2off(x_secs, fn_rva) + 2
                nm = x_file[nm_off:x_file.find(b"\x00", nm_off)].decode("latin1")
                struct.pack_into("<I", img, cell, EBASE + exp_map[nm] if nm in exp_map else STUB)
            else:
                struct.pack_into("<I", img, cell, STUB)
            q += 4
            n += 1
        p += 20
    return bytes(img)

def neutralize_fs(img):
    img = bytearray(img)
    for pat, rep in [(b"\x64\xa1\x00\x00\x00\x00", b"\x31\xc0\x90\x90\x90\x90"),
                     (b"\x64\xa3\x00\x00\x00\x00", b"\x90" * 6),
                     (b"\x64\x8b\x0d\x00\x00\x00\x00", b"\x31\xc9\x90\x90\x90\x90\x90"),
                     (b"\x64\x89\x0d\x00\x00\x00\x00", b"\x90" * 7)]:
        i = img.find(pat)
        while i >= 0:
            img[i:i + len(pat)] = rep
            i = img.find(pat, i + 1)
    return bytes(img)

eng_file = open("/home/z/my-project/repo_rix/engine.dll", "rb").read()
eng_secs = parse_secs(eng_file)
exp_map = engine_exports(eng_file, eng_secs)

x_img, x_secs, xib, xsoi, x_file = load_rebalanced if False else load_rebased(
    "/home/z/my-project/work/entitiesmp_v7.dll", XBASE)
eng_img, _, _, esoi, _ = load_rebased("/home/z/my-project/repo_rix/engine.dll", EBASE)

mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(EBASE, esoi)
mu.mem_write(EBASE, neutralize_fs(eng_img))
mu.mem_map(XBASE, xsoi)
mu.mem_write(XBASE, neutralize_fs(resolve_iat(x_img, x_secs, x_file, exp_map)))
mu.mem_map(STUB, 0x1000)
mu.mem_write(STUB, b"\xc3")
mu.mem_map(STACK, 0x10000)
mu.reg_write(UC_X86_REG_ESP, STACK + 0x8000)

RET_MAGIC = 0x60000000  # retaddr falsa (no mapeada como codigo, solo dato)

def call_engine(rva, ecx, args, name):
    """Llama una funcion stdcall del engine con stack bien formado."""
    sp = STACK + 0x6000
    # [esp] = retaddr falsa; args despues
    mu.mem_write(sp, struct.pack("<I", RET_MAGIC) + b"".join(struct.pack("<I", a) for a in args))
    mu.reg_write(UC_X86_REG_ESP, sp)
    mu.reg_write(UC_X86_REG_ECX, ecx)
    try:
        mu.emu_start(EBASE + rva, EBASE + rva + 0x30, timeout=5_000_000, count=200)
    except UcError as e:
        print("  %s: emu fallo (%s) — revisar estado parcial" % (name, e))
    return sp

# 1) ctor nodo2 {5, 0x4600a}
call_engine(0x7d30, XBASE + 0x65d42c, [5, 0x4600a, 0, XBASE + 0x4e49f4], "ctor nodo2")
n2 = struct.unpack("<IIIIII", bytes(mu.mem_read(XBASE + 0x65d42c, 0x18)))
print("nodo2 tras ctor: %s" % [hex(x) for x in n2])
# 2) ctor nodo1 {3, 0x4c001}
call_engine(0x7d30, XBASE + 0x65d414, [3, 0x4c001, 0, XBASE + 0x4e5000], "ctor nodo1")
n1 = struct.unpack("<IIIIII", bytes(mu.mem_read(XBASE + 0x65d414, 0x18)))
print("nodo1 tras ctor: %s" % [hex(x) for x in n1])

# 3) lookup con registro Exp {+0x18 array, +0x1c=2}:
REG = 0x30000000
mu.mem_map(REG, 0x1000)
mu.mem_write(REG + 0x18, struct.pack("<I", XBASE + 0x65d414))
mu.mem_write(REG + 0x1c, struct.pack("<I", 2))
mu.mem_write(REG + 0x2c, b"\x00" * 4)
sp = call_engine(0x145950, REG, [5, 0x4600a], "lookup v7")
eax = mu.reg_read(UC_X86_REG_EAX)
print("v7 lookup(5, 0x4600a): eax=0x%08x %s" %
      (eax, "== nodo2 — FIX OK" if eax == XBASE + 0x65d42c else ("NULL — bug" if eax == 0 else "otro")))
# 4) lookup count=1 (la v6):
mu.mem_write(REG + 0x1c, struct.pack("<I", 1))
call_engine(0x145950, REG, [5, 0x4600a], "lookup v6")
eax = mu.reg_read(UC_X86_REG_EAX)
print("v6 lookup(5, 0x4600a) count=1: eax=0x%08x %s" %
      (eax, "NULL — crash reproducido" if eax == 0 else "?"))
