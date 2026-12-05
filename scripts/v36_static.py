#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v36 static verify — 5 hooks CALL + 5 stubs con ret N exacto + relocs."""
import struct, pefile, hashlib
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

d = open('/home/z/my-project/work/v36/entitiesmp_v36.dll','rb').read()
o = open('/home/z/my-project/work/v34/entitiesmp_v34.dll','rb').read()
BASE = 0x35000000
pe = pefile.PE(data=d)
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+vs: return ro+(rva-va)
md = Cs(CS_ARCH_X86, CS_MODE_32)

SITES = [
    (0x176c10, 0x9a9a60, 0x175690, 0x00),
    (0x176c54, 0x9a9a80, 0x167f80, 0x04),
    (0x176ca4, 0x9a9a98, 0x168220, 0x7c),
    (0x176ce5, 0x9a9ac0, 0x1680c0, 0x04),
    (0x176d2b, 0x9a9ae0, 0x175410, 0x00),
]
allok = True

print('=== A) 5 hooks (todos CALL a su stub) ===')
for hook, stub, tgt, clean in SITES:
    off = rva2off(hook)
    ins = list(md.disasm(d[off:off+6], BASE+hook))[0]
    ok = ins.mnemonic == 'call' and int(ins.op_str,16) == BASE+stub
    allok &= ok
    print(f'  [{"OK" if ok else "FAIL"}] hook {hook:#x}: {ins.mnemonic} {ins.op_str}')

print('=== B) 5 stubs: cmp/je->retN/jmp stagger/ret N ===')
for hook, stub, tgt, clean in SITES:
    off = rva2off(stub)
    out = list(md.disasm(d[off:off+20], BASE+stub))
    c1 = out[0].mnemonic == 'cmp' and '0x359a9000' in out[0].op_str
    # je apunta al ret (tras el jmp de 5B)
    je_ins = out[1]
    skip_va = BASE + stub + 13
    c2 = je_ins.mnemonic == 'je' and int(je_ins.op_str,16) == skip_va
    c3 = out[2].mnemonic == 'jmp' and int(out[2].op_str,16) == BASE+tgt
    c4 = out[3].mnemonic == 'ret' and (int(out[3].op_str or '0',16) if out[3].op_str else 0) == clean
    ok = c1 and c2 and c3 and c4
    allok &= ok
    print(f'  [{"OK" if ok else "FAIL"}] stub {stub:#x}: je->{je_ins.op_str} jmp->{out[2].op_str} ret {out[3].op_str!r} (esperado N={clean:#x})')

print('=== C) relocs block page 0x9a9000 ===')
def all_blocks(data):
    pe_ = pefile.PE(data=data)
    r = [s for s in [(x.Name.decode().rstrip('\x00'), x.VirtualAddress, x.Misc_VirtualSize, x.PointerToRawData, x.SizeOfRawData) for x in pe_.sections] if s[0]=='.reloc'][0]
    p = r[3]; end = p + r[4]; out = {}
    while p < end:
        pg, sz = struct.unpack('<II', data[p:p+8])
        if pg==0 and sz==0: break
        if sz < 8: break
        n = (sz-8)//2
        es = [struct.unpack('<H', data[p+8+2*i:p+8+2*i+2])[0] for i in range(n)]
        out.setdefault(pg, []).extend(es)
        p += sz
    return out
b34 = all_blocks(o); b36 = all_blocks(d)
diffpg = [pg for pg in set(b34)|set(b36) if b34.get(pg)!=b36.get(pg)]
e34 = set(b34[0x9a9000]); e36 = set(b36[0x9a9000])
added = sorted(e36-e34); removed = sorted(e34-e36)
need = {(0x9a9a60+2)-0x9a9000, (0x9a9a80+2)-0x9a9000, (0x9a9a98+2)-0x9a9000,
        (0x9a9ac0+2)-0x9a9000, (0x9a9ae0+2)-0x9a9000}
have = {e & 0xfff for e in e36 if (e>>12)==3}
c_ok = set(diffpg)=={0x9a9000} and not removed and need.issubset(have)
allok &= c_ok
print(f'  added: {[hex(x) for x in added]} | removed: {[hex(x) for x in removed]} | 5 imm-offs presentes: {need.issubset(have)}')

print('=== D) vtable del clon INTACTA ===')
vt = struct.unpack('<I', d[rva2off(0x9a9000):rva2off(0x9a9000)+4])[0]
s68 = struct.unpack('<I', d[rva2off(0x9a9000)+68*4:rva2off(0x9a9000)+68*4+4])[0]
d_ok = vt == 0x353fd212 and s68 == 0x35176b10
allok &= d_ok
print(f'  slot0={vt:#x} slot68={s68:#x}: {"OK" if d_ok else "FAIL"}')

print('=== E) veneno v17 + clon v12 + stub v32 INTACTOS (diff vs v34 limitado a zonas) ===')
exp = [(rva2off(rva), sz) for rva, sz in [(0x176c10,5),(0x176c54,5),(0x176ca4,5),(0x176ce5,5),(0x176d2b,5),
        (0x9a9a60,14),(0x9a9a80,16),(0x9a9a98,16),(0x9a9ac0,16),(0x9a9ae0,14)]]
def in_exp(i):
    for off, sz in exp:
        if off <= i < off+sz: return True
    if 0x6da4f0 <= i <= 0x6da700: return True
    return False
diffs = [i for i in range(len(d)) if d[i]!=o[i]]
outside = [i for i in diffs if not in_exp(i)]
e_ok = len(outside)==0
allok &= e_ok
print(f'  total diffs: {len(diffs)}, fuera: {len(outside)} {[hex(i) for i in outside]}')

# F) los puntos calientes del veneno v17 (nodos .exp2 0x9a9b00) vs v23 de referencia
v23 = open('/home/z/my-project/upload/v23/entitiesmp.dll','rb').read()
pe23 = pefile.PE(data=v23)
s23 = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe23.sections]
def rva2off23(rva):
    for n,va,vs,ro,rs in s23:
        if va<=rva<va+vs: return ro+(rva-va)
nodos23 = v23[rva2off23(0x9a9b00):rva2off23(0x9a9b00)+72]
nodos36 = d[rva2off(0x9a9b00):rva2off(0x9a9b00)+72]
f_ok = nodos23 == nodos36
allok &= f_ok
print(f'  nodos veneno v17 @0x9a9b00: v23==v36: {f_ok} ({nodos36[:24].hex()})')

print()
print('ESTÁTICA v36:', 'ALL PASS' if allok else 'FAIL')
print('MD5 v36:', hashlib.md5(d).hexdigest())
