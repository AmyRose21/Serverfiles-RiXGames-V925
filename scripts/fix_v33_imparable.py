#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S60 fix_v33_imparable — v33 = v32 + MODO IMPARABLE para el boss (slot 156).

QUÉ HACE EL RETAIL (descubierto en deep8):
  ReceiveDamage NPC 0x35176b10 (el vt[68] de NUESTRO boss, del angel retail
  y del musk-king) despacha por [DamageInfo+0x50]:
    rama 0x72 (golpe de arma/espada):
        call 0x35158f40(this+0x390c, daño)      ; guarda el valor del golpe
        if IsOfClass(this,"NpcMasterGolem") -> skip   ; los golems NO sufren
        if IsOfClass(this,"NpcGoldGolem")  -> skip    ; el stagger (exentos)
        call 0x35175690(this)                   ; <<< EL STAGGER = anim de
                                                 ; dolor + knockdown + efecto
    ramas 0x7f/0x70/0x81/0x83: mismos gates golem + sus efectos
    COLA (todos los tipos): 0x1693b0 + virtual slot 0x258 + matemática de
    daño + bookkeeping del atacante  → EL DAÑO SE APLICA AQUÍ, DESPUÉS del
    dispatch. Saltarse el stagger NO toca el daño.

EL PATCH (patrón de la casa, igual que v10):
  Hook de 5 bytes en RVA 0x176c10 (el 'call 0x35175690' de la rama 0x72
  dentro de 0x35176b10):  E8 7B EA FF FF  ->  E8 rel32 -> stub @.exp2 0x9a9a60.
  Stub (18 B):
      cmp dword ptr [ecx+0x38ac], 156   ; ecx = this (mov ecx,ebx del call site)
      jne retail
      ret                              ; BOSS: NO stagger (modo imparable)
    retail:
      jmp 0x35175690                   ; el resto: stagger retail intacto
  rel32 en ambos sentidos = inmune a ASLR, CERO relocs nuevos (regla #21).
  Solo el slot 156 cambia de comportamiento: angel retail (103), musk-king
  (52), dragones, golems y todo lo demás pasa directo por el código retail.
"""
import hashlib, os, struct

REPO   = "/home/z/my-project/work/repo"
SRC    = os.path.join(REPO, "v32/entitiesmp.dll")
DST    = os.path.join(REPO, "v33/entitiesmp.dll")
V32_MD5 = "c29596ad6512d5a45c79708e17b13dec"

HOOK_RVA   = 0x176c10          # el 'call 0x35175690' dentro de la rama 0x72
OLD_BYTES  = bytes.fromhex("e87beaffff")   # call 0x35175690 (rel32 -0x1585)
STUB_RVA   = 0x9a9a60          # .exp2: libre (v32 stub termina 0x9a9a50; nodos 0x9a9b00)
RETAIL_RVA = 0x175690          # el stagger retail
SLOT_GATE  = 156               # 0x9C — el boss

data = bytearray(open(SRC, "rb").read())
md5 = hashlib.md5(data).hexdigest()
assert md5 == V32_MD5, f"base no es v32: {md5}"

# --- localizar secciones (mismo layout que siempre) ---
import pefile
pe = pefile.PE(SRC, data=data)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = {s.Name.decode(errors='ignore').rstrip('\0'):
        (s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections}
def rva2off(rva):
    for r0, vs, raw, rs in secs.values():
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    raise ValueError(hex(rva))

# --- 1) verificación del sitio del hook ---
off = rva2off(HOOK_RVA)
cur = bytes(data[off:off+5])
assert cur == OLD_BYTES, f"hook site inesperado: {cur.hex()}"
print(f"[1] hook site RVA {HOOK_RVA:#x}: {cur.hex()} = call 0x{BASE+RETAIL_RVA:08x}  OK")

# contexto: debe ser 'mov ecx,ebx' justo antes
assert bytes(data[off-2:off]) == bytes.fromhex("8bcb"), "falta 'mov ecx,ebx' previo"
print("[1] contexto 'mov ecx,ebx' previo  OK (ecx=this en el stub)")

# --- 2) zona libre del stub ---
soff = rva2off(STUB_RVA)
assert all(b == 0 for b in data[soff:soff+18]), "la zona del stub no esta libre"
assert STUB_RVA + 18 <= 0x9a9b00, "el stub pisaria la zona de nodos runtime"
print(f"[2] stub zone RVA {STUB_RVA:#x}: 18 B libres (nodos runtime en 0x9a9b00 intactos)  OK")

# --- 3) construir el stub ---
stub  = bytes.fromhex("81b9ac380000") + struct.pack("<I", SLOT_GATE)  # cmp [ecx+0x38ac],156
stub += bytes.fromhex("7501")                                        # jne retail(+1)
stub += bytes.fromhex("c3")                                          # ret (boss: sin stagger)
rel   = (BASE + RETAIL_RVA) - (BASE + STUB_RVA + 13 + 5)             # jmp retail
stub += b"\xe9" + struct.pack("<i", rel)                             # 13 = bytes previos del stub
assert len(stub) == 18, len(stub)
print(f"[3] stub {stub.hex(' ')}  (jmp rel32 -> RVA {RETAIL_RVA:#x})")

# --- 4) escribir stub + hook ---
data[soff:soff+18] = stub
hook_rel = (BASE + STUB_RVA) - (BASE + HOOK_RVA + 5)
new_hook = b"\xe8" + struct.pack("<i", hook_rel)
data[off:off+5] = new_hook
print(f"[4] hook {new_hook.hex(' ')} (call RVA {STUB_RVA:#x})")

os.makedirs(os.path.dirname(DST), exist_ok=True)
open(DST, "wb").write(data)
md5v33 = hashlib.md5(bytes(data)).hexdigest()
print(f"\n[v33] {DST}")
print(f"[v33] MD5 {md5v33}")
open(os.path.join(REPO, "v33/stub_v33.bin"), "wb").write(stub)
print(f"[v33] stub_v33.bin escrito (18 B)")
