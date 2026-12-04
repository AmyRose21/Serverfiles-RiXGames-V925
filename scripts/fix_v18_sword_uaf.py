#!/usr/bin/env python3
"""
v18 — FIX DEL CRASH DE LA LLUVIA DE ESPADAS (use-after-free, 22:43/22:46).
Ver análisis en la cabecera de versiones anteriores de este script.

Estrategia FINAL (montaje quirúrgico mínimo):
  * El preámbulo 0x9a9900..0x9a99d7 (gates + bone + box + FindEntities con
    sus 2 relocs anclados) queda BYTE A BYTE el de v14.
  * Desde 0x9a99d8 (post-call FindEntities) se REESCRIBE:
      count==0? -> dtor
      GUARD: y([esp+0x2c]) >= [esi+0x39c]-1.0 ? si no -> dtor (sin daño)
      DamageAround (patrón v14 exacto)
      latch -> [esi+0x3c8]=1        (antes 0x3a4)
      dtor contenedor; add esp,0x38; tail común (mov ecx,esi; pops; jmp tick)
  * Límite duro 0x9a9b00 (nodos v17).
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

# ---------- 0) sanidad: preámbulo v14 intacto ----------
pre = bytes(data[rva2off(0x9a9900):rva2off(0x9a9900)+0xe0])
assert pre[0x32:0x38] == b'\xff\x15\x70\xe0\x4b\x35', 'ancla1 rota'      # insn 0x9a9932, imm@0x9a9934
assert pre[0xd2:0xd8] == b'\xff\x15\xb8\xe4\x4b\x35', 'ancla2 rota'      # insn 0x9a99d2, imm@0x9a99d4
print('preambulo v14 OK (anclas intactas)')

# ---------- 1) reescritura post-FindEntities ----------
LIM = 0x9a9b00
P = 0x9a99d8
blob = {}

def E(bs, note=''):
    global P
    assert P + len(bs) <= LIM, f'overflow en {P:#x}'
    blob[P] = bs
    print(f'{P:08x}  {note}')
    P += len(bs)
    return P - len(bs)

# etiquetas
fix = {}          # pos del field rel32 a parchear -> label
labels = {}

def JCC(opbytes, label, note=''):
    pos = E(opbytes + b'\x00\x00\x00\x00', note)
    fix[pos + 2] = label

# --- count del contenedor ---
E(b'\x8d\x4c\x24\x18',                       'lea ecx,[esp+0x18]')
E(b'\xe8' + struct.pack('<i', 0xb0a0 - (0x9a99d8 + 5 + 3 + 5)), 'call 0xb0a0 Count')
# ojo: el rel32 se calcula sobre la dirección REAL de la instrucción:
# rehacer el call con la dirección correcta:
P = 0x9a99d8
blob.clear()
E(b'\x8d\x4c\x24\x18',                       'lea ecx,[esp+0x18]')
callc = E(b'\xe8\x00\x00\x00\x00',            'call 0xb0a0 Count')
blob[callc] = b'\xe8' + struct.pack('<i', 0xb0a0 - (callc + 5))
E(b'\x85\xc0',                                'test eax,eax')
JCC(b'\x0f\x8e', 'DTOR',                     'jle DTOR (sin víctimas)')
# --- GUARD de altura (spawn-zone) ---
E(b'\xd9\x86\x9c\x03\x00\x00',               'fld [esi+0x39c]  spawnY')
E(b'\xd9\xe8',                                'fld1')
E(b'\xde\xe1',                                'fsubrp st(1),st  spawn-1.0')
E(b'\xd9\x44\x24\x2c',                        'fld [esp+0x2c]   y')
E(b'\xdf\xe1',                                'fcomip st(1)    y vs spawn-1')
E(b'\xdd\xd8',                                'fstp st(0)      pop spawn-1')
JCC(b'\x0f\x86', 'DTOR',                      'jbe DTOR (zona baja: solo retail)')
# --- DamageAround (patrón v14 literal) ---
E(b'\x83\xec\x0c',                            'sub esp,0xc')
E(b'\x8b\x44\x24\x34',                       'mov eax,[esp+0x34]  x')
E(b'\x89\x04\x24',                            'mov [esp],eax')
E(b'\x8b\x44\x24\x38',                       'mov eax,[esp+0x38]  y')
E(b'\x89\x44\x24\x04',                       'mov [esp+4],eax')
E(b'\x8b\x44\x24\x3c',                       'mov eax,[esp+0x3c]  z')
E(b'\x89\x44\x24\x08',                       'mov [esp+8],eax')
E(b'\x8b\xce',                                'mov ecx,esi')
calld = E(b'\xe8\x00\x00\x00\x00',            'call 0xf9fe0 DamageAround')
blob[calld] = b'\xe8' + struct.pack('<i', 0xf9fe0 - (calld + 5))
# --- latch NUEVO en 0x3c8 ---
E(b'\xc7\x86\xc8\x03\x00\x00\x01\x00\x00\x00', 'mov [esi+0x3c8],1')
# --- DTOR ---
labels['DTOR'] = P
E(b'\x8d\x4c\x24\x18',                        'lea ecx,[esp+0x18]')
calldt = E(b'\xe8\x00\x00\x00\x00',            'call 0x15b10 dtor')
blob[calldt] = b'\xe8' + struct.pack('<i', 0x15b10 - (calldt + 5))
E(b'\x81\xc4\x38\x00\x00\x00',               'add esp,0x38')
# --- tail común (el early-exit 0x9a9a30 del v14 ya NO se usa) ---
E(b'\x8b\xce',                                'mov ecx,esi')
E(b'\x5b',                                    'pop ebx')
E(b'\x5f',                                    'pop edi')
E(b'\x5e',                                    'pop esi')
jmp = E(b'\xe9\x00\x00\x00\x00',              'jmp 0xfa2e0 tick retail')
blob[jmp] = b'\xe9' + struct.pack('<i', 0xfa2e0 - (jmp + 5))

# resolver los jcc hacia 'DTOR':
for pos, label in fix.items():
    rel = labels[label] - (pos + 4)
    bs = blob[pos - 2]
    blob[pos - 2] = bs[:2] + struct.pack('<i', rel)

# ---------- escribir ----------
for rva, bs in blob.items():
    off = rva2off(rva)
    data[off:off+len(bs)] = bs
# rellenar el gap hasta 0x9a9b00 con nops/int3 (limpieza del resto v14):
off = rva2off(P)
for r in range(P, LIM):
    data[rva2off(r)] = 0xcc          # int3 de guarda

open(DLL, 'wb').write(bytes(data))
print('v18 escrito. MD5:', hashlib.md5(bytes(data)).hexdigest())

# ---------- verificación con capstone ----------
print('\n--- stub v18 completo ---')
for ins in md.disasm(bytes(data[rva2off(0x9a9900):rva2off(0x9a9900)+ (P - 0x9a9900)]), 0x9a9900):
    print(f'{ins.address:08x}  {ins.mnemonic:<10s} {ins.op_str}')
