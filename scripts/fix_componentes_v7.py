#!/usr/bin/env python3
"""S28 FIX v7: los componentes {3,{id},ecl} y {5,{id},SMC} del donante con
los ids que el engine pide + count=2 en el registro Exp.

ROOT CAUSE (crash v6 en Engine.dll+0x1421ea, c0000005 leyendo [NULL+0x14]):
  La entidad Exp corre el Initialize retail (0x35156430, compartido via el
  trailer del registro) que hace SetSkaModel(0x4600a). El engine busca el
  componente {type=5, id=0x4600a} en el registro Exp: nuestro registro
  +0x18 apunta al array donante (0x3565d414) PERO +0x1c = 1 (solo el primer
  nodo visible) y ese nodo es {3, 0x4c001}. ComponentForTypeAndID(5,...)
  devuelve NULL -> SetSkaModel deref [NULL+0x14] -> crash 0x1421ea.
  EXACTAMENTE el crash del dump (Engine+0x1421ea, 88.4s = la invocacion).

EL FIX (3 dwords):
  1. XCU donante nodo 2: push 0x4c00a -> push 0x4600a (fileoff del imm:
     RVA 0x49a682+... = el imm del 'push 0x4c00a' en 0x49a67b..0x49a682).
     El nodo {5, id} queda con el id RETAIL que el Initialize pide.
  2. XCU donante nodo 1: push 0x4c001 -> push 0x46001?? NO: el retail
     Knight1 registra SOLO {5,0x4600a}; su BASE registra {3,0x45f01} +
     {5,0x45f0a}. Nuestro registro Exp APUNTA +0x2c a la base retail
     (herencia) que YA tiene sus nodos con ids 0x45f01/0x45f0a. El nodo
     {3, 0x4c001} del donante nunca se consulta via herencia... pero por
     COHERENCIA con el id de clase Exp (1216=0x4c0): (0x4c0<<8)|1 = 0x4c001
     y (0x4c0<<8)|0xa = 0x4c00a eran los ids CORRECTOS para la clase Exp.
     PERO el Initialize compartido pide 0x4600a (hardcoded retail). Para que
     SetSkaModel(5, 0x4600a) halle el nodo, el nodo DEBE tener id 0x4600a.
     => nodo 2 id = 0x4600a. El nodo 1 {3, 0x4c001} no lo consulta nadie
     (queda como reach-data correcto de la clase Exp).
  3. registro Exp +0x1c: 1 -> 2 (el array donante 0x3565d414 tiene DOS
     nodos contiguos de 0x18: 0x3565d414 y 0x3565d42c).

OFFSET del imm '0x4c00a' en el XCU (0x49a675: push 0x4c00a = 68 0a c0 04 00):
  el imm vive en RVA 0x49a682 (visto en el scan B del S28: 'RVA 0x009a9...' NO:
  es en .text: recon mostro 0x4c00a en RVA 0x49a683-1... calcular exacto).
Idempotente + verificacion de que los bytes actuales son exactamente
'68 0a c0 04 00' antes de tocar.
"""
import struct, hashlib

SRC = "/home/z/my-project/repo_rix/entitiesmp.dll"
DST = "/home/z/my-project/work/entitiesmp_v7.dll"

d = bytearray(open(SRC, "rb").read())

# --- localizar el imm del push 0x4c00a dentro del XCU donante ---
# patron exacto del XCU: 68 f4 49 4e 35 (push 0x354e49f4) ... 68 0a c0 04 00
zone_lo = 0x400 + (0x49a640 - 0x1000)
zone_hi = 0x400 + (0x49a6b8 - 0x1000)
zone = bytes(d[zone_lo:zone_hi])
pat_push = b"\x68\x0a\xc0\x04\x00"          # push 0x4c00a
i = zone.find(pat_push)
assert i >= 0, "no encontre push 0x4c00a en el XCU donante"
imm_off = zone_lo + i + 1
cur = struct.unpack_from("<I", d, imm_off)[0]
assert cur == 0x4c00a, "el dword no es 0x4c00a: 0x%x" % cur
print("push 0x4c00a: imm en fileoff 0x%x (RVA 0x%x) = 0x%08x"
      % (imm_off, 0x1000 + (imm_off - 0x400), cur))
struct.pack_into("<I", d, imm_off, 0x4600a)   # -> id retail del Initialize

# --- registro Exp +0x1c: 1 -> 2 (RVA 0x9a94dc, fileoff 0x6dcc00 + 0x4dc) ---
reg_off = 0x6dcc00 + (0x9a94c0 + 0x1c - 0x9a9000)
cur2 = struct.unpack_from("<I", d, reg_off)[0]
assert cur2 == 1, "registro+0x1c no es 1: 0x%x" % cur2
struct.pack_into("<I", d, reg_off, 2)
print("registro Exp +0x1c: 1 -> 2 (array donante con ambos nodos)")

open(DST, "wb").write(bytes(d))
print("\nMD5 v7: %s" % hashlib.md5(bytes(d)).hexdigest())
print("guardado en %s" % DST)

# --- diff v6 -> v7 ---
old = open(SRC, "rb").read()
diffs = [k for k in range(len(old)) if old[k] != d[k]]
print("diff bytes:", [hex(k) for k in diffs])
EOF_MARKER = None
