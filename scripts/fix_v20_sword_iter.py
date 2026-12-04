#!/usr/bin/env python3
"""
v20 — FIX DEL CRASH 23:57 (EIP=0x28a, retaddr en heap liberado, edx=12.25f).

v19 mató el NULL-write de la caja (ese ya no ocurre). El crash nuevo: EIP
basura + retaddr en bloque de heap LIBERADO + un importe de daño (12.25f)
en los registros. El stub llamaba DamageAround retail (0xf9fe0) desde un
marco sin SEH/ebp en mitad del tick del arma; el daño mata entidades
mientras el motor itera y algo acaba llamando a un objeto ya liberado.

v20 = réplica ENDURECIDA del bucle de víctimas retail (0xfa134..0xfa2b3):
  1. SNAPSHOT de víctimas aprobadas al stack (filtros IsDerivedFrom retail:
     0x35634a68 y 0x35641a90) — iteración muerta, sin mutación concurrente.
  2. Descriptor de daño [esi+0x494..0x4a0] = posición de la víctima +
     importe [esi+0x3b8] (igual que el retail).
  3. OnDamage via vtable+0x110, thiscall 2 args (callee limpia 8).
  4. dtor retail 0x15b40; frame balanceado a cero al salir.
Convenciones (copiadas del retail, byte a byte):
  GetAt 0xb070         thiscall, 1 arg push, CALLER limpia 4
  Count 0xb0a0         thiscall, sin args
  IsDerivedFrom IAT    cdecl 2 args, CALLER limpia 8
  GetPlacement IAT 0x354be078  thiscall ecx=entidad
  OnDamage vtbl+0x110  thiscall 2 args, CALLEE limpia 8
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = 'entitiesmp.dll'
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL)
md = Cs(CS_ARCH_X86, CS_MODE_32)

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None

# ---------- 0) sanidad: preámbulo v19 intacto ----------
pre = bytes(data[rva2off(0x9a9900):rva2off(0x9a9900)+0xe0])
assert pre[0x32:0x38] == b'\xff\x15\x70\xe0\x4b\x35', 'ancla1 rota'
assert pre[0xd2:0xd8] == b'\xff\x15\xb8\xe4\x4b\x35', 'ancla2 rota'
assert pre[0xbc:0xc4] == b'\xc7\x44\x24\x24\x10\x00\x00\x00', 'cap v19 rota'
print('preambulo v19 OK')

# ---------- 1) emisión de código con resolución de etiquetas ----------
LIM = 0x9a9b00
P = 0x9a99d8
blob = {}          # rva -> bytes (provisional; los rel32 se parchean al final)
labels = {}
jccs = []          # (pos_rel32, opbytes, label)
calls = []         # (pos, target) — call directo

def E(bs, note=''):
    global P
    assert P + len(bs) <= LIM, f'overflow en {P:#x}'
    blob[P] = bs
    print(f'{P:08x}  {note}')
    P += len(bs)
    return P - len(bs)

def JCC(opbytes, label, note=''):
    pos = E(opbytes + b'\x00\x00\x00\x00', note)
    jccs.append((pos + len(opbytes), opbytes, label))

def CALL(target, note=''):
    pos = E(b'\xe8\x00\x00\x00\x00', note)
    calls.append((pos, target))

# ============ CÓDIGO ============
# esi=espada, ebx=ancla array (esp tras sub 0x40),
# edi=índice fuente/daño, edx=índice destino, eax=entidad, ecx=thiscall.

# --- frame extra: array snapshot 16 punteros ---
E(b'\x83\xec\x40',                            'sub esp,0x40  array snapshot')
E(b'\x8b\xdc',                                'mov ebx,esp')
# contenedor = ebx+0x58; hueso x,y,z = ebx+0x68/0x6c/0x70; radio=ebx+0x74.

# --- count ---
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb0a0, 'call 0xb0a0 Count')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x8e', 'DTOR', 'jle DTOR (0 victimas)')

# --- GUARD de altura v18 ---
E(b'\xd9\x86\x9c\x03\x00\x00',               'fld [esi+0x39c] spawnY')
E(b'\xd9\xe8',                                'fld1')
E(b'\xde\xe1',                                'fsubrp st(1),st  spawn-1')
E(b'\xd9\x43\x6c',                            'fld [ebx+0x6c]  y')
E(b'\xdf\xe1',                                'fcomip st(1)')
E(b'\xdd\xd8',                                'fstp st(0)')
JCC(b'\x0f\x86', 'DTOR', 'jbe DTOR (zona baja)')

# --- BUCLE SNAPSHOT ---
E(b'\x33\xff',                                'xor edi,edi  idx fuente')
E(b'\x33\xd2',                                'xor edx,edx  idx destino')
labels['LOOP'] = P
E(b'\x57',                                    'push edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb070, 'call 0xb070 GetAt')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x84', 'NEXT', 'je NEXT')
# filtro clase 1 (0x35634a68):
E(b'\x50',                                    'push eax')
E(b'\x68\x68\x4a\x63\x35',                    'push 0x35634a68')
E(b'\xff\x15\x88\xe3\x4b\x35',               'call dword [0x354be388]')
E(b'\x83\xc4\x08',                            'add esp,8')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x85', 'KEEP', 'jne KEEP')
# filtro clase 2 (0x35641a90):
E(b'\x57',                                    'push edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb070, 'call 0xb070 GetAt (2a clase)')
E(b'\x50',                                    'push eax')
E(b'\x68\x90\x1a\x64\x35',                    'push 0x35641a90')
E(b'\xff\x15\x88\xe3\x4b\x35',               'call dword [0x354be388]')
E(b'\x83\xc4\x08',                            'add esp,8')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x84', 'NEXT', 'je NEXT')
labels['KEEP'] = P
# RE-obtener la entidad (eax = resultado del filtro, no la entidad):
E(b'\x57',                                    'push edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb070, 'call 0xb070 GetAt (re-fetch)')
E(b'\x89\x04\x93',                            'mov [ebx+edx*4],eax')
E(b'\x42',                                    'inc edx')
labels['NEXT'] = P
E(b'\x47',                                    'inc edi')
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0xb0a0, 'call 0xb0a0 Count')
E(b'\x39\xc7',                                'cmp eax,edi')
JCC(b'\x0f\x8f', 'LOOP', 'jg LOOP')

# --- fin snapshot: guardar el nº de aprobadas en [ebx+0x44] ---
E(b'\x89\x53\x44',                            'mov [ebx+0x44],edx  n aprobadas')
E(b'\x85\xd2',                                'test edx,edx')
JCC(b'\x0f\x8e', 'DTOR', 'jle DTOR (0 aprobadas)')

# --- BUCLE DE DAÑO sobre el snapshot ---
E(b'\x33\xff',                                'xor edi,edi')
labels['DLOOP'] = P
E(b'\x8b\x04\xbb',                            'mov eax,[ebx+edi*4] entidad')
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x84', 'DNEXT', 'je DNEXT')
# GetPlacement(thiscall, ecx=entidad) → eax = &placement(12B):
E(b'\x8b\xc8',                                'mov ecx,eax')
E(b'\xff\x15\x78\xe0\x4b\x35',               'call dword [0x354be078]')
# descriptor en [esi+0x494..0x4a0]:
E(b'\x8b\x08',                                'mov ecx,[eax]')
E(b'\x89\x8e\x94\x04\x00\x00',               'mov [esi+0x494],ecx')
E(b'\x8b\x48\x04',                            'mov ecx,[eax+4]')
E(b'\x89\x8e\x98\x04\x00\x00',               'mov [esi+0x498],ecx')
E(b'\x8b\x48\x08',                            'mov ecx,[eax+8]')
E(b'\x89\x8e\x9c\x04\x00\x00',               'mov [esi+0x49c],ecx')
E(b'\x8b\x8e\xb8\x03\x00\x00',               'mov ecx,[esi+0x3b8]')
E(b'\x89\x8e\xa0\x04\x00\x00',               'mov [esi+0x4a0],ecx amount')
# OnDamage: thiscall ecx=entidad, 2 args (desc, owner), callee limpia 8:
E(b'\x8b\x04\xbb',                            'mov eax,[ebx+edi*4] entidad')
E(b'\x8b\x10',                                'mov edx,[eax]     vtable')
E(b'\x8d\x8e\x94\x04\x00\x00',               'lea ecx,[esi+0x494]')
E(b'\x51',                                    'push ecx  desc')
E(b'\x8b\x8e\x64\x03\x00\x00',               'mov ecx,[esi+0x364]')
E(b'\x51',                                    'push ecx  owner')
E(b'\x8b\xc8',                                'mov ecx,eax       entidad (this)')
E(b'\xff\x92\x10\x01\x00\x00',               'call dword [edx+0x110] OnDamage')
labels['DNEXT'] = P
E(b'\x47',                                    'inc edi')
E(b'\x39\x7b\x44',                          'cmp edi,[ebx+0x44]')
JCC(b'\x0f\x8c', 'DLOOP', 'jl DLOOP')

# --- latch ---
E(b'\xc7\x86\xc8\x03\x00\x00\x01\x00\x00\x00', 'mov [esi+0x3c8],1 latch')

# --- DTOR + epílogo ---
labels['DTOR'] = P
E(b'\x8d\x4b\x58',                            'lea ecx,[ebx+0x58]')
CALL(0x15b40, 'call 0x15b40 dtor retail')
E(b'\x83\xc4\x40',                            'add esp,0x40')
E(b'\x81\xc4\x38\x00\x00\x00',               'add esp,0x38')
E(b'\x8b\xce',                                'mov ecx,esi')
E(b'\x5b',                                    'pop ebx')
E(b'\x5f',                                    'pop edi')
E(b'\x5e',                                    'pop esi')
jmp = E(b'\xe9\x00\x00\x00\x00',              'jmp 0xfa2e0 tick retail')
blob[jmp] = b'\xe9' + struct.pack('<i', 0xfa2e0 - (jmp + 5))

# ---------- resolución de saltos y llamadas ----------
for pos, opbytes, label in jccs:
    rel = labels[label] - (pos + 4)
    blob[pos - len(opbytes)] = opbytes + struct.pack('<i', rel)
for pos, target in calls:
    blob[pos] = b'\xe8' + struct.pack('<i', target - (pos + 5))

# ---------- re-apuntar los 3 early-exits del preámbulo al tail nuevo ----------
# (v18 apuntaban a 0x9a9a3b = tail viejo; el tail v20 empieza en TAIL).
TAIL = labels['DTOR']  # el DTOR cae justo antes del epílogo; el early-exit
# debe saltar al epílogo PURO (sin dtor del contenedor que no existe en el
# early path): usar la dirección de 'mov ecx,esi' del epílogo:
# localizar: la última emisión 'mov ecx,esi' antes de los pops:
epi = None
for rva, bs in blob.items():
    if bs == b'\x8b\xce':
        epi = rva
assert epi, 'epílogo no encontrado'
for jpos, opc in ((0x9a990c, '0f85'), (0x9a991a, '0f84'), (0x9a992a, '0f85')):
    rel = epi - (jpos + 6)
    blob[jpos] = bytes.fromhex(opc) + struct.pack('<i', rel)
print(f'early-exits re-apuntados al epílogo nuevo ({epi:#x})')

# ---------- escribir ----------
for rva, bs in blob.items():
    off = rva2off(rva)
    data[off:off+len(bs)] = bs
for r in range(P, LIM):
    data[rva2off(r)] = 0xcc

open(DLL, 'wb').write(bytes(data))
print('v20 escrito. MD5:', hashlib.md5(bytes(data)).hexdigest())

# ---------- verificación con capstone ----------
print('\n--- stub v20 completo (0x9a9900..fin) ---')
for ins in md.disasm(bytes(data[rva2off(0x9a9900):rva2off(0x9a9900)+(P-0x9a9900)]), 0x9a9900):
    print(f'{ins.address:08x}  {ins.mnemonic:<10s} {ins.op_str}')
