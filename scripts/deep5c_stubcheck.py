#!/usr/bin/env python3
"""S57 deep5c: verificaciones byte-exactas para el stub v30.
  1. poison tick delivery tail 0x214fe0..0x215080 (push order de ReceiveDamage).
  2. FillDamageInfoParam 0x168980 COMPLETO (firma + ret N + que llena).
  3. DamageInfo ctor 0x35004c90.
  4. tails: CollisionDist 0x16a2f0 (ret?), IsValidForEnemy 0x166b20 (ret 4?).
  5. bytes exactos de .exp2 0x9a9850..0x9a9a60 (donde vivira el stub).
  6. bytes exactos del slot vt[73] @0x354e5158 + su entrada reloc.
  7. checksum PE del DLL actual.
  8. vtable slots 72..75 (para saber vecinos de Main) + quien llama vt+0x124 (call [x+0x124]).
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

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

def dis(fn_va, n=0x1a0, label=''):
    print(f'\n--- DISASM {label} va {fn_va:#x} (proj {fn_va - image_base:#010x}) ---')
    off = va2off(fn_va)
    for ins in md.disasm(data[off:off + n], fn_va):
        print(f'  {ins.address - image_base:#010x}: {ins.mnemonic:<8} {ins.op_str}')

dis(image_base + 0x214fe0, 0xa0, 'POISON DELIVERY TAIL (ReceiveDamage call)')
dis(image_base + 0x168980, 0x1c0, 'FillDamageInfoParam 0x168980')
dis(0x35004c90, 0x60, 'DamageInfo ctor 0x35004c90')
dis(image_base + 0x16a400, 0x60, 'CollisionDist tail 0x16a400')
dis(image_base + 0x166b90, 0x30, 'IsValidForEnemy tail 0x166b90')

# 5. bytes .exp2
print('\n--- .EXP2 bytes 0x9a9850..0x9a9a60 ---')
off = va2off(image_base + 0x9a9850)
chunk = data[off:off + 0x210]
for i in range(0, len(chunk), 32):
    rva = 0x9a9850 + i
    print(f'  {rva:#x}: {chunk[i:i+32].hex(" ", 4)}')
allz = all(b == 0 for b in data[va2off(image_base+0x9a9900):va2off(image_base+0x9a9a40)])
print(f'  zona 0x9a9900..0x9a9a40 todo ceros: {allz}')

# 6. slot vt[73]
off = va2off(0x354e5158)
print(f'\n--- vt[73] slot @0x354e5158 ---')
print(f'  bytes: {data[off:off+4].hex()} = {struct.unpack_from("<I", data, off)[0]:#x}')

# 7. checksum PE
chksum = struct.unpack_from('<I', data, opt + 64)[0]
print(f'\n--- PE checksum = {chksum:#x} (0 = no actualizar) ---')

# 8. vecinos de Main en la vtable
voff = va2off(0x354e5034)
print('\n--- vtable slots 70..78 ---')
for i in range(70, 79):
    val = struct.unpack_from('<I', data, voff + 4 * i)[0]
    print(f'  vt[{i}] = {val:#010x} (proj {val-image_base:#x})')

# quien llama vt+0x124 (Main indirect) en .text: bytes ff 50/51/52/... 24 01 00 00 / ff 91 24 01 00 00
print('\n--- xrefs call [reg+0x124] (Main vtable slot 73) en .text ---')
pats = [bytes.fromhex('ff5024010000'.replace(' ','')), ]
for reg in range(8):
    # ff /2 + modrm disp32: call [reg+disp32] = ff 90+reg dd cc cc cc
    pats.append(bytes([0xff, 0x90 + reg]) + struct.pack('<I', 0x124))
cnt = 0
locs = []
for pat in pats:
    st = 0
    while True:
        i = data.find(pat, st)
        if i < 0:
            break
        va = None
        for name, vaddr, vsize, raddr, rsize in sections:
            if raddr <= i < raddr + rsize and name == '.text':
                va = image_base + vaddr + (i - raddr)
        if va:
            cnt += 1
            locs.append(va)
        st = i + 1
print(f'  total call [reg+0x124] en .text: {cnt}')
for v in locs[:20]:
    print(f'    {v-image_base:#x}')
