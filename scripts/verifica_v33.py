#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S60 verifica_v33 — batería estática completa de la v33 (modo imparable)."""
import hashlib, struct, sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/work/repo"
V32  = f"{REPO}/v32/entitiesmp.dll"
V33  = f"{REPO}/v33/entitiesmp.dll"
d32 = open(V32, "rb").read(); d33 = open(V33, "rb").read()

ok = fail = 0
def chk(name, cond, extra=""):
    global ok, fail
    if cond: ok += 1;  print(f"  [OK]   {name} {extra}")
    else:    fail += 1; print(f"  [FAIL] {name} {extra}")

pe = pefile.PE(V33, data=d33)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode(errors='ignore').rstrip('\0'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
S = {n: (r0, vs, raw, rs) for n, r0, vs, raw, rs in secs}
def rva2off(rva):
    for _n, r0, vs, raw, rs in secs:
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    return None
def secrange(name):
    r0, vs, raw, rs = S[name]
    return raw, raw + rs

print("== v33: modo IMPARABLE (slot 156 sin animación de dolor) ==")
print(f"MD5 v33: {hashlib.md5(d33).hexdigest()}")
print(f"MD5 stub: {hashlib.md5(d33[rva2off(0x9a9a60):rva2off(0x9a9a60)+18]).hexdigest()}")

# 1) diff .text: SOLO dentro del hook (5 B @RVA 0x176c10); el E8 no cambia
a, b = secrange(".text")
base_off = rva2off(0x176c10)
diffs = [a + i for i in range(b - a) if d32[a + i] != d33[a + i]]
chk(".text diff vs v32 = SOLO dentro del hook @RVA 0x176c10 (E8 igual, solo rel32)",
    all(base_off <= i < base_off + 5 for i in diffs) and len(diffs) >= 4,
    f"-> {len(diffs)} bytes difieren")

# 2) .reloc byte-identico
a, b = secrange(".reloc")
chk(".reloc byte-identico a v32", d32[a:b] == d33[a:b])

# 3) diff .exp2: SOLO dentro del stub (los 0x00 del imm32 ya eran ceros)
a, b = secrange(".exp2")
soff = rva2off(0x9a9a60)
d2 = [a + i for i in range(b - a) if d32[a + i] != d33[a + i]]
chk(".exp2 diff vs v32 = SOLO dentro del stub 18 B @RVA 0x9a9a60",
    all(soff <= i < soff + 18 for i in d2) and len(d2) >= 13,
    f"-> {len(d2)} bytes difieren (los 00 del imm32 ya eran ceros)")

# 4) resto de secciones byte-identico (headers, .rdata, .data, recursos)
for n in secs:
    name = n[0]
    if name in (".text", ".exp2", ".reloc"): continue
    a, b = secrange(name)
    chk(f"{name} byte-identico a v32", d32[a:b] == d33[a:b])
chk("headers PE byte-identicos", d32[:0x400] == d33[:0x400])

# 5) nodos runtime y stubs previos intactos
chk("zona nodos runtime 0x9a9b00..0x9a9b50 = ceros",
    all(x == 0 for x in d33[rva2off(0x9a9b00):rva2off(0x9a9b50)]))
for lo, hi, tag in ((0x9a9000, 0x9a9512, "vtable copy+registro+thunks"),
                    (0x9a9700, 0x9a97a8, "wrapper veneno v11"),
                    (0x9a9900, 0x9a9a50, "stub espada v32")):
    o1, o2 = rva2off(lo), rva2off(hi)
    chk(f"{tag} intacto", d32[o1:o2] == d33[o1:o2])

# 6) disasm del hook y del stub
md = Cs(CS_ARCH_X86, CS_MODE_32)
print("  -- hook site --")
o = rva2off(0x176c0e)
ins_list = list(md.disasm(d33[o:o+16], BASE+0x176c0e))
for i in ins_list[:3]:
    print(f"     {i.address:#010x}  {i.mnemonic} {i.op_str}")
chk("hook = 'mov ecx,ebx; call stub'",
    ins_list[0].mnemonic == "mov" and ins_list[1].mnemonic == "call"
    and int(ins_list[1].op_str, 16) == BASE + 0x9a9a60)
print("  -- stub v33 --")
o = rva2off(0x9a9a60)
stub_ins = list(md.disasm(d33[o:o+18], BASE+0x9a9a60))
for i in stub_ins:
    print(f"     {i.address:#010x}  {i.mnemonic} {i.op_str}")
chk("stub: cmp [ecx+0x38ac],0x9c", stub_ins[0].mnemonic == "cmp"
    and stub_ins[0].op_str == "dword ptr [ecx + 0x38ac], 0x9c")
chk("stub: jne -> jmp retail", stub_ins[1].mnemonic == "jne"
    and int(stub_ins[1].op_str, 16) == BASE + 0x9a9a6d)
chk("stub: ret (boss)", stub_ins[2].mnemonic == "ret")
chk("stub: jmp 0x175690 retail", stub_ins[3].mnemonic == "jmp"
    and int(stub_ins[3].op_str, 16) == BASE + 0x175690)

# 7) matemática del rel32 en base reubicada (regla #12)
REBASE = 0x606b0000
call_va = REBASE + 0x176c10
rel = struct.unpack("<i", d33[rva2off(0x176c10)+1:rva2off(0x176c10)+5])[0]
chk("hook rebasado 0x606b0000 cae en el stub",
    call_va + 5 + rel == REBASE + 0x9a9a60, f"-> {REBASE+0x9a9a60:#x}")
stub_jmp = REBASE + 0x9a9a6d
rel2 = struct.unpack("<i", d33[rva2off(0x9a9a60)+14:rva2off(0x9a9a60)+18])[0]
chk("jmp del stub rebasado cae en el stagger retail 0x35175690",
    stub_jmp + 5 + rel2 == REBASE + 0x175690)

# 8) el retail sigue intacto para los demas: la funcion 0x176b10 solo cambia
#    en el call redirigido; el angel retail (103) usa la misma funcion
chk("bytes alrededor del hook intactos (mov ecx,ebx antes / jmp 0x176d30 despues)",
    d33[rva2off(0x176c0e):rva2off(0x176c10)] == bytes.fromhex("8bcb")
    and d33[rva2off(0x176c15)] == 0xe9)

print(f"\n== RESULTADO: {ok} OK / {fail} FAIL ==")
sys.exit(1 if fail else 0)
