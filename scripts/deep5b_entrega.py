#!/usr/bin/env python3
"""S57 deep5b: la lluvia (0x158670) completa + ReceiveDamage + entrega de dano.
Todo solo-lectura. Produce:
  1. rain 0x158670 completo (como llena owner/target/DamageInfo+0x380/slot).
  2. Fire tail 0x15c3c3..0x15c510 (el ensamblado EIceWind + owner arg).
  3. ReceiveDamage 0x15c840 (firma: DI por valor? victim? attacker?).
  4. poison tick 0x214d60 (la receta FireOrHit por victima).
  5. CollisionDist 0x16a2f0 + IsValidForEnemy 0x166b20 + CanAttackEnemy 0x170300.
  6. censo: quien estampa la vtable 0x354e5034 (todas las ocurrencias).
  7. fin de la vtable (dump raw hasta el ancla siguiente).
  8. .exp2 libre: 0x9a9a40..fin — cuanto hay en ceros; reloc blocks de .exp2.
  9. float del cono 0x354c1a08 (valor + xrefs).
 10. sword init 0x15b2e0 + distance tracker 0x15b430 completos.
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
        for tok in ins.op_str.replace(',', ' ').replace('[', ' ').replace(']', ' ').split():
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

# 1. la lluvia completa
dis(image_base + 0x158670, 0x560, 'RAIN 0x158670 (Attack_02, spawnea las 7 espadas)')
# 2. Fire tail
dis(image_base + 0x15c3c3, 0x150, 'FIRE tail 0x15c3c3 (ensamblado EIceWind + CreateEntity)')
# 3. ReceiveDamage
dis(image_base + 0x15c840, 0x330, 'ReceiveDamage vt[68] 0x15c840 (firma)')
# 4. poison tick
dis(image_base + 0x214d60, 0x2c0, 'POISON TICK 0x214d60 (receta FireOrHit)')
# 5. helpers
dis(image_base + 0x16a2f0, 0x90, 'CollisionDist 0x16a2f0')
dis(image_base + 0x166b20, 0x60, 'IsValidForEnemy? 0x166b20')
dis(image_base + 0x170300, 0x100, 'CanAttackEnemy 0x170300')
# 10. sword init + tracker
dis(image_base + 0x15b2e0, 0x150, 'SWORD INIT 0x15b2e0 (Attack_01 anim)')
dis(image_base + 0x15b430, 0xd0, 'DIST TRACKER 0x15b430 (CollisionDist -> [+0x664])')

# 6. censo vtable 0x354e5034
print('\n--- CENSO: ocurrencias de 0x354e5034 en todo el binario ---')
pat = struct.pack('<I', 0x354e5034)
st = 0
while True:
    i = data.find(pat, st)
    if i < 0:
        break
    va = off2va(i)
    if va:
        sec = [s[0] for s in sections if s[3] <= i < s[3] + s[4]][0]
        ctx = ''
        if sec == '.text':
            off = i - 10
            for ins in md.disasm(data[off:i + 10], va - 10):
                if ins.address <= va < ins.address + ins.size:
                    ctx = f' <- {ins.mnemonic} {ins.op_str}'
        print(f'  va {va:#x} (proj {va-image_base:#x}) [{sec}]{ctx}')
    st = i + 1

# 7. fin de la vtable: dump de dwords hasta el primer 0 o ancla
print('\n--- VTABLE 0x354e5034: dimension ---')
voff = va2off(0x354e5034)
i = 0
last_nonzero = -1
while True:
    val = struct.unpack_from('<I', data, voff + 4 * i)[0]
    if val == 0:
        break
    last_nonzero = i
    i += 1
    if i > 400:
        break
print(f'  entradas no-cero consecutivas desde [0]: {last_nonzero + 1} (siguiente valor: 0)')
for j in range(max(0, last_nonzero - 4), last_nonzero + 6):
    val = struct.unpack_from('<I', data, voff + 4 * j)[0]
    print(f'  vt[{j}] (+{j*4:#x}) = {val:#010x}')

# 8. .exp2 libre + relocs de .exp2
print('\n--- .EXP2 mapa de uso (rva 0x9a9000, size 0x12400) ---')
exp2 = [s for s in sections if s[0] == '.exp2'][0]
eoff, esz = exp2[3], exp2[4]
# encuentra corridas de no-ceros
runs = []
i = 0
while i < esz:
    if data[eoff + i] != 0:
        j = i
        while j < esz and not all(b == 0 for b in data[eoff + j:eoff + j + 16]):
            j += 16
        runs.append((i, j))
        i = j
    else:
        i += 16
for a, b in runs:
    va_a = image_base + exp2[1] + a
    va_b = image_base + exp2[1] + b
    print(f'  no-cero: rva {exp2[1]+a:#x}..{exp2[1]+b:#x}  ({b-a} B)')
print(f'  TOTAL seccion: {esz:#x} B -> libres despues del ultimo bloque: {esz - runs[-1][1] if runs else 0:#x} B')

print('\n--- RELOC blocks que cubren paginas de .exp2 ---')
reloc_sec = [s for s in sections if s[0] == '.reloc'][0]
p = reloc_sec[3]
pend = reloc_sec[3] + reloc_sec[4]
while p < pend:
    page, blk = struct.unpack_from('<II', data, p)
    if blk == 0:
        break
    if exp2[1] <= page < exp2[1] + exp2[2]:
        n = (blk - 8) // 2
        ents = []
        for k in range(n):
            e = struct.unpack_from('<H', data, p + 8 + 2 * k)[0]
            ents.append((e >> 12, page + (e & 0xfff)))
        print(f'  page {page:#x}: {n} entradas -> {ents}')
    p += blk

# 9. float del cono de Fire
print('\n--- CONO de Fire: float @0x354c1a08 ---')
fo = va2off(0x354c1a08)
f = struct.unpack_from('<f', data, fo)[0]
print(f'  valor = {f}')
pat = struct.pack('<I', 0x354c1a08)
st = 0
cnt = 0
locs = []
while True:
    i = data.find(pat, st)
    if i < 0:
        break
    va = off2va(i)
    if va:
        cnt += 1
        locs.append(va)
    st = i + 1
print(f'  xrefs: {cnt} -> {[hex(v - image_base) for v in locs]}')

# valores de otros floats clave
for va in (0x354c1a4c, 0x354c1a08, 0x354cc458, 0x354c1a0c):
    o = va2off(va)
    if o:
        try:
            fv = struct.unpack_from('<f', data, o)[0]
            print(f'  float @{va:#x} = {fv}')
        except Exception as e:
            print(f'  float @{va:#x}: {e}')
o = va2off(0x354cc458)
print(f'  qword @0x354cc458 = {struct.unpack_from("<d", data, o)[0]}')
