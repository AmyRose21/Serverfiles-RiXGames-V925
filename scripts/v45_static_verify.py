#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v45_static_verify.py — S75: bateria estatica COMPLETA para v45 (GHOSTFIX).
Sobre los bytes REALES del archivo:
  A. geometria/PE: base v44 MD5, file 0x6EFC00, .exp2 0x13000, loader view
  B. CAVE_C_NDEDUP: decodifica lineal; SIN llamada a IsAnimationPlaying
     (thunk 0x353fd9bc o IAT 0x354be5c4); CON los 2 guards hopGet; los 3
     thunks correctos (CTString-copy 0x353fd5cc, NewClearState 0x353fd9b6,
     CTString-dtor 0x354bd8b5); GetAnimID 0x3515ef30; hopGet 0x35029af0 x2;
     sin absolutos; sin int3; constante 0.05f inmediata
  C. CAVE_D_ANGEL: decodifica lineal; gate 0x9C; delta EIP resuelve EXACTO al
     dword MULT angel (0x359BB668 = 1.35f); tail-jmp al wrapper D retail
     0x35172190; sin absolutos (salvo via thunks)
  D. sites: 0x351A96C7 + 0x351A9940 -> CAVE_D_ANGEL; contexto intacto;
     King_Attack sites 0x351A9807/0x351A9A05 + Idle/Run del boss + TODOS los
     sites D de los retail knights (0x351dc135..0x351e0f2c) y del lobo
     (0x3517fd15/0x3517ffc5/0x35180a31...) SIGUEN -> wrapper retail
  E. CAVE_D interno: e8 -> CAVE_C_NDEDUP; el resto de CAVE_D byte-identico
  F. los stores [0x39d0] del golpe del lobo INTACTOS (d9 9e d0 39 00 00)
  G. todo v44 byte-identico: caves lobo/angel/timers, pool, stubs, header
  H. relocs completas: 0 en caves/sites nuevos; dir .reloc sin cambios
  I. 0 dwords absolutos apuntando a la cola nueva
  J. thunks verificados en .text (ff 25 + IAT real)
"""
import struct, hashlib, sys
import pefile, capstone

BASE = "/home/z/my-project/work/s74/entitiesmp_v44.dll"
V45 = "/home/z/my-project/work/s75/entitiesmp_v45.dll"

CAVE_C_VA, CAVE_DA_VA = 0x359BBC00, 0x359BBE00
MULT_ANGEL_VA = 0x359BB668
THUNK_CTSTR_COPY, THUNK_NEWCLEAR, THUNK_CTSTR_DTOR = 0x353FD5CC, 0x353FD9B6, 0x354BD8B5
THUNK_ISANIMPLAY = 0x353FD9BC
HOPGET, GETANIMID = 0x35029AF0, 0x3515EF30
RETAIL_D = 0x35172190
SITES_BOSS = {0x351A96C7: CAVE_DA_VA, 0x351A9940: CAVE_DA_VA}
UNTOUCHED_D_SITES = [0x351A9807, 0x351A9A05, 0x351A9605, 0x351A9B31, 0x351AAB61,
                     0x351B60A5, 0x351DC135, 0x351DC1F2, 0x351DC317, 0x351DC445,
                     0x351DC4E5, 0x351DC611, 0x351DC6BC, 0x351DD111, 0x351E0E81,
                     0x351E0F2C, 0x3517FD15, 0x3517FFC5, 0x35180A31, 0x35184760]
WOLF_39D0_STORES = [0x3517FDFC, 0x3517FF34]

base = open(BASE, "rb").read()
data = open(V45, "rb").read()
pe = pefile.PE(data=data)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def va2off(va):
    for s in pe.sections:
        b = s.VirtualAddress + pe.OPTIONAL_HEADER.ImageBase
        if b <= va < b + max(s.Misc_VirtualSize, s.SizeOfRawData):
            if va - b < s.SizeOfRawData:
                return s.PointerToRawData + (va - b)
    return None

PASS = FAIL = 0
def check(cond, msg):
    global PASS, FAIL
    if cond: PASS += 1; print(f"  [PASS] {msg}")
    else: FAIL += 1; print(f"  [FAIL] {msg}")

print(f"base v44 MD5 {hashlib.md5(base).hexdigest()} size {hex(len(base))}")
print(f"v45   MD5 {hashlib.md5(data).hexdigest()} size {hex(len(data))}")

# --- A ---
check(hashlib.md5(base).hexdigest() == "ca2a2d8e9a85cfe8078586474273f408", "A1 base = v44")
check(len(data) == 0x6EFC00, f"A1 file 0x6EFC00 ({hex(len(data))})")
exp2 = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".exp2"][0]
check(exp2.Misc_VirtualSize == 0x13000 and exp2.SizeOfRawData == 0x13000, "A2 .exp2 0x13000")
img_end = pe.OPTIONAL_HEADER.ImageBase + pe.OPTIONAL_HEADER.SizeOfImage
check(CAVE_DA_VA + 0x200 <= img_end, f"A2 SizeOfImage cubre ({hex(img_end)})")
check(va2off(CAVE_C_VA) == 0x6EF800 and va2off(CAVE_DA_VA) == 0x6EFA00, "A3 loader view")

# --- B: CAVE_C_NDEDUP ---
o = va2off(CAVE_C_VA)
blob = data[o:o+0x200]
# hasta el ret (0xC2 14 00) y padding
ins = list(md.disasm(blob[:0x200], CAVE_C_VA))
ret_idx = next(i for i, x in enumerate(ins) if x.mnemonic == "ret")
cave_ins = ins[:ret_idx+1]
cave_blob = blob[:cave_ins[-1].address + cave_ins[-1].size - CAVE_C_VA]
print(f"  CAVE_C_NDEDUP: {len(cave_blob)}B, {len(cave_ins)} insns")
calls = [(i.mnemonic, i.op_str) for i in cave_ins if i.mnemonic == "call"]
call_tgts = [int(op, 16) for m, op in calls if op.startswith("0x")]
check(all(b == 0 for b in blob[len(cave_blob):0x200]), "B cola tras CAVE_C en ceros")
check(THUNK_ISANIMPLAY not in call_tgts and 0x3516AB20 not in call_tgts,
      f"B SIN IsAnimationPlaying ni C retail: {[hex(t) for t in call_tgts]}")
check(THUNK_CTSTR_COPY in call_tgts and THUNK_NEWCLEAR in call_tgts and THUNK_CTSTR_DTOR in call_tgts,
      "B los 3 thunks correctos")
check(call_tgts.count(HOPGET) == 2, "B hopGet x2 (locks freeze/stun conservados)")
check(GETANIMID in call_tgts, "B GetAnimID presente")
check(cave_ins[-1].op_str == "0x14", "B ret 0x14 (firma thiscall identica)")
check(bytes.fromhex("68cdcc4c3d") in cave_blob, "B constante 0.05f como inmediato")
abs_hits = [struct.unpack_from("<I", cave_blob, i)[0] for i in range(len(cave_blob)-3)
            if 0x35000000 <= struct.unpack_from("<I", cave_blob, i)[0] < 0x35A00000]
check(not abs_hits, f"B 0 absolutos ({[hex(a) for a in abs_hits]})")
check(not any(i.mnemonic.startswith("int") for i in cave_ins), "B sin int3 (como instruccion)")

# --- C: CAVE_D_ANGEL ---
o2 = va2off(CAVE_DA_VA)
blob2 = data[o2:o2+0x200]
ins2_all = list(md.disasm(blob2[:0x200], CAVE_DA_VA))
last = next(i for i, x in enumerate(ins2_all) if x.mnemonic == "ret")
cave2_ins = ins2_all[:last+1]
cave2_blob = blob2[:cave2_ins[-1].address + cave2_ins[-1].size - CAVE_DA_VA]
print(f"  CAVE_D_ANGEL: {len(cave2_blob)}B, {len(cave2_ins)} insns")
gate_ok = any(i.mnemonic == "cmp" and "0x38ac" in i.op_str and "0x9c" in i.op_str
              for i in ins2_all)
check(gate_ok, "C gate [esi+0x38ac]==0x9C")
jmps = [i for i in ins2_all if i.mnemonic == "jmp" and i.op_str.startswith("0x")]
check(len(jmps) == 1 and int(jmps[0].op_str, 16) == RETAIL_D,
      f"C tail-jmp al wrapper D retail ({jmps[0].op_str if jmps else '??'})")
# delta EIP: mov eax,[eax+disp] tras call $+5; pop eax
mov = next(i for i in ins2_all if i.mnemonic == "mov" and i.op_str.startswith("eax, dword ptr [eax"))
disp_raw = struct.unpack("<i", cave2_blob[mov.address - CAVE_DA_VA + 2:
                                          mov.address - CAVE_DA_VA + 6])[0]
pop_addr = mov.address - 1  # pop eax (1B) justo antes del mov
check(pop_addr + disp_raw == MULT_ANGEL_VA,
      f"C delta EIP {disp_raw:+d} resuelve EXACTO al dword MULT 0x359BB668")
mv = struct.unpack_from("<f", data, va2off(MULT_ANGEL_VA))[0]
check(abs(mv - 1.35) < 1e-6, f"C dword MULT = {mv}")
call_tgts_da = [int(i.op_str, 16) for i in ins2_all
                if i.mnemonic == "call" and i.op_str.startswith("0x")]
check(CAVE_C_VA in call_tgts_da and THUNK_CTSTR_COPY in call_tgts_da
      and THUNK_CTSTR_DTOR in call_tgts_da,
      "C calls -> CAVE_C_NDEDUP + thunks")
check(cave2_ins[-1].op_str == "0xc", "C ret 0xc (firma D identica)")
abs2 = [struct.unpack_from("<I", cave2_blob, i)[0] for i in range(len(cave2_blob)-3)
        if 0x35000000 <= struct.unpack_from("<I", cave2_blob, i)[0] < 0x35A00000]
check(not abs2, f"C 0 absolutos ({[hex(a) for a in abs2]})")
check(all(b == 0 for b in blob2[jmps[0].address + 5 - CAVE_DA_VA:0x200]),
      "C cola tras el jmp retail en ceros")

# --- D: sites ---
for site, tgt in SITES_BOSS.items():
    off = va2off(site)
    b = data[off:off+5]
    t = site + 5 + struct.unpack("<i", b[1:5])[0]
    check(b[0] == 0xE8 and t == tgt, f"D site {hex(site)} -> {hex(t)} (CAVE_D_ANGEL)")
    check(data[off-0x10:off] == base[off-0x10:off] and
          data[off+5:off+0x15] == base[off+5:off+0x15], f"D {hex(site)} contexto intacto")
ok = True
for s in UNTOUCHED_D_SITES:
    off = va2off(s)
    if data[off:off+5] != b"\xE8" + struct.pack("<i", RETAIL_D - (s+5)):
        ok = False; print(f"       tocado: {hex(s)}")
check(ok, f"D los otros {len(UNTOUCHED_D_SITES)} sites D (King/Idle/Run/knights/lobo) intactos -> retail D")

# --- E: CAVE_D interno ---
off = va2off(0x359BB4CC)
b = data[off:off+5]
t = 0x359BB4CC + 5 + struct.unpack("<i", b[1:5])[0]
check(b[0] == 0xE8 and t == CAVE_C_VA, f"E CAVE_D interno -> CAVE_C_NDEDUP ({hex(t)})")
caved = data[va2off(0x359BB400):va2off(0x359BB400)+0x90]
caved_base = base[va2off(0x359BB400):va2off(0x359BB400)+0x90]
diffs = [i for i in range(len(caved)) if caved[i] != caved_base[i]]
check(set(diffs) <= set(range(0x3B, 0x40)), f"E CAVE_D solo el rel32 interno ({diffs})")

# --- F: stores [0x39d0] intactos ---
ok = all(data[va2off(s):va2off(s)+6] == bytes.fromhex("d99ed0390000") for s in WOLF_39D0_STORES)
check(ok, "F stores [0x39d0] del golpe del lobo INTACTOS (fuera de alcance)")

# --- G: v44 intacto (excepto el rel32 interno de CAVE_D — el cambio E intencional) ---
CD_INT = va2off(0x359BB4CC)
masked = bytearray(data[0x6EF000:0x6EF800])
masked[CD_INT-0x6EF000:CD_INT-0x6EF000+5] = base[CD_INT:CD_INT+5]
check(bytes(masked) == base[0x6EF000:0x6EF800],
      "G caves v41/v42/timers v44 byte-identicos (salvo el E8 interno de CAVE_D)")
check(data[0x6DD660:0x6DDFF0] == base[0x6DD660:0x6DDFF0], "G pool+stubs intactos")

# --- H: relocs ---
reloc_sec = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".reloc"][0]
r, r_end = reloc_sec.PointerToRawData, reloc_sec.PointerToRawData + reloc_sec.SizeOfRawData
rva_relocs = set()
while r < r_end - 8:
    page, blk = struct.unpack_from("<II", data, r)
    if blk == 0: break
    for k in range(r+8, r+blk, 2):
        e = struct.unpack_from("<H", data, k)[0]
        if e >> 12: rva_relocs.add(page + (e & 0xFFF))
    r += blk
bad = [x for x in rva_relocs
       if CAVE_C_VA-0x35000000 <= x <= CAVE_DA_VA-0x35000000+0x200]
for s in SITES_BOSS: bad += [x for x in rva_relocs if x == s-0x35000000]
check(not bad, f"H 0 relocs en caves/sites ({len(rva_relocs)} parseadas)")
check(struct.unpack_from("<I", data, 0x1B4)[0] == struct.unpack_from("<I", base, 0x1B4)[0] and
      struct.unpack_from("<I", data, 0x1B8)[0] == struct.unpack_from("<I", base, 0x1B8)[0],
      "H dir .reloc sin cambios")

# --- I: absolutos -> cola nueva ---
refs = sum(1 for i in range(len(data)-3)
           if CAVE_C_VA <= struct.unpack_from("<I", data, i)[0] < CAVE_DA_VA + 0x200)
check(refs == 0, f"I 0 dwords absolutos -> cola nueva ({refs})")

# --- J: thunks reales ---
for name, va, iat in (("CTString-copy", THUNK_CTSTR_COPY, 0x354BE308),
                      ("NewClearState", THUNK_NEWCLEAR, 0x354BE5C0),
                      ("CTString-dtor", THUNK_CTSTR_DTOR, 0x354BE248)):
    off = va2off(va)
    exp = b"\xFF\x25" + struct.pack("<I", iat)
    check(data[off:off+6] == exp, f"J thunk {name} real ({data[off:off+6].hex()})")

print(f"\n===== TOTAL: {PASS} PASS / {FAIL} FAIL =====")
sys.exit(1 if FAIL else 0)
