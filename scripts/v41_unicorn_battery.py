#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v41_unicorn_battery.py — S72: emulacion x86 de CAVE_A y CAVE_D, PARAMETRICA.

Corre sobre v41 (x1.25) y el control (x1.0) con los valores esperados derivados
del multiplicador (no hardcodeados de la evidencia previa).
"""
import struct, sys
from unicorn import *
from unicorn.x86_const import *
import pefile

R = "/home/z/my-project/rakion"
BUILDS = [
    ("v41 x1.25", f"{R}/work/s72/entitiesmp_v41.dll", 1.25),
    ("ctrl x1.00", f"{R}/work/s72/entitiesmp_v41_ctrl10.dll", 1.00),
]
BASE = 0x35000000
CAVE_A_VA = 0x359BB400   # cola extendida de .exp2 (fuera del pool de nodos)
CAVE_D_VA = 0x359BB490
GETTER   = 0x35029AF0
FN_C     = 0x3516AB20
IAT_CTOR = 0x354BE308
IAT_DTOR = 0x354BE248
SCRATCH, STACK_TOP = 0x3F000000, 0x3F100000
STOP, REC_A = 0x3F002000, 0x3F003000
MOCK_CTOR, MOCK_DTOR = 0x3F004000, 0x3F005000
NPC, VTABLE, FAKE_STR = 0x3F006000, 0x3F007000, 0x3F008000

f2i = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]
ALL = []

for TAG, PATH, MULT in BUILDS:
    data = open(PATH, "rb").read()
    pe = pefile.PE(data=data, fast_load=True)
    assert pe.OPTIONAL_HEADER.ImageBase == BASE
    print(f"\n=== UNICORN {TAG} ===")
    results = []
    def check(name, ok, detail=""):
        results.append(ok)
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    ALL.append((TAG, results))

    def setup():
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        for s in pe.sections:
            vsize = max(s.Misc_VirtualSize, s.SizeOfRawData)
            start = BASE + s.VirtualAddress
            uc.mem_map(start & ~0xFFF, ((start + vsize + 0xFFF) & ~0xFFF) - (start & ~0xFFF))
            uc.mem_write(start, data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])
        uc.mem_map(SCRATCH, 0x10000)
        uc.mem_map(STACK_TOP - 0x10000, 0x20000)
        uc.mem_write(GETTER, bytes.fromhex("31C0C3"))
        uc.mem_write(FN_C, bytes.fromhex("C21400"))
        uc.mem_write(MOCK_CTOR, bytes.fromhex("C70144332211C7410488776655C20400"))
        uc.mem_write(MOCK_DTOR, bytes.fromhex("C3"))
        uc.mem_write(REC_A, bytes.fromhex("C22000"))
        uc.mem_write(IAT_CTOR, struct.pack("<I", MOCK_CTOR))
        uc.mem_write(IAT_DTOR, struct.pack("<I", MOCK_DTOR))
        uc.mem_write(STOP, bytes.fromhex("F4"))
        return uc

    captures = {}
    def hook_code(uc, addr, size, ud):
        if addr == REC_A:
            esp = uc.reg_read(UC_X86_REG_ESP)
            captures["addanim"] = struct.unpack("<8I", bytes(uc.mem_read(esp + 4, 32)))
        elif addr == FN_C:
            esp = uc.reg_read(UC_X86_REG_ESP)
            captures["fnC"] = struct.unpack("<5I", bytes(uc.mem_read(esp + 4, 20)))
        elif addr == MOCK_CTOR:
            captures["ctor_slot"] = uc.reg_read(UC_X86_REG_ECX)
        elif addr == MOCK_DTOR:
            captures["dtor_arg"] = uc.reg_read(UC_X86_REG_ECX)

    def top_x87(uc):
        return (uc.reg_read(UC_X86_REG_FPSW) >> 11) & 7

    def prep_npc(uc, s814, s7dc=0):
        uc.mem_write(NPC, b"\x00" * 0x900)
        uc.mem_write(NPC + 0x814, struct.pack("<f", s814))
        uc.mem_write(NPC + 0x7dc, struct.pack("<I", s7dc))
        uc.mem_write(VTABLE, struct.pack("<I", 0) * 64)
        uc.mem_write(VTABLE + 0x2c, struct.pack("<I", REC_A))
        uc.mem_write(NPC, struct.pack("<I", VTABLE))

    # ---------------- CAVE_A ----------------
    def run_a(npc814, npc7dc=0):
        uc = setup()
        uc.hook_add(UC_HOOK_CODE, hook_code)
        prep_npc(uc, npc814, npc7dc)
        esp = STACK_TOP - 0x100
        uc.mem_write(esp, struct.pack("<III", STOP, 7, 8))
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_ECX, NPC)
        t0 = top_x87(uc)
        uc.emu_start(CAVE_A_VA, STOP, count=100000)
        return uc, t0, top_x87(uc)

    for base in (1.0, 0.5, 0.8):
        exp = base * MULT
        captures.clear()
        uc, t0, t1 = run_a(base)
        aa = captures.get("addanim")
        ok = aa is not None and aa[5] == f2i(exp) and aa[0] == 7 and aa[1] == 8 \
             and aa[2] == f2i(1.0) and aa[3] == 1 and aa[4] == 0xFFFFFFFF \
             and aa[6] == f2i(0.05) and aa[7] == 41
        check(f"CAVE_A [0x814]={base} -> speed={exp}", ok, f"args={aa}")
        now = struct.unpack("<f", uc.mem_read(NPC + 0x814, 4))[0]
        check(f"CAVE_A [0x814]={base}: campo intacto", abs(now - base) < 1e-6)
        check(f"CAVE_A [0x814]={base}: x87 balanceado", t0 == t1)

    captures.clear()
    uc, t0, t1 = run_a(1.0, npc7dc=2)
    aa = captures.get("addanim")
    check("CAVE_A struck [0x7dc]==2: forzado 1.0 retail",
          aa is not None and aa[5] == f2i(1.0))
    check("CAVE_A struck: x87 balanceado", t0 == t1)

    uc = setup()
    uc.hook_add(UC_HOOK_CODE, hook_code)
    uc.mem_write(GETTER, bytes.fromhex("B801000000C3"))
    prep_npc(uc, 1.0)
    esp = STACK_TOP - 0x100
    uc.mem_write(esp, struct.pack("<III", STOP, 7, 8))
    uc.reg_write(UC_X86_REG_ESP, esp)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    captures.clear()
    uc.emu_start(CAVE_A_VA, STOP, count=100000)
    check("CAVE_A guard activo: bail sin AddAnimation", "addanim" not in captures)

    uc = setup()
    uc.hook_add(UC_HOOK_CODE, hook_code)
    prep_npc(uc, 1.0)
    ok16, t0 = True, None
    t0 = top_x87(uc)
    for _ in range(16):
        esp = STACK_TOP - 0x100
        uc.mem_write(esp, struct.pack("<III", STOP, 7, 8))
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_ECX, NPC)
        try:
            uc.emu_start(CAVE_A_VA, STOP, count=100000)
        except UcError:
            ok16 = False
            break
        if top_x87(uc) != t0:
            ok16 = False
            break
    check("CAVE_A 16 corridas seguidas OK", ok16)

    # ---------------- CAVE_D ----------------
    def run_d(npc814, M=0.7):
        uc = setup()
        uc.hook_add(UC_HOOK_CODE, hook_code)
        prep_npc(uc, npc814)
        uc.mem_write(FAKE_STR, struct.pack("<II", 0xAABBCCDD, 0xEEFF0011))
        esp = STACK_TOP - 0x100
        uc.mem_write(esp, struct.pack("<IIIf", STOP, 0xAABBCCDD, 0xEEFF0011, M))
        last_esp = esp
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_ECX, NPC)
        t0 = top_x87(uc)
        uc.emu_start(CAVE_D_VA, STOP, count=100000)
        return uc, t0, top_x87(uc), last_esp

    for base in (1.0, 0.5):
        exp = base * MULT
        captures.clear()
        uc, t0, t1, lesp = run_d(base)
        c = captures.get("fnC")
        ok = c is not None and c[0] == 0x11223344 and c[1] == 0x55667788 \
             and c[2] == f2i(1.0) and c[3] == f2i(0.7) and c[4] == f2i(exp)
        check(f"CAVE_D [0x814]={base} -> C(..., speed={exp})", ok, f"C={c}")
        now = struct.unpack("<f", uc.mem_read(NPC + 0x814, 4))[0]
        check(f"CAVE_D [0x814]={base}: campo intacto", abs(now - base) < 1e-6)
        check(f"CAVE_D [0x814]={base}: x87 balanceado", t0 == t1)
        if "dtor_arg" in captures:
            check(f"CAVE_D [0x814]={base}: dtor sobre &arg1 del caller",
                  captures["dtor_arg"] == lesp + 4,
                  f"0x{captures['dtor_arg']:x} vs 0x{lesp+4:x}")

    n = sum(results)
    print(f"=== {TAG}: {n}/{len(results)} PASS ===")
    assert n == len(results)

print("\nUNICORN: TODOS LOS BUILDS PASS")
