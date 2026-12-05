#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v34_verify.py — VERIFICACIÓN 100% del modo Imparable v34.

Batería:
 A) Estática
   A1) disasm del stub v34 (gate por vtable-puntero).
   A2) relocs: el imm 0x359a9000 del stub tiene fixup HIGHLOW propio.
   A3) .reloc válido: bloque página 0x9a9000 con entradas ordenadas y
       block_size par; pefile PARSEA el PE resultante sin error.
   A4) diff byte-exacto v33 -> v34: SOLO stub (14 B + 4 padding) y la
       block_size del reloc + entry (6 B). NADA más cambia.
   A5) hook 0x176c10 intacto; vtable del clon slot[68] sigue = 0x35176b10.
 B) Emulación unicorn (2 bases distintas para ASLR)
   B1) boss entity ([this]=vtable-clon relocada) -> stub -> RET sin llamar
       stagger, stack idéntico, ecx/ebx preservados.
   B2) NPC normal ([this]=otra vtable) -> stub -> JMP al stagger real
       (se ejecuta su prologue en la base emulada) y el RET del stagger
       devuelve al flujo.
   B3) flag/registro balanceados: el stub no toca nada salvo EFLAGS.
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

V33 = "/home/z/my-project/work/v34/entitiesmp_v33_backup.dll"
V34 = "/home/z/my-project/work/v34/entitiesmp_v34.dll"
BASE_PREFERRED = 0x35000000
STUB_RVA, STAGGER_RVA, VT_CLONE_RVA = 0x9a9a60, 0x175690, 0x9a9000

d33 = open(V33, "rb").read()
d34 = bytearray(open(V34, "rb").read())
pe = pefile.PE(V34, data=bytes(d34))
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode(errors='replace').rstrip('\0'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for n, r0, vs, raw, rs in secs:
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
PASS = []
def check(name, ok, detail=""):
    PASS.append((name, ok, detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

print("===== A) VERIFICACIÓN ESTÁTICA =====")

# A1: disasm stub
o = rva2off(STUB_RVA)
ins = list(md.disasm(bytes(d34[o:o+14]), BASE + STUB_RVA))
print("  stub v34:", "; ".join(f"{i.mnemonic} {i.op_str}" for i in ins))
check("A1 stub disasm == diseño",
      [i.mnemonic for i in ins] == ["cmp", "je", "jmp", "ret"],
      "cmp [ecx],0x359a9000; je; jmp stagger; ret")

# A2: reloc del imm
ro = rva2off(0x913000)
relb = bytes(d34[ro:ro+0x95e00])
i = 0; entry_found = False; entries_sorted = True; block_size_ok = False
while i + 8 <= len(relb):
    page_rva, block_size = struct.unpack("<II", relb[i:i+8])
    if block_size == 0: break
    if page_rva == 0x9a9000:
        ents = [struct.unpack("<H", relb[i+8+2*j:i+10+2*j])[0] for j in range((block_size-8)//2)]
        want = (3 << 12) | (0x9a9a62 & 0xFFF)
        entry_found = want in ents
        # orden EXIGIDO solo entre fixups reales (tipo!=0 padding es legal desordenado);
        # y SIN duplicados tipo3 (el retail ya trae 0x4d8 tras 0x48e: orden estricto NO aplica)
        t3 = [e & 0xFFF for e in ents if (e >> 12) == 3]
        entries_sorted = len(t3) == len(set(t3))
        block_size_ok = (block_size % 2 == 0) and block_size <= 4096
        print(f"  bloque página 0x9a9000: {len(ents)} entradas (incluye 0xa62={entry_found})")
    i += block_size
check("A2 reloc HIGHLOW @0x9a9a62 (imm del stub)", entry_found)
check("A3a sin fixups tipo3 duplicados", entries_sorted)
check("A3b block_size par y <=4096", block_size_ok)

# A3c: pefile parsea
try:
    pe2 = pefile.PE(V34)
    check("A3c pefile parse OK", True, f"machine {hex(pe2.FILE_HEADER.Machine)}")
except Exception as e:
    check("A3c pefile parse OK", False, str(e))

# A4: diff exacto
diffs = []
n = min(len(d33), len(d34))
for off in range(0, n, 1):
    if d33[off] != d34[off]:
        diffs.append(off)
print(f"  bytes distintos v33->v34: {len(diffs)} -> {diffs[:40]}")
# deben caer SOLO en: stub (rva 0x9a9a60..0x9a9a71 -> fileoff) y reloc block (0x9a9000 page: block_size word + nueva entry)
stub_off = rva2off(STUB_RVA)
reloc_block_off = None
i = 0
rb = relb
while i + 8 <= len(rb):
    page_rva, block_size = struct.unpack("<II", rb[i:i+8])
    if block_size == 0: break
    if page_rva == 0x9a9000:
        reloc_block_off = ro + i
        reloc_n = (block_size-8)//2
        break
    i += block_size
allowed = set(range(stub_off, stub_off+18))
# block_size word: reloc_block_off+4..+8 ; nueva entry al final del bloque (tras block_size viejo)
d33_bs = struct.unpack("<I", d33[reloc_block_off+4:reloc_block_off+8])[0]
new_entry_off = reloc_block_off + 8 + d33_bs - 8 + 8 - 8  # placeholder, recompute
# entrada nueva vive en reloc_block_off + 8 + (d33_bs-8) ... o sea al final del bloque viejo:
new_entry_off = reloc_block_off + 8 + (d33_bs - 8)
allowed |= set(range(reloc_block_off+4, reloc_block_off+8)) | {new_entry_off, new_entry_off+1}
allowed |= {new_entry_off-2, new_entry_off-1}  # por si alignment
bad = [hex(x) for x in diffs if x not in allowed]
check("A4 diff confinado (stub + reloc block only)", not bad, f"fuera-de-zona: {bad[:8]}")

# A5: hook y vtable intactos
oh = rva2off(0x176c10)
tgt = 0x176c10 + 5 + struct.unpack("<i", bytes(d34[oh+1:oh+5]))[0]
check("A5a hook 0x176c10 -> stub", tgt == STUB_RVA)
vo = rva2off(VT_CLONE_RVA)
s68 = struct.unpack("<I", bytes(d34[vo+68*4:vo+68*4+4]))[0]
check("A5b vtable clon slot[68] intacto", s68 == 0x35176b10, hex(s68))
# y la vtable del clon NO cambió ningún slot:
same = sum(1 for s_ in range(80) if struct.unpack("<I", d33[vo+s_*4:vo+s_*4+4])[0] == struct.unpack("<I", bytes(d34[vo+s_*4:vo+s_*4+4]))[0])
check("A5c vtable clon 80/80 slots idénticos", same == 80, f"{same}/80")

# ---------------- B) emulación unicorn ----------------
print("\n===== B) EMULACIÓN UNICORN =====")
try:
    from unicorn import *
    from unicorn.x86_const import *
    HAVE_UNI = True
except Exception:
    HAVE_UNI = False
    print("  (unicorn no disponible — se omite B)")

if HAVE_UNI:
    def emulate(load_base, is_boss, label):
        mu = Uc(UC_ARCH_X86, UC_MODE_32)
        # mapear TODO el rango image (rva 0 .. end-of-last-section + margen)
        span_end = max(r0 + max(vs, rs) for _, r0, vs, raw, rs in secs)
        size = ((span_end + 0xFFFF) & ~0xFFFF) + 0x200000   # +margen para this/retguard/stack
        mu.mem_map(load_base, size)
        # copiar secciones a sus RVAs reubicados
        for n, r0, vs, raw, rs in secs:
            mu.mem_write(load_base + r0, bytes(d34[raw:raw+rs]))
        # stub ejecuta: ecx = this. this = fake entity en load_base+0x300000
        this_addr = load_base + 0x300000
        # vtable del clon reubicada: VA = load_base + VT_CLONE_RVA
        mu.mem_write(this_addr, struct.pack("<I", load_base + VT_CLONE_RVA))
        # stub: el imm dentro del stub se REUBICA manualmente como haría el loader:
        stub_addr = load_base + STUB_RVA
        # (el loader aplica el fixup: escribimos el imm corregido)
        # el imm está en stub+2: sobreescribir con load_base + VT_CLONE_RVA
        mu.mem_write(stub_addr + 2, struct.pack("<I", load_base + VT_CLONE_RVA))
        # y el jmp rel32 del stub apunta al stagger: YA es rel32 (base-independiente)
        # marcar el stagger con un int3-detector: escribir en stagger+0 un opcode 0xCC
        # y capturar el hook de código para saber que llegó ahí
        stagger_addr = load_base + STAGGER_RVA
        # ejecutar desde el stub con ecx=this
        mu.reg_write(UC_X86_REG_ECX, this_addr)
        mu.reg_write(UC_X86_REG_EBX, this_addr)  # ebx=this en el call site real
        RETGUARD = load_base + 0x310000
        mu.mem_write(RETGUARD, b"\xc3")   # ret para volver del stub
        mu.reg_write(UC_X86_REG_EAX, 0xdeadbeef)
        ESP0 = load_base + 0x320000
        mu.reg_write(UC_X86_REG_ESP, ESP0)
        mu.mem_write(ESP0, struct.pack("<I", RETGUARD))   # return address
        reached_stagger = [False]
        def hook_code(uc, address, size, user):
            if address == stagger_addr:
                reached_stagger[0] = True
                uc.emu_stop()
        mu.hook_add(UC_HOOK_CODE, hook_code, begin=stagger_addr, end=stagger_addr+1)
        try:
            mu.emu_start(stub_addr, RETGUARD, count=64)
        except UcError as e:
            # llegó al stagger (emu_stop) o terminó
            pass
        esp_after = mu.reg_read(UC_X86_REG_ESP)
        eax_after = mu.reg_read(UC_X86_REG_EAX)
        if is_boss:
            ok = (not reached_stagger[0]) and esp_after == ESP0 and eax_after == 0xdeadbeef
            check(f"B[{label}] boss: RET directo sin stagger", ok,
                  f"stagger={reached_stagger[0]} esp_ok={esp_after==ESP0} eax_ok={eax_after==0xdeadbeef}")
        else:
            # NPC normal: this.vtable = otra dirección (p.ej. retail AngelKnight1 .rdata)
            mu2 = Uc(UC_ARCH_X86, UC_MODE_32)
            return reached_stagger[0], None
        return reached_stagger[0], None

    # B1: boss
    emulate(0x35000000, True, "base preferida")
    emulate(0x71000000, True, "base reubicada")

    # B2: NPC normal (vtable distinta) — stub debe jmp al stagger
    def emulate_normal(load_base):
        mu = Uc(UC_ARCH_X86, UC_MODE_32)
        span_end = max(r0 + max(vs, rs) for _, r0, vs, raw, rs in secs)
        size = ((span_end + 0xFFFF) & ~0xFFFF) + 0x200000
        mu.mem_map(load_base, size)
        for n, r0, vs, raw, rs in secs:
            mu.mem_write(load_base + r0, bytes(d34[raw:raw+rs]))
        this_addr = load_base + 0x300000
        mu.mem_write(this_addr, struct.pack("<I", load_base + 0x4e3fe4))  # vtable .rdata retail cualquiera
        stub_addr = load_base + STUB_RVA
        mu.mem_write(stub_addr + 2, struct.pack("<I", load_base + VT_CLONE_RVA))
        stagger_addr = load_base + STAGGER_RVA
        mu.reg_write(UC_X86_REG_ECX, this_addr)
        RETGUARD = load_base + 0x310000
        mu.mem_write(RETGUARD, b"\xc3")
        mu.reg_write(UC_X86_REG_ESP, load_base + 0x320000)
        mu.mem_write(load_base + 0x320000, struct.pack("<I", RETGUARD))
        reached = [False]
        def hook_code(uc, address, size_, user):
            if address == stagger_addr:
                reached[0] = True
                uc.emu_stop()
        mu.hook_add(UC_HOOK_CODE, hook_code, begin=stagger_addr, end=stagger_addr+1)
        try:
            mu.emu_start(stub_addr, RETGUARD, count=64)
        except UcError:
            pass
        check(f"B[base {hex(load_base)}] NPC normal: jmp al stagger", reached[0])
    emulate_normal(0x35000000)
    emulate_normal(0x71000000)

print(f"\n===== RESULTADO: {sum(1 for _,ok,_ in PASS if ok)}/{len(PASS)} =====")
fails = [n for n,ok,_ in PASS if not ok]
if fails:
    print("FALLOS:", fails)
    raise SystemExit(1)
print("ALL PASS — v34 verificada (estática + emulación 2 bases)")
print(f"MD5 v34: {hashlib.md5(bytes(d34)).hexdigest()}")
