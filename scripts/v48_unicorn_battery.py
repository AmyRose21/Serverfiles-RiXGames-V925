#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v48_unicorn_battery.py — S78: emulacion x86 del v48 (BETA_WOLF aplicado).
  1. DEFAULT BAKED BETA_WOLF=1.10 (lobo slot 0x6A): len=2.0 ->
     2.0/(1.25x1.10) = 1.4545 (= 90.9% del anim x1.25 — el mismo margen
     confirmado del paladin)
  2. Ancla BETA_WOLF=1.0 -> 1.6 (= v45/v46/v47 EXACTO — sin margen)
  3. Retune lobo en vivo: 1.05 -> 1.5238 | 1.25 -> 1.28 | MULT=2.0+BETA=2.0 -> 0.5
  4. PALADIN (regresion): baked BETA angel 1.10 -> 2.0/(1.35x1.10)=1.3468;
     BETA_A=1.0 -> 1.4815 (= v45 exacto)
  5. No-lobo/no-angel (slot 0x67): arg INTACTO (2.0) por AMBOS caves
  6. Regresion ghostfix v45: CAVE_D lobo sin dedup (speed 1.25) +
     CAVE_D_ANGEL boss (speed 1.35) + no-boss = D retail con dedup retail
  7. Estabilidad (6 corridas con BETA_WOLF retuneada)
"""
import struct, sys
from unicorn import *
from unicorn.x86_const import *

DLL = "/home/z/my-project/work/s78/entitiesmp_v48.dll"
data = open(DLL, "rb").read()

def toff(va): return va - 0x35000C00
def eoff(va): return va - 0x359A9000 + 0x6DCC00

TIMER_A, TIMER_W = 0x359BB800, 0x359BBA00
CAVE_D = 0x359BB490
RETAIL_D, RETAIL_C = 0x35172190, 0x3516AB20
MULT_A_VA, BETA_A_VA = 0x359BB668, 0x359BB850
MULT_W_VA, BETA_W_VA = 0x359BB45C, 0x359BBA50

NPC = 0x50000000
STACK_TOP = 0x90001000
STOP = 0x70001000
CAP = 0x60000000

VTSENT = (bytes.fromhex("890D") + struct.pack("<I", CAP + 0x40) +
          bytes.fromhex("8B442404 A3") + struct.pack("<I", CAP + 0x44) +
          bytes.fromhex("8B442408 A3") + struct.pack("<I", CAP + 0x48) +
          bytes.fromhex("8B44240C A3") + struct.pack("<I", CAP + 0x4C) +
          bytes.fromhex("8B442410 A3") + struct.pack("<I", CAP + 0x50) +
          bytes.fromhex("8B442414 A3") + struct.pack("<I", CAP + 0x54) +
          bytes.fromhex("8B442418 A3") + struct.pack("<I", CAP + 0x58) +
          bytes.fromhex("C22000"))
ISANIM = (bytes.fromhex("FF05") + struct.pack("<I", CAP + 0x30) +
          bytes.fromhex("8B442408 A3") + struct.pack("<I", CAP + 0x34) +
          bytes.fromhex("A1") + struct.pack("<I", 0x60000104) +
          bytes.fromhex("C20800"))
SETTIMER = (bytes.fromhex("890D") + struct.pack("<I", CAP + 0x70) +
            bytes.fromhex("8B442404 A3") + struct.pack("<I", CAP + 0x74) +
            bytes.fromhex("C20400"))

_M = set()
def map_text(uc, va):
    pg = va & ~0xFFF
    if pg in _M: return
    uc.mem_map(pg, 0x1000)
    uc.mem_write(pg, data[toff(pg):toff(pg) + 0x1000])
    _M.add(pg)

def setup():
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    for va in (0x35029AF0, 0x3515EF30, 0x353FD4FA, 0x353FD5CC, 0x353FD9B6,
               0x354BD8B5, RETAIL_D, RETAIL_C):
        map_text(uc, va)
    uc.mem_map(0x359BB000, 0x1000)   # UNA pagina: todo (MULT/BETA dwords + caves)
    uc.mem_write(0x359BB000, data[eoff(0x359BB000):eoff(0x359BB000) + 0x1000])
    uc.mem_map(0x354C1000, 0x1000); uc.mem_write(0x354C145C, struct.pack("<f", 0.05))
    uc.mem_map(0x35648000, 0x1000); uc.mem_write(0x356482D8, struct.pack("<I", 0xDEADBEEF))
    uc.mem_map(0x354BE000, 0x1000)
    for slot, target in ((0x354BE584, 0x70000000), (0x354BE308, 0x70000020),
                         (0x354BE248, 0x70000040), (0x354BE5C0, 0x70000060),
                         (0x354BE5C4, 0x70000080), (0x354BE560, 0x700000A0),
                         (0x354BE04C, 0x700000C0), (0x354BE55C, 0x700000E0),
                         (0x354BE278, 0x70009000)):
        uc.mem_write(slot, struct.pack("<I", target))
    uc.mem_map(0x70000000, 0x2000)
    uc.mem_write(0x70000000, bytes.fromhex("A1") + struct.pack("<I", 0x60000100) +
                 bytes.fromhex("C20400"))
    uc.mem_write(0x70000020, bytes.fromhex("8B442404 8B10 8901 8B5004 895104 C20400"))
    uc.mem_write(0x70000040, bytes.fromhex("FF05") + struct.pack("<I", CAP + 0x10) + bytes.fromhex("C3"))
    uc.mem_write(0x70000060, bytes.fromhex("890D") + struct.pack("<I", CAP + 0x20) +
                 bytes.fromhex("8B442404 A3") + struct.pack("<I", CAP + 0x24) +
                 bytes.fromhex("8B442408 A3") + struct.pack("<I", CAP + 0x28) + bytes.fromhex("C20800"))
    uc.mem_write(0x70000080, ISANIM)
    uc.mem_write(0x700000A0, bytes.fromhex("8B442404C3"))
    uc.mem_write(0x700000C0, bytes.fromhex("B8") + struct.pack("<I", 0x70008000) + bytes.fromhex("C20C00"))
    uc.mem_write(0x700000E0, bytes.fromhex("A1") + struct.pack("<I", 0x60000108) + bytes.fromhex("C3"))
    uc.mem_map(0x70008000, 0x1000); uc.mem_write(0x70008000, VTSENT)
    uc.mem_map(0x70009000, 0x1000); uc.mem_write(0x70009000, SETTIMER)
    uc.mem_write(STOP, b"\xF4")
    uc.mem_map(NPC, 0x4000)
    uc.mem_map(0x50100000, 0x1000)
    uc.mem_write(NPC, struct.pack("<I", 0x50100000))
    uc.mem_write(0x50100000 + 0x2C, struct.pack("<I", 0x70008000))
    uc.mem_write(NPC + 0x3920, struct.pack("<II", 0x11111111, 0x50200200))
    uc.mem_write(NPC + 0x3948, struct.pack("<II", 0x22222222, 0x50200200))
    uc.mem_write(NPC + 0x814, struct.pack("<f", 1.0))
    uc.mem_map(0x0, 0x1000); uc.mem_write(0x0, struct.pack("<I", 0xFFFFFFFF))
    uc.mem_map(CAP, 0x1000)
    uc.mem_map(STACK_TOP - 0x3000, 0x4000)
    uc.mem_write(0x60000100, struct.pack("<I", 0))
    uc.mem_write(0x60000104, struct.pack("<I", 0))
    uc.mem_write(0x60000108, struct.pack("<I", 7))
    return uc

def f32(v): return struct.unpack("<f", struct.pack("<I", v))[0]
def clear(uc): uc.mem_write(CAP, b"\x00" * 0x80)
def set_slot(uc, s): uc.mem_write(NPC + 0x38AC, struct.pack("<I", s))
def setf(uc, va, f): uc.mem_write(va, struct.pack("<f", f))
def caps(uc):
    return {off: struct.unpack("<I", uc.mem_read(CAP + off, 4))[0] for off in (0x30, 0x40, 0x44, 0x58, 0x70, 0x74)}

def call_timer(uc, cave):
    clear(uc)
    uc.mem_write(STACK_TOP - 4, struct.pack("<f", 2.0))
    uc.mem_write(STACK_TOP - 8, struct.pack("<I", STOP))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP - 8)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    uc.emu_start(cave, STOP, count=1000)
    return caps(uc)

def call_anim_d(uc, cave, gate_slot):
    set_slot(uc, gate_slot)
    uc.mem_write(0x60000104, struct.pack("<I", 1))
    clear(uc)
    uc.mem_write(STACK_TOP - 4, struct.pack("<f", 2.0))
    uc.mem_write(STACK_TOP - 8, struct.pack("<I", 0x60000200))
    uc.mem_write(STACK_TOP - 12, struct.pack("<I", 0xCAFEBABE))
    uc.mem_write(STACK_TOP - 16, struct.pack("<I", STOP))
    uc.reg_write(UC_X86_REG_ESP, STACK_TOP - 16)
    uc.reg_write(UC_X86_REG_ECX, NPC)
    uc.emu_start(cave, STOP, count=3000)
    return caps(uc)

PASS = FAIL = 0
def check(cond, msg):
    global PASS, FAIL
    if cond: PASS += 1; print(f"  [PASS] {msg}")
    else: FAIL += 1; print(f"  [FAIL] {msg}")

print("== 1. LOBO DEFAULT BAKED (BETA_WOLF=1.10) ==")
uc = setup()
set_slot(uc, 0x6A)
c = call_timer(uc, TIMER_W); got = f32(c[0x74])
check(abs(got - 2.0 / (1.25 * 1.10)) < 1e-4,
      f"lobo baked 1.10: 2.0 -> {got:.4f} (= 2.0/1.375 — clock muere al 90.9% del anim x1.25)")

print("== 2. ANCLA BETA_WOLF=1.0 ==")
setf(uc, BETA_W_VA, 1.0)
c = call_timer(uc, TIMER_W); got = f32(c[0x74])
check(abs(got - 2.0 / 1.25) < 1e-4, f"BETA_WOLF=1.0: {got:.4f} (= 1.6 = v45/v46/v47 EXACTO)")
setf(uc, BETA_W_VA, 1.10)

print("== 3. RETUNE LOBO EN VIVO ==")
setf(uc, BETA_W_VA, 1.05)
c = call_timer(uc, TIMER_W); got = f32(c[0x74])
check(abs(got - 2.0 / (1.25 * 1.05)) < 1e-4, f"BETA_WOLF=1.05: {got:.4f} (margen minimo)")
setf(uc, BETA_W_VA, 1.25)
c = call_timer(uc, TIMER_W); got = f32(c[0x74])
check(abs(got - 2.0 / (1.25 * 1.25)) < 1e-4, f"BETA_WOLF=1.25: {got:.4f} (margen amplio)")
setf(uc, MULT_W_VA, 2.0); setf(uc, BETA_W_VA, 2.0)
c = call_timer(uc, TIMER_W); got = f32(c[0x74])
check(abs(got - 0.5) < 1e-4, f"MULT lobo=2.0 + BETA=2.0: {got:.4f} (ambos live-tuneables)")
setf(uc, MULT_W_VA, 1.25); setf(uc, BETA_W_VA, 1.10)

print("== 4. PALADIN (regresion — BETA angel intacto) ==")
set_slot(uc, 0x9C)
c = call_timer(uc, TIMER_A); got = f32(c[0x74])
check(abs(got - 2.0 / (1.35 * 1.10)) < 1e-4,
      f"paladin baked 1.10: {got:.4f} (= 1.3468 — sin cambios vs v47)")
setf(uc, BETA_A_VA, 1.0)
c = call_timer(uc, TIMER_A); got = f32(c[0x74])
check(abs(got - 2.0 / 1.35) < 1e-4, f"BETA angel=1.0: {got:.4f} (= v45 exacto, ancla)")
setf(uc, BETA_A_VA, 1.10)

print("== 5. NO-LOBO/NO-ANGEL (slot 0x67) — arg INTACTO por ambos caves ==")
set_slot(uc, 0x67)
c = call_timer(uc, TIMER_A); got_a = f32(c[0x74])
c = call_timer(uc, TIMER_W); got_w = f32(c[0x74])
check(abs(got_a - 2.0) < 1e-6 and abs(got_w - 2.0) < 1e-6,
      f"slot 0x67: angel {got_a:.4f} / lobo {got_w:.4f} — retail SIN tocar")

print("== 6. REGRESION GHOSTFIX v45 ==")
c = call_anim_d(uc, CAVE_D, 0x6A)
check(c[0x40] == NPC and abs(f32(c[0x58]) - 1.25) < 1e-4,
      "CAVE_D lobo sin dedup, speed 1.25 (v45 vivo)")
c = call_anim_d(uc, 0x359BBE00, 0x9C)
check(c[0x40] == NPC and abs(f32(c[0x58]) - 1.35) < 1e-4,
      "CAVE_D_ANGEL boss speed 1.35 (v45 vivo)")
c = call_anim_d(uc, 0x359BBE00, 0x67)
check(c[0x40] != NPC and c[0x30] >= 1, "no-boss: D retail + dedup retail")

print("== 7. Estabilidad ==")
ok = True
try:
    for i in range(6):
        set_slot(uc, 0x6A)
        setf(uc, BETA_W_VA, 1.0 + i * 0.05)
        c = call_timer(uc, TIMER_W)
        if abs(f32(c[0x74]) - 2.0 / (1.25 * (1.0 + i * 0.05))) > 1e-4: ok = False
    check(ok, "6 corridas BETA_WOLF 1.00..1.25: formula exacta")
except UcError as e:
    check(False, f"excepcion: {e}")

print(f"\n===== TOTAL: {PASS} PASS / {FAIL} FAIL =====")
sys.exit(1 if FAIL else 0)
