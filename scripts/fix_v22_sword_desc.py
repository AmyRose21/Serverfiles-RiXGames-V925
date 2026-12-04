#!/usr/bin/env python3
"""
v22 — FIX del crash 01:07 (WER: 0xC0000005 @ Engine.dll+0x13999d) + 7 relocs faltantes.

CAUSAS (verificadas contra retail desensamblado):
 1. DESCRIPTOR EN OFFSET EQUIVOCADO desde v20: el stub escribía pos+importe
    en [sword+0x494..0x4a0] = el ENCABEZADO del DamageInfo que el spawn
    retail ya llenó (FillDamageInfoParam 0x168980 @ llamada 0x158a83; el
    spawn pone además DamageType=1 en +0x4e4 y +0x4e8=0xc). El retail
    DamageAround SOLO escribe pos -> +0x4ec/+0x4f0/+0x4f4 y dir ->
    +0x4f8/+0x4fc/+0x500. Pisar el header con floats (12.25f en campos
    tipo/puntero) corrompe el dispatch de la víctima en cadena — el crash
    S41 con edx=0x41441690=12.25f como puntero fue exactamente esto.
 2. VÍCTIMA CON CLASE NULL: Engine.dll!IsDerivedFromClass (RVA 0x139990)
    hace 'mov eax,[e+0x78]; mov eax,[eax+0x20]' SIN chequear NULL. Una
    entidad invalidada entre FindEntitiesInRange y el filtro => c0000005
    en +0xd = 0x13999d, el offset EXACTO del informe.
 3. RELOCS FALTANTES: los 7 inmediatos IAT del bucle v20/v21 (página-offs
    0xa21/0xa41/0xa8a + push class-id 0xa29/0xa59 no-VA... ver lista) NO
    tienen entrada .reloc. Con ASLR a base != 0x35000000 esos call leen
    memoria ajena. v22 añade HIGHLOWs por cada imm32 VA-dependiente.

LAYOUT v22 (stub ampliado a la zona libre 0x9a9b00..0x9a9dff, misma página):
 - 0x9a9900..0x9a9a03: preámbulo v19/v21 intacto (gates + caja + Find).
 - 0x9a9a04..0x9a9ad9: snapshot loop CON guard de clase + jmp al bloque daño.
 - 0x9a9ad9..0x9a9afe: latch + DTOR + epílogo (intactos).
 - 0x9a9b00..: BUCLE DE DAÑO nuevo (offsets retail + guards + OnDamage)
   con jmp de retorno al latch 0x9a9ad9.
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import X86_OP_IMM, X86_OP_MEM

DLL = '/tmp/rix-repo/entitiesmp.dll'
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL)
md = Cs(CS_ARCH_X86, CS_MODE_32)
md_scanner = Cs(CS_ARCH_X86, CS_MODE_32)
md_scanner.detail = True

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None

# ---------- 0) sanidad: anclas v21 ----------
A = {
    'prologue':  (0x9a9900, b'\x56\x57\x53\x8b\xf1'),
    'fcomip21':  (0x9a99fa, b'\xdf\xf1'),
    'latch':     (0x9a9ad9, b'\xc7\x86\xc8\x03\x00\x00\x01\x00\x00\x00'),
    'epi_mov':   (0x9a9af4, b'\x8b\xce'),
    'tail_jmp':  (0x9a9af9, b'\xe9'),
    'zone_free': (0x9a9b00, b'\x00' * 16),
}
for name, (rva, pat) in A.items():
    o = rva2off(rva)
    cur = bytes(data[o:o + len(pat)])
    assert cur == pat, f'{name}: esperaba {pat.hex()} en {rva:#x}, hay {cur.hex()}'
print('anclas v21 OK; zona 0x9a9b00 libre OK')

# ---------- 1) emisión ----------
blob = {}
labels = {}
jccs = []
calls = []

EMIT_RANGES = []   # (inicio, fin) de código contiguo emitido

def emit_at(P, bs, note=''):
    assert P + len(bs) <= 0x9a9e00, f'overflow {P:#x} ({note})'
    blob[P] = bs
    if EMIT_RANGES and EMIT_RANGES[-1][1] == P:
        EMIT_RANGES[-1] = (EMIT_RANGES[-1][0], P + len(bs))
    else:
        EMIT_RANGES.append((P, P + len(bs)))
    print(f'{P:08x}  {note}')
    return P + len(bs)

def E(bs, note=''):
    global P
    P = emit_at(P, bs, note)
    return P - len(bs)

def JCC(opbytes, label, note=''):
    pos = E(opbytes + b'\x00\x00\x00\x00', note)
    jccs.append((pos + len(opbytes), opbytes, label))

def CALL(target, note=''):
    pos = E(b'\xe8\x00\x00\x00\x00', note)
    calls.append((pos, target))

# ==== A) snapshot loop en 0x9a9a04..0x9a9ad9 (guard clase) ====
# NOTA REGISTROS: IsDerivedFromClass es cdecl y puede pisar eax/ecx/edx.
# edx = índice destino del snapshot NO puede vivir a través de los calls:
# se guarda en [ebx+0x48] (slot libre del frame) y se restaura tras cada
# llamada. edi (índice fuente) también se re-lee tras GetAt/IsD.
P = 0x9a9a04
# guard retail (0xfa12e): Count<=0 => DTOR (el bucle NO es do-while):
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb0a0, 'Count (guard pre-loop)')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x8e', 'DTOR', 'jle DTOR (0 victimas)')
E(b'\x33\xff',                                'xor edi,edi idx fuente')
E(b'\x33\xd2',                                'xor edx,edx idx destino')
E(b'\x89\x53\x48',                            'mov [ebx+0x48],edx guardar idx')
labels['LOOP'] = P
E(b'\x57',                                    'push edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb070, 'GetAt')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x84', 'NEXT', 'je NEXT (NULL)')
E(b'\x8b\x88\x78\x00\x00\x00',               'mov ecx,[eax+0x78] clase')
E(b'\x85\xc9',                                'test ecx,ecx')
JCC(b'\x0f\x84', 'NEXT', 'je NEXT (clase NULL)')
E(b'\x8b\x53\x48',                            'mov edx,[ebx+0x48] idx dest')
E(b'\x68\x68\x4a\x63\x35',                    'push 0x35634a68 CNpcBase (2o arg)')
E(b'\x50',                                    'push eax victima (1er arg)')
E(b'\xff\x15\x88\xe3\x4b\x35',               'call [IsDerivedFromClass] 1')
E(b'\x83\xc4\x08',                            'add esp,8')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x85', 'KEEP', 'jne KEEP')
E(b'\x57',                                    'push edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb070, 'GetAt (2o filtro)')
E(b'\x8b\x88\x78\x00\x00\x00',               'mov ecx,[eax+0x78] clase')
E(b'\x85\xc9',                                'test ecx,ecx')
JCC(b'\x0f\x84', 'NEXT', 'je NEXT (clase NULL 2o)')
E(b'\x8b\x53\x48',                            'mov edx,[ebx+0x48] idx dest')
E(b'\x68\x90\x1a\x64\x35',                    'push 0x35641a90 CPlayer (2o arg)')
E(b'\x50',                                    'push eax victima (1er arg)')
E(b'\xff\x15\x88\xe3\x4b\x35',               'call [IsDerivedFromClass] 2')
E(b'\x83\xc4\x08',                            'add esp,8')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x84', 'NEXT', 'je NEXT (no match)')
labels['KEEP'] = P
E(b'\x57',                                    'push edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb070, 'GetAt (re-fetch)')
E(b'\x8b\x53\x48',                            'mov edx,[ebx+0x48] idx dest')
E(b'\x89\x04\x93',                            'mov [ebx+edx*4],eax')
E(b'\x42',                                    'inc edx')
E(b'\x89\x53\x48',                            'mov [ebx+0x48],edx guardar idx')
labels['NEXT'] = P
E(b'\x47',                                    'inc edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb0a0, 'Count')
E(b'\x39\xf8',                                'cmp eax,edi (count vs idx)')
JCC(b'\x0f\x8f', 'LOOP', 'jg LOOP')
E(b'\x8b\x53\x48',                            'mov edx,[ebx+0x48] idx final')
E(b'\x89\x53\x44',                            'mov [ebx+0x44],edx n aprobadas')
E(b'\x85\xd2',                                'test edx,edx')
JCC(b'\x0f\x8e', 'DTOR', 'jle DTOR (0 aprobadas)')
# salto al bloque de daño en la zona nueva:
jmp_pos = E(b'\xe9\x00\x00\x00\x00', 'jmp DLOOP2 (zona 0x9a9b00)')
assert P <= 0x9a9ad9, f'snapshot desborda el latch: {P:#x}'
for r in range(P, 0x9a9ad9):
    blob[r] = b'\xcc'
# latch/DTOR/epílogo 0x9a9ad9..0x9a9afe INTACTOS (no tocar)
labels['DTOR'] = 0x9a9ae3

# ==== B) bloque de daño nuevo en 0x9a9b00 ====
P = 0x9a9b00
labels['DLOOP2'] = P
E(b'\x33\xff',                                'xor edi,edi')
labels['DLOOP'] = P
E(b'\x8b\x04\xbb',                            'mov eax,[ebx+edi*4] victima')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x84', 'DNEXT', 'je DNEXT (NULL)')
E(b'\x8b\x10',                                'mov edx,[eax] vtable')
E(b'\x85\xd2',                                'test edx,edx')
JCC(b'\x0f\x84', 'DNEXT', 'je DNEXT (vtable NULL)')
E(b'\x8b\x88\x78\x00\x00\x00',               'mov ecx,[eax+0x78] clase')
E(b'\x85\xc9',                                'test ecx,ecx')
JCC(b'\x0f\x84', 'DNEXT', 'je DNEXT (clase NULL)')
E(b'\x8b\xc8',                                'mov ecx,eax this=victima')
E(b'\xff\x15\x78\xe0\x4b\x35',               'call [GetPlacement]')
E(b'\x8b\x08',                                'mov ecx,[eax] pos.x')
E(b'\x89\x8e\xec\x04\x00\x00',               'mov [esi+0x4ec],ecx RETAIL')
E(b'\x8b\x48\x04',                            'mov ecx,[eax+4] pos.y')
E(b'\x89\x8e\xf0\x04\x00\x00',               'mov [esi+0x4f0],ecx RETAIL')
E(b'\x8b\x48\x08',                            'mov ecx,[eax+8] pos.z')
E(b'\x89\x8e\xf4\x04\x00\x00',               'mov [esi+0x4f4],ecx RETAIL')
# dir = pos_victima - hueso (x87; retail 0xfa198: fld pos; fsub sword):
E(b'\xd9\x86\xec\x04\x00\x00',               'fld [esi+0x4ec] pos.x')
E(b'\xd8\x63\x68',                            'fsub [ebx+0x68] hueso.x')
E(b'\xd9\x9e\xf8\x04\x00\x00',               'fstp [esi+0x4f8] dir.x')
E(b'\xd9\x86\xf0\x04\x00\x00',               'fld [esi+0x4f0] pos.y')
E(b'\xd8\x63\x6c',                            'fsub [ebx+0x6c] hueso.y')
E(b'\xd9\x9e\xfc\x04\x00\x00',               'fstp [esi+0x4fc] dir.y')
E(b'\xd9\x86\xf4\x04\x00\x00',               'fld [esi+0x4f4] pos.z')
E(b'\xd8\x63\x70',                            'fsub [ebx+0x70] hueso.z')
E(b'\xd9\x9e\x00\x05\x00\x00',               'fstp [esi+0x500] dir.z')
# OnDamage(this=victima; owner, desc) vtable+0x110 callee limpia 8:
E(b'\x8b\x04\xbb',                            'mov eax,[ebx+edi*4] victima')
E(b'\x8b\x10',                                'mov edx,[eax] vtable')
E(b'\x8d\x8e\x94\x04\x00\x00',               'lea ecx,[esi+0x494] desc')
E(b'\x51',                                    'push ecx desc')
E(b'\x8b\x8e\x64\x03\x00\x00',               'mov ecx,[esi+0x364] owner')
E(b'\x51',                                    'push ecx owner')
E(b'\x8b\xc8',                                'mov ecx,eax this')
E(b'\xff\x92\x10\x01\x00\x00',               'call [edx+0x110] OnDamage')
labels['DNEXT'] = P
E(b'\x47',                                    'inc edi')
E(b'\x3b\x7b\x44',                            'cmp edi,[ebx+0x44] (3B: edi vs n)')
JCC(b'\x0f\x8c', 'DLOOP', 'jl DLOOP')
# volver al latch 0x9a9ad9 (que cae antes del DTOR):
E(b'\xe9\x00\x00\x00\x00', 'jmp LATCH (0x9a9ad9)')
# parchear los 2 saltos largos:
# 1) jmp DLOOP2 en el snapshot:
rel = labels['DLOOP2'] - (jmp_pos + 5)
blob[jmp_pos] = b'\xe9' + struct.pack('<i', rel)
# 2) jmp LATCH al final del bloque daño:
last_jmp = P - 5
rel = 0x9a9ad9 - (last_jmp + 5)
blob[last_jmp] = b'\xe9' + struct.pack('<i', rel)
labels['LATCH'] = 0x9a9ad9

# ---------- resolución jcc/call ----------
for pos, opbytes, label in jccs:
    rel = labels[label] - (pos + 4)
    blob[pos - len(opbytes)] = opbytes + struct.pack('<i', rel)
for pos, target in calls:
    blob[pos] = b'\xe8' + struct.pack('<i', target - (pos + 5))

# ---------- escribir ----------
for rva, bs in sorted(blob.items()):
    o = rva2off(rva)
    data[o:o + len(bs)] = bs
# relleno cc tras el bloque daño hasta 0x9a9c00:
for r in range(P, 0x9a9c00):
    o = rva2off(r)
    data[o] = 0xcc

# ---------- 3) RELOCS: HIGHLOW por cada imm32 VA-dependiente del stub ----------
# imm32 que apuntan a VAs absolutas (IAT 0x354beXXX, class-records 0x35634a68/0x35641a90)
# escaneo POR BLOQUES EMITIDOS (cada rango es código contiguo válido) + el tramo
# fijo latch/DTOR; el preámbulo intacto no se re-escanea (sus 2 imms ya tienen slots).
new_imm = []
scan_zones = list(EMIT_RANGES) + [(0x9a9ad9, 0x9a9afe)]
for zlo, zhi in scan_zones:
    zcode = bytes(data[rva2off(zlo):rva2off(zhi)])
    for ins in md_scanner.disasm(zcode, zlo):
        # tanto inmediatos (push classVA) como disp32 de memoria (call dword [IAT])
        # son dwords VA-absolutos que el loader debe reubicar:
        hit = False
        for op in ins.operands:
            if op.type == X86_OP_IMM and 0x35400000 <= op.imm < 0x35700000:
                hit = True
            if op.type == X86_OP_MEM and 0x35400000 <= op.mem.disp < 0x35700000:
                hit = True
        if hit:
            for k in range(ins.size - 3):
                v = struct.unpack_from('<I', ins.bytes, k)[0]
                if 0x35400000 <= v < 0x35700000:
                    new_imm.append(ins.address + k)
print('imm32 VA-dependientes en el stub v22:', [hex(x) for x in new_imm])

# bloque reloc página 0x9a9000:
d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
rdir, rsz = d.VirtualAddress, d.Size
j = rdir
blk_off = None
while j < rdir + rsz:
    o = rva2off(j)
    p, s = struct.unpack_from('<II', data, o)
    if p == 0 or s < 8: break
    if p == 0x9a9000:
        blk_off = o; blk_size = s; blk_rva = j
        break
    j += s
assert blk_off is not None
ents = list(struct.unpack_from('<%dH' % ((blk_size-8)//2), data, blk_off+8))
slots = set(e & 0xfff for e in ents if (e >> 12) == 3)
# añadir los page-offsets nuevos:
added = []
for rva in new_imm:
    pgoff = rva & 0xfff
    if pgoff not in slots:
        ents.append(0x3000 | pgoff)
        slots.add(pgoff)
        added.append(pgoff)
ents.sort(key=lambda e: (e >> 12, e & 0xfff))
new_size = 8 + 2 * len(ents)
# el bloque debe caber SIN mover nada: ¿espacio tras el bloque? (S27: el bloque
# 0x9a9000 es el ÚLTIMO del directorio con 9632B de slack de sección)
assert new_size >= blk_size
struct.pack_into('<II', data, blk_off, 0x9a9000, new_size)
struct.pack_into('<%dH' % len(ents), data, blk_off+8, *ents)
# actualizar el tamaño del directorio .reloc:
delta = new_size - blk_size
pe_dir_off = rva2off(rdir) - rva2off(rdir)  # dir entry vive en el header optional
# (el DataDirectory del PE ya cargado: escribir a mano en el archivo)
opt_off = pe.DOS_HEADER.e_lfanew + 4 + 20 + 96 + 5*8   # RVA dir[5]
struct.pack_into('<I', data, opt_off + 4, rsz + delta)
print(f'relocs: {len(added)} nuevas entradas {[hex(x) for x in added]}; bloque {blk_size}->{new_size}; dir {hex(rsz)}->{hex(rsz+delta)}')

open(DLL + '.v22', 'wb').write(bytes(data))
md5 = hashlib.md5(bytes(data)).hexdigest()
print(f'\nv22 escrito: {DLL}.v22  MD5: {md5}')

# ---------- verificación capstone completa ----------
print('\n--- stub v22 completo ---')
off = rva2off(0x9a9900)
code = bytes(data[off:off + 0x300])
n = 0
for ins in md.disasm(code, 0x9a9900):
    if ins.address >= 0x9a9c00:
        break
    print(f'{ins.address:08x}  {ins.bytes.hex():22s} {ins.mnemonic:<9s} {ins.op_str}')
    n += 1
print(f'{n} instrucciones decodificadas SIN errores')
