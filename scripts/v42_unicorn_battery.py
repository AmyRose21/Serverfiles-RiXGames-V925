#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v42_unicorn_battery.py — S73: emulacion x86 de CAVE_ANGEL (v42), PARAMETRICA.

Cubre lo que el gate agrega respecto a la bateria v41:
  * BOSS (slot 156 = [0x38ac] 0x9C) -> speed = [0x814] * MULT
  * RETAIL (AngelKnight1 0x67 / AngelKnight2 0x73 / Archangel 0x97 / cualquier
    otro) -> speed RETAIL = [0x814] (la multiplicacion NO aplica)
  * struck [0x7dc]==2 -> forzado 1.0 (boss y retail)
  * slow combinable ([0x814]=0.5)
  * guards/bail/args/balance/16 corridas
  * REGRESION lobo: su CAVE_A sigue en x1.25 dentro de v42.
"""
import struct
from unicorn import *
from unicorn.x86_const import *
import pefile

R = "/home/z/my-project/rakion"
BUILDS = [
    ("v42 angel x1.35", f"{R}/work/s73/entitiesmp_v42.dll", 1.35),
    ("ctrl  x1.00",     f"{R}/work/s73/entitiesmp_v42_ctrl10.dll", 1.00),
]
BASE = 0x35000000
CAVE_ANGEL_VA = 0x359BB600   # cola extendida .exp2 (bloque nuevo v42)
CAVE_WOLF_A_VA = 0x359BB400  # cave lobo (v41, intacto)
GETTER = 0x35029AF0
SCRATCH, STACK_TOP = 0x3F000000, 0x3F100000
STOP, REC_A = 0x3F002000, 0x3F003000
NPC, VTABLE = 0x3F006000, 0x3F007000

f2i = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]
i2f = lambda i: struct.unpack("<f", struct.pack("<I", i))[0]
ALL = []

for TAG, PATH, MULT in BUILDS:
    data = open(PATH, "rb").read()
    pe = pefile.PE(data=data, fast_load=True)
    assert pe.OPTIONAL_HEADER.ImageBase == BASE
    print(f"\n=== UNICORN {TAG} ===")
    stats = [0, 0]
    def check(name, ok, detail=""):
        stats[0] += 1 if ok else 0
        stats[1] += 1
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    ALL.append((TAG, stats))

    def setup():
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        for s in pe.sections:
            vsize = max(s.Misc_VirtualSize, s.SizeOfRawData)
            start = BASE + s.VirtualAddress
            uc.mem_map(start & ~0xFFF, ((start + vsize + 0xFFF) & ~0xFFF) - (start & ~0xFFF))
            uc.mem_write(start, data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])
        uc.mem_map(SCRATCH, 0x10000)
        uc.mem_map(STACK_TOP - 0x10000, 0x20000)
        uc.mem_write(GETTER, bytes.fromhex("31C0C3"))      # getter: xor eax,eax; ret
        uc.mem_write(REC_A, bytes.fromhex("C22000"))        # AddAnimation recorder: ret 0x20
        uc.mem_write(VTABLE, struct.pack("<I", 0) * 64)
        uc.mem_write(VTABLE + 0x2C, struct.pack("<I", REC_A))   # vt[11]
        uc.mem_write(STOP, bytes.fromhex("F4"))
        return uc

    captures = {}
    def hook_code(uc, addr, size, ud):
        if addr == REC_A:
            esp = uc.reg_read(UC_X86_REG_ESP)
            captures["addanim"] = struct.unpack("<8I", bytes(uc.mem_read(esp + 4, 32)))

    def top_x87(uc):
        return (uc.reg_read(UC_X86_REG_FPSW) >> 11) & 7

    def prep_npc(uc, s814, slot=0x9C, s7dc=0):
        uc.mem_write(NPC, b"\x00" * 0x900)
        uc.mem_write(NPC + 0x814, struct.pack("<f", s814))
        uc.mem_write(NPC + 0x7DC, struct.pack("<I", s7dc))
        uc.mem_write(NPC + 0x38AC, struct.pack("<I", slot))
        uc.mem_write(NPC, struct.pack("<I", VTABLE))

    def run_cave(cave_va, s814, slot, s7dc=0, animid=7, flags=8):
        uc = setup()
        uc.hook_add(UC_HOOK_CODE, hook_code)
        prep_npc(uc, s814, slot, s7dc)
        esp = STACK_TOP - 0x100
        uc.mem_write(esp, struct.pack("<III", STOP, animid, flags))
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_ECX, NPC)
        t0 = top_x87(uc)
        uc.emu_start(cave_va, STOP, count=100000)
        return uc, t0, top_x87(uc)

    # ---------------- 1. BOSS: slot 0x9C -> base*MULT ----------------
    for base in (1.0, 0.5, 0.8):
        exp = base * MULT
        captures.clear()
        uc, t0, t1 = run_cave(CAVE_ANGEL_VA, base, 0x9C)
        aa = captures.get("addanim")
        ok = (aa is not None and aa[0] == 7 and aa[1] == 8 and aa[2] == f2i(1.0)
              and aa[3] == 1 and aa[4] == 0xFFFFFFFF and aa[5] == f2i(exp)
              and aa[6] == f2i(0.05) and aa[7] == 41)
        check(f"BOSS slot 0x9C [0x814]={base} -> speed={exp}", ok, f"args={aa}")
        now = struct.unpack("<f", uc.mem_read(NPC + 0x814, 4))[0]
        check(f"BOSS [0x814]={base}: campo intacto", abs(now - base) < 1e-6)
        check(f"BOSS [0x814]={base}: x87 balanceado", t0 == t1)

    # ---------------- 2. RETAIL: otros slots -> velocidad RETAIL ----------------
    for slot, tag in ((0x67, "AngelKnight1 retail"), (0x73, "BlackAngelKnight retail"),
                      (0x97, "Archangel retail"), (0x6A, "BerserkerWolf (por si acaso)")):
        captures.clear()
        uc, t0, t1 = run_cave(CAVE_ANGEL_VA, 1.0, slot)
        aa = captures.get("addanim")
        ok = aa is not None and aa[5] == f2i(1.0)
        check(f"{tag} slot 0x{slot:02X}: speed RETAIL 1.0 (gate NO aplica)", ok, f"speed={i2f(aa[5]) if aa else None}")
        check(f"{tag} slot 0x{slot:02X}: x87 balanceado", t0 == t1)

    # retail con slow: 0.5 -> 0.5 (sin multiplicar)
    captures.clear()
    uc, t0, t1 = run_cave(CAVE_ANGEL_VA, 0.5, 0x67)
    aa = captures.get("addanim")
    check("retail + slow [0x814]=0.5 -> 0.5 (retail)",
          aa is not None and aa[5] == f2i(0.5), f"speed={i2f(aa[5]) if aa else None}")

    # ---------------- 3. struck [0x7dc]==2 -> forzado 1.0 (boss y retail) ----------------
    for slot, tag in ((0x9C, "BOSS"), (0x67, "retail")):
        captures.clear()
        uc, t0, t1 = run_cave(CAVE_ANGEL_VA, 1.0, slot, s7dc=2)
        aa = captures.get("addanim")
        check(f"struck [0x7dc]==2 {tag}: forzado 1.0",
              aa is not None and aa[5] == f2i(1.0), f"speed={i2f(aa[5]) if aa else None}")
        check(f"struck {tag}: x87 balanceado", t0 == t1)

    # ---------------- 4. guards / animID -1 -> bail sin AddAnimation ----------------
    uc = setup()
    uc.hook_add(UC_HOOK_CODE, hook_code)
    uc.mem_write(GETTER, bytes.fromhex("B801000000C3"))    # getter devuelve 1
    prep_npc(uc, 1.0, 0x9C)
    esp = STACK_TOP - 0x100
    uc.mem_write(esp, struct.pack("<III", STOP, 7, 8))
    uc.reg_write(UC_X86_REG_ESP, esp)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    captures.clear()
    uc.emu_start(CAVE_ANGEL_VA, STOP, count=100000)
    check("guard activo: bail sin AddAnimation", "addanim" not in captures)

    captures.clear()
    uc, t0, t1 = run_cave(CAVE_ANGEL_VA, 1.0, 0x9C, animid=0xFFFFFFFF)
    check("animID -1: bail sin AddAnimation", "addanim" not in captures)

    # ---------------- 5. 16 corridas seguidas (stack/x87 estables) ----------------
    uc = setup()
    uc.hook_add(UC_HOOK_CODE, hook_code)
    prep_npc(uc, 1.0, 0x9C)
    ok16 = True
    t0 = top_x87(uc)
    esp0 = None
    for _ in range(16):
        esp = STACK_TOP - 0x100
        uc.mem_write(esp, struct.pack("<III", STOP, 7, 8))
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_ECX, NPC)
        try:
            uc.emu_start(CAVE_ANGEL_VA, STOP, count=100000)
        except UcError:
            ok16 = False
            break
        esp_now = uc.reg_read(UC_X86_REG_ESP)
        if esp0 is None:
            esp0 = esp_now
        if esp_now != esp0 or top_x87(uc) != t0:
            ok16 = False
            break
    check("16 corridas seguidas OK (esp/x87 estables)", ok16)

    # ---------------- 6. REGRESION lobo: su cave sigue x1.25 en v42 ----------------
    captures.clear()
    uc, t0, t1 = run_cave(CAVE_WOLF_A_VA, 1.0, 0x6A)   # wolf slot, sin gate en su cave
    aa = captures.get("addanim")
    check("REGRESION lobo CAVE_A: [0x814]=1.0 -> speed 1.25 intacto",
          aa is not None and aa[5] == f2i(1.25), f"speed={i2f(aa[5]) if aa else None}")

    print(f"=== {TAG}: {stats[0]}/{stats[1]} PASS ===")
    assert stats[0] == stats[1]

print("\nUNICORN: TODOS LOS BUILDS PASS")
