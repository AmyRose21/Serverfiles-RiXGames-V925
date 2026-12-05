#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v36 build — IMPARABLE 5 RUTAS, convención de llamadas CORRECTA.

FALLO v35 (diagnóstico S64): los hooks #2-5 reemplazaron `call stagger`
por `jmp stub`. Los callees son callee-cleanup (`ret 4`, `ret 0x7c`, `ret`):
sin el `call` no hay retaddr => el `ret N` consume el primer arg como
dirección de retorno => stack corruption para TODA NPC dañada por esas
ramas (rompió el tick del veneno y cualquier daño no-0x72).

v36 = v34 + 5 hooks como CALL + stubs callee-cleanup-correctos:
  stub (15-18 B):
      cmp [ecx], 0x359a9000          ; identity gate (ecx = this)
      je   SKIP                        ; boss -> skip el stagger
      jmp  <stagger original>          ; no-boss -> stagger retail
                                         (el callee hace su propio ret N
                                          y limpia los args del CALLER:
                                          el call del hook los empujó)
  SKIP:
      ret  N                          ; boss: retorno limpio, N = el MISMO
                                       cleanup que haría el stagger
                                       (0x72: c3 | 0x7f: ret 4 |
                                        0x70: ret 0x7c | 0x81: ret 4 |
                                        0x83: c3)
Stubs en .exp2 (zona libre 0x9a9a60..0x9a9aa8):
  #1 0x9a9a60 (rama 0x72, stagger A 0x175690, ret c3)      15 B -> cabe
  #2 0x9a9a80 (rama 0x7f, 0x167f80,  ret 4)                17 B
  #3 0x9a9a98 (rama 0x70, 0x168220,  ret 0x7c)             19 B
  #4 0x9a9ac0 (rama 0x81, 0x1680c0,  ret 4)                17 B
  #5 0x9a9ae0 (rama 0x83, 0x175410,  ret c3)               15 B
  (margen holgado: hasta 0x9aa000 hay 0x158 bytes)
Hooks: los 5 sites mantienen CALL (e8 rel32 -> stub): la convención del
caller queda EXACTAMENTE retail (args en stack, callee limpia).

Base: v34 (6689e77cee50e9b31afa69919d9f8028) = linaje con veneno v17
+ airtouch v32 + clon v12 + stats v33. Salida: v36.
"""
import hashlib, struct
import pefile
import os

SRC = '/home/z/my-project/work/v34/entitiesmp_v34.dll'
OUT = '/home/z/my-project/work/v36/entitiesmp_v36.dll'
BASE = 0x35000000
os.makedirs('/home/z/my-project/work/v36', exist_ok=True)

d = bytearray(open(SRC,'rb').read())
orig = bytes(d)
print(f'base v34 MD5: {hashlib.md5(orig).hexdigest()}')

pe = pefile.PE(data=orig)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro+(rva-va)
    raise ValueError(hex(rva))

VT_CLONE = 0x359a9000

# (hook RVA, stub RVA, stagger RVA, cleanup N, etiqueta)
SITES = [
    (0x176c10, 0x9a9a60, 0x175690, 0x00, 'rama 0x72 (stagger A)'),
    (0x176c54, 0x9a9a80, 0x167f80, 0x04, 'rama 0x7f'),
    (0x176ca4, 0x9a9a98, 0x168220, 0x7c, 'rama 0x70'),
    (0x176ce5, 0x9a9ac0, 0x1680c0, 0x04, 'rama 0x81'),
    (0x176d2b, 0x9a9ae0, 0x175410, 0x00, 'rama 0x83 (stagger B)'),
]

def mk_stub(stub_rva, tgt_rva, cleanup_n):
    # layout: cmp [ecx],imm32 (6) + je SKIP (2) + jmp rel32 (5) + SKIP: ret N (1/3)
    stub_va = BASE + stub_rva
    jmp_off = 8                      # jmp empieza en stub+8
    skip_off = jmp_off + 5           # SKIP empieza en stub+13
    je_rel = skip_off - (6 + 2)      # je en stub+6, next = stub+8
    b  = b'\x81\x39' + struct.pack('<I', VT_CLONE)      # cmp [ecx], imm32
    b += b'\x74' + bytes([je_rel])                      # je -> SKIP
    rel = (BASE + tgt_rva) - (stub_va + jmp_off + 5)      # jmp stagger
    b += b'\xe9' + struct.pack('<i', rel)
    if cleanup_n == 0:
        b += b'\xc3'                                     # ret
    else:
        b += b'\xc2' + struct.pack('<H', cleanup_n)      # ret N
    return b

# ---------------- 1) escribir los 5 stubs y los 5 hooks (CALL) ----------------
for hook_rva, stub_rva, tgt_rva, clean, label in SITES:
    sb = mk_stub(stub_rva, tgt_rva, clean)
    off = rva2off(stub_rva)
    # stub #1 (0x9a9a60): sobreescribe el stub v34 (14B); los demás: zona cero
    if stub_rva != 0x9a9a60:
        assert all(x == 0 for x in d[off:off+len(sb)]), f'zona {stub_rva:#x} no libre ({len(sb)} B)'
    d[off:off+len(sb)] = sb
    # hook: e8 rel32 -> stub (CALL, convención retail intacta)
    hoff = rva2off(hook_rva)
    cur = bytes(d[hoff:hoff+5])
    assert cur[0] == 0xe8, f'hook {hook_rva:#x} no es call: {cur.hex()}'
    # restaurar el call retail ORIGINAL para calcular: rel = stub - (hook+5)
    rel = (BASE + stub_rva) - (BASE + hook_rva + 5)
    d[hoff:hoff+5] = b'\xe8' + struct.pack('<i', rel)
    print(f'[{label}] hook RVA {hook_rva:#x}: call -> stub {stub_rva:#x} ({len(sb)} B, cleanup ret {clean:#x})')

# ---------------- 2) relocs: imm32 de los 4 stubs nuevos ----------------
# (0x9a9a60 ya tenía su reloc del v34: 0x3a62)
reloc = [s for s in secs if s[0] == '.reloc'][0]
ro, rend = reloc[3], reloc[3] + reloc[4]
page = 0x9a9000
found = None
p = ro
while p < rend:
    pg, sz = struct.unpack('<II', d[p:p+8])
    if pg == 0 and sz == 0: break
    if pg == page:
        found = p; break
    p += sz
assert found is not None
pgva, sz = struct.unpack('<II', d[found:found+8])
n_entries = (sz - 8) // 2
entries = [struct.unpack('<H', d[found+8+2*i:found+8+2*i+2])[0] for i in range(n_entries)]

# offsets de los imm32 dentro de la page (stub+2)
new_offs = set()
for hook_rva, stub_rva, tgt_rva, clean, label in SITES:
    imm_off = (stub_rva + 2) - page
    if imm_off == 0xa62:   # stub #1: la reloc v34 (0x3a62) ya cubre este imm
        continue
    new_offs.add(imm_off)
existing = {e & 0xfff for e in entries if (e >> 12) == 3}
dup = new_offs & existing
assert not dup, f'reloc duplicada: {[hex(x) for x in dup]}'

all_entries = sorted(set([e for e in entries if (e >> 12) != 0] +
                         [off | (3 << 12) for off in new_offs]))
while (8 + 2*len(all_entries)) % 4:
    all_entries.append(0)
new_sz = 8 + 2*len(all_entries)
old_sz = sz
assert new_sz >= old_sz

# terminator: el block page 0x9a9000 es el ÚLTIMO con terminator detrás + padding
next_block = found + old_sz
tail_is_term = struct.unpack('<II', d[next_block:next_block+8]) == (0, 0)
assert tail_is_term, 'lo que sigue al block no es terminator'
d[next_block + (new_sz - old_sz): next_block + (new_sz - old_sz) + 8] = struct.pack('<II', 0, 0)

blk = struct.pack('<II', page, new_sz)
for e in all_entries:
    blk += struct.pack('<H', e)
d[found:found+len(blk)] = blk
print(f'reloc block page {page:#x}: size {old_sz} -> {new_sz}, entries {n_entries} -> {len(all_entries)}')
print(f'  nuevas: {[hex(x) for x in sorted(new_offs)]}')

# ---------------- 3) sanity PE ----------------
pe2 = pefile.PE(data=bytes(d))
try:
    pe2.parse_data_directories()
except Exception as e:
    raise SystemExit(f'pefile FALLO: {e}')

open(OUT,'wb').write(bytes(d))
md5 = hashlib.md5(bytes(d)).hexdigest()
print(f'\nv36 escrito: {OUT}')
print(f'MD5 v36: {md5}')
print(f'rollback v34: {hashlib.md5(orig).hexdigest()}')

diffs = [i for i in range(len(d)) if d[i] != orig[i]]
print(f'diff bytes: {len(diffs)}')
groups = []
for i in diffs:
    if groups and i - groups[-1][-1] <= 8: groups[-1].append(i)
    else: groups.append([i])
for g in groups:
    print(f'  zona fileoff {g[0]:#x}..{g[-1]:#x}')
