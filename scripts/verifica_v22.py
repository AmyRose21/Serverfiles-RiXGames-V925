#!/usr/bin/env python3
"""Verificación final de integridad v21 -> v22:
 1. diff de bytes: TODO cambio dentro de {stub 0x9a9900..0x9a9c00} + bloque reloc
    página 0x9a9000 + dir size. NADA fuera.
 2. exports: 7052 entradas idénticas.
 3. stubs previos intactos: v11 wrapper 0x9a9700 (veneno), v13 0x9a9800 (frustum),
    latch/DTOR/epílogo 0x9a9ad9..0x9a9afe, preámbulo 0x9a9900..0x9a9a04, hook 0xfa6e8.
 4. headers PE coherentes (TimeDateStamp intacto, secciones intactas).
 5. reloc: 5 entradas nuevas presentes, 0 perdidas (set-diff).
"""
import struct, hashlib
import pefile

V21 = '/tmp/rix-repo/entitiesmp.dll'
V22 = '/tmp/rix-repo/entitiesmp.dll.v22'
a = open(V21, 'rb').read()
b = open(V22, 'rb').read()
assert len(a) == len(b), 'tamaños distintos!'
pa, pb = pefile.PE(data=a), pefile.PE(data=b)

def rva2off(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData

# 1) diff de bytes
diffs = [i for i in range(len(a)) if a[i] != b[i]]
print(f'bytes distintos: {len(diffs)}')
# mapear cada diff a RVA
def off2rva(pe, off):
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            return s.VirtualAddress + (off - s.PointerToRawData)
    return None
rvs = sorted(set(r for r in (off2rva(pa, o) for o in diffs) if r is not None))
raw_outside = [hex(o) for o in diffs if off2rva(pa, o) is None]
print('diffs en file-offsets fuera de secciones (headers):', raw_outside if raw_outside else 'ninguno')
# zonas permitidas: stub 0x9a9900..0x9a9c00, reloc dir 0x913000..(dir nuevo fin), bloque 0x9a9000
def in_allowed(rva):
    if rva is None: return False
    if 0x9a9900 <= rva < 0x9a9c00: return True
    # .reloc dir y bloque página 0x9a9000:
    d = pa.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    # bloque 0x9a9000 vive al FINAL del dir: file offsets del bloque:
    # localizar el bloque en v22:
    j = d.VirtualAddress
    end21 = d.VirtualAddress + d.Size
    end22 = pb.OPTIONAL_HEADER.DATA_DIRECTORY[5].VirtualAddress + pb.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size
    # el bloque 0x9a9000 empieza en rva X y acaba en end: diffs en [X-8, end22)
    # aprox: permitir todo rva >= (bloque_start) usando el bloque de v22:
    jj = d.VirtualAddress
    blk = None
    while jj < end22:
        o = rva2off(pb, jj)
        p, sz = struct.unpack_from('<II', b, o)
        if p == 0 or sz < 8: break
        if p == 0x9a9000: blk = (jj, sz); break
        jj += sz
    if blk and blk[0] <= rva < blk[0] + blk[1]: return True
    return False
bad = [hex(r) for r in rvs if not in_allowed(r)]
print('RVAs tocados:', f'{len(rvs)} distintos; fuera de zonas permitidas: {bad if bad else "NINGUNO"}')
assert not bad, 'hay cambios fuera de las zonas permitidas!'

# 2) exports
ea = [(e.name, e.address) for e in pa.DIRECTORY_ENTRY_EXPORT.symbols]
eb = [(e.name, e.address) for e in pb.DIRECTORY_ENTRY_EXPORT.symbols]
assert ea == eb, 'exports cambiaron!'
print(f'exports: {len(ea)} idénticos OK')

# 3) zonas intactas
for name, lo, hi in (('v11 veneno 0x9a9700', 0x9a9700, 0x9a9800),
                     ('v13 frustum 0x9a9800', 0x9a9800, 0x9a9900),
                     ('preámbulo stub', 0x9a9900, 0x9a9a04),
                     ('latch/DTOR/epílogo', 0x9a9ad9, 0x9a9afe)):
    oa, ob = rva2off(pa, lo), rva2off(pb, lo)
    assert a[oa:rva2off(pa, hi)] == b[ob:rva2off(pb, hi)], f'{name} CAMBIÓ!'
    print(f'{name}: intacto OK')
# hook 0xfa6e8 (call->stub)
oa, ob = rva2off(pa, 0xfa6e8), rva2off(pb, 0xfa6e8)
assert a[oa:oa+5] == b[ob:ob+5], 'hook 0xfa6e8 cambió!'
print('hook 0xfa6e8: intacto OK')

# 4) PE headers
assert pa.OPTIONAL_HEADER.SizeOfImage == pb.OPTIONAL_HEADER.SizeOfImage
assert pa.FILE_HEADER.TimeDateStamp == pb.FILE_HEADER.TimeDateStamp
sa = [(s.Name, s.VirtualAddress, s.SizeOfRawData, s.PointerToRawData) for s in pa.sections]
sb = [(s.Name, s.VirtualAddress, s.SizeOfRawData, s.PointerToRawData) for s in pb.sections]
assert sa == sb, 'secciones cambiaron!'
print('PE headers/secciones: idénticos OK')

# 5) relocs: set-diff
def relocs(pe, data):
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    j = d.VirtualAddress; end = j + d.Size
    out = set()
    while j < end:
        o = rva2off(pe, j)
        p, sz = struct.unpack_from('<II', data, o)
        if p == 0 or sz < 8: break
        for e in struct.unpack_from('<%dH' % ((sz-8)//2), data, o+8):
            if (e >> 12) == 3 and (e & 0xfff):
                out.add((p, e & 0xfff))
        j += sz
    return out
ra, rb = relocs(pa, a), relocs(pb, b)
lost = ra - rb
new = rb - ra
print(f'relocs: {len(ra)} -> {len(rb)}; perdidas: {len(lost)}; nuevas: {sorted(hex(0x9a9000+o) for p, o in new)}')
assert not lost, 'se perdieron relocs!'
assert all(p == 0x9a9000 for p, o in new), 'relocs nuevas fuera de página 0x9a9000?'

print('\n=== VERIFICACIÓN DE INTEGRIDAD v22: TODO OK ===')
print('MD5 v21:', hashlib.md5(a).hexdigest())
print('MD5 v22:', hashlib.md5(b).hexdigest())
