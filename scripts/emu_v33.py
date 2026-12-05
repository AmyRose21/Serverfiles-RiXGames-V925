#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S60 emu_v33 — emulación unicorn de la cadena DEL HOOK v33 en base REUBICADA.

Cadena emulada (bytes REALES de la v33 mapeados en 0x606b0000):
    0x176c0e  mov ecx,ebx          ; ecx = this
    0x176c10  call stub_v33        ; (el hook)
    stub:     cmp [ecx+0x38ac],156 / jne retail / ret / retail: jmp 0x175690
    0x176c15  jmp 0x176d30         ; convergencia post-stagger

El stagger retail 0x175690 se sustituye en la COPIA EMULADA por un mock
'mov [canary],1; ret' — el test valida el ROUTING del stub, no el retail
(que esta verificado byte a byte por verifica_v33.py).

Escenarios (todos deben converger en 0x176d30 con la pila balanceada):
  slot 156 (BOSS)    -> canary INTACTA (0): NO entra al stagger
  slot 103 (angel)   -> canary 1: stagger retail
  slot 52  (musking) -> canary 1: stagger retail
  slot 0             -> canary 1: stagger retail
  + un escenario extra del boss en una SEGUNDA base (ASLR).
"""
import struct, sys
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_ESP, UC_X86_REG_EIP

REPO = "/home/z/my-project/work/repo"
V33  = f"{REPO}/v33/entitiesmp.dll"
data = open(V33, "rb").read()
pe = pefile.PE(V33, data=data)
BASE = pe.OPTIONAL_HEADER.ImageBase
IMG  = pe.OPTIONAL_HEADER.SizeOfImage

HOOK_CHAIN_RVA = 0x176c0e      # mov ecx,ebx ; call stub ; jmp 0x176d30
STOP_RVA       = 0x176d30      # convergencia post-stagger
RETAIL_RVA     = 0x175690      # el stagger (mock en la copia emulada)
STUB_RVA       = 0x9a9a60
SLOT_OFF       = 0x38ac

STACK = 0x30000000; STACK_SZ = 0x100000; ESP0 = 0x30080000
ENTS  = 0x20000000; ENTS_SZ = 0x10000
CANARY = 0x40000000; CANARY_SZ = 0x1000

MOCK = b"\xc7\x05" + struct.pack("<I", CANARY) + struct.pack("<I", 1) + b"\xc3"  # mov [canary],1; ret

def align_up(x, a=0x1000): return (x + a - 1) & ~(a - 1)

def build(ubase):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(ubase, align_up(IMG))
    uc.mem_write(ubase, data[:0x1000])                       # headers
    for s in pe.sections:
        raw = s.PointerToRawData
        if raw:
            uc.mem_write(ubase + s.VirtualAddress, data[raw:raw + s.SizeOfRawData])
    # mock sobre el stagger retail (SOLO en la copia emulada)
    uc.mem_write(ubase + RETAIL_RVA, MOCK)
    uc.mem_map(STACK, STACK_SZ)
    uc.mem_map(ENTS, ENTS_SZ)
    uc.mem_map(CANARY, CANARY_SZ)
    uc.mem_write(CANARY, b"\x00" * 4)
    return uc

def scenario(ubase, slot, tag):
    uc = build(ubase)
    ent = ENTS
    uc.mem_write(ent + SLOT_OFF, struct.pack("<I", slot))
    uc.reg_write(UC_X86_REG_EBX, ent)          # el 'mov ecx,ebx' lo pasa a ecx
    uc.reg_write(UC_X86_REG_ESP, ESP0)
    trace = []
    def hook_code(uc_, addr, size, ud):
        trace.append(addr)
    uc.hook_add(UC_HOOK_CODE, hook_code)
    try:
        uc.emu_start(ubase + HOOK_CHAIN_RVA, ubase + STOP_RVA, count=200)
    except Exception as e:
        print(f"  [FAIL] {tag}: excepcion {e}")
        return False
    canary = struct.unpack("<I", uc.mem_read(CANARY, 4))[0]
    esp = uc.reg_read(UC_X86_REG_ESP)
    ok = (canary == (0 if slot == 156 else 1)) and esp == ESP0
    verdict = "SIN stagger (imparable)" if canary == 0 else "stagger retail"
    print(f"  [{'OK' if ok else 'FAIL'}] {tag:28s} slot={slot:3d} -> canary={canary} esp={esp:#x} "
          f"({verdict}; stop en 0x{ubase+STOP_RVA:x})")
    return ok

print(f"v33 MD5 {__import__('hashlib').md5(data).hexdigest()}")
print(f"== emulacion de la cadena del hook en base reubicada 0x606b0000 ==")
results = [
    scenario(0x606b0000, 156, "BOSS (Grand Paladin Angel)"),
    scenario(0x606b0000, 103, "angel retail"),
    scenario(0x606b0000, 52,  "musketeer king"),
    scenario(0x606b0000, 0,   "otro NPC (slot 0)"),
]
print("== segunda base (ASLR) ==")
results.append(scenario(0x70000000, 156, "BOSS @0x70000000"))

ok = sum(results); total = len(results)
print(f"\n== RESULTADO: {ok}/{total} ==")
sys.exit(0 if ok == total else 1)
