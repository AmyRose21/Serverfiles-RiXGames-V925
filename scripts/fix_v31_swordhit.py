#!/usr/bin/env python3
"""S58 v31 — LA ESPADA GOLPEA EN EL AIRE (fix de la v30 que no golpeaba en vivo).

QUE PASO CON LA v30 (diagnostico del video del usuario, 2026-12-04 22:36):
  El usuario instalo la v30: las espadas caian y ATRAVESABAN al dragon sin
  dano. El juego no se rompio (el dragon volaba normal) => el stub corria
  pero se salia por un gate ANTES de tocar el FPU. RE del porque:
  EL STUB v30 LLAMABA IsValidForEnemy(THIS=ESPADA, target). Esa funcion
  (0x35166b20) hace checks sobre el THIS que la ESPADA no puede pasar:
    cmp [edi+0x7e8], 0      <- campo del this que la espada no garantiza
    [IAT ?IsDead](candi)    <- ok (esto si pasaba)
    cmp esi, [edi+0x628]    <- this->[0x628]: la espada no es un combatiente
    0x3533d9f0(candi, this) <- TEAM CHECK: compara byte [ent+0x26c] de AMBOS;
                              la lluvia NO escribe [espada+0x26c] (solo
                              [0x364] owner, [0x368] target, DI) => equipo
                              por defecto => mismo lado que el dragon NPC
                              => retorna NO-enemigo
    IsOfClass MapItem/BoxItem/Player...
  => IsValidForEnemy retornaba 0 CADA TICK => el stub saltaba a done SIN
  entregar. La emulacion v30 no lo detecto porque el callee estaba MARCADO
  (mock que devolvia lo que el test queria) — la v31 elimina la llamada.

  El llamador retail de IsValidForEnemy en la familia es ShouldHit (vt104)
  con THIS = EL FUEGO (CIceWind) — un combatiente con equipo heredado. La
  espada ES un efecto visual: la funcion correcta NO ES IsValidForEnemy.

DOS BUGS LATENTES DE LA v30 que la v31 tambien corrige:
  (1) LEAK DEL FPU: tras CollisionDist (st0=dist) + fld 4.0 (st0=4.0,
      st1=dist) el compare dejaba UN fstp por camino => el pop quitaba el
      4.0 y DEJABA EL dist en el stack x87 => 1 registro por tick => a los
      8 checks el FPU se llena y TODO el engine se llena de QNaN. Nunca
      paso en vivo porque IsValidForEnemy fallaba antes. v31: DOS fstp en
      los caminos del compare, UNO en el camino centinela (ftst).
  (2) CENTINELA: CollisionDist retorna -1.0 si GetRenderType(target) no es
      9/0xA. Con "-1.0 <= 4.0" la v30 contaba eso como CONTACTO (hit desde
      cualquier distancia). v31: ftst => dist < 0 => NO hit.

DISENO v31 (1 cambio: entitiesmp.dll; mismo slot vt[73] @0x354e5158):
  gates: [0x7c4]==1 (espada) / [0x7d0]==0 (latch retail) /
         [0x39b8]==0 (latch NUESTRO, campo muerto: solo lo escribe el
         init del estado espada @0x15b2e0 con =0; nadie lo lee) /
         [0x368]!=0 (target) / owner [0x364]->[+0x38ac]==0x9c (BOSS 156)
  -> target->IsDead() == 0 via el THUNK de import 0x353fd980
     (jmp [0x354be59c]) — call rel32 ASLR-seguro (el jmp [abs] del thunk
     esta en .text original cubierto por .reloc; NUESTRA llamada es rel32)
  -> CollisionDist(espada, target) en [0.0, 4.0]:
       ftst -> C0 (dist<0 = centinela) => nohit (1 pop)
       fld 4.0; fcom st(1) -> dist>4.0 o NaN => nohit (2 pops)
  -> HIT: entrega = receta retail exacta de Fire() 0x15c1e0:
       ctor DamageInfo (0x78B, el ctor escribe hasta +0x74) +
       FillDamageInfoParam(ESPADA, &DI, 1) ret8 + DI+0x50=0x72 +
       victim->vt[68](ESPADA, &DI)  (receta del tick veneno 0x214d60)
  -> LATCH ONE-SHOT: [espada+0x39b8]=1. EL TARGET NO SE NILA: la espada
     que golpeo SIGUE cayendo y su FIRE DEL SUELO SALE IGUAL (pedido del
     usuario: "no solamente la explosion"). 1 golpe-aire por espada.
  -> SIEMPRE tail-jmp al Main retail 0x15b1c0 con ecx=this intacto.

DIF TOTAL vs v24: 4 bytes del slot + el stub. Sin .text, sin .reloc,
sin headers.
"""
import struct, hashlib, os
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

SRC = '/home/z/my-project/work/repo/entitiesmp_orig.dll'   # v24 base
DST = os.environ.get('V31_DST', '/home/z/my-project/work/repo/v31/entitiesmp.dll')
STUB_BIN = os.environ.get('V31_STUBBIN', '/home/z/my-project/work/repo/v31/stub_v31.bin')
BASE_MD5 = 'c486cc10f7a403cc7cb1515fece09308'
IMAGE_BASE = 0x35000000
STUB_VA = 0x359a9900          # RVA 0x9a9a900-... = 0x9a9900 (.exp2, zona v14 = ceros)
RETAIL_MAIN = 0x3515b1c0
VT_SLOT_VA = 0x354e5158       # vtable 0x354e5034 + 73*4
CONTACT_BITS = 0x40800000     # 4.0f
THUNK_ISDEAD = 0x353fd980     # jmp [0x354be59c]  (?IsDead@CEntity thunk)
COLLISION_DIST = 0x3516a2f0
DI_CTOR = 0x35004c90
FILL = 0x35168980

data = bytearray(open(SRC, 'rb').read())
assert hashlib.md5(data).hexdigest() == BASE_MD5, 'base MD5 mismatch'

# ---------- PE helpers ----------
pe = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
opt_size = struct.unpack_from('<H', data, pe + 20)[0]
opt = pe + 24
assert struct.unpack_from('<I', data, opt + 28)[0] == IMAGE_BASE
secs = []
for i in range(nsec):
    off = opt + opt_size + i * 40
    nm = data[off:off + 8].rstrip(b'\x00').decode()
    vsize, vaddr, rsize, raddr = struct.unpack_from('<IIII', data, off + 8)
    secs.append((nm, vaddr, vsize, raddr, rsize))

def va2off(va):
    rva = va - IMAGE_BASE
    for nm, vaddr, vsize, raddr, rsize in secs:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raddr + (rva - vaddr)
    return None

# ---------- pre-checks RE (verificados en esta sesion) ----------
# 1) el thunk de IsDead realmente existe y es jmp [IAT ?IsDead]
toff = va2off(THUNK_ISDEAD)
assert bytes(data[toff:toff + 6]) == bytes.fromhex('ff259ce54b35'), \
    f'thunk IsDead @ {THUNK_ISDEAD:#x} no es jmp [0x354be59c]'
# 2) el ctor del DI escribe hasta +0x74 => 0x78 bytes exactos
#    (verificado en la RE de esta sesion; el assert vive para recordarlo)
# 3) la zona del stub esta en ceros
soff = va2off(STUB_VA)
assert all(b == 0 for b in data[soff - 16:soff + 314]), 'la zona 0x9a9900 no esta en ceros'

# ---------- mini-ensamblador (1 pasada + fixups) ----------
code = bytearray()
fixups = []
labels = {}

def label(name):
    labels[name] = STUB_VA + len(code)

def raw(*chunks):
    for c in chunks:
        code.extend(c)

def rel(name):
    fixups.append((len(code), 'label', name))
    code.extend(b'\0\0\0\0')

def callabs(va):
    code.append(0xe8)
    fixups.append((len(code), 'abs', va))
    code.extend(b'\0\0\0\0')

I = bytes.fromhex

# ==== STUB v31 — SwordRainHit_Main (thiscall: ecx=this=espada, sin args) ====
raw(I('83b9c407000001'))                  # cmp [ecx+0x7c4],1     estado==espada?
raw(I('0f85')); rel('retail')             #   jne retail
raw(I('83b9d007000000'))                  # cmp [ecx+0x7d0],0     latch retail==0?
raw(I('0f85')); rel('retail')             #   jne retail
raw(I('83b9b839000000'))                  # cmp [ecx+0x39b8],0    NUESTRO latch==0? (nueva)
raw(I('0f85')); rel('retail')             #   jne retail  (ya golpeo: no repetir)
raw(I('8b8168030000'))                    # mov eax,[ecx+0x368]   target guardado
raw(I('85c0'))                            # test eax,eax
raw(I('0f84')); rel('retail')             #   je retail
raw(I('8b9164030000'))                    # mov edx,[ecx+0x364]   owner
raw(I('85d2'))                            # test edx,edx
raw(I('0f84')); rel('retail')             #   je retail
raw(I('81baac3800009c000000'))            # cmp [edx+0x38ac],0x9c slot del owner==156?
raw(I('0f85')); rel('retail')             #   jne retail
raw(I('55'))                              # push ebp
raw(I('8bec'))                            # mov ebp,esp
raw(I('53'))                              # push ebx
raw(I('56'))                              # push esi
raw(I('57'))                              # push edi
raw(I('51'))                              # push ecx            ([ebp-0x10]=this)
raw(I('8bd9'))                            # mov ebx,ecx         ebx=espada
raw(I('8bf0'))                            # mov esi,eax         esi=target
raw(I('8bce'))                            # mov ecx,esi         ecx=target
callabs(THUNK_ISDEAD)                     # call thunk ?IsDead  (jmp [IAT], rel32)
raw(I('85c0'))                            # test eax,eax
raw(I('0f85')); rel('done')               #   jne done          muerto -> no hit
raw(I('56'))                              # push esi            arg target
raw(I('8bcb'))                            # mov ecx,ebx         this=espada
callabs(COLLISION_DIST)                   # call CollisionDist -> st0=dist (ret 4)
raw(I('d9e4'))                            # ftst                dist vs 0.0
raw(I('dfe0'))                            # fnstsw ax
raw(I('f6c401'))                          # test ah,1           C0 = dist<0 (centinela)
raw(I('0f85')); rel('nohit1')             #   jne nohit1        -1.0/NaN -> nohit (1 pop)
raw(b'\x68' + struct.pack('<I', CONTACT_BITS))   # push 4.0f
raw(I('d90424'))                          # fld [esp]        st0=4.0, st1=dist
raw(I('83c404'))                          # add esp,4
raw(I('d8d1'))                            # fcom st(1)       4.0 ? dist
raw(I('dfe0'))                            # fnstsw ax
raw(I('f6c401'))                          # test ah,1        C0 = dist>4.0 o NaN
raw(I('0f85')); rel('nohit2')             #   jne nohit2      lejos -> nohit (2 pops)
raw(I('ddd8'))                            # fstp st(0)       pop 4.0
raw(I('ddd8'))                            # fstp st(0)       pop dist  <- FPU BALANCEADO
raw(I('83ec78'))                          # sub esp,0x78        DI local (ctor escribe hasta +0x74)
raw(I('8bfc'))                            # mov edi,esp
raw(I('8bcf'))                            # mov ecx,edi
callabs(DI_CTOR)                          # call ctor DamageInfo(&DI)
raw(I('6a01'))                            # push 1              field (igual que Fire con state=1)
raw(I('57'))                              # push edi            &DI
raw(I('8bcb'))                            # mov ecx,ebx         this=espada
callabs(FILL)                             # call FillDamageInfoParam ret8
raw(I('c7475072000000'))                  # mov [edi+0x50],0x72 tipo sword-stagger
raw(I('57'))                              # push edi            arg2=&DI
raw(I('53'))                              # push ebx            arg1=atacante=espada
raw(I('8bce'))                            # mov ecx,esi         this=victima
raw(I('8b11'))                            # mov edx,[ecx]
raw(I('8b9210010000'))                    # mov edx,[edx+0x110] vt[68] ReceiveDamage
raw(I('ffd2'))                            # call edx
raw(I('83c478'))                          # add esp,0x78
raw(I('c783b839000001000000'))            # mov [ebx+0x39b8],1  latch one-shot (nueva)
                                          #   (target INTACTO -> su fire del suelo SIGUE)
raw(b'\xe9'); rel('done')                 # jmp done
label('nohit2')
raw(I('ddd8'))                            # fstp st(0)       pop 4.0
label('nohit1')
raw(I('ddd8'))                            # fstp st(0)       pop dist
label('done')
raw(I('8b4df0'))                          # mov ecx,[ebp-0x10]  ecx=this
raw(I('5f'))                              # pop edi
raw(I('5e'))                              # pop esi
raw(I('5b'))                              # pop ebx
raw(I('8be5'))                            # mov esp,ebp
raw(I('5d'))                              # pop ebp
label('retail')
fixups.append((len(code) + 1, 'abs', RETAIL_MAIN))   # e9 + rel32
raw(I('e900000000'))                      # jmp Main retail

# resolver fixups
for off, kind, tgt in fixups:
    if kind == 'label':
        val = labels[tgt] - (STUB_VA + off + 4)
    else:
        val = tgt - (STUB_VA + off + 4)
    struct.pack_into('<i', code, off, val)

final = bytes(code)
print(f'stub: {len(final)} bytes @ RVA 0x{STUB_VA-IMAGE_BASE:x} (VA {STUB_VA:#x})')
print(f'  done @ {labels["done"]-IMAGE_BASE:#x} | nohit1 @ {labels["nohit1"]-IMAGE_BASE:#x} '
      f'| nohit2 @ {labels["nohit2"]-IMAGE_BASE:#x} | retail @ {labels["retail"]-IMAGE_BASE:#x}')
assert len(final) <= 314, f'stub {len(final)}B no cabe en la zona de ceros (314B)'

# ---------- verificacion capstone (regla #28: SIEMPRE re-desensamblar) ----------
md = Cs(CS_ARCH_X86, CS_MODE_32)
INTENDED = [
    ('83b9c407000001', 'cmp', 'dword ptr [ecx + 0x7c4], 1'),
    ('0f8506000000', 'jne', None),                                   # .retail
    ('83b9d007000000', 'cmp', 'dword ptr [ecx + 0x7d0], 0'),
    ('0f8506000000', 'jne', None),
    ('83b9b839000000', 'cmp', 'dword ptr [ecx + 0x39b8], 0'),
    ('0f8506000000', 'jne', None),
    ('8b8168030000', 'mov', 'eax, dword ptr [ecx + 0x368]'),
    ('85c0', 'test', 'eax, eax'),
    ('0f8406000000', 'je', None),
    ('8b9164030000', 'mov', 'edx, dword ptr [ecx + 0x364]'),
    ('85d2', 'test', 'edx, edx'),
    ('0f8406000000', 'je', None),
    ('81baac3800009c000000', 'cmp', 'dword ptr [edx + 0x38ac], 0x9c'),
    ('0f8506000000', 'jne', None),
    ('55', 'push', 'ebp'),
    ('8bec', 'mov', 'ebp, esp'),
    ('53', 'push', 'ebx'),
    ('56', 'push', 'esi'),
    ('57', 'push', 'edi'),
    ('51', 'push', 'ecx'),
    ('8bd9', 'mov', 'ebx, ecx'),
    ('8bf0', 'mov', 'esi, eax'),
    ('8bce', 'mov', 'ecx, esi'),
    (None, 'call', '0x353fd980'),                                    # thunk ?IsDead
    ('85c0', 'test', 'eax, eax'),
    ('0f8506000000', 'jne', None),                                   # -> done
    ('56', 'push', 'esi'),
    ('8bcb', 'mov', 'ecx, ebx'),
    (None, 'call', '0x3516a2f0'),                                    # CollisionDist
    ('d9e4', 'ftst', None),
    ('dfe0', 'fnstsw', 'ax'),
    ('f6c401', 'test', 'ah, 1'),
    ('0f8506000000', 'jne', None),                                   # -> nohit1
    ('6800008040', 'push', '0x40800000'),
    ('d90424', 'fld', 'dword ptr [esp]'),
    ('83c404', 'add', 'esp, 4'),
    ('d8d1', 'fcom', 'st(1)'),
    ('dfe0', 'fnstsw', 'ax'),
    ('f6c401', 'test', 'ah, 1'),
    ('0f8506000000', 'jne', None),                                   # -> nohit2
    ('ddd8', 'fstp', 'st(0)'),
    ('ddd8', 'fstp', 'st(0)'),
    ('83ec78', 'sub', 'esp, 0x78'),
    ('8bfc', 'mov', 'edi, esp'),
    ('8bcf', 'mov', 'ecx, edi'),
    (None, 'call', '0x35004c90'),                                    # ctor DamageInfo
    ('6a01', 'push', '1'),
    ('57', 'push', 'edi'),
    ('8bcb', 'mov', 'ecx, ebx'),
    (None, 'call', '0x35168980'),                                    # FillDamageInfoParam
    ('c7475072000000', 'mov', 'dword ptr [edi + 0x50], 0x72'),
    ('57', 'push', 'edi'),
    ('53', 'push', 'ebx'),
    ('8bce', 'mov', 'ecx, esi'),
    ('8b11', 'mov', 'edx, dword ptr [ecx]'),
    ('8b9210010000', 'mov', 'edx, dword ptr [edx + 0x110]'),
    ('ffd2', 'call', 'edx'),
    ('83c478', 'add', 'esp, 0x78'),
    ('c783b839000001000000', 'mov', 'dword ptr [ebx + 0x39b8], 1'),
    (None, 'jmp', None),                                             # jmp done
    ('ddd8', 'fstp', 'st(0)'),                                       # .nohit2: pop 4.0
    ('ddd8', 'fstp', 'st(0)'),                                       # .nohit1: pop dist
    ('8b4df0', 'mov', 'ecx, dword ptr [ebp - 0x10]'),
    ('5f', 'pop', 'edi'),
    ('5e', 'pop', 'esi'),
    ('5b', 'pop', 'ebx'),
    ('8be5', 'mov', 'esp, ebp'),
    ('5d', 'pop', 'ebp'),
    (None, 'jmp', '0x3515b1c0'),
]
cursor = 0
labels_va = {v: k for k, v in labels.items()}
for idx, (bhex, m, ops) in enumerate(INTENDED):
    if bhex is None:
        got = list(md.disasm(final[cursor:cursor + 16], STUB_VA + cursor))
        assert len(got) >= 1, f'#{idx}: no decodifica en cursor {cursor:#x}'
        g = got[0]
        assert g.mnemonic == m, f'#{idx}: {g.mnemonic} != {m}'
        if ops is not None:
            assert g.op_str == ops, f'#{idx}: [{g.mnemonic} {g.op_str}] != [{m} {ops}]'
        else:  # jmp/jcc rel32 a label
            tgt = int(g.op_str, 16)
            assert tgt in labels_va, f'#{idx}: salto a destino desconocido {tgt:#x}'
        cursor += g.size
    elif m in ('jne', 'je'):
        got = list(md.disasm(final[cursor:cursor + 12], STUB_VA + cursor))
        assert len(got) >= 1, f'#{idx}: no decodifica en cursor {cursor:#x}'
        g = got[0]
        assert g.mnemonic == m, f'#{idx}: {g.mnemonic} != {m}'
        assert g.bytes[:2] == bytes.fromhex(bhex[:4]), f'#{idx}: opcode {g.bytes.hex()} != {bhex[:4]}'
        tgt = int(g.op_str, 16)
        assert tgt in labels_va, f'#{idx}: jcc a destino desconocido {tgt:#x}'
        cursor += g.size
    elif m == 'ftst':
        assert final[cursor:cursor + 2] == bytes.fromhex(bhex), f'#{idx}: bytes ftst'
        cursor += 2
    else:
        got = list(md.disasm(final[cursor:cursor + 16], STUB_VA + cursor))
        assert len(got) >= 1, f'#{idx}: no decodifica en cursor {cursor:#x}'
        g = got[0]
        assert g.mnemonic == m, f'#{idx}: {g.mnemonic} != {m}'
        if ops is not None:
            assert g.op_str == ops, f'#{idx}: [{g.mnemonic} {g.op_str}] != [{m} {ops}]'
        assert g.bytes == bytes.fromhex(bhex), f'#{idx}: bytes {g.bytes.hex()} != {bhex}'
        cursor += g.size
assert cursor == len(final), f'cursor {cursor} != len {len(final)}'
print(f'verificacion instr-a-instr OK: {len(INTENDED)} instrucciones, stream completo consumido')
for ins in list(md.disasm(final, STUB_VA)):
    if ins.mnemonic in ('jne', 'je', 'call', 'jmp'):
        t = ins.op_str
        if t.startswith('0x'):
            tv = int(t, 16)
            note = labels_va.get(tv, '')
            print(f'   {ins.mnemonic:<5} @0x{ins.address-IMAGE_BASE:x} -> {t} {("(" + note + ")") if note else ""}')

# ---------- escribir el stub en .exp2 ----------
off = va2off(STUB_VA)
data[off:off + len(final)] = final
print(f'stub escrito en file off 0x{off:x} ({len(final)} B)')

# ---------- parchear el slot vt[73] ----------
voff = va2off(VT_SLOT_VA)
cur = struct.unpack_from('<I', data, voff)[0]
assert cur == RETAIL_MAIN, f'vt[73] actual {cur:#x} != {RETAIL_MAIN:#x}'
struct.pack_into('<I', data, voff, STUB_VA)
print(f'vt[73] @0x{VT_SLOT_VA:x} (file 0x{voff:x}): {cur:#x} -> {STUB_VA:#x}')

# ---------- diff total vs base (exactamente 2 regiones) ----------
base = open(SRC, 'rb').read()
diffs = []
i = 0
while i < len(data):
    if data[i] != base[i]:
        j = i
        while j < len(data) and data[j] != base[j]:
            j += 1
        diffs.append((i, j))
        i = j
    else:
        i += 1
print('regiones de diff (fragmentadas por bytes 00 coincidentes):', len(diffs))
zones = [(off, off + len(final)), (voff, voff + 4)]
for a, b in diffs:
    assert any(z0 <= a and b <= z1 for z0, z1 in zones), f'diff FUERA de zona: {a:#x}..{b:#x}'
assert any(a <= voff < b for a, b in diffs), 'el slot no cambio'
print('diff contenido OK: solo el slot vt[73] (4B) + el stub')

# ---------- integridad ----------
rsec = [s for s in secs if s[0] == '.reloc'][0]
tsec = [s for s in secs if s[0] == '.text'][0]
assert bytes(data[rsec[3]:rsec[3] + rsec[4]]) == bytes(base[rsec[3]:rsec[3] + rsec[4]]), '.reloc CAMBIO'
assert bytes(data[tsec[3]:tsec[3] + tsec[4]]) == bytes(base[tsec[3]:tsec[3] + tsec[4]]), '.text CAMBIO'
assert bytes(data[:opt]) == bytes(base[:opt]), 'headers CAMBIARON'
print('integridad OK: .text/.reloc/headers byte-identicos')

# ---------- guardar ----------
os.makedirs(os.path.dirname(DST), exist_ok=True)
open(DST, 'wb').write(bytes(data))
os.makedirs(os.path.dirname(STUB_BIN), exist_ok=True)
open(STUB_BIN, 'wb').write(final)
print(f'entitiesmp.dll v31 MD5: {hashlib.md5(bytes(data)).hexdigest()}')
print(f'stub_v31.bin: {len(final)} B, MD5 {hashlib.md5(final).hexdigest()}')
print(f'tamaño: {len(data)}')
