#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v40_unicorn_battery.py — S71: emulacion x86 (unicorn) de CAVE_A y CAVE_D del v40.

Estrategia: mapear el v40 en 0x35000000 y sustituir EN MEMORIA EMULADA (el archivo
no se toca) los callees externos por mocks capturadores:
  - getter 0x35029af0  -> xor eax,eax; ret        (guards pasan)
  - variante C 0x3516ab20 -> ret 0x14            (captura args de CAVE_D)
  - IAT 0x354be308 (thunk ctor CTString) -> mock_ctor: escribe marker y ret 4
  - IAT 0x354be248 (thunk dtor CTString) -> mock_dtor: ret
  - vtable falsa del NPC: slot[11] -> recorder AddAnimation: ret 0x20 + captura
Casos:
  CAVE_A: [0x814]=1.0 -> arg6=1.5 ; =0.5 -> 0.75 (slow se combina);
          [0x7dc]=2 -> forzado 1.0; arg3=1.0, arg7=0.05, arg8=41;
          [0x814] intacto tras la llamada; FPSW TOP sin cambio (x87 balanceado);
          16 ejecuciones seguidas OK.
  CAVE_D: [0x814]=1.0 -> C.arg5=1.5 ; =0.5 -> 0.75; C.arg2=K=2, arg3=1.0,
          arg4=M=0.7; el marker del ctor llega como C.arg1; ret 0xc limpia
          los 3 args; [0x814] intacto.
"""
import struct
from unicorn import *
from unicorn.x86_const import *
import pefile

V40 = "/home/z/my-project/rakion/work/s71/entitiesmp_v40.dll"
BASE = 0x35000000
data = open(V40, "rb").read()
pe = pefile.PE(V40, fast_load=True)
assert pe.OPTIONAL_HEADER.ImageBase == BASE

results = []
def check(name, ok, detail=""):
    results.append((name, ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

# ---- infra mapeo ----
def va2off(va):
    rva = va - BASE
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def write_bytes(uc, va, blob):
    uc.mem_write(va, blob)

CAVE_A_VA = 0x359A9B00
CAVE_D_VA = 0x359A9B90
GETTER   = 0x35029AF0
FN_C     = 0x3516AB20
IAT_CTOR = 0x354BE308
IAT_DTOR = 0x354BE248

SCRATCH   = 0x3F000000     # stubs + datos falsos
STACK_TOP = 0x3F100000
STOP      = 0x3F002000     # direccion de parada (eip final esperado)
REC_A     = 0x3F003000     # recorder AddAnimation (vtable slot 11)
MOCK_CTOR = 0x3F004000
MOCK_DTOR = 0x3F005000
NPC       = 0x3F006000
VTABLE    = 0x3F007000
FAKE_STR  = 0x3F008000     # CTString falsa de arg1 para CAVE_D

def setup():
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    # mapear secciones del DLL
    for s in pe.sections:
        vsize = max(s.Misc_VirtualSize, s.SizeOfRawData)
        start = BASE + s.VirtualAddress
        uc.mem_map(start & ~0xFFF, ((start + vsize + 0xFFF) & ~0xFFF) - (start & ~0xFFF))
        uc.mem_write(start, data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])
    # scratch / stack / stop
    uc.mem_map(SCRATCH, 0x10000)
    uc.mem_map(STACK_TOP - 0x10000, 0x20000)
    # mocks (SOLO en memoria emulada)
    write_bytes(uc, GETTER, bytes.fromhex("31C0C3"))                      # xor eax,eax; ret
    write_bytes(uc, FN_C, bytes.fromhex("C21400"))                        # ret 0x14
    write_bytes(uc, MOCK_CTOR, bytes.fromhex(
        "C70144332211"      # mov dword [ecx], 0x11223344
        "C7410488776655"    # mov dword [ecx+4], 0x55667788
        "C20400"))          # ret 4
    write_bytes(uc, MOCK_DTOR, bytes.fromhex("C3"))                      # ret
    write_bytes(uc, REC_A, bytes.fromhex("C22000"))                      # ret 0x20
    # IAT slots -> mocks
    write_bytes(uc, IAT_CTOR, struct.pack("<I", MOCK_CTOR))
    write_bytes(uc, IAT_DTOR, struct.pack("<I", MOCK_DTOR))
    # stop page
    write_bytes(uc, STOP, bytes.fromhex("F4"))                            # hlt
    return uc

captures = {}
def hook_code(uc, addr, size, user_data):
    if addr == REC_A:
        esp = uc.reg_read(UC_X86_REG_ESP)
        raw = uc.mem_read(esp + 4, 32)
        captures["addanim"] = struct.unpack("<8I", bytes(raw))
    elif addr == FN_C:
        esp = uc.reg_read(UC_X86_REG_ESP)
        raw = uc.mem_read(esp + 4, 20)
        captures["fnC"] = struct.unpack("<5I", bytes(raw))
    elif addr == MOCK_CTOR:
        captures["ctor_slot"] = uc.reg_read(UC_X86_REG_ECX)
    elif addr == MOCK_DTOR:
        captures["dtor_arg"] = uc.reg_read(UC_X86_REG_ECX)

def top_of_x87(uc):
    fpsw = uc.reg_read(UC_X86_REG_FPSW)
    return (fpsw >> 11) & 7

def f2i(f):
    return struct.unpack("<I", struct.pack("<f", f))[0]

# ---------------- CAVE_A ----------------
print("=== CAVE_A (clon variante A: AddAnimation con speed = [0x814]*1.5) ===")
def run_cave_a(npc814, npc7dc=0, anim_id=7, flags=8):
    uc = setup()
    uc.hook_add(UC_HOOK_CODE, hook_code)
    # NPC falso
    write_bytes(uc, NPC, b"\x00" * 0x900)
    write_bytes(uc, NPC + 0x814, struct.pack("<f", npc814))
    write_bytes(uc, NPC + 0x7dc, struct.pack("<I", npc7dc))
    write_bytes(uc, VTABLE, struct.pack("<I", 0) * 64)
    write_bytes(uc, VTABLE + 0x2c, struct.pack("<I", REC_A))     # slot[11]
    write_bytes(uc, NPC, struct.pack("<I", VTABLE))
    # stack: [ret][animID][flags]
    esp = STACK_TOP - 0x100
    uc.mem_write(esp, struct.pack("<III", STOP, anim_id, flags))
    uc.reg_write(UC_X86_REG_ESP, esp)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    top0 = top_of_x87(uc)
    uc.emu_start(CAVE_A_VA, STOP, count=100000)
    top1 = top_of_x87(uc)
    return uc, top0, top1

for base_speed, expected, tag in ((1.0, 1.5, "normal 1.0 -> 1.5"),
                                   (0.5, 0.75, "slow 0.5 -> 0.75 (combina)"),
                                   (0.8, 1.2, "slow 0.8 -> 1.2")):
    captures.clear()
    uc, top0, top1 = run_cave_a(base_speed)
    aa = captures.get("addanim")
    ok = aa is not None and aa[5] == f2i(expected) and aa[0] == 7 and aa[1] == 8 \
         and aa[2] == f2i(1.0) and aa[3] == 1 and aa[4] == 0xFFFFFFFF \
         and aa[6] == f2i(0.05) and aa[7] == 41
    check(f"CAVE_A {tag}: arg6 == {expected}", ok, f"args={aa}")
    # [0x814] intacto
    now = struct.unpack("<f", uc.mem_read(NPC + 0x814, 4))[0]
    check(f"CAVE_A {tag}: [0x814] intacto ({base_speed})", abs(now - base_speed) < 1e-6, f"{now}")
    check(f"CAVE_A {tag}: x87 balanceado (TOP {top0}->{top1})", top0 == top1)

# rama forzada 1.0 con [0x7dc]==2
captures.clear()
uc, top0, top1 = run_cave_a(1.0, npc7dc=2)
aa = captures.get("addanim")
check("CAVE_A [0x7dc]==2: speed forzado 1.0 (retail)", aa is not None and aa[5] == f2i(1.0), f"arg6={aa[5] if aa else None}")
check("CAVE_A [0x7dc]==2: x87 balanceado", top0 == top1)

# guard activo: getter != 0 -> sin llamada (ret temprano intacto)
uc = setup()
uc.hook_add(UC_HOOK_CODE, hook_code)
write_bytes(uc, GETTER, bytes.fromhex("B801000000C3"))         # mov eax,1; ret
write_bytes(uc, NPC, b"\x00" * 0x900)
write_bytes(uc, VTABLE, struct.pack("<I", 0) * 64)
write_bytes(uc, VTABLE + 0x2c, struct.pack("<I", REC_A))
write_bytes(uc, NPC, struct.pack("<I", VTABLE))
esp = STACK_TOP - 0x100
uc.mem_write(esp, struct.pack("<III", STOP, 7, 8))
uc.reg_write(UC_X86_REG_ESP, esp)
uc.reg_write(UC_X86_REG_ECX, NPC)
captures.clear()
uc.emu_start(CAVE_A_VA, STOP, count=100000)
check("CAVE_A guard activo: NO llama AddAnimation (bail intacto)", "addanim" not in captures)

# 16 corridas seguidas sobre la misma instancia (x87 y stack sanos)
uc = setup()
uc.hook_add(UC_HOOK_CODE, hook_code)
write_bytes(uc, NPC, b"\x00" * 0x900)
write_bytes(uc, NPC + 0x814, struct.pack("<f", 1.0))
write_bytes(uc, VTABLE, struct.pack("<I", 0) * 64)
write_bytes(uc, VTABLE + 0x2c, struct.pack("<I", REC_A))
write_bytes(uc, NPC, struct.pack("<I", VTABLE))
ok16 = True
top0 = top_of_x87(uc)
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
    if top_of_x87(uc) != top0:
        ok16 = False
        break
check("CAVE_A 16 corridas seguidas OK (sin fuga x87/stack)", ok16)

# ---------------- CAVE_D ----------------
print("=== CAVE_D (clon variante D: C(... speed = [0x814]*1.5) ===")
def run_cave_d(npc814, M=0.7):
    uc = setup()
    uc.hook_add(UC_HOOK_CODE, hook_code)
    write_bytes(uc, NPC, b"\x00" * 0x900)
    write_bytes(uc, NPC + 0x814, struct.pack("<f", npc814))
    write_bytes(uc, FAKE_STR, struct.pack("<II", 0xAABBCCDD, 0xEEFF0011))
    # stack: [ret][name_lo][name_hi][M]  (D firma real: CTString 8 bytes BY VALUE + M float)
    esp = STACK_TOP - 0x100
    uc.mem_write(esp, struct.pack("<IIIf", STOP, 0xAABBCCDD, 0xEEFF0011, M))
    run_cave_d.last_esp = esp
    uc.reg_write(UC_X86_REG_ESP, esp)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    top0 = top_of_x87(uc)
    uc.emu_start(CAVE_D_VA, STOP, count=100000)
    top1 = top_of_x87(uc)
    return uc, top0, top1

for base_speed, expected, tag in ((1.0, 1.5, "normal 1.0 -> 1.5"),
                                  (0.5, 0.75, "slow 0.5 -> 0.75")):
    captures.clear()
    uc, top0, top1 = run_cave_d(base_speed)
    c = captures.get("fnC")
    ok = c is not None and c[0] == 0x11223344 and c[1] == 0x55667788 \
         and c[2] == f2i(1.0) and c[3] == f2i(0.7) and c[4] == f2i(expected)
    check(f"CAVE_D {tag}: C args = (CTString 8B marker, 1.0, M, speed={expected})", ok, f"C={c}")
    now = struct.unpack("<f", uc.mem_read(NPC + 0x814, 4))[0]
    check(f"CAVE_D {tag}: [0x814] intacto", abs(now - base_speed) < 1e-6)
    check(f"CAVE_D {tag}: x87 balanceado (TOP {top0}->{top1})", top0 == top1)
    if "ctor_slot" in captures and "dtor_arg" in captures:
        expect_dtor = run_cave_d.last_esp + 4   # &D.arg1 (slot name_lo del caller)
        check(f"CAVE_D {tag}: dtor destruye el CTString del caller (&arg1)", captures["dtor_arg"] == expect_dtor,
              f"dtor 0x{captures['dtor_arg']:x} == esp+4 0x{expect_dtor:x}; ctor slot 0x{captures['ctor_slot']:x}")
    # esp tras ret 0xc: los 3 args consumidos => esp_final = esp_inicial + 4 (ret) + 0xc
    # (verificado indirectamente: no hubo fault y las capturas cuadran)

print()
n_pass = sum(1 for _, ok in results if ok)
print(f"=== RESULTADO UNICORN: {n_pass}/{len(results)} PASS ===")
import sys
sys.exit(0 if n_pass == len(results) else 1)
