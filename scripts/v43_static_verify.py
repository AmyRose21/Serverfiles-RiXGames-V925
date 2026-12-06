#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v43_static_verify.py — S74: bateria estatica de v43 (y ctrl).
Verifica: linaje, PE, header .exp2, decodificacion lineal del cave, los 2
sites, que los SetTimerAfter de OTROS estados queden retail, regresiones
(lobo x1.25, CAVE_ANGEL x1.35, stubs v37), y el diff exacto v42->v43.
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/rakion"
BASE = f"{R}/work/s73/entitiesmp_v42.dll"
V43 = f"{R}/work/s74/entitiesmp_v43.dll"
CTRL = f"{R}/work/s74/entitiesmp_v43_ctrl10.dll"

BUILDS = [("v43", V43, 1.35), ("ctrl10", CTRL, 1.00)]
base = open(BASE, "rb").read()
assert hashlib.md5(base).hexdigest() == "9ecc346c7bb4f3cba1f739d3a2b3a3f6"
md = Cs(CS_ARCH_X86, CS_MODE_32)

PASS = 0
def ok(cond, msg):
    global PASS
    assert cond, "FALLO: " + msg
    PASS += 1
    print(f"  [PASS] {msg}")

def va2off_pe(pe, va):
    rva = va - 0x35000000
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

CAVE_VA, MULT_VA = 0x359BB800, 0x359BB668
IAT = 0x354BE278
SITES = [0x35158623, 0x35158AEA]
ANIM_SITES = [0x351585A7, 0x351586F4]
UNTOUCHED_TIMERS = [0x35157371, 0x35157502, 0x35157684]  # spawn, ciclo/recovery, Rise_Front
WOLF_CAVES = (0x6EF000, 0x6EF200)
ANGEL_CAVE = (0x6EF200, 0x6EF400)
STUBS = (0x6DD660, 0x6DDFF0)

for tag, path, mult in BUILDS:
    print(f"\n===== {tag} ({path.split('/')[-1]}) =====")
    data = open(path, "rb").read()

    # 1) tamanos y header
    ok(len(data) == 0x6EF600, f"EOF 0x6EF600 (= v42 + 0x200)")
    ok(struct.unpack_from("<I", data, 0x290)[0] == 0x12A00, ".exp2 VirtualSize 0x12800 -> 0x12A00")
    ok(struct.unpack_from("<I", data, 0x298)[0] == 0x12A00, ".exp2 SizeOfRawData 0x12800 -> 0x12A00")

    pe = pefile.PE(data=data, fast_load=True)
    ok(pe.OPTIONAL_HEADER.ImageBase == 0x35000000, "ImageBase 0x35000000")
    ok(pe.OPTIONAL_HEADER.SizeOfImage >= 0x359BC000 - 0x35000000, "SizeOfImage cubre la cola extendida")
    exp2 = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".exp2"][0]
    ok(exp2.Misc_VirtualSize == 0x12A00 and exp2.SizeOfRawData == 0x12A00, "header seccion .exp2 coherente")

    # 2) cave: decodificacion lineal exacta
    off = va2off_pe(pe, CAVE_VA)
    ins = list(md.disasm(data[off:off + 37], CAVE_VA))
    expect = [
        ("cmp", "dword ptr [ecx + 0x38ac], 0x9c"),
        ("jne", "0x359bb820"),
        ("call", "0x359bb811"),                       # call $+5 (truco EIP)
        ("pop", "eax"),
        ("fld", "dword ptr [esp + 4]"),
        ("fdiv", "dword ptr [eax - 0x1a9]"),          # eax = cave+0x11; MULT = eax-0x1A9
        ("fstp", "dword ptr [esp + 4]"),
        ("jmp", "0x353fd4fa"),                        # tail-jmp al import thunk en .text
    ]
    ok(len(ins) == 8, "cave: 8 instrucciones, sin bytes de sobra")
    for i, (m, o) in enumerate(expect):
        ok(i < len(ins) and ins[i].mnemonic == m and ins[i].op_str == o,
           f"cave ins{i}: {m} {o}")
    ok(all(x.mnemonic != "int3" for x in ins), "cave: sin int3")
    # fdiv lee el MULT del CAVE_ANGEL via EIP-relativo (un punto de tuneo, 0 absolutos)
    fd = ins[5]
    ok(fd.op_str == "dword ptr [eax - 0x1a9]", "fdiv MULT via eax-0x1A9 (EIP-relativo, 0 absolutos)")
    ok(ins[7].op_str == "0x353fd4fa", "tail jmp rel32 al import thunk 0x353FD4FA")
    # thunk intacto en .text: jmp [0x354be278]
    ok(data[0x3FC8FA:0x3FC900] == bytes([0xFF, 0x25]) + struct.pack("<I", 0x354BE278),
       "thunk .text 0x353FD4FA intacto: jmp [IAT SetTimerAfter]")
    # el cave NO contiene ninguna direccion absoluta 0x35xxxxxx (reloc-free)
    cave_blob = data[0x6EF400:0x6EF400 + 37]
    abs_vas = [struct.unpack_from("<I", cave_blob, i)[0]
               for i in range(len(cave_blob) - 3)
               if 0x35000000 <= struct.unpack_from("<I", cave_blob, i)[0] <= 0x35A00000]
    ok(not abs_vas, f"cave: CERO direcciones absolutas 0x35xxxxxx (position-independent)")
    mult_bits = struct.unpack_from("<I", data, 0x6EF268)[0]
    want = struct.unpack("<I", struct.pack("<f", mult))[0]
    ok(mult_bits == want, f"MULT dword @0x6EF268 = {mult}f (0x{mult_bits:08X})")
    fmult = struct.unpack("<f", struct.pack("<I", mult_bits))[0]
    ok(abs(fmult - mult) < 1e-6, f"MULT decodifica a {fmult}")

    # 3) sites retargeteados
    for site in SITES:
        o = va2off_pe(pe, site)
        b = data[o:o + 6]
        ok(b[0] == 0xE8, f"site 0x{site:08X}: E8 call rel32")
        rel = struct.unpack("<i", b[1:5])[0]
        ok(site + 5 + rel == CAVE_VA, f"site 0x{site:08X}: -> 0x{site+5+rel:08X} == CAVE_TIMER")
        ok(b[5] == 0x90, f"site 0x{site:08X}: byte 6 = NOP (padding)")
        # verificacion: los 6 bytes reemplazados eran call [IAT] en v42
        ov = va2off_pe(pe, site)
        orig = base[ov:ov + 6]
        ok(orig == bytes([0xFF, 0x15]) + struct.pack("<I", IAT),
           f"site 0x{site:08X}: original v42 == call [SetTimerAfter IAT]")
        # lo que sigue al site intacto
        ok(data[o + 6:o + 12] == base[ov + 6:ov + 12], f"site 0x{site:08X}: bytes siguientes intactos")

    # 4) SetTimerAfter de OTROS estados: retail (call [IAT] directo)
    for va in UNTOUCHED_TIMERS:
        o = va2off_pe(pe, va)
        b = data[o:o + 6]
        ok(b == bytes([0xFF, 0x15]) + struct.pack("<I", IAT),
           f"timer NO-ataque 0x{va:08X} intacto (call [IAT] retail)")

    # 5) sites de ANIM siguen apuntando al CAVE_ANGEL (v42 intacto)
    for site in ANIM_SITES:
        o = va2off_pe(pe, site)
        b = data[o:o + 5]
        ok(b[0] == 0xE8 and site + 5 + struct.unpack("<i", b[1:5])[0] == 0x359BB600,
           f"anim site 0x{site:08X} sigue -> CAVE_ANGEL 0x359BB600")

    # 6) regresiones byte a byte
    ok(data[WOLF_CAVES[0]:WOLF_CAVES[1]] == base[WOLF_CAVES[0]:WOLF_CAVES[1]], "caves del lobo (x1.25) intactos")
    ok(data[ANGEL_CAVE[0]:0x6EF268] == base[ANGEL_CAVE[0]:0x6EF268] and
       data[0x6EF26C:ANGEL_CAVE[1]] == base[0x6EF26C:ANGEL_CAVE[1]],
       "CAVE_ANGEL intacto (salvo MULT en ctrl)")
    ok(data[STUBS[0]:STUBS[1]] == base[STUBS[0]:STUBS[1]], "pool/stubs v37 intactos")
    ok(data[:0x290] == base[:0x290], "headers PE intactos hasta secciones")
    # todo 0x29C..0x6EF000 identico salvo las ventanas de los 2 sites
    sites_f = [va2off_pe(pe, s) for s in SITES]
    bad2 = []
    for i in range(0x29C, 0x6EF000):
        if data[i] != base[i] and not any(s <= i < s + 6 for s in sites_f):
            bad2.append(i)
    ok(not bad2, f"todo .text/.rdata/.data intacto salvo las ventanas de los 2 sites "
                 f"(bytes inesperados: {len(bad2)})")

    # 7) diff exacto v42 -> build
    diffs = [i for i in range(len(base)) if data[i] != base[i]]
    sites_f = [va2off_pe(pe, s) for s in SITES]
    allowed = [(s, s + 6) for s in sites_f] + [(0x290, 0x294), (0x298, 0x29C),
                (0x6EF268, 0x6EF26C), (0x6EF400, len(data))]
    bad = [i for i in diffs if not any(a <= i < b for a, b in allowed)]
    ok(not bad, f"diff v42->{tag} == solo 2 sites + 2 dwords header + MULT(ctrl) + cola nueva "
                f"(total bytes distintos: {len(diffs)})")
    # la cola nueva: cave 37B y resto zeros
    ok(all(x == 0 for x in data[0x6EF425:0x6EF600]), "cola nueva: cave 37B + resto zeros")
    print()

print(f"===== BATERIA ESTATICA COMPLETA: {PASS} PASS, 0 FALLOS =====")
