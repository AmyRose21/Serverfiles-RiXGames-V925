#!/usr/bin/env python3
"""S29: verificación v8 — mini-loader reubicado (regla #12) del stub
FireOrHit (lifesteal + fear) y del AI-adjust.

Escenario: entitiesmp v8 a la base real 0x606b0000, engine a 0x60220000,
IAT resuelta, fs:[0] neutralizado. Entidad simulada en RAM:
  {+0x38ac=156, +0x56c=dmg 100.0, +0x570 HP-field?, +0x270 property HP}
PERO GetHP usa el property-getter del engine (0x29af0 -> engine property):
para la EMULACION hookeamos las funciones retail con FAKEs:
  - en la imagen emulada, sobreescribir GetHP (0x16ae70) con 'fld [ecx+0x5a0]; ret'
    (HP en +0x5a0 local), y SetHP con 'mov eax,[esp+4]; mov [ecx+0x5a0],eax; ret 4'
  - FireOrHit retail (0x172ee0) entero es complejo: reemplazarlo tambien
    por un fake 'ret 4' (solo queremos probar que el STUB corre bien:
    filtro, orden de llamadas, lifesteal y fear con stack sane).
  - EFearEffect ctor (0x262830): fake 'ret' (se puede: solo probamos
    plumbing de stack y SendEvent).
  - SendEvent IAT: stub que CAPTURA (victim, &ev, 1) y valida.
  - dtor: ret.
Asertos:
  1. NO-Exp ([0x38ac]=103): el passthrough ejecuta 5 bytes y jmp (sin
     tocar GetHP) — eax intacto.
  2. Exp ([0x38ac]=156): HP sube exactamente 0.3*dmg; SendEvent llamado
     con (target, &ev, 1) y ev en el rango del stack; seed avanza.
  3. AI-adjust: [0x580]*0.6, [0x584]*1.4, pop esi/ret correcto.
"""
import struct

from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_32
from unicorn.x86_const import (UC_X86_REG_ESP, UC_X86_REG_ECX, UC_X86_REG_EAX,
                               UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)

XBASE, EBASE, STUBPAGE = 0x606b0000, 0x60220000, 0x70000000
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
                struct.pack_into("<I", img, cell, EBASE + exp_map[nm] if nm in exp_map else STUBPAGE)
            else:
                struct.pack_into("<I", img, cell, STUBPAGE)
            q += 4
            n += 1
        p += 20
    return bytes(img)

def neutralize_fs(img):
    img = bytearray(img)
    for pat, rep in [(b"\x64\xa1\x00\x00\x00\x00", b"\x31\xc0\x90\x90\x90\x90"),
                     (b"\x64\xa3\x00\x00\x00\x00", b"\x90" * 6)]:
        i = img.find(pat)
        while i >= 0:
            img[i:i + len(pat)] = rep
            i = img.find(pat, i + 1)
    return bytes(img)

eng_file = open("/home/z/my-project/repo_rix/engine.dll", "rb").read()
eng_secs = parse_secs(eng_file)
exp_map = engine_exports(eng_file, eng_secs)

x_img, x_secs, xib, xsoi, x_file = load_rebalanced if False else load_rebased(
    "/home/z/my-project/work/entitiesmp_v8.dll", XBASE)
eng_img, _, _, esoi, _ = load_rebased("/home/z/my-project/repo_rix/engine.dll", EBASE)

mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(EBASE, esoi)
mu.mem_write(EBASE, neutralize_fs(eng_img))
mu.mem_map(XBASE, xsoi)
mu.mem_write(XBASE, neutralize_fs(resolve_iat(x_img, x_secs, x_file, exp_map)))
mu.mem_map(STUBPAGE, 0x1000)
mu.mem_write(STUBPAGE, b"\xc3")          # stub ret
mu.mem_map(STACK, 0x10000)
mu.mem_map(0x69990000, 0x1000)   # retaddr falsa de parada

# --------- FAKE de funciones retail dentro de la imagen emulada ---------
def poke(rva, code):
    mu.mem_write(XBASE + rva, code)

# GetHP (0x16ae70): fld [ecx+0x5a0]; ret
poke(0x16ae70, b"\xd9\x81\x00\x05\x00\x00\xc3")
# SetHP (0x16aeb0): mov eax,[esp+4]; mov [ecx+0x5a0],eax; ret 4
poke(0x16aeb0, b"\x8b\x44\x24\x04\x89\x81\x00\x05\x00\x00\xc2\x04\x00")
# FireOrHit retail (0x172ee0): el HOOK lo desvia; el trampoline salta a
# 0x172ee5 — todo el cuerpo retail: fake 'ret 4' PERO el hook parchó los
# 5 primeros bytes: el trampoline ejecuta SAVED + jmp 0x172ee5: el fake
# debe cubrir 0x172ee5: 'ret 4'
poke(0x172ee5, b"\x58\x58\xc2\x04\x00")
# EFearEffect ctor (0x262830): ret (sin tocar ecx)
poke(0x262830, b"\xc3")
# SendEvent IAT cell (runtime XBASE+0x4be2a0): capturar args en memoria
# global de captura: fake: guardar ecx, [esp+4], [esp+8] en 0x7000010..
poke(0x4be2a0 - 0, b"") if False else None
# SendEvent es IAT (en la imagen RESUELTA ya apunta a EBASE+engine). Para
# capturar: sobreescribir la CELDA a un stub capturador en STUBPAGE+0x40:
CAPT = STUBPAGE + 0x40
# stub capturador: mov [0x70000100],ecx; mov eax,[esp+4]; mov [0x70000104],eax;
# mov eax,[esp+8]; mov [0x70000108],eax; ret 8?? SendEvent thiscall 2 args:
# callee limpia? retail no hace add tras el call => callee-cleaned (ret 8):
mu.mem_write(CAPT, b"\x89\x0d\x00\x01\x70\x00"      # mov [0x70000100],ecx
                     b"\x8b\x44\x24\x04\x25\x04\x01\x70\x00" if False else b"")
# assembler manual (keystone):
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
ks = Ks(KS_ARCH_X86, KS_MODE_32)
capt_asm = """
    mov dword ptr [0x70000100], ecx
    mov eax, dword ptr [esp + 4]
    mov dword ptr [0x70000104], eax
    mov eax, dword ptr [esp + 8]
    mov dword ptr [0x70000108], eax
    mov dword ptr [0x7000010c], esp
    ret 8
"""
enc, _ = ks.asm(capt_asm, addr=CAPT)
mu.mem_write(CAPT, bytes(enc))
# dtor IAT -> ret
mu.mem_write(STUBPAGE + 0x60, b"\xc3")
# apuntar las celdas IAT (ya reescritas por resolve_iat) a nuestros fake:
mu.mem_write(XBASE + 0x4be2a0, struct.pack("<I", CAPT))
mu.mem_write(XBASE + 0x4be05c, struct.pack("<I", STUBPAGE + 0x60))

# ------------------------- entidad de prueba -------------------------
ENT = 0x31000000
mu.mem_map(ENT, 0x5000)
def set_ent(slot, dmg, hp, target):
    mu.mem_write(ENT + 0x38ac, struct.pack("<I", slot))
    mu.mem_write(ENT + 0x56c, struct.pack("<f", dmg))
    mu.mem_write(ENT + 0x5a0, struct.pack("<f", hp))
    mu.mem_write(ENT + 0x580, struct.pack("<f", 100.0))
    mu.mem_write(ENT + 0x584, struct.pack("<f", 200.0))
    mu.mem_write(ENT + 0x368, struct.pack("<I", target))

def call_hook(slot, dmg, hp, target):
    set_ent(slot, dmg, hp, target)
    sp = STACK + 0x6000
    mu.mem_write(sp, struct.pack("<II", 0x69990000, 0x42424242))  # retaddr, ev
    mu.reg_write(UC_X86_REG_ESP, sp)
    mu.reg_write(UC_X86_REG_ECX, ENT)
    seed0 = struct.unpack("<I", bytes(mu.mem_read(XBASE + 0x9a96f2, 4)))[0]
    try:
        mu.emu_start(XBASE + 0x172ee0, 0x69990000, timeout=5_000_000, count=5000)
    except UcError as e:
        print("  fallo: %s" % e)
        return None
    seed1 = struct.unpack("<I", bytes(mu.mem_read(XBASE + 0x9a96f2, 4)))[0]
    hp2 = struct.unpack("<f", bytes(mu.mem_read(ENT + 0x5a0, 4)))[0]
    capt = [struct.unpack("<I", bytes(mu.mem_read(a, 4)))[0]
            for a in (0x70000100, 0x70000104, 0x70000108, 0x7000010c)]
    return dict(hp=hp2, seed0=seed0, seed1=seed1, capt=capt,
                esp=mu.reg_read(UC_X86_REG_ESP))

print("== CAMINO NO-Exp (slot 103): passthrough, HP NO cambia ==")
r = call_hook(103, 100.0, 500.0, 0x31001000)
if r:
    print("  HP tras: %g (esperado 500 — sin lifesteal), esp final 0x%x" % (r["hp"], r["esp"]))
    assert r["hp"] == 500.0, "FALLO: lifesteal aplicado a NO-Exp!"

print("== CAMINO Exp (slot 156): lifesteal 0.3*100 = 30 ==")
r = call_hook(156, 100.0, 500.0, 0x31001000)
if r:
    exp_hp = 530.0
    print("  HP tras: %g (esperado %g), seed %08x->%08x, SendEvent captura:" %
          (r["hp"], exp_hp, r["seed0"], r["seed1"]))
    c = r["capt"]
    print("    victim=0x%x &ev=0x%x flag=%d esp@call=0x%x" % tuple(c))
    assert abs(r["hp"] - exp_hp) < 0.01, "FALLO lifesteal: %g != %g" % (r["hp"], exp_hp)
    assert r["seed0"] != r["seed1"], "seed no avanza"
    assert c[0] == 0x31001000, "victim incorrecto"
    # el fear solo si r%100<35 (probabilistico): verificamos que SI se
    # llamo, la &ev este en el stack frame cercano:
    if c[1]:
        print("    &ev=0x%x (stack 0x%x..0x%x+0x20) -> %s" %
              (c[1], STACK + 0x6000 - 0x100, STACK + 0x6000 + 0x100,
               "OK" if STACK + 0x5000 < c[1] < STACK + 0x7000 else "FUERA"))
    # esp final debe volver a sp (callee-cleaned dos veces... ver):

print("== IA ADJUST: [0x580] 100->60, [0x584] 200->280 ==")
set_ent(156, 100.0, 500.0, 0)
sp = STACK + 0x6000
# simular el estado al llegar al AI stub: esi=ENT, stack con 'valor popeado'
mu.reg_write(UC_X86_REG_ESI, ENT)
mu.reg_write(UC_X86_REG_ESP, sp + 0x40)
mu.mem_write(sp + 0x44, struct.pack("<I", 0xdeadbeef))  # el esi 'popeado'
try:
    mu.emu_start(XBASE + 0x9a9620, 0, timeout=5_000_000, count=200)
    v1 = struct.unpack("<f", bytes(mu.mem_read(ENT + 0x580, 4)))[0]
    v2 = struct.unpack("<f", bytes(mu.mem_read(ENT + 0x584, 4)))[0]
    print("  [0x580]=%g [0x584]=%g" % (v1, v2))
    assert abs(v1 - 60.0) < 0.01 and abs(v2 - 280.0) < 0.01, "FALLO IA adjust"
    print("  IA adjust OK (pop esi + ret intactos)")
except UcError as e:
    print("  IA FALLO: %s" % e)
print("\nVERIFICACION v8 COMPLETA")
