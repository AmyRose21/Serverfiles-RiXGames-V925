#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v43_unicorn_battery.py — S74: bateria de emulacion (unicorn) del CAVE_TIMER.

Emula la entrada EXACTA de SetTimerAfter desde los 2 handlers de ataque:
ecx = npc (this), [esp] = dir de retorno, [esp+4] = duracion (float).
El IAT 0x354be278 apunta a un centinela (fnstsw ax + hlt) para inspeccionar
que recibe SetTimerAfter y el estado x87/registros al llegar.
"""
import struct, hashlib
import pefile, unicorn

R = "/home/z/my-project/rakion"
V43 = f"{R}/work/s74/entitiesmp_v43.dll"
CTRL = f"{R}/work/s74/entitiesmp_v43_ctrl10.dll"
IMG = 0x35000000
CAVE = 0x359BB800
MULT_VA = 0x359BB668
IAT = 0x354BE278
SENT = 0x60000000              # centinela: fnstsw ax ; hlt
STACK = 0x00200000
NPC = 0x50000000
GATE_OFF = 0x38AC

def va2off_pe(pe, va):
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

def run_case(data, slot, dur, mult=None):
    """Emula CAVE_TIMER como si viniera del handler (via E8 del site).
    Ruta: cave -> jmp rel32 thunk 0x353FD4FA (jmp [IAT]) -> [IAT] -> centinela
    (fnstsw ax + hlt). Devuelve (arg_final, ecx_ok, esp_ok, ret_ok, regs_ok,
    top, excs)."""
    pe = pefile.PE(data=data, fast_load=True)
    uc = unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_32)
    # mapa: caves + IAT + thunk + centinela + stack + npc
    uc.mem_map(0x359BB000, 0x1000)               # caves (lobo+angel+timer) + MULT
    uc.mem_map(0x354BE000, 0x1000)               # pagina IAT
    uc.mem_map(0x353FD000, 0x1000)               # pagina del import thunk
    uc.mem_map(SENT & ~0xFFF, 0x1000)            # centinela
    uc.mem_map((STACK & ~0xFFF) - 0x1000, 0x2000)   # stack (pagina extra abajo p/ call $+5)
    uc.mem_map(NPC & ~0xFFF, 0x5000)             # npc (cubre +0x38AC)
    # cargar bytes reales del DLL (caves completos + MULT)
    for va_start, va_end in ((0x359BB400, 0x359BC000),):
        off = va2off_pe(pe, va_start)
        uc.mem_write(va_start, data[off:off + (va_end - va_start)])
    # cargar el thunk REAL de .text (jmp [IAT SetTimerAfter])
    thunk_off = va2off_pe(pe, 0x353FD4FA)
    uc.mem_write(0x353FD4FA, data[thunk_off:thunk_off + 6])
    assert data[thunk_off:thunk_off + 6] == bytes([0xFF, 0x25]) + struct.pack("<I", IAT), \
        "thunk 0x353FD4FA no es jmp [IAT]"
    # IAT de SetTimerAfter -> centinela
    uc.mem_write(IAT, struct.pack("<I", SENT))
    # centinela: DF E0 (fnstsw ax) ; F4 (hlt)
    uc.mem_write(SENT, bytes([0xDF, 0xE0, 0xF4]))
    # opcional: retune del MULT en memoria emulada
    if mult is not None:
        uc.mem_write(MULT_VA, struct.pack("<f", mult))
    # npc
    uc.mem_write(NPC + GATE_OFF, struct.pack("<I", slot))
    # stack: [esp]=ret, [esp+4]=dur
    esp = STACK
    uc.mem_write(esp, struct.pack("<I", 0xDEADBEEF))
    uc.mem_write(esp + 4, struct.pack("<f", dur))
    uc.reg_write(unicorn.x86_const.UC_X86_REG_ESP, esp)
    uc.reg_write(unicorn.x86_const.UC_X86_REG_ECX, NPC)
    for r, v in (("ESI", 0x11111111), ("EDI", 0x22222222), ("EBX", 0x33333333),
                 ("EDX", 0x44444444), ("EAX", 0x55555555), ("EBP", 0x66666666)):
        uc.reg_write(getattr(unicorn.x86_const, f"UC_X86_REG_{r}"), v)
    # TOP inicial (x87 vacio)
    uc.emu_start(SENT, SENT + 2)                 # fnstsw ax
    fsw0 = uc.reg_read(unicorn.x86_const.UC_X86_REG_EAX)
    top0 = (fsw0 >> 11) & 7
    # restaurar EAX al sentinel y correr el cave
    uc.reg_write(unicorn.x86_const.UC_X86_REG_EAX, 0x55555555)
    try:
        uc.emu_start(CAVE, SENT + 2)             # corre cave -> jmp [IAT] -> fnstsw; para en hlt
    except unicorn.UcError as e:
        return None, None, None, None, None, None, f"EXC {e}"
    arg = struct.unpack("<f", uc.mem_read(esp + 4, 4))[0]
    ecx = uc.reg_read(unicorn.x86_const.UC_X86_REG_ECX)
    esp_f = uc.reg_read(unicorn.x86_const.UC_X86_REG_ESP)
    ret = struct.unpack("<I", uc.mem_read(esp, 4))[0]
    # EAX se consume a proposito (truco EIP); no se verifica
    regs = {r: uc.reg_read(getattr(unicorn.x86_const, f"UC_X86_REG_{r}"))
            for r in ("ESI", "EDI", "EBX", "EDX", "EBP")}
    fsw1 = uc.reg_read(unicorn.x86_const.UC_X86_REG_EAX)  # tras fnstsw (AX en EAX)
    top1 = (fsw1 >> 11) & 7
    excs = fsw1 & 0x3F
    pc = uc.reg_read(unicorn.x86_const.UC_X86_REG_EIP)
    ok_all = (ecx == NPC and esp_f == esp and ret == 0xDEADBEEF and top1 == top0
              and excs == 0 and pc == SENT + 3)
    return arg, (ecx == NPC), (esp_f == esp), (ret == 0xDEADBEEF), \
           (regs["ESI"] == 0x11111111 and regs["EDI"] == 0x22222222 and
            regs["EBX"] == 0x33333333 and regs["EDX"] == 0x44444444 and
            regs["EBP"] == 0x66666666), (top0, top1), (excs, pc)

PASS = 0
def ok(cond, msg):
    global PASS
    assert cond, "FALLO: " + msg
    PASS += 1

v43 = open(V43, "rb").read()
ctrl = open(CTRL, "rb").read()

CASES_V43 = [
    # (slot, dur, mult_override, esperado)
    (0x9C, 2.0, None, 2.0 / 1.35, "BOSS dur=2.0 -> 2.0/1.35"),
    (0x9C, 1.5, None, 1.5 / 1.35, "BOSS dur=1.5 -> 1.5/1.35"),
    (0x9C, 0.7, None, 0.7 / 1.35, "BOSS dur=0.7 -> 0.7/1.35"),
    (0x67, 2.0, None, 2.0, "AngelKnight1 retail (103) sin cambio"),
    (0x73, 2.0, None, 2.0, "BlackAngelKnight retail (115) sin cambio"),
    (0x97, 2.0, None, 2.0, "Archangel retail (151) sin cambio"),
    (0x00, 3.3, None, 3.3, "slot arbitrario 0 sin cambio"),
    (0x9C, 2.0, 1.25, 2.0 / 1.25, "BOSS MULT retuneado 1.25 -> 1.6"),
    (0x9C, 1.5, 1.50, 1.0, "BOSS MULT retuneado 1.50 -> 1.0"),
    (0x9C, 2.0, 1.00, 2.0, "BOSS MULT=1.0 -> retail exacto"),
]
print("===== v43 =====")
for slot, dur, mo, want, desc in CASES_V43:
    arg, ecx_ok, esp_ok, ret_ok, regs_ok, tops, excs_pc = run_case(v43, slot, dur, mo)
    ok(arg is not None, f"{desc}: sin excepcion")
    ok(abs(arg - want) < 1e-5, f"{desc}: arg={arg:.7f} == {want:.7f}")
    ok(ecx_ok, f"{desc}: ecx (this) preservado")
    ok(esp_ok and ret_ok, f"{desc}: esp y dir. de retorno intactos")
    ok(regs_ok, f"{desc}: esi/edi/ebx/edx/ebp preservados")
    ok(tops[0] == tops[1], f"{desc}: pila x87 balanceada (top {tops[0]}=={tops[1]})")
    ok(excs_pc[0] == 0 and excs_pc[1] == SENT + 2, f"{desc}: sin excepciones FPU, llego al IAT (eip SENT+2)")
    print(f"  [PASS x7] {desc}: arg={arg:.6f}")

print("\n===== ctrl10 (MULT=1.0) =====")
for slot, dur, mo, want, desc in [
    (0x9C, 2.0, None, 2.0, "BOSS MULT=1.0 -> timer retail"),
    (0x9C, 1.337, None, 1.337, "BOSS MULT=1.0, dur=1.337 -> igual"),
    (0x67, 2.0, None, 2.0, "retail 103 sin cambio"),
]:
    arg, ecx_ok, esp_ok, ret_ok, regs_ok, tops, excs_pc = run_case(ctrl, slot, dur, mo)
    ok(arg is not None, f"{desc}: sin excepcion")
    ok(abs(arg - want) < 1e-5, f"{desc}: arg={arg:.7f} == {want:.7f}")
    ok(ecx_ok and esp_ok and ret_ok and regs_ok, f"{desc}: registros/stack intactos")
    ok(tops[0] == tops[1] and excs_pc[0] == 0 and excs_pc[1] == SENT + 2,
       f"{desc}: x87 balanceada, sin excepciones FPU")
    print(f"  [PASS x7] {desc}: arg={arg:.6f}")

# determinismo: 16 corridas seguidas del caso base
last = None
for i in range(16):
    arg, *_ = run_case(v43, 0x9C, 2.0)
    last = arg
ok(last is not None and abs(last - 2.0 / 1.35) < 1e-5, f"determinismo 16 corridas: {last:.7f}")
print(f"  [PASS] 16 corridas estables (ultima {last:.6f})")

print(f"\n===== BATERIA EMULACION COMPLETA: {PASS} PASS, 0 FALLOS =====")
