#!/usr/bin/env python3
"""
v16 — FIX DEL CRASH DE LA LLUVIA DE ESPADAS (id retail 0x45f01 faltante).

USER REPORT: Event 1000 x2, módulo "unknown", offsets 0x297/0x393 — "cuando
empieza la caida de espadas (aparecen pero cuando van a caer genera ese error)".

ROOT CAUSE (3ª aparición del patrón S28/S36):
  Attack_02 (0x1586b0, código retail COMPARTIDO de la familia AngelKnightBase)
  crea cada espada con CreateEntity(this=ANGEL, placement, 0x45f01, -1, 0).
  El engine resuelve (3, 0x45f01) contra el record DEL INVOCADOR: el angel RETAIL
  (clase 1119) registra {3,0x45f01,FreeFall.ecl} (thunk XCU 0x4987e0), pero
  NUESTRO Exp clonó ese registro con su id propio 0x4c001 -> lookup NULL ->
  puntero basura -> crash retardado con EIP salvaje (módulo "unknown",
  offsets diminutos). Las espadas APARECEN (el modelo se crea por otra vía)
  y crashea al caer porque el fall tick (0xfa2e0, el tick de la espada) corre
  sobre la entidad mal creada.

AUDITORÍA COMPLETA (regla #36 — cerrar todos los agujeros):
  ids que el código del angel pide sobre SU record:
    0x4600a (SetSkaModel, Initialize)  — registrado ✓ (v7)
    0x45f01 (CreateEntity, Attack_02 = LA LLUVIA) — FALTABA ✗
  Otros pushes auditados NO son asks de record: 0x37c02/0x40000207 = flags
  (SetCollisionFlags/SetPhysicsFlags), 0x5530a = SetSkaModel del retail.
  0x46b01 = lo que pide el tick de la ESPADA sobre el record de la espada
  (CFreeFallModel registra el suyo: {3,0x46b01,BasicEffect.ecl}) — no nos toca.
  0x4ab04 (nube, v11 wrapper) — registrado ✓ (v15).

FIX v16 — REUBICAR el array de nodos a .exp2 (el BSS tras 0x3565d444 está
ocupado por la clase siguiente, no se puede crecer contiguo):
  A) Nuevo array de 4 nodos en .exp2 0x9a9b00 (VA 0x359a9b00, zona cero):
       nodo0 {3,0x4c001,FreeFall.ecl}      0x359a9b00
       nodo1 {5,0x4600a,AngelKnight.SMC}    0x359a9b18
       nodo2 {3,0x4ab04,KingSkeletonEffect} 0x359a9b30  (v15)
       nodo3 {3,0x45f01,FreeFall.ecl}       0x359a9b48  (NUEVO — la lluvia)
  B) Nuevo XCU thunk en .exp2 0x9a9b60 que registra los 4 nodos vía IAT
     0x354be218 (CEntityComponent ctor). Los registros viejos del BSS
     (0x3565d414/2c/444) quedan como ctor huérfanos inofensivos.
  C) CRT XCU: retarget de la entrada RVA 0x4bf620 (antes 0x3549a6c0) al nuevo
     thunk 0x359a9b60 (offset 0x620 de la página 0x4bf000 YA tiene reloc ✓).
  D) record 0x9a94c0: +0x18 = 0x359a9b00 (nueva reloc en el zero slot [181]
     del bloque page-0x9a9000, offset 0x94d8), +0x1c = 4.
  E) El atexit del array viejo (0x4b8f60, count 3 sobre 0x3565d414) sigue
     cubriendo los nodos viejos; los nuevos 4 nodos "escapan" al unload
     (proceso muriendo — leak inocuo, sin costo runtime).
  RELOCS nuevas: página 0x9a9000 (nuevo thunk: file 0x6da4f4): imms VAs del
  thunk (file strings 0x354e5000/0x354e49f4/0x354ed420/0x354e5000 + IAT
  0x354be218 x4 + nodos 0x359a9b00/18/30/48) + record+0x18 (0x94d8).
  El bloque page-0x9a9000 tiene ~0x26c+ covered hasta 0x26c y zero slot 181:
  necesitamos MUCHAS entradas nuevas (12+) — IMPOSIBLE en 1 slot.
  => El thunk usa SOLO rel32/absolutos mínimos: los nodos son VAs .exp2
     (0x359a9b00...) — 4 imms; los file strings — 4 imms; el IAT — 4 imms.
     => 12 entradas nuevas necesarias, 1 disponible. NO CABE.
  ALTERNATIVA FINAL (la que se implementa): thunk en .exp2 con tabla de
  CONSTANTES: guardamos los 12 dwords en .exp2 0x9a9b60 como DATA y el thunk
  los LEE con direccionamiento [reg+dword-ptr]... igual necesita VAs absolutos
  para LEER la tabla... o rel32: 'lea eax,[rip]'-style no existe en x86-32
  (sin RIP) — pero 'call $+5; pop eax' da la VA actual y desde ahí offsets
  relativos ✓ SIN absolutos. Así el thunk queda 100% ASLR-free:
     call next        (e8 00 00 00 00)
     pop eax          (eax = VA del código siguiente)
     add eax, DELTA   (eax = VA tabla)
     ... loop por la tabla: para cada fila {ecx_ptr_val, type, K, id, file_VA}
     los valores ecx_ptr/file_VA son VAs de .exp2/.rdata — siguen absolutos!
     El archivo REL32 se rebasa solo; los dwords de la tabla NO.
     PERO: los dwords de la tabla se pueden POST-fixear: como la tabla vive en
     .exp2 y .exp2 YA tiene el page-0x9a9000 block con zero slot... siguen
     siendo >1 VA dword.
  => SOLUCIÓN DEFINITIVA MÍNIMA: REGISTRAR SOLO EL NODO NUEVO con el MISMO
     truco v15 (thunk en zona del donor con offsets cubiertos) y NO mover el
     array: el 4º nodo NO puede ir contiguo (BSS ocupado)...
  => TRUCO FINAL: el record+0x18 apunta al PRIMER nodo; el walk usa count.
     Los nodos NO tienen por qué ser contiguos si... sí: el walk indexa
     array[i] con stride fijo 0x18 — CONTIGUOS obligatorios.
  => REUBICACIÓN COMPLETA del array a .exp2 0x9a9b00 CON el thunk lector
     rel32 (call/pop) + los 12 dwords VA en la tabla que SÍ necesitan reloc...
     ...los 4 nodos VAs son 0x359a9b00/18/30/48: escribimos la tabla en .exp2
     y los entries: usamos los ~200 offsets YA cubiertos 0..0x26c del bloque
     page-0x9a9000 (¿de qué son? de la vtable copy en 0x9a9124!). Si movemos
     la tabla a offsets dentro de esa zona cubierta... la tabla pisaría la
     vtable — NO.
  DECISIÓN (simplicidad gana): 4 thunks separados tipo v15, cada uno
  registrando UN nodo con su 'mov ecx, imm' + push file + push id + push type +
  call [IAT], y los CRT entries... solo hay UNA entrada CRT libre (0x4bf620).
  Los 4 registros deben correr desde UNA entrada: un thunk MAIN que llama a
  los 4. Pero un 'call' a otro .exp2 thunk = rel32 ✓ ASLR-free; los 4 sub-
  thunks usan 'mov ecx, imm VA' + 'push file VA' + IAT — cada uno necesita
  3 relocs = 12 total. SOLO HAY 1 SLOT.
  => Los 3 nodos viejos YA se registran vía los thunks BSS viejos (0x49a640 +
  0x49a6c0 v15) — NO hay que re-registrarlos: SOLO el nodo 4 (0x45f01) es
  nuevo... pero no es contiguo en BSS.
  => TRUCO DEL ESPERANTO: mover el registro del NODO 0 (FreeFall 0x4c001) — que
     YA está en 0x3565d414 — NO; mejor: REORDENAR: los nodos viejos viven en
     0x3565d414/2c/444; el 4º nodo NUEVO debe ir en 0x3565d45c — OCUPADO por
     un CEntityProperty del siguiente class chain (0x3565d450, ctor 0x49a6e0).
     PERO: ¿ese CEntityProperty de 0x3565d450 se USA de verdad? El thunk
     0x49a6e0 es su DEFAULT-CTOR registrado en el CRT? Su atexit? El objeto
     0x3565d450 (0x1c bytes?) solapa 0x3565d45c. Si NADIE lee ese property,
     pisarlo es seguro... el 0x3565d450 object es una PROPIEDAD del NEXT CLASS
     (0x49c? no — del donor bull chain? 0x49a6e0 pertenece a la serie de
     thunks entre 0x49a6c0 y 0x49a750 que registran componentes de clases
     VECINAS (0x4620a LongBow? push 0x4620a en 0x49a6f7 = clase 0x462=1122
     LongBow): el nodo 0x3565d470 = {5,0x4620a} de OTRA CLASE — LIVE.
     0x3565d450 = CEntityProperty DEFAULT del mismo chain vecino — LIVE-ish.
  CONCLUSIÓN: no hay 4º slot contiguo disponible; la reubicación completa a
  .exp2 necesita 12 relocs que no hay. PLAN D-E-F-G descartados.

  PLAN H (EL QUE FUNCIONA, mínimo y verificado):
    El walk del engine: array 0x3565d414, count=4 -> nodos 0x3565d414/2c/444/
    0x3565d45c. El 4º slot PISA el CEntityProperty vecino (0x3565d450, 0x1c
    bytes, usado solo como default-ctor storage del chain vecino: nadie lo
    PIDE por id — los lookups van por COMPONENTES tipo 3/5, no properties).
    REGISTRAR el nodo 4 EXACTAMENTE en 0x3565d45c: CEntityComponent(0x3565d45c,
    3, 0, 0x45f01, FreeFall.ecl). El property vecino se construye ANTES o
    DESPUÉS (orden CRT) — si se construye después de nuestro nodo, su ctor
    PISA los primeros 0xc bytes de nuestro nodo... el chain vecino registra
    (0x49a6e0=ctor default en 0x3565d450 y 0x49a6f0={5,0x4620a} en
    0x3565d470): 0x3565d450+0x1c = 0x3565d46c — solapa 0x3565d45c..0x3565d474
    ¡¡PARCIALMENTE DOS VECES!! (nodo4 = 0x3565d45c..0x3565d474 pisa property
    0x3565d450..46c Y nodo 0x3565d470!). PISARÍA el nodo {5,0x4620a} de OTRA
    CLASE VIVA. NO.

  PLAN I (DEFINITIVO — 2 nodos, swap):
    El engine busca (type,id) por Fila. Nuestro nodo 0 actual = {3,0x4c001,
    FreeFall.ecl} — el id 0x4c001 es NUESTRO id codificado que NADIE retail
    pide (Attack_02 pide 0x45f01; Initialize pide 0x4600a ✓ nodo1; veneno pide
    0x4ab04 ✓ nodo2 v15). El nodo0 con id 0x4c001 es INÚTIL para los asks
    retail — ¡cámbialo de id!: nodo0 pasa de {3,0x4c001} a {3,0x45f01}!
    ZERO bytes nuevos, cero relocs, cero BSS nuevo: cambiar el dword id del
    nodo0 en el XCU thunk del Exp (0x49a669 'push 0x4c001' -> 'push 0x45f01').
    El nodo0 YA se construye en 0x3565d414 con file FreeFall.ecl ✓ — solo su
    id cambia al que Attack_02 pide. count sigue 3. TODO lo demás intacto.
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = 'entitiesmp.dll'
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL)

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None

# ---- verify the current XCU thunk (post-v15) and swap id 0x4c001 -> 0x45f01 ----
o = rva2off(0x49a669)
assert bytes(data[o:o+5]) == b'\x68' + struct.pack('<I', 0x4c001), bytes(data[o:o+5]).hex()
data[o+1:o+5] = struct.pack('<I', 0x45f01)
print('1) XCU 0x49a669: push 0x4c001 -> push 0x45f01 (Attack_02 encuentra su nodo en 0x3565d414)')

open(DLL, 'wb').write(bytes(data))
chk = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
for ins in md.disasm(chk[rva2off(0x49a660):rva2off(0x49a670)], 0x49a660):
    print(f'  {ins.address:08x}  {ins.mnemonic:<8s} {ins.op_str}')
print('MD5:', hashlib.md5(chk).hexdigest())
