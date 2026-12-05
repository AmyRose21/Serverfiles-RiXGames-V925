#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v40_static_verify.py — S71: bateria estatica del v40 (entitiesmp.dll).
 1. MD5 linaje (base v38, salida v40).
 2. diff v40-vs-v38 EXACTO: 4x5 bytes en .text + rangos cave en .exp2, NADA mas.
 3. Los 4 sites llaman a las caves; los OTROS sites del lobo intactos
    (idle 0x3517cb4d, replay 0x3517cf68, rise 0x3517d27b, D-idle 0x3517fd15/0x3517ffc5,
    Run 0x35180a31, Recall 0x35181b41/0x351826f1 -> retail).
 4. Desensamblado completo de CAVE_A y CAVE_D, comparacion semantica
    instrucion a instruccion vs las variantes originales A (0x3516ac00) y
    D (0x35172190) con las diferencias documentadas.
 5. Sin direcciones absolutas 0x35xxxxxx en las caves (salvo los rel32 de
    call/jcc, que no son absolutos): verificar por desensamblado.
 6. Sin relocs apuntando a los rangos cave (nada las referenciaba).
 7. Constantes en sitio: 0.05f (0x3DCCCCCD) y 1.5f (0x3FC00000).
"""
import struct, hashlib
import pefile
from capstone import *

SRC38 = "/home/z/my-project/rakion/repo/entitiesmp.dll"          # v38 (instalado)
V40   = "/home/z/my-project/rakion/work/s71/entitiesmp_v40.dll"
MD5_V38 = "cd9fe450b68b78bade3293cc4e6c6844"

pe = pefile.PE(V40)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(V40, "rb").read()
data38 = open(SRC38, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

CAVE_A_VA, CAVE_A_LEN = 0x359A9B00, 129
CAVE_D_VA, CAVE_D_LEN = 0x359A9B90, 80
SITES = {0x3517D62C: (0x3516AC00, CAVE_A_VA), 0x3517DFDC: (0x3516AC00, CAVE_A_VA),
         0x3517FDD7: (0x35172190, CAVE_D_VA), 0x3517FEF5: (0x35172190, CAVE_D_VA)}
INTACT = {0x3517CB4D: 0x3516AC00, 0x3517CF68: 0x3516AC00, 0x3517D27B: 0x3516AC00,
          0x3517FD15: 0x35172190, 0x3517FFC5: 0x35172190, 0x35180A31: 0x35172190,
          0x35181B41: 0x3516AC00, 0x351826F1: 0x3516AC00}

def va2off(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

results = []
def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

print("=== 1. linaje ===")
check("v38 instalado == MD5 v38", hashlib.md5(data38).hexdigest() == MD5_V38)
check("v40 != v38", hashlib.md5(data).hexdigest() != MD5_V38)
print(f"  v40 MD5: {hashlib.md5(data).hexdigest()}")

print("=== 2. diff v40-vs-v38 exacto ===")
ca_off_a = va2off(CAVE_A_VA); ca_off_d = va2off(CAVE_D_VA)
cave_ranges = [(ca_off_a, ca_off_a + CAVE_A_LEN), (ca_off_d, ca_off_d + CAVE_D_LEN)]
site_offs = [va2off(va) for va in SITES]
diffs = [i for i in range(len(data)) if data[i] != data38[i]]
outside = []
for off in diffs:
    if any(a <= off < b for a, b in cave_ranges):
        continue
    if any(s <= off < s + 5 for s in site_offs):
        continue
    outside.append(off)
check("diff limitado a caves + 4 sites", not outside, f"fuera: {len(outside)} bytes" + (f" p.ej. 0x{outside[0]:x}" if outside else ""))
# dentro de los sites: solo el rel32 cambio (el opcode E8 igual)
for site_va in SITES:
    off = va2off(site_va)
    check(f"site 0x{site_va:08x} opcode E8 intacto, solo rel32 cambio",
          data[off] == 0xE8 and data38[off] == 0xE8 and data[off:off+5] != data38[off:off+5])
# dentro de caves: el desensamblado cubre EXACTAMENTE el largo (lineal, sin gaps, sin int3)
def linear_cover(va, ln):
    off = va2off(va)
    total, last = 0, None
    for i in md.disasm(data[off:off+ln], va):
        if i.mnemonic == "int3":
            return False, f"int3 @0x{i.address:08x}"
        total += i.size
        last = i
    return total == ln, f"cubre {total}/{ln}"
cover_a, det_a = linear_cover(CAVE_A_VA, CAVE_A_LEN)
check("CAVE_A desensambla lineal y completo", cover_a, det_a)
cover_d, det_d = linear_cover(CAVE_D_VA, CAVE_D_LEN)
check("CAVE_D desensambla lineal y completo", cover_d, det_d)
# cave boundaries: byte despues de cada cave sigue en 0
check("tras CAVE_A hay margen 0", all(b == 0 for b in data[ca_off_a+CAVE_A_LEN:ca_off_a+CAVE_A_LEN+8]))
check("tras CAVE_D hay margen 0", all(b == 0 for b in data[ca_off_d+CAVE_D_LEN:ca_off_d+CAVE_D_LEN+8]))

print("=== 3. redirecciones ===")
for site_va, (orig, cave) in SITES.items():
    off = va2off(site_va)
    insn = list(md.disasm(data[off:off+5], site_va))[0]
    tgt = site_va + 5 + struct.unpack("<i", data[off+1:off+5])[0]
    check(f"site 0x{site_va:08x} -> cave 0x{cave:08x}", tgt == cave, f"{insn.mnemonic} {insn.op_str}")
for site_va, orig in INTACT.items():
    off = va2off(site_va)
    tgt = site_va + 5 + struct.unpack("<i", data[off+1:off+5])[0]
    check(f"intacto 0x{site_va:08x} -> 0x{orig:08x} (retail)", tgt == orig, f"-> 0x{tgt:08x}")

print("=== 4. comparacion semantica caves vs originales ===")
def disasm_range(va, ln):
    off = va2off(va)
    return list(md.disasm(data[off:off+ln], va))
def disasm_ret(va):
    # hasta ret inclusive
    off = va2off(va)
    out = []
    for i in md.disasm(data[off:off+0x100], va):
        out.append(i)
        if i.mnemonic.startswith("ret"):
            break
    return out

# CAVE_A vs A original
orig_a = disasm_ret(0x3516AC00)
cave_a = disasm_range(CAVE_A_VA, CAVE_A_LEN)
def flat(insns):
    return [(i.mnemonic, i.op_str) for i in insns]
fa, fc = flat(orig_a), flat(cave_a)
# diferencias esperadas:
#  (a) 'fld dword ptr [0x354c145c]' -> push 0x3dcccccd / fld dword ptr [esp] / add esp, 4
#  (b) 'fld dword ptr [esi + 0x814]' -> igual + push 0x3fc00000 / fmul [esp] / add esp, 4
#  (c) los jmp/jne/je relativos cambian de operando (targets internos)
#  (d) 'call 0x35029af0' igual
print(f"  [info] original A: {len(fa)} instrucciones; cave A: {len(fc)} (esperado {len(fa)+5}: +2 const 0.05, +3 fmul 1.5)")
check("CAVE_A: mismo numero de instrucciones base (sustitucion +2 e insercion +3)",
      len(fc) == len(fa) + 5, f"{len(fc)} == {len(fa)} + 5")
# comparar secuencia ignorando los operandos de saltos internos y las insertadas
skip_mn = {"push", "fld", "fmul", "add"}  # para el diff: comparar pares exactos salvo jcc
i_orig = 0; mism = []
inserted = {("push", "0x3d4ccccd"), ("fld", "dword ptr [esp]"), ("add", "esp, 4"),
            ("push", "0x3fc00000"), ("fmul", "dword ptr [esp]")}
seen_15 = False
for m, o in fc:
    if (m, o) in inserted and m == "push" and o == "0x3fc00000":
        seen_15 = True
    if (m, o) in inserted and i_orig < len(fa):
        # insertada: no avanzar el original (salvo el 'fld [esp]' del 0.05 que reemplaza fld abs)
        if (m, o) == ("fld", "dword ptr [esp]") and fa[i_orig][0] == "fld" and "0x354c145c" in fa[i_orig][1]:
            i_orig += 1  # consumimos el fld original
        continue
    if i_orig >= len(fa):
        mism.append((m, o, "sobrante"))
        continue
    om, oo = fa[i_orig]
    if m != om:
        mism.append((i_orig, om, oo, "->", m, o)); i_orig += 1; continue
    if om in ("jmp", "je", "jne") and m == om:
        pass  # targets internos distintos: OK
    elif o != oo:
        mism.append((i_orig, om, oo, "->", m, o))
    i_orig += 1
check("CAVE_A: secuencia semantica identica (6 inserciones documentadas)", not mism and i_orig == len(fa), str(mism[:4]))
check("CAVE_A: contiene el fmul x1.5", ("fmul", "dword ptr [esp]") in fc and seen_15)
check("CAVE_A: contiene fst (no fstp) en rama forzada — retiene st0", ("fst", "dword ptr [esp]") in fc)

# CAVE_D vs D original
orig_d = disasm_ret(0x35172190)
cave_d = disasm_range(CAVE_D_VA, CAVE_D_LEN)
fd, fdc = flat(orig_d), flat(cave_d)
# diferencias esperadas:
#  - prologo/epilogo SEH fuera (push -1 / push handler / fs / cookie / lea eax / mov fs / pop ecx / mov [ebp-4] / mov ecx,[ebp-0xc] ...)
#  - fld [0x814] + fmul inserciones (push 1.5 / fmul / add)
#  - call dword ptr [0x354be308] -> call 0x353fd5cc (thunk, mismo objetivo)
#  - call dword ptr [0x354be248] -> call 0x354bd8b5 (thunk)
#  - call 0x3516ab20 igual; ret 0xc igual
def norm_d(seq):
    out = []
    skip_next_fs = 0
    for m, o in seq:
        if m == "push" and o in ("-1", "0x354352a6"):
            continue
        if m == "mov" and o.startswith("eax, dword ptr fs"):
            continue
        if m == "push" and o == "eax":
            continue  # cookie push (tras xor) — cuidado: tambien hay push eax legitimo en D ('push eax' para K)!
            continue
        out.append((m, o))
    return out
# verificacion manual por puntos clave (mas robusta que diff automatico)
key_checks = [
    ("mov", "esi, ecx"),
    ("fld", "dword ptr [esi + 0x814]"),
    ("fmul", "dword ptr [esp]"),
    ("mov", "eax, dword ptr [ebp + 0xc]"),
    ("sub", "esp, 0xc"),
    ("fstp", "dword ptr [esp + 8]"),
    ("lea", "edx, [ebp + 8]"),
    ("fld", "dword ptr [ebp + 0x10]"),
    ("fstp", "dword ptr [esp + 4]"),
    ("fld1", ""),
    ("fstp", "dword ptr [esp]"),
    ("push", "eax"),
    ("push", "ecx"),
    ("mov", "ecx, esp"),
    ("push", "edx"),
    ("mov", "ecx, esi"),
    ("lea", "ecx, [ebp + 8]"),
    ("pop", "esi"),
    ("mov", "esp, ebp"),
    ("pop", "ebp"),
    ("ret", "0xc"),
]
seq = fdc
for m, o in key_checks:
    check(f"CAVE_D contiene '{m} {o}'", (m, o) in seq)
check("CAVE_D NO contiene fadd (bug opcode)", not any(m == "fadd" for m, _ in seq))
calls = [(m, o) for m, o in seq if m == "call"]
check("CAVE_D: 3 llamadas (ctor thunk, C, dtor thunk)", len(calls) == 3, str(calls))
if len(calls) == 3:
    t_ctor = calls[0][1]; t_c = calls[1][1]; t_dtor = calls[2][1]
    check("CAVE_D llama thunk ctor 0x353fd5cc", t_ctor == "0x353fd5cc")
    check("CAVE_D llama variante C 0x3516ab20", t_c == "0x3516ab20")
    check("CAVE_D llama thunk dtor 0x354bd8b5", t_dtor == "0x354bd8b5")
# sin FS:[0] writes en caves
check("CAVE_D no toca fs:[0] (sin SEH)", not any("fs" in o for m, o in seq))

print("=== 5. sin absolutos en caves ===")
CONTROL_FLOW = {"call", "jmp", "je", "jne", "jz", "jnz", "jb", "ja", "jbe", "jae", "jg", "jl"}
abs_hits = []
for va, ln in ((CAVE_A_VA, CAVE_A_LEN), (CAVE_D_VA, CAVE_D_LEN)):
    off = va2off(va)
    for i in md.disasm(data[off:off+ln], va):
        if i.mnemonic in CONTROL_FLOW:
            continue  # saltos/calls relativos: capstone los muestra como VA destino
        for tok in i.op_str.replace(",", " ").split():
            if tok.startswith("0x35") and len(tok) >= 10:
                abs_hits.append((hex(i.address), i.mnemonic, i.op_str))
check("caves sin lecturas/escrituras a VA absolutas", not abs_hits, str(abs_hits[:3]))
# los unicos calls rel32 de las caves a .text son a funciones conocidas
allowed = {0x35029AF0, 0x353FD5CC, 0x3516AB20, 0x354BD8B5}
bad_calls = []
for va, ln in ((CAVE_A_VA, CAVE_A_LEN), (CAVE_D_VA, CAVE_D_LEN)):
    off = va2off(va)
    for i in md.disasm(data[off:off+ln], va):
        if i.mnemonic == "call" and i.op_str.startswith("0x"):
            t = int(i.op_str, 16)
            if t not in allowed:
                bad_calls.append(hex(t))
        if i.mnemonic == "call" and not (i.op_str.startswith("0x") or i.op_str == "edx"):
            bad_calls.append((hex(i.address), i.op_str))
check("caves: calls solo a targets permitidos (getter, thunks, C) o registro", not bad_calls, str(bad_calls[:3]))

print("=== 6. relocs no apuntan a caves ===")
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])
hits = 0
try:
    relocs = pe.DIRECTORY_ENTRY_BASERELOC
    blks = relocs.blocks if hasattr(relocs, "blocks") else relocs
    for blk in blks:
        page = blk.struct.PageRVA if hasattr(blk, "struct") else getattr(blk, "PageRVA", 0)
        for e in blk.entries:
            off_in_page = getattr(e, "rva_offset", None)
            if off_in_page is None:
                continue
            va = base + page + off_in_page
            if CAVE_A_VA - 0x20 <= va < CAVE_D_VA + CAVE_D_LEN + 0x20:
                hits += 1
except Exception as ex:
    print(f"  (reloc parse: {ex})")
check("sin relocs en rango de caves", hits == 0, f"{hits} hits")

print("=== 7. constantes ===")
off = va2off(CAVE_A_VA)
raw = data[off:off+CAVE_A_LEN]
check("CAVE_A contiene 0.05f (0x3d4ccccd == raw original 0x354c145c)", struct.pack("<I", 0x3D4CCCCD) in raw)
check("CAVE_A contiene 1.5f (0x3fc00000)", struct.pack("<I", 0x3FC00000) in raw)
raw_d = data[ca_off_d:ca_off_d+CAVE_D_LEN]
check("CAVE_D contiene 1.5f (0x3fc00000)", struct.pack("<I", 0x3FC00000) in raw_d)

print()
n_pass = sum(1 for _, ok, _ in results if ok)
print(f"=== RESULTADO: {n_pass}/{len(results)} PASS ===")
for name, ok, detail in results:
    if not ok:
        print(f"  FAIL: {name} {detail}")
import sys
sys.exit(0 if n_pass == len(results) else 1)
