#!/usr/bin/env python3
"""S57 deep5: LA ESPADA DEL ATAQUE 2 (FreeFall) — RE solo lectura para v30.

Objetivo: darle hitbox a la ESPADA QUE CAE (FreeFall state sword) para que
golpee a los voladores en pleno vuelo. Este script NO modifica nada; produce
el mapa exacto:
  1. vtable 0x354e5034 (FreeFall/CIceWind) — slot 73 (Main) exacto.
  2. reloc coverage del slot 73 (para saber si un swap de DWORD es loader-safe).
  3. disasm completo: Main 0x15b1c0, Fire 0x15c1e0, ShouldHit 0x15c520,
     ReceiveDamage 0x15c840, FillDamageInfoParam 0x168980, CollisionDist 0x16a2f0,
     poison tick 0x214d60 (la receta de entrega), AcidPoison 0x168220,
     New thunk 0x157fe0, SetStateData 0x16ef90.
  4. quien escribe [ent+0x7c4] (el estado espada/fire) y [ent+0x368] (target).
  5. .exp2: bytes en 0x9a9700 (wrapper v11), 0x9a9800 (stub melee v13),
     0x9a9900 (zona v14 — debe ser 314B de ceros).
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PATH = '/home/z/my-project/work/repo/entitiesmp_orig.dll'
data = open(PATH, 'rb').read()

pe = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
opt_size = struct.unpack_from('<H', data, pe + 20)[0]
opt = pe + 24
image_base = struct.unpack_from('<I', data, opt + 28)[0]
sections = []
sec_tbl = opt + opt_size
for i in range(nsec):
    off = sec_tbl + i * 40
    name = data[off:off + 8].rstrip(b'\x00').decode()
    vsize, vaddr, rsize, raddr = struct.unpack_from('<IIII', data, off + 8)
    sections.append((name, vaddr, vsize, raddr, rsize))

def va2off(va):
    rva = va - image_base
    for name, vaddr, vsize, raddr, rsize in sections:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            o = raddr + (rva - vaddr)
            return o if o < len(data) else None
    return None

def off2va(off):
    for name, vaddr, vsize, raddr, rsize in sections:
        if raddr <= off < raddr + rsize:
            return image_base + vaddr + (off - raddr)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def dis(fn_va, n=0x1a0, label=''):
    print(f'\n--- DISASM {label} va {fn_va:#x} (proj {fn_va - image_base:#010x}) ---')
    off = va2off(fn_va)
    for ins in md.disasm(data[off:off + n], fn_va):
        extra = ''
        if ins.mnemonic == 'call' and ins.op_str.startswith('0x'):
            v = int(ins.op_str, 16)
            o = va2off(v)
            if o:
                # ¿IAT? las calls a IAT son indirectas; directas a .text
                extra = ''
        if ins.mnemonic in ('push', 'mov', 'fld') and '0x' in ins.op_str:
            for tok in ins.op_str.replace(',', ' ').split():
                if tok.startswith('0x'):
                    try:
                        v = int(tok, 16)
                    except ValueError:
                        continue
                    if image_base + 0x1000 <= v < image_base + 0x9a9000:
                        o = va2off(v)
                        if o:
                            s = data[o:o + 60].split(b'\x00')[0]
                            if len(s) > 2 and all(32 <= c < 127 for c in s):
                                extra += f'   ; "{s.decode()[:56]}"'
                                break
        print(f'  {ins.address - image_base:#010x}: {ins.mnemonic:<8} {ins.op_str}{extra}')

print('image_base', hex(image_base), 'sections:')
for name, vaddr, vsize, raddr, rsize in sections:
    print(f'  {name:8} rva {vaddr:#010x} vsz {vsize:#x} raw {raddr:#010x} rsz {rsize:#x}')

# ---------- 1. vtable 0x354e5034 ----------
VT = 0x354e5034
KNOWN = {68: 'ReceiveDamage', 73: 'Main', 104: 'ShouldHit', 130: 'SetDefaultProperties',
         157: 'HIT_Flag-one-shot(2/3/4)', 158: 'Fire'}
print(f'\n--- VTABLE dump {VT:#x} (proj {VT - image_base:#x}) ---')
voff = va2off(VT)
n_vt = 170
for i in range(n_vt):
    val = struct.unpack_from('<I', data, voff + 4 * i)[0]
    tag = KNOWN.get(i, '')
    if val and tag:
        print(f'  vt[{i:3}] +{i*4:#06x} = {val:#010x} (proj {val-image_base:#010x})  {tag}')
print('... (solo slots conocidos listados arriba)')

# ---------- 2. reloc coverage del slot 73 ----------
print('\n--- RELOC: entradas que cubren slots de la vtable ---')
reloc_sec = [s for s in sections if s[0] == '.reloc'][0]
rva0, rsize = reloc_sec[1], reloc_sec[4]
roff = reloc_sec[3]
rva_end = rva0 + rsize
targets = {VT + 4 * i: f'vt[{i}]({KNOWN[i]})' for i in KNOWN}
found = {}
p = roff
while p < roff + rsize:
    page, blk = struct.unpack_from('<II', data, p)
    if blk == 0:
        break
    n = (blk - 8) // 2
    for k in range(n):
        e = struct.unpack_from('<H', data, p + 8 + 2 * k)[0]
        typ = e >> 12
        ofs = e & 0xfff
        if typ == 3:  # HIGHLOW
            slot_rva = page + ofs
            slot_va = image_base + slot_rva
            if slot_va in targets:
                found[slot_va] = (p, typ)
    p += blk
for va, name in targets.items():
    st = 'COVERED' if va in found else 'NO-RELOC!!'
    print(f'  {name:28} va {va:#x} -> {st}')

# ---------- 3. disasms clave ----------
dis(image_base + 0x157fe0, 0x120, 'FreeFall New thunk')
dis(image_base + 0x15b1c0, 0x340, 'FreeFall::Main (vt[73])')
dis(image_base + 0x15c1e0, 0x1f0, 'FreeFall::Fire (vt[158])')
dis(image_base + 0x15c520, 0x400, 'FreeFall::ShouldHit (vt[104])')
dis(image_base + 0x15c840, 0x120, 'FreeFall::ReceiveDamage (vt[68])')

# ---------- 4. escritores de [+0x7c4] y [+0x368] ----------
print('\n--- XREFS disp 0x7c4 (estado espada/fire) en .text ---')
disp = struct.pack('<I', 0x7c4)
start = 0
hits = []
while True:
    i = data.find(disp, start)
    if i < 0:
        break
    va = off2va(i)
    if va and image_base + 0x1000 <= va < image_base + 0x4be000:
        hits.append(va)
    start = i + 1
for h in hits:
    # disasm contexto: retrocede hasta 8 bytes antes y decodifica 24
    off = va2off(h)
    print(f'\n  ... contexto @ {h - image_base:#x}:')
    for ins in md.disasm(data[off - 8:off + 16], h - 8):
        print(f'    {ins.address - image_base:#010x}: {ins.mnemonic:<8} {ins.op_str}')

print('\n--- XREFS disp 0x3790 (sector recordado) en .text (primeras 12) ---')
disp = struct.pack('<I', 0x3790)
start = 0
hits = []
while True:
    i = data.find(disp, start)
    if i < 0:
        break
    va = off2va(i)
    if va and image_base + 0x1000 <= va < image_base + 0x4be000:
        hits.append(va)
    start = i + 1
for h in hits[:12]:
    off = va2off(h)
    for ins in md.disasm(data[off - 8:off + 16], h - 8):
        print(f'    {ins.address - image_base:#010x}: {ins.mnemonic:<8} {ins.op_str}')
    print('    ---')

# ---------- 5. .exp2 ----------
print('\n--- .EXP2: zonas clave ---')
for rva, ln, lab in ((0x9a9700, 0xb0, 'wrapper veneno v11 (168B)'),
                     (0x9a9800, 0x50, 'stub melee v13 CanAttackEnemyWide (67B)'),
                     (0x9a9900, 0x160, 'zona stub v14 (debe ser ceros)')):
    off = va2off(image_base + rva)
    chunk = data[off:off + ln]
    nz = sum(1 for b in chunk if b)
    print(f'  {lab}: rva {rva:#x} {ln} bytes, no-cero: {nz}')
    print('   ', chunk[:64].hex(' ', 8))

print('\n--- string "Angelknight_Sword_Fire.SMC" xrefs ---')
for pat in (b'Angelknight_Sword_Fire.SMC', b'Angelknight_Sword_Fire_B.SMC'):
    i = data.find(pat)
    if i >= 0:
        va = off2va(i)
        print(f'string {pat.decode()} @ va {va:#x}')
        le = struct.pack('<I', va)
        st = 0
        while True:
            j = data.find(le, st)
            if j < 0:
                break
            hv = off2va(j)
            if hv:
                print(f'   ptr en va {hv:#x} (proj {hv-image_base:#x})')
            st = j + 1
