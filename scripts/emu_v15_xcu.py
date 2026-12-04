#!/usr/bin/env python3
"""Emulación XCU de la v15 en base reubicada 0x606b0000 (ASLR end-to-end):
   - mapear secciones, aplicar relocs de páginas 0x49a000/0x4b8000/0x9a9000
     (los thunks usan imm32 absolutos: BSS + strings + IAT);
   - fake CEntityComponent ctor (ret 0x10) con hook que registra (this, type, id,
     K, file);
   - correr el thunk Exp 0x49a640 (nodos FreeFall + SMC) y el thunk veneno 0x49a6c0
     (nodo KingSkeletonEffect) — el orden del CRT (0x4bea1c < 0x4bea20);
   - asserts: 3 nodos (3,0x4c001)+(5,0x4600a)+(3,0x4ab04), this rebaseado
     0x3565d444, file de la nube rebaseado.
   (Los accesos fs del SEH se NOPean solo en el emulador; unicorn no soporta fs
   en x86-32; no afectan la semántica del registro.)
"""
import struct
from unicorn import *
from unicorn.x86_const import *
import pefile

pe = pefile.PE('entitiesmp.dll', fast_load=False)
dll = open('entitiesmp.dll', 'rb').read()
base = 0x606b0000

mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(base, 0x2000000)
for s in pe.sections:
    mu.mem_write(base + s.VirtualAddress, dll[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])

RELOC_START = 0x646e00
RELOC_END = RELOC_START + 0x93864

def apply_page(pg):
    j = RELOC_START
    while j + 8 <= RELOC_END:
        p, sz = struct.unpack_from('<II', dll, j)
        if p == 0 or sz < 8:
            return False
        if p == pg:
            for e in struct.unpack_from('<%dH' % ((sz - 8) // 2), dll, j + 8):
                t, o = e >> 12, e & 0xfff
                if t == 3 and o:
                    a = base + pg + o
                    old = struct.unpack('<I', mu.mem_read(a, 4))[0]
                    if 0x35000000 <= old < 0x36000000:
                        mu.mem_write(a, struct.pack('<I', old - 0x35000000 + base))
            return True
        j += sz
    return False

for pg in (0x49a000, 0x4b8000, 0x9a9000):
    assert apply_page(pg), f'no reloc block for page {pg:#x}'

# NOP fs (solo emulador):
mu.mem_write(base + 0x49a64a, b'\x90' * 6)
mu.mem_write(base + 0x49a65c, b'\x90' * 7)
mu.mem_write(base + 0x49a6ab, b'\x90' * 7)

fake_ctor = base + 0x1900000
for iat, scr in {0x354be218: 0x1900000, 0x354be248: 0x1904000}.items():
    mu.mem_write(base + (iat - 0x35000000), struct.pack('<I', base + scr))
mu.mem_write(fake_ctor, b'\xc2\x10\x00')          # ret 0x10 (4 args)
mu.mem_write(base + 0x1904000, b'\xc3')
mu.mem_write(base + 0x3fea8e, b'\xc2\x04\x00')    # atexit neutro

STACK = 0x70000000
mu.mem_map(STACK - 0x10000, 0x20000)
mu.mem_map(0x60000000, 0x10000)
mu.mem_write(0x60000000, b'\xcc')

regs = []
def hk(uc, addr, sz, ud):
    if addr == fake_ctor:
        ecx = uc.reg_read(UC_X86_REG_ECX)
        sp = uc.reg_read(UC_X86_REG_ESP)
        regs.append((ecx, struct.unpack('<4I', uc.mem_read(sp + 4, 16))))
mu.hook_add(UC_HOOK_CODE, hk)

def run(rva):
    regs.clear()
    mu.mem_write(STACK, struct.pack('<I', 0x60000000))
    mu.reg_write(UC_X86_REG_ESP, STACK)
    mu.emu_start(base + rva, 0x60000000)
    return list(regs)

t1 = run(0x49a640)
t2 = run(0x49a6c0)
print('thunk Exp  ->', [(hex(c), a[0], hex(a[1]), hex(a[3])) for c, a in t1])
print('thunk nube ->', [(hex(c), a[0], hex(a[1]), hex(a[3])) for c, a in t2])

allr = t1 + t2
seen = {(a[0], a[1]) for _, a in allr}
thiss = {c for c, _ in allr}
files = {a[3] for _, a in allr}
assert (3, 0x4c001) in seen and (5, 0x4600a) in seen and (3, 0x4ab04) in seen, seen
assert base + 0x65d444 in thiss, [hex(x) for x in thiss]
assert 0x354ed420 - 0x35000000 + base in files, [hex(f) for f in files]
print('V15 XCU EMULACIÓN PASS (ASLR 0x606b0000): 3 nodos contiguos, (3,0x4ab04) con file rebaseado')
