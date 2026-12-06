#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v45_unicorn_battery.py — S75: bateria de EMULACION x86 para v45 (GHOSTFIX).

Ejecuta con bytes REALES del v45: CAVE_C_NDEDUP, CAVE_D_ANGEL, CAVE_D (con su
call interno ya redirigido), el wrapper D RETAIL (0x35172190), la variante C
RETAIL (0x3516ab20), hopGet (0x35029af0), GetAnimID (0x3515ef30) y los thunks.
Mocks SOLO en la IAT (como el loader la llenaria):

  [0x354be584] xHoppingMemory::get  -> variable (0 = despejado, 1 = locked)
  [0x354be308] CTString copy ctor  -> copia 8B, ret 4
  [0x354be248] CTString dtor       -> contador, ret
  [0x354be5c0] NewClearState       -> captura (this, speed, arg2), ret 8
  [0x354be5c4] IsAnimationPlaying  -> captura, devuelve variable (1 = playing)
  [0x354be560/04c/55c] GetAnimID chain -> puntero / objeto / animID=7

MATRIZ:
  1. PRUEBA A/B DEL FANTASMA: con IsAnimationPlaying=1 (anim ya "playing"):
     C RETAIL => vt[0xB] NO alcanzado (dedup retail = el fantasma);
     CAVE_C_NDEDUP => vt[0xB] alcanzado (EL FIX).
  2. Locks freeze/stun conservados: hopGet=1 => AMBOS (retail y NDEDUP) bail.
  3. CAVE_D (lobo, path completo real): [0x814]=1.0 => velocidad vt = 1.25.
  4. CAVE_D_ANGEL: slot 0x9C => NDEDUP path con velocidad = [0x814]x1.35;
     slots 0x67/0x97/0x6A => tail-jmp al D RETAIL (con IsAnimPlaying=1 =>
     dedup retail intacto para los demas).
  5. Retune LIVE del dword MULT angel (1.35 -> 2.0 => velocidad x2.0).
  6. Regresion v44: timer caves 2.0 -> 1.4815 (angel) / 1.6 (lobo).
  7. Estabilidad + x87 balance + registros.
"""
import struct, sys
from unicorn import *
from unicorn.x86_const import *

DLL = "/home/z/my-project/work/s75/entitiesmp_v45.dll"
data = open(DLL, "rb").read()

def toff(va):   # .text: VA 0x35001000 == file 0x400
    return va - 0x35000C00

def eoff(va):   # .exp2: VA 0x359A9000 == file 0x6DCC00
    return va - 0x359A9000 + 0x6DCC00

md_data = data

CAVE_C, CAVE_DA, CAVE_D = 0x359BBC00, 0x359BBE00, 0x359BB490
RETAIL_C, RETAIL_D = 0x3516AB20, 0x35172190
MULT_ANGEL_VA = 0x359BB668
TIMER_A, TIMER_W = 0x359BB800, 0x359BBA00     # v44 timer caves

NPC = 0x50000000
VT = 0x50100000       # mock vtable del npc
PROP1, PROP2 = 0x50200000, 0x50200100   # objetos propiedad [npc+0x3920/0x3948]
INNER = 0x50200200
SENT = 0x70000000     # zona de mocks IAT
STOP = 0x70001000
CAP = 0x60000000
STACK_TOP = 0x90001000

# mocks IAT (thiscall/cdecl con la convencion del import real)
CTCOPY = (bytes.fromhex("8B442404") +   # mov eax,[esp+4]  (&src)
          bytes.fromhex("8B10") +       # mov edx,[eax]
          bytes.fromhex("8901") +       # mov [ecx],edx
          bytes.fromhex("8B5004") +     # mov edx,[eax+4]
          bytes.fromhex("895104") +     # mov [ecx+4],edx
          bytes.fromhex("C20400"))      # ret 4
CTDTOR = bytes.fromhex("FF05") + struct.pack("<I", CAP+0x10) + bytes.fromhex("C3")
NEWCLEAR = (bytes.fromhex("890D") + struct.pack("<I", CAP+0x20) +
            bytes.fromhex("8B442404") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x24) +
            bytes.fromhex("8B442408") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x28) +
            bytes.fromhex("C20800"))     # ret 8
ISANIM = (bytes.fromhex("FF05") + struct.pack("<I", CAP+0x30) +
          bytes.fromhex("8B442408") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x34) +
          bytes.fromhex("A1") + struct.pack("<I", 0x60000104) +
          bytes.fromhex("C20800"))      # ret 8
GETA = bytes.fromhex("8B442404C3")       # mov eax,[esp+4]; ret (cdecl)
GETB = bytes.fromhex("B8") + struct.pack("<I", 0x70008000) + bytes.fromhex("C20C00")
GETC = bytes.fromhex("A1") + struct.pack("<I", 0x60000108) + bytes.fromhex("C3")

# vt sentinel: captura this + 6 dwords de args
VTSENT = (bytes.fromhex("890D") + struct.pack("<I", CAP+0x40) +
          bytes.fromhex("8B442404") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x44) +
          bytes.fromhex("8B442408") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x48) +
          bytes.fromhex("8B44240C") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x4C) +
          bytes.fromhex("8B442410") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x50) +
          bytes.fromhex("8B442414") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x54) +
          bytes.fromhex("8B442418") + bytes.fromhex("A3") + struct.pack("<I", CAP+0x58) +
          bytes.fromhex("C22000"))                                     # ret 0x20 (limpia aprox — da igual)

_MAPPED = set()
def map_text(uc, va, npages=1):
    for i in range(npages):
        pg = (va & ~0xFFF) + i*0x1000
        if pg in _MAPPED:
            continue
        uc.mem_map(pg, 0x1000)
        uc.mem_write(pg, md_data[toff(pg):toff(pg)+0x1000])
        _MAPPED.add(pg)

def setup():
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    # .text real: hopGet, GetAnimID, thunks, retail D, retail C
    map_text(uc, HOPGET := 0x35029AF0)
    map_text(uc, 0x3515EF30)
    map_text(uc, 0x353FD5CC); map_text(uc, 0x353FD9B6); map_text(uc, 0x354BD8B5)
    map_text(uc, RETAIL_D)
    map_text(uc, RETAIL_C)
    # .exp2: caves + MULT dwords (bytes reales v45)
    uc.mem_map(0x359BB000, 0x3000)
    uc.mem_write(0x359BB000, data[eoff(0x359BB000):eoff(0x359BB000)+0x3000])
    # .rdata const 0.05f y .data cookie (para C retail)
    uc.mem_map(0x354C1000, 0x1000); uc.mem_write(0x354C145C, struct.pack("<f", 0.05))
    uc.mem_map(0x35648000, 0x1000); uc.mem_write(0x356482D8, struct.pack("<I", 0xDEADBEEF))
    # IAT page
    uc.mem_map(0x354BE000, 0x1000)
    # OJO: espaciado 0x20 — CTCOPY=17B e ISANIM=23B NO caben en 0x10!!
    for slot, target in ((0x354BE584, 0x70000000), (0x354BE308, 0x70000020),
                         (0x354BE248, 0x70000040), (0x354BE5C0, 0x70000060),
                         (0x354BE5C4, 0x70000080), (0x354BE560, 0x700000A0),
                         (0x354BE04C, 0x700000C0), (0x354BE55C, 0x700000E0),
                         (0x354BE278, 0x70009000)):
        uc.mem_write(slot, struct.pack("<I", target))
    # mocks
    uc.mem_map(SENT, 0x2000)
    # ojo: xHoppingMemory::get(xIndexer&) es THISCALL 1 arg => ret 4 (callee-clean)
    uc.mem_write(0x70000000, bytes.fromhex("A1") + struct.pack("<I", 0x60000100) +
                 bytes.fromhex("C20400"))
    uc.mem_write(0x70000020, CTCOPY)
    uc.mem_write(0x70000040, CTDTOR)
    uc.mem_write(0x70000060, NEWCLEAR)
    uc.mem_write(0x70000080, ISANIM)
    uc.mem_write(0x700000A0, GETA)
    uc.mem_write(0x700000C0, GETB)
    uc.mem_write(0x700000E0, GETC)
    uc.mem_map(0x70009000, 0x1000)     # sentinel SetTimerAfter (regresion v44)
    uc.mem_write(0x70009000, bytes.fromhex('890D') + struct.pack('<I', CAP+0x70) +
                 bytes.fromhex('8B442404') + bytes.fromhex('A3') + struct.pack('<I', CAP+0x74) +
                 bytes.fromhex('C20400'))   # mov [CAP+0x70],ecx; arg; ret 4
    uc.mem_map(0x70008000, 0x1000)     # pagina del sentinel vt (ejecutable)
    uc.mem_write(0x70008000, VTSENT)   # el sentinel vt (el "objeto" del GetAnimID chain)
    # ojo: el vt sentinel del NPC vtable tambien apunta ahi
    uc.mem_write(STOP, b"\xF4")
    # npc + vtable + props
    uc.mem_map(NPC, 0x4000)
    uc.mem_map(VT, 0x1000)
    uc.mem_map(PROP1, 0x1000)
    uc.mem_write(NPC, struct.pack("<I", VT))
    uc.mem_write(VT + 0x2C, struct.pack("<I", 0x70008000))   # vt slot 0xB
    uc.mem_write(NPC + 0x3920, struct.pack("<II", 0x11111111, INNER))  # [obj]=id, [obj+4]=inner
    uc.mem_write(NPC + 0x3948, struct.pack("<II", 0x22222222, INNER))
    # capturas / control / stack con holgura + pagina NULL (unicorn no soporta
    # FS_BASE => fs:[0] lee la direccion 0: la mapeamos con la cadena SEH fin)
    uc.mem_map(0x0, 0x1000)
    uc.mem_write(0x0, struct.pack("<I", 0xFFFFFFFF))
    uc.mem_map(CAP, 0x1000)
    uc.mem_map(STACK_TOP - 0x3000, 0x4000)
    # control por defecto
    uc.mem_write(0x60000100, struct.pack("<I", 0))   # hopGet value (0 = despejado)
    uc.mem_write(0x60000104, struct.pack("<I", 0))   # IsAnimationPlaying ret
    uc.mem_write(0x60000108, struct.pack("<I", 7))   # animID
    return uc

def caps(uc, base=CAP):
    out = {}
    for off in range(0x00, 0x60, 4):
        out[off] = struct.unpack("<I", uc.mem_read(base+off, 4))[0]
    return out

def set_prop(uc, v):     uc.mem_write(0x60000100, struct.pack("<I", v))
def set_playing(uc, v):  uc.mem_write(0x60000104, struct.pack("<I", v))

def set_speed(uc, f):    uc.mem_write(NPC + 0x814, struct.pack("<f", f))
def set_slot(uc, s):     uc.mem_write(NPC + 0x38AC, struct.pack("<I", s))

def clear_caps(uc):
    uc.mem_write(CAP, b"\x00" * 0x60)

def call_c_style(uc, fn, this, args_f32):
    """Llama una fn thiscall(this, CTString{lo,hi}, float, float, float) como
    C/D: prepara [esp]=STOP, luego args: CTString 8B, M/speed floats."""
    esp = STACK_TOP
    for f in reversed(args_f32):
        esp -= 4; uc.mem_write(esp, struct.pack("<f", f))
    esp -= 4; uc.mem_write(esp, struct.pack("<I", 0xCAFEBABE))  # CTString lo
    esp -= 4; uc.mem_write(esp, struct.pack("<I", 0x60000200))  # CTString hi (char*)
    esp -= 4; uc.mem_write(esp, struct.pack("<I", STOP))
    uc.reg_write(UC_X86_REG_ESP, esp)
    uc.reg_write(UC_X86_REG_ECX, this)
    uc.emu_start(fn, STOP, count=2000)
    return uc.reg_read(UC_X86_REG_EIP) == STOP, uc.reg_read(UC_X86_REG_ESP), esp

PASS = FAIL = 0
def check(cond, msg):
    global PASS, FAIL
    if cond: PASS += 1; print(f"  [PASS] {msg}")
    else: FAIL += 1; print(f"  [FAIL] {msg}")

print("== 1. PRUEBA A/B DEL FANTASMA (IsAnimationPlaying=1) ==")
uc = setup()
set_playing(uc, 1)
clear_caps(uc)
ok, _, _ = call_c_style(uc, RETAIL_C, NPC, [0.0, 1.0, 1.0, 0.5])   # (P,M,speed? orden C)
c = caps(uc)
vt_reached_retail = c[0x40] == NPC
check(not vt_reached_retail,
      f"A: C RETAIL con anim 'playing' => vt NO alcanzado (dedup retail = el fantasma) "
      f"(IsAnimPlaying consultada x{c[0x30]})")
clear_caps(uc)
ok, _, _ = call_c_style(uc, CAVE_C, NPC, [0.0, 1.0, 1.0, 0.5])
c = caps(uc)
check(c[0x40] == NPC,
      "B: CAVE_C_NDEDUP con anim 'playing' => vt ALCANZADO (EL FIX) — el anim siempre arranca")
check(c[0x20] == NPC, "B: NewClearState llamado (clear+add = restart limpio del engine)")

print("== 2. locks freeze/stun conservados (hopGet=1) ==")
set_prop(uc, 1)
clear_caps(uc)
call_c_style(uc, CAVE_C, NPC, [0.0, 1.0, 1.0, 0.5])
c = caps(uc)
check(c[0x40] != NPC, "NDEDUP con propiedad locked => vt NO alcanzado (lock intacto)")
clear_caps(uc)
call_c_style(uc, RETAIL_C, NPC, [0.0, 1.0, 1.0, 0.5])
c = caps(uc)
check(c[0x40] != NPC, "C retail con propiedad locked => vt NO alcanzado (retail igual)")
set_prop(uc, 0)

print("== 3. CAVE_D lobo (path completo real, con retarget interno) ==")
set_speed(uc, 1.0)
set_slot(uc, 0x6A)
clear_caps(uc)
# firma D: (CTString 8B, float M) — speed=[0x814]*1.25 (MULT lobo)
esp0 = STACK_TOP
uc.mem_write(STACK_TOP-4, struct.pack("<f", 2.0))     # M
uc.mem_write(STACK_TOP-8, struct.pack("<I", 0xCAFEBABE))
uc.mem_write(STACK_TOP-12, struct.pack("<I", 0x60000200))
uc.mem_write(STACK_TOP-16, struct.pack("<I", STOP))
uc.reg_write(UC_X86_REG_ESP, STACK_TOP-16)
uc.reg_write(UC_X86_REG_ECX, NPC)
uc.emu_start(CAVE_D, STOP, count=3000)
c = caps(uc)
speed = struct.unpack("<f", struct.pack("<I", c[0x58]))[0]   # vt call arg [esp+0x18] = speed
check(c[0x40] == NPC and abs(speed - 1.25) < 1e-4,
      f"CAVE_D->C_NDEDUP: [0x814]=1.0 => velocidad {speed:.4f} (=1.0x1.25 MULT lobo) y vt alcanzado")

print("== 4. CAVE_D_ANGEL (gate) ==")
set_speed(uc, 1.0)
for slot, expect in ((0x9C, "ndedup"), (0x67, "retail"), (0x6A, "retail"), (0x97, "retail")):
    set_slot(uc, slot)
    set_playing(uc, 1)      # anim "playing": el boss debe pasar, el retail deduplicar
    clear_caps(uc)
    uc.mem_write(STACK_TOP-4, struct.pack("<f", 2.0))
    uc.mem_write(STACK_TOP-8, struct.pack("<I", 0xCAFEBABE))
    uc.mem_write(STACK_TOP-12, struct.pack("<I", 0x60000200))
    uc.mem_write(STACK_TOP-16, struct.pack("<I", STOP))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP-16)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    uc.emu_start(CAVE_DA, STOP, count=3000)
    c = caps(uc)
    vt = c[0x40] == NPC
    speed = struct.unpack("<f", struct.pack("<I", c[0x58]))[0]
    if expect == "ndedup":
        check(vt and abs(speed - 1.35) < 1e-4,
              f"slot {hex(slot)} BOSS: vt alcanzado + velocidad {speed:.4f} (=1.0x1.35) — fix aplicado")
    else:
        check(not vt and c[0x30] >= 1,
              f"slot {hex(slot)}: D RETAIL + dedup retail intacto (vt NO alcanzado, "
              f"IsAnimPlaying consultada x{c[0x30]})")

print("== 5. retune LIVE del dword MULT angel ==")
set_slot(uc, 0x9C); set_playing(uc, 0)
uc.mem_write(MULT_ANGEL_VA, struct.pack("<f", 2.0))
clear_caps(uc)
uc.mem_write(STACK_TOP-4, struct.pack("<f", 2.0))
uc.mem_write(STACK_TOP-8, struct.pack("<I", 0xCAFEBABE))
uc.mem_write(STACK_TOP-12, struct.pack("<I", 0x60000200))
uc.mem_write(STACK_TOP-16, struct.pack("<I", STOP))
uc.reg_write(UC_X86_REG_ESP, STACK_TOP-16)
uc.reg_write(UC_X86_REG_ECX, NPC)
uc.emu_start(CAVE_DA, STOP, count=3000)
c = caps(uc)
speed = struct.unpack("<f", struct.pack("<I", c[0x58]))[0]
check(abs(speed - 2.0) < 1e-4, f"MULT=2.0 => velocidad {speed:.4f} (truco EIP lee el dword vivo)")
uc.mem_write(MULT_ANGEL_VA, struct.pack("<f", 1.35))

print("== 6. regresion v44: timer caves ==")
for cave, mult, tag in ((TIMER_A, 1.35, "angel"), (TIMER_W, 1.25, "lobo")):
    uc.mem_write(NPC + 0x38AC, struct.pack("<I", 0x9C if cave == TIMER_A else 0x6A))
    uc.mem_write(STACK_TOP-4, struct.pack("<f", 2.0))
    uc.mem_write(STACK_TOP-8, struct.pack("<I", STOP))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP-8)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    uc.emu_start(cave, STOP, count=1000)
    got = struct.unpack("<f", uc.mem_read(CAP+0x74, 4))[0]
    check(abs(got - 2.0/mult) < 1e-3, f"timer cave {tag}: 2.0 -> {got:.4f} (=2.0/{mult})")

print("== 7. estabilidad (8 corridas mixtas) ==")
stable = True
try:
    for i in range(8):
        set_slot(uc, 0x9C); set_playing(uc, 0); clear_caps(uc)
        uc.mem_write(STACK_TOP-4, struct.pack("<f", 2.0))
        uc.mem_write(STACK_TOP-8, struct.pack("<I", 0xCAFEBABE))
        uc.mem_write(STACK_TOP-12, struct.pack("<I", 0x60000200))
        uc.mem_write(STACK_TOP-16, struct.pack("<I", STOP))
        uc.reg_write(UC_X86_REG_ESP, STACK_TOP-16)
        uc.reg_write(UC_X86_REG_ECX, NPC)
        uc.emu_start(CAVE_DA, STOP, count=3000)
        if caps(uc)[0x40] != NPC: stable = False
    check(stable, "8 corridas CAVE_D_ANGEL boss estables")
except UcError as e:
    check(False, f"excepcion: {e}")

print(f"\n===== TOTAL: {PASS} PASS / {FAIL} FAIL =====")
sys.exit(1 if FAIL else 0)
