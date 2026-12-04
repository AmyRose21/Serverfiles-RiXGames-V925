#!/usr/bin/env python3
"""
v21 — FIX del crash 00:35 (WER: 0xC000001D @ EntitiesMP.dll+0x9a99fa).

CAUSA RAÍZ (verificada con GNU as + unicorn):
  0x9a99fa contenía 'df e1'. FCOMIP ST(1) real = 'df f1' (DF F0+i).
  'df e1' cae en el espacio x87 INDEFINIDO → la CPU levanta #UD →
  STATUS_ILLEGAL_INSTRUCTION (0xC000001D) con EIP exactamente en
  0x9a99fa — coincide byte a byte con el informe WER. El crash cae a
  0xfa bytes dentro del stub v20 ⇒ el usuario estaba corriendo v20 y la
  instalación/inyección del parche funcionó.

  ¿Por qué la emulación v20 dio 5/5 verde? El emu de esta build de
  unicorn NO actualiza EFLAGS en FCOMIP, así que el script saltaba la
  instrucción con un hook que fijaba los flags a mano — la instrucción
  nunca se decodificó en emulación y el encoding inviso pasó.

FIX 2 bytes:
  0x9a99fa: df e1 -> df f1  (FCOMIP st(1) real)
  0x9a99f5: de e1 -> de e9  (FSUBRP st(1)): el umbral del guard v18
             quedaba 1-spawn (signo invertido) en vez de spawn-1; con
             spawns altos el umbral era siempre negativo → guard nunca
             activo → daño aéreo SIEMPRE (además del #UD).

VERIFICACIÓN:
  - GNU as ground truth: fcomip st(1)=df f1; fsubrp st(1)=de e9.
  - unicorn + fcom/fstsw/sahf: bone>spawn-1 → daño; bone<=spawn-1 → zona
    baja; bone==spawn-1 → ZF. 168 instrucciones del stub decodificadas
    seguidas; 0 encodings x87 indefinidos restantes.
  - emu_v20_iter sobre v21: PASS A-E + BOX OK.
"""
import struct, hashlib
import pefile

DLL = 'entitiesmp.dll'
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL)

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData

FIXES = {
    0x9a99fa: (b'\xdf\xe1', b'\xdf\xf1', 'FCOMIP st(1) real (df e1 = #UD)'),
    0x9a99f5: (b'\xde\xe1', b'\xde\xe9', 'FSUBRP st(1): umbral spawn-1, no 1-spawn'),
}
for rva, (old, new, note) in FIXES.items():
    off = rva2off(rva)
    cur = bytes(data[off:off + len(old)])
    assert cur == old, f'{rva:#x}: esperaba {old.hex()} hay {cur.hex()}'
    data[off:off + len(new)] = new
    print(f'FIX {rva:#x}: {old.hex()} -> {new.hex()}  ({note})')

open(DLL, 'wb').write(bytes(data))
md5 = hashlib.md5(open(DLL, 'rb').read()).hexdigest()
print('MD5 v21:', md5)

# auditoría: 0 encodings x87 indefinidos en toda la región de stubs
off = rva2off(0x9a9800)
region = bytes(data[off:rva2off(0x9a9b40)])
bad = [(0x9a9800 + i) for i in range(len(region) - 1)
       if region[i] == 0xdf and (region[i + 1] & 0xC0) == 0xC0
       and region[i + 1] < 0xF0 and region[i + 1] != 0xE0]
assert not bad, f'quedan indefinidos: {[hex(a) for a in bad]}'
print('auditoría x87: 0 encodings indefinidos en 0x9a9800..0x9a9b40')
