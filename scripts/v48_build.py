#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v48_build.py — S78: aplicar la ESTRATEGIA CONFIRMADA (clock "poquitin antes")
al BERSERKER WOLF.

CONFIRMADO (test del usuario con v47 paladin): "Exitoso. el metodo funciona a
la perfeccion" — el margen BETA del clock ES la estrategia (el clock muere ~3
frames antes de que acabe el anim => sin ventana muerta => encadena sin
trabarse).

v48: el CAVE_TIMER_WOLF @ VA 0x359BBA00 (file 0x6EF600) se reescribe con la
misma estructura de 63B del angel (receta v46/v47):
  - gate [ecx+0x38ac]==0x6A intacto (solo BerserkerWolves)
  - timer = len / (MULT x BETA) con DOS fdiv y DOS lecturas EIP:
    deltaM -> 0x359BB45C (el dword 1.25f compartido animA+timer del lobo,
    file 0x6EF05C — el MULT de siempre) y
    deltaB -> 0x359BBA50 (dword NUEVO BETA_WOLF, file 0x6EF650, = 1.10f)
  - BETA_WOLF: 1.0 = exactamente v47 (len/1.25); 1.10 = clock al 90.9% del
    anim x1.25 (mismo margen ~3 frames que el paladin confirmado).
  - PALADIN: SIN CAMBIOS (su BETA queda en 1.10 confirmado @ 0x6EF450).

CAMBIOS AL PE (todo lo demas BYTE-IDENTICO a v47): SOLO el bloque del cave de
timer del lobo (42B viejos -> 63B nuevos) + el dword BETA_WOLF nuevo. Ni el
header ni el tamanio del archivo cambian.
"""
import struct, hashlib
import capstone

SRC = "/home/z/my-project/work/s77/entitiesmp_v47.dll"
OUT = "/home/z/my-project/work/s78"
BASE_V47_MD5 = "c78a19bc86da49e7d1f4f6ed01073d1e"

TIMER_W_VA = 0x359BBA00          # file 0x6EF600
TIMER_W_FILE = 0x6EF600
MULT_WOLF_VA = 0x359BB45C       # file 0x6EF05C (el dword 1.25f del lobo, animA+timer)
BETA_W_VA = 0x359BBA50           # file 0x6EF650 — dentro del bloque del cave del lobo
BETA_W_FILE = 0x6EF650
THUNK_SETTIMERAFTER = 0x353FD4FA
GATE = 0x6A                      # slot 106 = BerserkerWolf


def build(dst):
    base = open(SRC, "rb").read()
    assert hashlib.md5(base).hexdigest() == BASE_V47_MD5, "base != v47"
    data = bytearray(base)     # MISMO tamano (0x6EFC00) — sin extension

    # --- el cave nuevo (63B) — misma receta v46/v47, gate del lobo ---
    cave = bytearray()
    cave += bytes.fromhex(f"81 B9 AC 38 00 00 {GATE:02X} 00 00 00")  # cmp [ecx+0x38ac],0x6A
    jne_off = len(cave)
    cave += bytes.fromhex("75 00")                                  # jne .retail (patch luego)
    cave += bytes.fromhex("D9 44 24 04")                            # fld [esp+4] (len)
    # --- EIP read #1: MULT del lobo ---
    cave += bytes.fromhex("E8 00 00 00 00")                         # call $+5
    pop1_va = TIMER_W_VA + len(cave)
    cave += bytes.fromhex("58")                                     # pop eax
    delta_m = MULT_WOLF_VA - pop1_va
    cave += bytes.fromhex("8B 80") + struct.pack("<i", delta_m)     # mov eax,[eax+deltaM]
    cave += bytes.fromhex("50 D8 34 24 83 C4 04")                    # push; fdiv [esp]; add esp,4
    # --- EIP read #2: BETA_WOLF ---
    cave += bytes.fromhex("E8 00 00 00 00")
    pop2_va = TIMER_W_VA + len(cave)
    cave += bytes.fromhex("58")
    delta_b = BETA_W_VA - pop2_va
    cave += bytes.fromhex("8B 80") + struct.pack("<i", delta_b)     # mov eax,[eax+deltaB]
    cave += bytes.fromhex("50 D8 34 24 83 C4 04")                    # push; fdiv [esp]; add esp,4
    cave += bytes.fromhex("D9 5C 24 04")                            # fstp [esp+4] (sobrescribe el arg)
    retail_va = TIMER_W_VA + len(cave)
    cave += bytes.fromhex("E9") + struct.pack(
        "<i", THUNK_SETTIMERAFTER - (retail_va + 5))                # jmp thunk (tail)
    d = retail_va - (TIMER_W_VA + jne_off + 2)
    assert -128 <= d <= 127
    cave[jne_off + 1] = d & 0xFF

    assert len(cave) == 63, len(cave)
    # decodifica lineal: 17 insns, 2 fdiv, termina en el jmp al thunk
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    ins = list(md.disasm(bytes(cave), TIMER_W_VA))
    fdivs = [i for i in ins if i.mnemonic == "fdiv"]
    assert ins[-1].mnemonic == "jmp" and int(ins[-1].op_str, 16) == THUNK_SETTIMERAFTER, \
        "el cave no termina en el tail-jmp al thunk"
    assert len(ins) == 17 and len(fdivs) == 2, f"cave raro: {len(ins)} insns, {len(fdivs)} fdiv"

    # el area debe estar: 42B de cave viejo + zeros (el bloque es del cave del lobo)
    assert all(b == 0 for b in data[TIMER_W_FILE + 42:BETA_W_FILE]), \
        "el area del cave nuevo no estaba libre (esperado 42B cave + zeros)"

    data[TIMER_W_FILE:TIMER_W_FILE + len(cave)] = cave
    data[BETA_W_FILE:BETA_W_FILE + 4] = struct.pack("<f", 1.10)    # BETA_WOLF default 1.10

    open(dst, "wb").write(bytes(data))
    m = hashlib.md5(bytes(data)).hexdigest()
    print(f"[OK] v48 MD5 {m} ({len(data)} bytes — mismo tamanio que v47)")
    print(f"  cave lobo: 42B -> {len(cave)}B | deltas: MULT {delta_m:+d} BETA {delta_b:+d}")
    print(f"  BETA_WOLF @ file 0x{BETA_W_FILE:X} (VA 0x{BETA_W_VA:08X}) = 1.10f "
          f"(clock lobo = len/(1.25x1.10) = 90.9% del anim)")

    # auditoria: diff v47 -> v48 == solo el bloque del cave del lobo + el dword
    regs = [i for i in range(len(base)) if data[i] != base[i]]
    merged = []
    for i in regs:
        if merged and i - merged[-1][1] <= 8:
            merged[-1] = (merged[-1][0], i + 1)
        else:
            merged.append((i, i + 1))
    ok = all((a >= TIMER_W_FILE and b <= BETA_W_FILE + 4) for a, b in merged)
    print(f"[AUDIT] diff v47->v48: {[(hex(a), hex(b)) for a, b in merged]} "
          f"=> {'OK (solo cave lobo+dword)' if ok else 'FAIL'}")
    assert ok, "diff fuera de rango!"
    return bytes(data)


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    build(f"{OUT}/entitiesmp_v48.dll")
