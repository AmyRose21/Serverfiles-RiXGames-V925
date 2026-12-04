#!/usr/bin/env python3
"""verifica_v23.py — bateria ESTRUCTURAL de la fusion v23 (v13 + veneno v17).
Checks: PE intacto, exports 7053, diff exacto, disasm de los 3 thunks + dtor,
record decodificado, relocs correctos, stub espadas AUSENTE, v11/v13 intactos."""
import pefile, hashlib
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

V13 = '/tmp/zips/v13/entitiesmp.dll'
FUS = '/tmp/fusion_v23/entitiesmp.dll'
PASA, FALLA = [], []
def chk(name, cond, detail=''):
    (PASA if cond else FALLA).append(name + (f' [{detail}]' if detail else ''))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  ({detail})' if detail else ''))

fus = open(FUS,'rb').read(); v13 = open(V13,'rb').read()
pe = pefile.PE(FUS)

# 1) PE/sections/export table intactos
chk('PE sections 6 + .exp2', len(pe.sections) == 5 and pe.sections[4].Name.startswith(b'.exp2'))


chk('exports 7053', len(pe.DIRECTORY_ENTRY_EXPORT.symbols) == 7053, str(len(pe.DIRECTORY_ENTRY_EXPORT.symbols)))
chk('export CNpcAngelKnight1Exp presente', b'CNpcAngelKnight1Exp_DLLClass' in [e.name for e in pe.DIRECTORY_ENTRY_EXPORT.symbols][:7100] or any(e.name == b'CNpcAngelKnight1Exp_DLLClass' for e in pe.DIRECTORY_ENTRY_EXPORT.symbols))

# 2) diff v13 vs fusion: EXACTAMENTE las 11 regiones de veneno
POISON = [(0x499a6b,0x499a6b),(0x499a71,0x499a73),(0x499a8a,0x499a8c),
          (0x499ac0,0x499add),(0x4b8367,0x4b8367),(0x4b836b,0x4b836d),
          (0x69aec2,0x69aec5),(0x69b07e,0x69b07f),(0x6da666,0x6da667),
          (0x6dd0d8,0x6dd0db),(0x6dd0dc,0x6dd0dc)]
diffs = [i for i in range(len(fus)) if fus[i] != v13[i]]
outside = [i for i in diffs if not any(s <= i <= e for s,e in POISON)]
chk('diff vs v13 = solo regiones veneno', not outside, f'{len(diffs)} bytes, fuera={len(outside)}')

# 3) stub espadas v14 AUSENTE (ceros en .exp2 0x9a9900) y call site retail
def sec(name): return [s for s in pe.sections if s.Name.decode().strip(chr(0))==name][0]
exp2 = sec('.exp2'); text = sec('.text')
def r2r(rva, secname):
    s = sec(secname); return s.PointerToRawData + (rva - s.VirtualAddress)
stub = fus[r2r(0x9a9900,'.exp2'):r2r(0x9a9900,'.exp2')+314]
chk('stub espadas v14 AUSENTE (ceros)', stub == b'\x00'*314)
call = fus[r2r(0xfa6e8,'.text'):r2r(0xfa6e8,'.text')+5]
chk('call site 0xfa6e8 = e8 rel32', call[:1] == b'\xe8', call.hex())
# compute target: rel32 at 0xfa6e9
import struct
rel = struct.unpack('<i', fus[r2r(0xfa6e9,'.text'):r2r(0xfa6e9,'.text')+4])[0]
tgt = 0xfa6ed + rel
chk('call 0xfa6e8 -> retail 0xfa2e0 (NO stub)', tgt == 0xfa2e0, hex(tgt))
chk('reloc slots 177/180 = 0 (stub v14 fuera); 178/179 S27 intactos; 181=dummy v17', fus[0x6da65e:0x6da660] == b'\x00\x00' and fus[0x6da664:0x6da666] == b'\x00\x00' and fus[0x6da660:0x6da664] == bytes.fromhex('26348e34') and fus[0x6da666:0x6da668] == bytes.fromhex('d8b4'), fus[0x6da65e:0x6da668].hex())

# 4) thunks decodificados
md = Cs(CS_ARCH_X86, CS_MODE_32)
def dis(rva, n, label):
    r = r2r(rva, '.text')
    return list(md.disasm(fus[r:r+n], rva))
# thunk 2 nodos @0x49a640: nodo espada id 0x45f01 -> ecx 0x359a9b00; modelo -> 0x359a9b18
ins = dis(0x49a640, 0x60, 'thunk')
pushes = [i for i in ins if i.mnemonic == 'push' and i.op_str.startswith('0x')]
ecx1 = [i.op_str for i in ins if i.mnemonic == 'mov' and i.op_str.startswith('ecx, 0x')]
chk('thunk: nodo espada id 0x45f01', 'push 0x45f01' in [f'{i.mnemonic} {i.op_str}' for i in ins])
chk('thunk: nodo espada ecx .exp2 0x359a9b00', 'ecx, 0x359a9b00' in ecx1)
chk('thunk: nodo modelo ecx .exp2 0x359a9b18', 'ecx, 0x359a9b18' in ecx1)
chk('thunk: nodo modelo id 0x4600a', 'push 0x4600a' in [f'{i.mnemonic} {i.op_str}' for i in ins])
# thunk nube @0x49a6c0: {3, 0x4ab04} -> 0x359a9b30, call [0x354be218], ret
ins2 = dis(0x49a6c0, 0x22, 'nube')
txt2 = [f'{i.mnemonic} {i.op_str}' for i in ins2]
chk('nube: nodo {3,0x4ab04} @0x359a9b30 via IAT 0x354be218',
    all(t in txt2 for t in ('push 0x4ab04','mov ecx, 0x359a9b30','call dword ptr [0x354be218]','ret ')), str(txt2))
# array-dtor @0x4b8f60: 3 nodos, ptr 0x359a9b00
ins3 = dis(0x4b8f60, 0x18, 'dtor')
txt3 = [f'{i.mnemonic} {i.op_str}' for i in ins3]
chk('dtor: push 3 / push 0x18 / push 0x359a9b00', 'push 3' in txt3 and 'push 0x18' in txt3 and 'push 0x359a9b00' in txt3)
# record @0x9a94c0: +0x18 = 0x359a9b00, +0x1c = 3
rr = r2r(0x9a94c0, '.exp2')
rec18 = struct.unpack('<I', fus[rr+0x18:rr+0x1c])[0]
rec1c = struct.unpack('<I', fus[rr+0x1c:rr+0x20])[0]
chk('record+0x18 -> array .exp2 0x359a9b00', rec18 == 0x359a9b00, hex(rec18))
chk('record+0x1c count=3', rec1c == 3, str(rec1c))
rec28 = struct.unpack('<I', fus[rr+0x28:rr+0x2c])[0]
chk('record+0x28 class-id 1216 (0x4c0)', rec28 == 1216, hex(rec28))

# 5) relocs: entries viejas retiradas, nueva 0x49a6d7 presente
import struct as st
def reloc_set(raw):
    d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    data = raw[d.VirtualAddress - 0x813000 + 0x646e00:]  # .reloc raw base
    out = {}
    off = 0x646e00
    while off + 8 <= 0x6dcc00:
        page, size = st.unpack('<II', raw[off:off+8])
        if size == 0 or size < 8: break
        for i in range((size-8)//2):
            e = st.unpack('<H', raw[off+8+i*2:off+10+i*2])[0]
            if e >> 12 == 3: out[page + (e & 0xfff)] = off+8+i*2
        off += size
    return out
r13 = reloc_set(v13); r23 = reloc_set(fus)
chk('reloc viejas 0x49a6ce/0x49a6d3 RETIRADAS', 0x49a6ce not in r23 and 0x49a6d3 not in r23)
chk('reloc nueva 0x49a6d7 PRESENTE', 0x49a6d7 in r23)
chk('reloc 0x9a94d8 (record+0x18) PRESENTE', 0x9a94d8 in r23)
chk('total entries v13-2+1 = v23 (295391-1)', len(r13) - len(r23) == 1, f'{len(r13)} vs {len(r23)}')

# 6) v11 wrapper + v13 stub intactos (byte-identicos a v13)
for rva, n, name in ((0x9a9700, 0x100, 'wrapper veneno v11'), (0x9a9800, 0x100, 'stub melee v13')):
    r = r2r(rva, '.exp2')
    chk(f'{name} byte-identico a v13', fus[r:r+n] == v13[r:r+n])
chk('vtable[73] .exp2 0x359a9700 apunta al wrapper (reloc 0x9a976e intacto)', 0x9a976e in r23)

print(f"\n===== {len(PASA)} PASS / {len(FALLA)} FAIL =====")
if FALLA: print("FALLAS:", FALLA)
else:
    print("MD5 fusion:", hashlib.md5(fus).hexdigest())
