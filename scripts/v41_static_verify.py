#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v41_static_verify.py — S72: bateria estatica (geometria corregida).

v41: caves en la COLA EXTENDIDA de .exp2 (VA 0x359BB400+), NO en el pool de
nodos 0x9A9B00 (causa raiz del crash v40). Chequeos:

  A. linaje + diff exacto vs v38 (4 sites + 2 dwords header + cola nueva)
  B. sites redirigidos; 8 sites no-ataque intactos; opcode E8 intacto
  C. caves: desensamblado lineal completo, sin int3, margen a EOF
  D. clon A == original A + 2 inserciones (alineacion semantica exacta);
     clon D: marcadores estructurales + 3 llamadas correctas
  E. thunks == jmp [MISMO IAT] que el original
  F. RELOCS: parseo manual COMPLETO incluido el ultimo bloque (pagina .exp2)
  G. VISTA LOADER: imagen mapeada como el SO; caves intactos; .exp2 X
  H. NUEVO — causa raiz: pool de nodos 0x9A9B00-0x9AA000 INTACTO byte a byte
     vs retail; stubs v37 intactos; header .exp2 extendido bien;
     CERO referencias en el archivo a la zona nueva [0x359BB400, 0x359BC000)
  I. multiplicadores correctos en los 2 dwords (AHORA: 0x6EF05B y 0x6EF09C —
     dentro de los caves, NO los offsets del v40)
  J. checksum campo == 0 (el juego no lo verifica; precedente v38)
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/rakion"
BASE_V38 = f"{R}/work/s72/entitiesmp_v38.dll"
RETAIL = f"{R}/work/s72/entitiesmp_retail.dll"
BUILDS = [
    ("v41 x1.25", f"{R}/work/s72/entitiesmp_v41.dll", 1.25),
    ("ctrl x1.00", f"{R}/work/s72/entitiesmp_v41_ctrl10.dll", 1.0),
]
MD5_V38 = "cd9fe450b68b78bade3293cc4e6c6844"

CAVE_A_VA, CAVE_A_LEN = 0x359BB400, 129
CAVE_D_VA, CAVE_D_LEN = 0x359BB490, 80
CAVE_A_FILE, CAVE_D_FILE = 0x6EF000, 0x6EF090
SITES = [
    (0x3517D62C, 0x3516AC00, "A"), (0x3517DFDC, 0x3516AC00, "A"),
    (0x3517FDD7, 0x35172190, "D"), (0x3517FEF5, 0x35172190, "D"),
]
RETAIL_SITES_INTACT = [
    (0x3517CB4D, 0x3516AC00), (0x3517CF68, 0x3516AC00), (0x3517D27B, 0x3516AC00),
    (0x3517FD15, 0x35172190), (0x3517FFC5, 0x35172190), (0x35180A31, 0x35172190),
    (0x35181B41, 0x3516AC00), (0x351826F1, 0x3516AC00),
]
THUNKS = [(0x353FD5CC, 0x354BE308), (0x354BD8B5, 0x354BE248)]
NEW_VSZ = 0x12600
POOL_OFF_LO, POOL_OFF_HI = 0x6DD700, 0x6DDFF0   # file offsets del pool 0x9A9B00+
STUBS37_LO, STUBS37_HI = 0x6DD660, 0x6DD6F0     # file offsets stubs v37

md = Cs(CS_ARCH_X86, CS_MODE_32)
d38 = open(BASE_V38, "rb").read()
dret = open(RETAIL, "rb").read()
assert hashlib.md5(d38).hexdigest() == MD5_V38
pe38 = pefile.PE(data=d38, fast_load=True)
BASE = pe38.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b"\0").decode(errors="replace"), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Characteristics)
        for s in pe38.sections]

def va2off(va, table=None):
    rva = va - BASE
    for name, vaddr, vsz, rptr, rsz, ch in (table or secs):
        if vaddr <= rva < vaddr + max(vsz, rsz):
            return rptr + (rva - vaddr)
    raise ValueError(hex(va))

def dis(va, nbytes, data, table=None):
    off = va2off(va, table)
    return [(i.address, i.bytes.hex(), i.mnemonic, i.op_str)
            for i in md.disasm(data[off:off + nbytes], va)]

def reloc_entries_all(data):
    for name, vaddr, vsz, rptr, rsz, ch in secs:
        if name == ".reloc":
            dir_rptr, dir_rsz = rptr, rsz
            break
    p, end = dir_rptr, dir_rptr + dir_rsz
    entries = []
    while p + 8 <= end:
        page_rva, block_size = struct.unpack_from("<II", data, p)
        if block_size == 0 or block_size < 8 or block_size % 2:
            break
        if p + block_size > end + 16:
            break
        for i in range((block_size - 8) // 2):
            e, = struct.unpack_from("<H", data, p + 8 + i * 2)
            et, eo = e >> 12, e & 0xFFF
            if et:
                entries.append((page_rva + eo, et))
        p += block_size
    return entries

f2i = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]

for tag, path, mult in BUILDS:
    data = open(path, "rb").read()
    pe = pefile.PE(data=data, fast_load=True)
    print(f"\n{'='*70}\n=== VERIFICACION ESTATICA {tag} ===\n{'='*70}")
    R_ = []
    def check(name, ok, detail=""):
        R_.append(ok)
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
        assert ok, f"FALLO: {name} {detail}"

    # A. linaje + diff exacto
    check("tamaño == v38 + 0x200", len(data) == len(d38) + 0x200)
    diffs = [i for i in range(len(d38)) if data[i] != d38[i]]
    merged = []
    for i in diffs:
        if merged and i - merged[-1][1] <= 8:
            merged[-1] = (merged[-1][0], i + 1)
        else:
            merged.append((i, i + 1))
    site_windows = [(0x17CA2C, 0x17CA31), (0x17D3DC, 0x17D3E1),
                    (0x17F1D7, 0x17F1DC), (0x17F2F5, 0x17F2FA)]
    hdr_window = (0x290, 0x29C)
    ok_all = True
    for a0, b0 in merged:
        if not any(wa <= a0 and b0 <= wb for wa, wb in site_windows + [hdr_window]):
            ok_all = False
            print(f"    [!!] diff inesperado: 0x{a0:X}..0x{b0:X}")
    check("diff vs v38 == 4 sites + 2 dwords header (nada mas en el cuerpo)", ok_all)
    tail = data[len(d38):]
    # los caves viven en tail[0 : CAVE_D_FILE+80-len(d38)] = tail[0:0xE0]; el resto: ceros
    cave_end_tail = (CAVE_D_FILE + CAVE_D_LEN) - len(d38)
    nz = sum(1 for b in tail if b)
    check(f"cola nueva: caves en tail[0:0x{cave_end_tail:X}], resto puro cero "
          f"({nz} bytes no-cero, esperado <= 209)",
          all(b == 0 for b in tail[cave_end_tail:]) and nz <= CAVE_A_LEN + CAVE_D_LEN)

    # B. sites
    for sv, orig, _ in SITES:
        off = va2off(sv)
        check(f"site 0x{sv:08X}: E8 intacto + retarget", data[off] == 0xE8)
        tgt = sv + 5 + struct.unpack("<i", data[off + 1:off + 5])[0]
        cave = CAVE_A_VA if sv in (0x3517D62C, 0x3517DFDC) else CAVE_D_VA
        check(f"site 0x{sv:08X} -> 0x{cave:08X}", tgt == cave)
    for sv, tgt0 in RETAIL_SITES_INTACT:
        off = va2off(sv)
        tgt = sv + 5 + struct.unpack("<i", data[off + 1:off + 5])[0]
        check(f"site retail intacto 0x{sv:08X} -> 0x{tgt0:08X}", tgt == tgt0 and data[off] == 0xE8)

    # C. caves (tabla de secciones DEL BUILD — .exp2 extendida)
    secs_x = [(s.Name.rstrip(b"\0").decode(errors="replace"), s.VirtualAddress,
               s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Characteristics)
              for s in pe.sections]
    caveA = dis(CAVE_A_VA, CAVE_A_LEN, data, secs_x)
    caveD = dis(CAVE_D_VA, CAVE_D_LEN, data, secs_x)
    for cv, cl, ins, name in [(CAVE_A_VA, CAVE_A_LEN, caveA, "CAVE_A"),
                              (CAVE_D_VA, CAVE_D_LEN, caveD, "CAVE_D")]:
        cov = sum(len(bytes.fromhex(b)) for _, b, _, _ in ins)
        check(f"{name}: desensambla lineal completo ({cov}/{cl})", cov == cl)
        check(f"{name}: sin int3/CC", not any(b in ("cc", "f4") for _, b, _, _ in ins))
        check(f"{name}: termina en ret N", ins[-1][2] == "ret")
    check("margen tras CAVE_D hasta EOF: solo ceros",
          all(b == 0 for b in data[CAVE_D_FILE + CAVE_D_LEN:]))

    # D. clon A == original + 2 inserciones
    origA = dis(0x3516AC00, 200, d38, secs)
    origA = origA[:next(i for i, x in enumerate(origA) if x[2] == "ret") + 1]
    immult = hex(f2i(mult))
    expA = []
    for a, b, m, o in origA:
        if m == "fld" and "0x354c145c" in o:
            expA += [("push", "0x3d4ccccd"), ("fld", "dword ptr [esp]"), ("add", "esp, 4")]
        else:
            expA.append((m, o))
            if m == "fld" and "0x814" in o:
                expA += [("push", immult), ("fmul", "dword ptr [esp]"), ("add", "esp, 4")]
    gotA = [(m, o) for _, _, m, o in caveA]
    norm = lambda seq: [(m, "<rel8>" if m in ("jne", "je", "jmp") else o) for m, o in seq]
    if norm(expA) == norm(gotA):
        check("CAVE_A == ORIGINAL A + 2 inserciones (semantica exacta)", True)
    else:
        for k, (x, y) in enumerate(zip(norm(expA), norm(gotA))):
            if x != y:
                print(f"      [{k}] exp={x} got={y}")
        check("CAVE_A == ORIGINAL A + 2 inserciones", False)
    check("CAVE_A ret 8", caveA[-1][3] == "8")
    seqD = [(m, o) for _, _, m, o in caveD]
    required = [
        ("fld", "dword ptr [esi + 0x814]"), ("fmul", "dword ptr [esp]"),
        ("mov", "eax, dword ptr [ebp + 0xc]"), ("sub", "esp, 0xc"),
        ("fstp", "dword ptr [esp + 8]"), ("lea", "edx, [ebp + 8]"),
        ("fld", "dword ptr [ebp + 0x10]"), ("fstp", "dword ptr [esp + 4]"),
        ("fld1", ""), ("fstp", "dword ptr [esp]"),
        ("push", "eax"), ("push", "ecx"), ("mov", "ecx, esp"), ("push", "edx"),
        ("mov", "ecx, esi"), ("lea", "ecx, [ebp + 8]"),
        ("pop", "esi"), ("mov", "esp, ebp"), ("pop", "ebp"), ("ret", "0xc"),
    ]
    for m, o in required:
        check(f"CAVE_D contiene '{m} {o}'".strip(), (m, o) in seqD)
    check("CAVE_D sin fadd", not any(m == "fadd" for m, _ in seqD))
    check("CAVE_D no toca fs:[0]", not any("fs:" in o for _, o in seqD))
    callsD = [(m, o) for m, o in seqD if m == "call"]
    check("CAVE_D: ctor thunk -> C -> dtor thunk",
          len(callsD) == 3 and callsD[0][1] == "0x353fd5cc"
          and callsD[1][1] == "0x3516ab20" and callsD[2][1] == "0x354bd8b5")

    # E. thunks
    for th, iat in THUNKS:
        blob = data[va2off(th, secs_x):va2off(th, secs_x) + 6]
        check(f"thunk 0x{th:08X} == jmp [0x{iat:08X}]",
              blob[0] == 0xFF and blob[1] == 0x25 and struct.unpack("<I", blob[2:6])[0] == iat)

    # F. relocs completas
    ents = reloc_entries_all(data)
    check(f"relocs parseadas (todos los bloques): {len(ents)}", len(ents) > 290000)
    for cv, cl, name in [(CAVE_A_VA, CAVE_A_LEN, "CAVE_A"), (CAVE_D_VA, CAVE_D_LEN, "CAVE_D")]:
        hits = [(r, t) for r, t in ents if cv - BASE <= r < cv - BASE + cl]
        check(f"0 relocs en {name}", not hits)
    for sv, _, _ in SITES:
        hits = [(r, t) for r, t in ents if sv - BASE <= r < sv - BASE + 5]
        check(f"0 relocs en site 0x{sv:08X}", not hits)
    # el bloque final (pagina .exp2 0x9A9000) FUE parseado
    page_ents = [r for r, t in ents if 0x9A9000 <= r < 0x9AC000]
    check(f"bloque final pagina .exp2 parseado ({len(page_ents)} entries)", len(page_ents) >= 180)

    # G. vista loader
    exp2 = [s for s in secs if s[0] == ".exp2"][0]
    name_, eva, evsz, erptr, ersz, ech = exp2
    check(".exp2 header: VirtualSize extendida a 0x12600", struct.unpack_from("<I", data, 0x290)[0] == NEW_VSZ)
    check(".exp2 header: SizeOfRawData extendida a 0x12600", struct.unpack_from("<I", data, 0x298)[0] == NEW_VSZ)
    rel = CAVE_A_VA - BASE - eva
    check("caves dentro del nuevo VirtualSize", 0 <= rel < NEW_VSZ)
    check(".exp2 X", bool(ech & 0x20000000))
    check("SizeOfImage cubre la extension",
          0x9A9000 + NEW_VSZ <= pe.OPTIONAL_HEADER.SizeOfImage)
    mem = bytearray(pe.OPTIONAL_HEADER.SizeOfImage)
    mem[0:pe.OPTIONAL_HEADER.SizeOfHeaders] = data[0:pe.OPTIONAL_HEADER.SizeOfHeaders]
    for nm, vaddr, vsz, rptr, rsz, ch in secs:
        n = min(rsz, vsz)
        if nm == ".exp2":
            n = NEW_VSZ   # el raw del BUILD llega a 0x12600 (archivo extendido)
        if n:
            mem[vaddr:vaddr + n] = data[rptr:rptr + n]
    for cv, cl, name, cfile in [(CAVE_A_VA, CAVE_A_LEN, "CAVE_A", CAVE_A_FILE),
                                (CAVE_D_VA, CAVE_D_LEN, "CAVE_D", CAVE_D_FILE)]:
        blob = bytes(mem[cv - BASE: cv - BASE + cl])
        same = blob == data[cfile:cfile + cl]
        check(f"vista loader: {name} intacto en memoria mapeada", same)

    # H. causa raiz: pool intacto + zona virgen
    check("POOL DE NODOS 0x9A9B00-0x9AA000 INTACTO byte a byte vs retail",
          data[POOL_OFF_LO:POOL_OFF_HI] == dret[POOL_OFF_LO:POOL_OFF_HI])
    check("stubs v37 (0x9A9A61-0x9A9AEE) intactos vs v38",
          data[STUBS37_LO:STUBS37_HI] == d38[STUBS37_LO:STUBS37_HI])
    hits = 0
    for va in range(0x359BB400, 0x359BC000, 4):
        if struct.pack("<I", va) in data[:len(data)]:
            # los caves NO contienen VA absolutos (position-independent) —
            # un hit aqui seria una referencia externa
            if not (CAVE_A_FILE <= data.find(struct.pack("<I", va)) < CAVE_D_FILE + CAVE_D_LEN):
                hits += 1
    check("CERO referencias a la zona nueva en todo el archivo", hits == 0, f"{hits}")

    # I. multiplicadores
    offA_mult = CAVE_A_FILE + (0x359BB45B - CAVE_A_VA) + 1   # push imm32 @0x359BB45B
    offD_mult = CAVE_D_FILE + (0x359BB49C - CAVE_D_VA) + 1
    for off, label in [(offA_mult, "CAVE_A"), (offD_mult, "CAVE_D")]:
        got = struct.unpack("<f", data[off:off + 4])[0]
        check(f"multiplicador {label} @0x{off:X} == {mult}", abs(got - mult) < 1e-9, f"{got}")

    # J. checksum
    lf = pe.DOS_HEADER.e_lfanew
    check("checksum campo == 0 (como v38)", struct.unpack_from("<I", data, lf + 88)[0] == 0)

    n = sum(1 for x in R_ if x)
    print(f"\n=== {tag}: {n}/{len(R_)} PASS ===")
    assert n == len(R_)

print("\nTODAS LAS VERIFICACIONES PASS")
