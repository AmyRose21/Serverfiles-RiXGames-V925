#!/usr/bin/env python3
"""
fix_v23_fusion.py — FUSION v13 + v17 (2026-12-04)
================================================
MISION (regla de oro del usuario): una sola version con
  - ESPADAS BUENAS  = la v13 (lluvia retail pura, sin stub v14)
  - VENENO BUENO    = la v17 (nube registrada en zona .exp2 segura)

La v17 = v13 + fix-veneno(5 regiones) + stub-espadas-v14(5 regiones).
La fusion = v13 + fix-veneno  ==  v17 - stub-espadas.
Estrategia: partir de v13 (base funcional en repo HEAD c8707e2) y copiar
de v17 EXACTAMENTE las regiones del fix de veneno, byte por byte.

Regiones copiadas de v17 (raw file offsets, DLL 7,270,400 B):
  1. 0x499a6b            (1 B)  id nodo espada: 0x4c001 -> 0x45f01
  2. 0x499a71..0x499a73   (3 B)  ecx nodo espada -> .exp2 0x359a9b00
  3. 0x499a8a..0x499a8c   (3 B)  ecx nodo modelo -> .exp2 0x359a9b18
  4. 0x499ac0..0x499add  (30 B)  thunk nube reescrito -> nodo .exp2 0x359a9b30
  5. 0x4b8367             (1 B)  array-dtor: 2 -> 3 nodos
  6. 0x4b836b..0x4b836d   (3 B)  array-dtor ptr -> .exp2 0x359a9b00
  7. 0x69aec2..0x69aec5   (4 B)  reloc: retirar entries 0x49a6ce/0x49a6d3 (codigo viejo ya no existe)
  8. 0x69b07e..0x69b07f   (2 B)  reloc: nueva entry 0x49a6d7 (call [0x354be218] del thunk nube)
  9. 0x6da666..0x6da667   (2 B)  reloc slot[181] del bloque page-0x9a9000 (0xb4d8, como v17)
 10. 0x6dd0d8..0x6dd0db   (4 B)  record+0x18 -> array .exp2 0x359a9b00
 11. 0x6dd0dc             (1 B)  record+0x1c count: 2 -> 3

NO se toca (queda v13): call site 0xfa6e8 (retail), stub 0x9a9900 (ceros),
relocs slots 177/180 (ceros), wrapper veneno v11 0x9a9700, stub melee v13 0x9a9800.
"""
import hashlib, sys

V13 = '/tmp/zips/v13/entitiesmp.dll'
V17 = '/tmp/zips/v17/entitiesmp.dll'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/fusion_v23/entitiesmp.dll'

a = bytearray(open(V13, 'rb').read())          # base = v13
b = open(V17, 'rb').read()                     # donante de las regiones de veneno
assert len(a) == len(b) == 7270400, "size mismatch"

# (raw_start, raw_end_inclusive) de v17 a copiar sobre v13
POISON_REGIONS = [
    (0x499a6b, 0x499a6b),    # 1 byte: id 0x45f01
    (0x499a71, 0x499a73),    # 3: ecx nodo espada
    (0x499a8a, 0x499a8c),    # 3: ecx nodo modelo
    (0x499ac0, 0x499add),    # 30: thunk nube completo
    (0x4b8367, 0x4b8367),    # 1: dtor count 3
    (0x4b836b, 0x4b836d),    # 3: dtor ptr
    (0x69aec2, 0x69aec5),    # 4: retirar 2 reloc entries viejas
    (0x69b07e, 0x69b07f),    # 2: nueva reloc entry
    (0x6da666, 0x6da667),    # 2: slot[181] page-0x9a9000
    (0x6dd0d8, 0x6dd0db),    # 4: record+0x18
    (0x6dd0dc, 0x6dd0dc),    # 1: record+0x1c = 3
]

for s, e in POISON_REGIONS:
    a[s:e+1] = b[s:e+1]

fusion = bytes(a)

# ---------- AUTO-CHECK: la fusion debe ser exactamente v17 menos el stub ----------
# Regiones del stub v14 que v13/v17 difieren y la fusion debe conservar como v13:
STUB_KEEP_V13 = [
    (0xf9ae9,  0xf9aec),    # call site rel32 retail
    (0x6dd500, 0x6dd639),   # stub 314B (ceros en v13/fusion)
    (0x6da65e, 0x6da665),   # reloc slots 177/180 (ceros)
]
ok = True
# 1) fusion == v17 en todo EXCEPTO las regiones del stub
diff_vs17 = [i for i in range(len(fusion)) if fusion[i] != b[i]]
outside = [i for i in diff_vs17 if not any(s <= i <= e for s, e in STUB_KEEP_V13)]
if outside:
    ok = False
    print("FALLO: diffs vs v17 fuera de las regiones del stub:", [hex(i) for i in outside[:10]])
# 2) fusion == v13 en todo EXCEPTO las regiones de veneno
v13bytes = open(V13, 'rb').read()
diff_vs13 = [i for i in range(len(fusion)) if fusion[i] != v13bytes[i]]
outside13 = [i for i in diff_vs13 if not any(s <= i <= e for s, e in POISON_REGIONS)]
if outside13:
    ok = False
    print("FALLO: diffs vs v13 fuera de las regiones de veneno:", [hex(i) for i in outside13[:10]])

n13 = len(diff_vs13)
print(f"bytes cambiados vs v13: {n13} (esperados ~53)")
print(f"bytes cambiados vs v17: {len(diff_vs17)} (esperados: TODO el stub = 4+314+8=326 zone... solo los que difieren)")

import os
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'wb').write(fusion)
md5 = hashlib.md5(fusion).hexdigest()
print("MD5 fusion v23:", md5)
if not ok:
    print("RESULTADO: FALLO DE CONSISTENCIA — NO ENTREGAR")
    sys.exit(1)
print("RESULTADO: fusion consistente (v13 + veneno v17, stub fuera)")
