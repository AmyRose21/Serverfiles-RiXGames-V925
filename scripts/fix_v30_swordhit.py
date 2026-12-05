#!/usr/bin/env python3
"""S57 v30 — LA HITBOX DE LA ESPADA (primer cambio de DLL desde v24).

UN SOLO CAMBIO (regla de oro): las espadas de la lluvia (Attack_02) del boss
golpean en pleno vuelo a lo que tocan. Todo lo demas queda retail.

QUE HACE (verificado contra retail, ver deep5/deep5b/deep5c):
  - vt[73] (Main) de la vtable compartida FreeFall/CIceWind 0x354e5034
    @0x354e5158 apunta a un wrapper en .exp2 0x9a9900 (la vieja zona v14,
    hoy ceros). El slot YA tiene entrada HIGHLOW en .reloc: el loader aplica
    delta al valor nuevo = ASLR-seguro, CERO edits de .reloc.
  - El wrapper (reloc-free: calls rel32 + vtable-indirect + immediatos):
      gate1 [this+0x7c4]==1               (estado espada; fires 2/3 pasan)
      gate2 [this+0x7d0]==0               (latch retail intacto)
      gate3 [this+0x368]!=0               (target guardado)
      gate4 [this+0x364]->[+0x38ac]==156  (owner = NUESTRO Exp)
      -> IsValidForEnemy(sword, target)   (0x166b20, ret 4)
      -> CollisionDist(sword, target)<=4.0(0x16a2f0, ret 4)
      -> ctor DamageInfo(&DI)            (0x35004c90, idiom de Fire)
      -> FillDamageInfoParam(sword,&DI,1)(0x168980, ret 8 — la MISMA fuente
         de dano que el fire retail)
      -> DI+0x50 = 0x72                   (tipo sword-stagger, como Fire)
      -> target->vt[68](sword, &DI)       (ReceiveDamage ret 8 — la MISMA via
         de entrega que el tick de veneno 0x214d60)
      -> [sword+0x368] = 0               (latch one-shot: nila el target; los
         polls retail de Main saltan con target==0 => cero side effects)
      -> SIEMPRE tail-jmp al Main retail 0x3515b1c0 con ecx=this intacto.

DIF TOTAL vs v24: 4 bytes del slot + el stub (ceros => codigo). Sin .text,
sin .reloc, sin headers.
"""
import struct, hashlib, os
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

SRC = '/home/z/my-project/work/repo/entitiesmp_orig.dll'   # v24 base
DST = os.environ.get('V30_DST', '/home/z/my-project/work/repo/v30/entitiesmp.dll')
STUB_BIN = os.environ.get('V30_STUBBIN', '/home/z/my-project/work/repo/v30/stub_v30.bin')
BASE_MD5 = 'c486cc10f7a403cc7cb1515fece09308'
IMAGE_BASE = 0x35000000
STUB_VA = 0x359a9900          # RVA 0x9a9900 (.exp2, zona v14 = ceros)
RETAIL_MAIN = 0x3515b1c0
VT_SLOT_VA = 0x354e5158       # vtable 0x354e5034 + 73*4
CONTACT_BITS = 0x40800000     # 4.0f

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

# ---------- mini-ensamblador (1 pasada + fixups) ----------
code = bytearray()
fixups = []      # (offset_en_code, tipo, target)  tipo: 'label' | 'abs'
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
    code.append(0xe8)                       # opcode call rel32
    fixups.append((len(code), 'abs', va))
    code.extend(b'\0\0\0\0')

I = bytes.fromhex

# ==== STUB v30 — SwordRainHit_Main (thiscall: ecx=this, sin args) ====
raw(I('83b9c407000001'))                  # cmp [ecx+0x7c4],1     estado==espada?
raw(I('0f85')); rel('retail')             #   jne retail
raw(I('83b9d007000000'))                  # cmp [ecx+0x7d0],0     latch retail==0?
raw(I('0f85')); rel('retail')             #   jne retail
raw(I('8b8168030000'))                    # mov eax,[ecx+0x368]   target guardado
raw(I('85c0'))                            # test eax,eax
raw(I('0f84')); rel('retail')             #   je retail
raw(I('8b9164030000'))                    # mov edx,[ecx+0x364]   owner
raw(I('85d2'))                            # test edx,edx
raw(I('0f84')); rel('retail')             #   je retail
raw(I('81baac3800009c000000'))            # cmp [edx+0x38ac],0x9c  slot del owner==156?
raw(I('0f85')); rel('retail')             #   jne retail
raw(I('55'))                              # push ebp
raw(I('8bec'))                            # mov ebp,esp
raw(I('53'))                              # push ebx
raw(I('56'))                              # push esi
raw(I('57'))                              # push edi
raw(I('51'))                              # push ecx            ([ebp-0x10]=this)
raw(I('8bd9'))                            # mov ebx,ecx         ebx=espada
raw(I('8bf0'))                            # mov esi,eax         esi=target
raw(I('56'))                              # push esi
raw(I('8bcb'))                            # mov ecx,ebx
callabs(0x35166b20)                       # call IsValidForEnemy(sword,target) ret4
raw(I('85c0'))                            # test eax,eax
raw(I('0f84')); rel('done')               #   je done
raw(I('56'))                              # push esi
raw(I('8bcb'))                            # mov ecx,ebx
callabs(0x3516a2f0)                       # call CollisionDist(sword,target) -> st0 ret4
raw(b'\x68' + struct.pack('<I', CONTACT_BITS))   # push 4.0f
raw(I('d90424'))                          # fld [esp]        st0=4.0, st1=dist
raw(I('83c404'))                          # add esp,4
raw(I('d8d1'))                            # fcom st(1)       4.0 ? dist (sin pop)
raw(I('dfe0'))                            # fnstsw ax
raw(I('f6c401'))                          # test ah,1        C0 = dist > 4.0 (o NaN)
raw(I('0f85')); rel('nohit')               #   jne nohit      sin contacto
raw(I('ddd8'))                            # fstp st(0)       HIT: pop dist antes de entregar
raw(I('83ec78'))                          # sub esp,0x78        DI local
raw(I('8bfc'))                            # mov edi,esp
raw(I('8bcf'))                            # mov ecx,edi
callabs(0x35004c90)                       # call ctor DamageInfo(&DI)
raw(I('6a01'))                            # push 1              field
raw(I('57'))                              # push edi            &DI
raw(I('8bcb'))                            # mov ecx,ebx         this=espada
callabs(0x35168980)                       # call FillDamageInfoParam ret8
raw(I('c7475072000000'))                  # mov [edi+0x50],0x72 tipo sword-stagger
raw(I('57'))                              # push edi            arg2=&DI
raw(I('53'))                              # push ebx            arg1=atacante=espada
raw(I('8bce'))                            # mov ecx,esi         this=victima
raw(I('8b11'))                            # mov edx,[ecx]
raw(I('8b9210010000'))                    # mov edx,[edx+0x110] vt[68] ReceiveDamage
raw(I('ffd2'))                            # call edx
raw(I('c7836803000000000000'))            # mov [ebx+0x368],0   latch one-shot
raw(I('83c478'))                          # add esp,0x78
raw(b'\xe9'); rel('done')                   # jmp done
label('nohit')
raw(I('ddd8'))                            # fstp st(0)       NO hit: pop dist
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
print(f'  done @ {labels["done"]-IMAGE_BASE:#x} | retail @ {labels["retail"]-IMAGE_BASE:#x}')

# ---------- verificacion capstone (regla #28: SIEMPRE re-desensamblar) ----------
# OJO: capstone 32-bit NO decodifica FCOMIP (df f9) — se verifica por bytes.
md = Cs(CS_ARCH_X86, CS_MODE_32)
INTENDED = [
    ('83b9c407000001', 'cmp', 'dword ptr [ecx + 0x7c4], 1'),
    ('0f8506000000', 'jne', None),                                   # .retail (rel calculado)
    ('83b9d007000000', 'cmp', 'dword ptr [ecx + 0x7d0], 0'),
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
    ('56', 'push', 'esi'),
    ('8bcb', 'mov', 'ecx, ebx'),
    (None, 'call', '0x35166b20'),                                    # e8 + rel32
    ('85c0', 'test', 'eax, eax'),
    ('0f8406000000', 'je', None),
    ('56', 'push', 'esi'),
    ('8bcb', 'mov', 'ecx, ebx'),
    (None, 'call', '0x3516a2f0'),
    ('6800008040', 'push', '0x40800000'),
    ('d90424', 'fld', 'dword ptr [esp]'),
    ('83c404', 'add', 'esp, 4'),
    ('d8d1', 'fcom', 'st(1)'),                                        # 4.0 ? dist
    ('dfe0', 'fnstsw', 'ax'),
    ('f6c401', 'test', 'ah, 1'),                                      # C0 = dist>4.0/NaN
    ('0f8506000000', 'jne', None),                                    # -> nohit
    ('ddd8', 'fstp', 'st(0)'),                                        # pop dist (HIT)
    ('83ec78', 'sub', 'esp, 0x78'),
    ('8bfc', 'mov', 'edi, esp'),
    ('8bcf', 'mov', 'ecx, edi'),
    (None, 'call', '0x35004c90'),
    ('6a01', 'push', '1'),
    ('57', 'push', 'edi'),
    ('8bcb', 'mov', 'ecx, ebx'),
    (None, 'call', '0x35168980'),
    ('c7475072000000', 'mov', 'dword ptr [edi + 0x50], 0x72'),
    ('57', 'push', 'edi'),
    ('53', 'push', 'ebx'),
    ('8bce', 'mov', 'ecx, esi'),
    ('8b11', 'mov', 'edx, dword ptr [ecx]'),
    ('8b9210010000', 'mov', 'edx, dword ptr [edx + 0x110]'),
    ('ffd2', 'call', 'edx'),
    ('c7836803000000000000', 'mov', 'dword ptr [ebx + 0x368], 0'),
    ('83c478', 'add', 'esp, 0x78'),
    (None, 'jmp', None),                                              # jmp done
    ('ddd8', 'fstp', 'st(0)'),                                        # .nohit: pop dist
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
        else:  # jmp rel32 a label
            tgt = int(g.op_str, 16)
            assert tgt in labels_va, f'#{idx}: jmp a destino desconocido {tgt:#x}'
        cursor += g.size
    elif False:
        assert final[cursor:cursor + 2] == bytes.fromhex(bhex), f'#{idx}: bytes fcomip'
        cursor += 2
    elif m in ('jne', 'je', 'jb'):
        got = list(md.disasm(final[cursor:cursor + 12], STUB_VA + cursor))
        assert len(got) >= 1, f'#{idx}: no decodifica en cursor {cursor:#x}'
        g = got[0]
        assert g.mnemonic == m, f'#{idx}: {g.mnemonic} != {m}'
        assert g.bytes[:2] == bytes.fromhex(bhex[:4]), f'#{idx}: opcode {g.bytes.hex()} != {bhex[:4]}'
        tgt = int(g.op_str, 16)
        assert tgt in labels_va, f'#{idx}: jcc a destino desconocido {tgt:#x}'
        cursor += g.size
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
    if ins.mnemonic in ('jne', 'je', 'jb', 'call', 'jmp'):
        t = ins.op_str
        if t.startswith('0x'):
            tv = int(t, 16)
            note = labels_va.get(tv, '')
            print(f'   {ins.mnemonic:<5} @0x{ins.address-IMAGE_BASE:x} -> {t} {("(" + note + ")") if note else ""}')

# ---------- escribir el stub en .exp2 ----------
off = va2off(STUB_VA)
assert all(b == 0 for b in data[off - 16:off + 314]), 'la zona 0x9a9900 no esta en ceros'
data[off:off + len(final)] = final
print(f'stub escrito en file off 0x{off:x} ({len(final)} B)')

# ---------- parchear el slot vt[73] ----------
soff = va2off(VT_SLOT_VA)
cur = struct.unpack_from('<I', data, soff)[0]
assert cur == RETAIL_MAIN, f'vt[73] actual {cur:#x} != {RETAIL_MAIN:#x}'
struct.pack_into('<I', data, soff, STUB_VA)
print(f'vt[73] @0x{VT_SLOT_VA:x} (file 0x{soff:x}): {cur:#x} -> {STUB_VA:#x}')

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
# OJO: el stub vive en una zona de ceros => los 0x00 del stub coinciden con el
# original y el diff se fragmenta. Lo correcto: TODO diff dentro de las 2 zonas.
zones = [(off, off + len(final)), (soff, soff + 4)]
for a, b in diffs:
    assert any(z0 <= a and b <= z1 for z0, z1 in zones), f'diff FUERA de zona: {a:#x}..{b:#x}'
assert any(a <= soff < b for a, b in diffs), 'el slot no cambio'
# el stub re-leido del archivo debe ser byte-exacto (lo verifica la bateria)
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
print(f'entitiesmp.dll v30 MD5: {hashlib.md5(bytes(data)).hexdigest()}')
print(f'stub_v30.bin: {len(final)} B, MD5 {hashlib.md5(final).hexdigest()}')
print(f'tamaño: {len(data)}')
