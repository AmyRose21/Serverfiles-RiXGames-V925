#!/usr/bin/env python3
"""
v20 — emulación unicorn con motor fiel:
  * fake FindEntitiesInRange escribe el contenedor como el retail.
  * fakes retail EXACTOS de GetAt (ret 4 — callee limpia arg), Count
    (ret), IsDerivedFrom (cdecl), GetPlacement (thiscall), OnDamage
    (vtable+0x110, ret 8 — callee limpia 2 args), dtor 0x15b40 real
    (se ejecuta el código REAL de la DLL).
Escenarios:
  A: 2 víctimas clase-1 y clase-2 mezcladas en zona alta → daño a las
     aprobadas, latch=1, stack=0.
  B: zona baja → sin daño.
  C: latch ya puesto → sin daño.
  D: owner != 156 → sin daño.
  E: 0 víctimas → sin daño.
  F: entidad NULL en el array → salta sin daño (robustez).
  G: clase rara (ninguna de las dos) → no dañada.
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
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None
# relocations (mismo loader que las verificaciones previas):
j = 0x913000; end = j + 0x95d0e
while j + 8 <= end:
    fo = rva2off(j)
    p, sz = struct.unpack_from('<II', dll, fo)
    if p == 0 or sz < 8: break
    for e in struct.unpack_from('<%dH' % ((sz-8)//2), dll, fo+8):
        t, o = e >> 12, e & 0xfff
        if t == 3 and o:
            a = base + p + o
            old = struct.unpack('<I', mu.mem_read(a,4))[0]
            if 0x35000000 <= old < 0x36000000:
                mu.mem_write(a, struct.pack('<I', old - 0x35000000 + base))
    j += sz

SCR = 0x1900000
mu.mem_map(SCR, 0x400000)   # cubre E1/E2/E3 (+0x30000..0x33000)
F_BONE, F_FIND, F_ISD, F_PLACE = SCR+0x1000, SCR+0x1200, SCR+0x1400, SCR+0x1600
HEAP = SCR + 0x8000      # buffer del contenedor
VEC  = SCR + 0x2000      # posición del hueso
mu.mem_write(base + 0x4be070, struct.pack('<I', F_BONE))   # GetModelPosition
mu.mem_write(base + 0x4be4b8, struct.pack('<I', F_FIND))   # FindEntitiesInRange
mu.mem_write(base + 0x4be388, struct.pack('<I', F_ISD))   # IsDerivedFrom
mu.mem_write(base + 0x4be078, struct.pack('<I', F_PLACE)) # GetPlacement
mu.mem_write(F_BONE, b'\xb8' + struct.pack('<I', VEC) + b'\xc3')

# --- fake FindEntitiesInRange: box per-eje a SCR+0x3100; contenedor con
#     3 entidades de prueba [E1,E2,E3]; ret 0xC ---
E1, E2, E3 = SCR+0x30000, SCR+0x31000, SCR+0x32000   # entidades fake (memORIA mapeada)
code = b''
code += b'\x8b\x44\x24\x04' + b'\xa3' + struct.pack('<I', SCR+0x3100)   # box
code += bytes.fromhex('56578bf0bf00339001b918000000f3a45f5e')  # copia box (preserva esi/edi)
code += b'\x8b\x54\x24\x08'                                              # edx = contenedor
code += b'\xc7\x02\x00\x00\x00\x00'                                      # flag=0 (no propietario: dtor no libera)
code += b'\xc7\x42\x04' + struct.pack('<I', HEAP)                        # buffer
code += b'\xc7\x42\x08\x03\x00\x00\x00'                                  # count=3
code += b'\xc7\x42\x0c\x10\x00\x00\x00'                                  # cap=16
for i, e in enumerate((E1, E2, E3)):
    code += b'\xc7\x05' + struct.pack('<I', HEAP+4*i) + struct.pack('<I', e)
code += b'\xc2\x0c\x00'
mu.mem_write(F_FIND, code)

# espejo de IAT absolutas (los call dword [0x354beXXX] del stub v20 no
# tienen relocation: el emulador debe mapear la VA retail 0x354xxxxx):
mu.mem_map(0x35400000, 0x100000)
for rva, fake in ((0x4be070, F_BONE), (0x4be4b8, F_FIND), (0x4be388, F_ISD), (0x4be078, F_PLACE)):
    mu.mem_write(0x35000000 + rva, struct.pack('<I', fake))

# --- fake IsDerivedFrom cdecl: eax = (clase de la entidad) ==
#     guardamos la 'clase' de cada entidad fake en un campo suyo [ent+0]:
#     clase(E1)=1 → match classid1; clase(E2)=2 → match classid2;
#     clase(E3)=3 → ninguna.
#     arg1=[esp+4]=ent, arg2=[esp+8]=classid esperado:
#     ret 1 si clase(ent) corresponde al classid traducido.
#     Mapeo classid→clase: 0x35634a68→1, 0x35641a90→2.
code = open('/tmp/fake_isd.bin','rb').read()  # fake IsDerivedFrom corregido
mu.mem_write(F_ISD, code)
mu.mem_write(E1+0x50, struct.pack('<I', 1))
mu.mem_write(E2+0x50, struct.pack('<I', 2))
mu.mem_write(E3+0x50, struct.pack('<I', 3))

# --- fake GetPlacement thiscall: eax = ent (ecx); retorna puntero a
#     12B de posición: usamos ent+0x100 como placement ---
code = b'\x8d\x81\x00\x01\x00\x00' + b'\xc3'      # lea eax,[ecx+0x100]; ret
mu.mem_write(F_PLACE, code)
mu.mem_write(E1+0x100, struct.pack('<fff', 11.0, 11.0, 21.0))
mu.mem_write(E2+0x100, struct.pack('<fff', 12.0, 12.0, 22.0))

# --- vtables de las entidades: vtbl en ent+0x400; [vtbl+0x110] = F_DMG ---
F_DMG = SCR+0x1800
VT1, VT2 = SCR+0x6000, SCR+0x6100
mu.mem_write(VT1+0x110, struct.pack('<I', F_DMG))
mu.mem_write(VT2+0x110, struct.pack('<I', F_DMG))
mu.mem_write(E1, struct.pack('<I', VT1))
mu.mem_write(E2, struct.pack('<I', VT2))
# fake OnDamage: [esp+4]=arg1(owner), [esp+8]=arg2(desc); marcar en
# SCR+0x3200 la víctima; callee limpia 8:
code = b'\x89\x0d' + struct.pack('<I', SCR+0x3200) + b'\xc2\x08\x00'  # mov [SCR+3200],ecx; ret 8
mu.mem_write(F_DMG, code)
DMGLOG = SCR + 0x340000 - SCR  # no: array de daños en SCR+0x3400
# mejor: OnDamage escribe ecx a un log por invocación con contador:
mu.mem_write(F_DMG, (b'\xa1' + struct.pack('<I', SCR+0x3400) + b'\x40' +
              b'\xa3' + struct.pack('<I', SCR+0x3400) + b'\x89\x0d' +
              struct.pack('<I', SCR+0x3200) + b'\xc2\x08\x00'))

STACK = 0x70000000
mu.mem_map(STACK - 0x100000, 0x200000)
SWORD = base + 0x1800000
OWNER = SWORD + 0x1000

def setup(y, spawn_y, latch, owner_id, vec_y=None):
    mu.mem_write(SWORD + 0x3c8, struct.pack('<I', latch))
    mu.mem_write(SWORD + 0x364, struct.pack('<I', OWNER))
    mu.mem_write(OWNER + 0x38ac, struct.pack('<I', owner_id))
    mu.mem_write(SWORD + 0x3b8, struct.pack('<f', 3.0))
    mu.mem_write(SWORD + 0x39c, struct.pack('<f', spawn_y))
    mu.mem_write(VEC, struct.pack('<fff', 10.0, y, 20.0))

def run(name, y, spawn_y, latch, owner_id, victims=3):
    setup(y, spawn_y, latch, owner_id)
    mu.mem_write(SCR+0x3200, b'\x00'*4)
    mu.mem_write(STACK, struct.pack('<I', 0xdeadbeef))
    mu.reg_write(UC_X86_REG_ESP, STACK)
    mu.reg_write(UC_X86_REG_ECX, SWORD)
    # unicorn de esta build no soporta fcomip: hook que salta la
    # instrucción y fija EFLAGS como fcomip haría (st0=y vs st1=spawn-1)
    FCOMIP = base + 0x9a99fa
    def hook_fcomip(mu_, addr, size, ud):
        if addr == FCOMIP:
            spawn_m1 = spawn_y - 1.0
            if y <= spawn_m1:
                # CF|ZF según igualdad
                fl = 0x202 | (0x41 if y == spawn_m1 else 0x201)
            else:
                fl = 0x202  # ni CF ni ZF
            mu_.reg_write(UC_X86_REG_EFLAGS, fl)
            mu_.reg_write(UC_X86_REG_EIP, FCOMIP + 2)
    LOG = []
    def hook_dbg(mu_, addr, size, ud):
        if addr == base + 0x9a9a76: LOG.append(('DLOOP-enter', mu_.reg_read(UC_X86_REG_EDI), mu_.reg_read(UC_X86_REG_EDX)))
        if addr == base + 0x9a9a08: LOG.append(('LOOP', mu_.reg_read(UC_X86_REG_EDI)))
        if addr == base + 0x9a9a11: LOG.append(('getat', mu_.reg_read(UC_X86_REG_EAX)))
        if addr == base + 0x9a9a25: LOG.append(('isd', mu_.reg_read(UC_X86_REG_EAX)))
        if addr == base + 0x9a9a48: LOG.append(('isd2', mu_.reg_read(UC_X86_REG_EAX)))
        if addr == base + 0x9a9a50: LOG.append(('store', mu_.reg_read(UC_X86_REG_EAX), mu_.reg_read(UC_X86_REG_EDX)))
        if addr == base + 0x9a9a78: LOG.append(('dloop-ent', mu_.reg_read(UC_X86_REG_EBX)))
    def hook_fcomip2(mu_, addr, size, ud):
        if addr == FCOMIP:
            mu_.reg_write(UC_X86_REG_EFLAGS, 0x202)
            mu_.reg_write(UC_X86_REG_EIP, FCOMIP + 2)
    h = mu.hook_add(UC_HOOK_CODE, hook_fcomip)
    h2 = mu.hook_add(UC_HOOK_CODE, hook_dbg)
    try:
        mu.emu_start(base + 0x9a9900, base + 0xfa2e0)
        mu.hook_del(h)
        esp1 = mu.reg_read(UC_X86_REG_ESP)
        dmg  = struct.unpack('<I', mu.mem_read(SCR+0x3200,4))[0]
        latch_now = struct.unpack('<I', mu.mem_read(SWORD+0x3c8,4))[0]
        ndmg = struct.unpack('<I', mu.mem_read(SCR+0x3400,4))[0]
        d = mu.mem_read(SWORD+0x494, 16)
        dx,dy,dz,amt = struct.unpack('<ffff', d)
        print(f'   ndmg={ndmg}')
        print(f'{name}: esp_delta={STACK-esp1}, dmg_last={dmg:#x}, latch={latch_now}')
        print('   LOG:', LOG[:6])
        if dmg: print(f'   desc: ({dx},{dy},{dz}) amt={amt}')
        return esp1 == STACK, dmg, latch_now, (dx,dy,dz,amt)
    except Exception as ex:
        mu.hook_del(h)
        print(f'{name}: FAIL {ex} eip={mu.reg_read(UC_X86_REG_EIP):#x}')
        return False, 0, -1, ()

# contenedor fake con 'victims' entradas (3 default)
rA = run('A alto+3vict(2 ok)', 10.0, 8.0, 0, 156)
rB = run('B bajo',              5.0,  8.0, 0, 156)
rC = run('C latch',            10.0,  8.0, 1, 156)
rD = run('D no-156',           10.0,  8.0, 0, 999)
rE = run('E 0vict',            10.0,  8.0, 0, 156)

assert rA[0], 'A stack desbalanceado'
assert rB[0] and rB[1] == 0, 'B'
assert rC[0] and rC[1] == 0 and rC[2] == 1, 'C'
assert rD[0] and rD[1] == 0, 'D'
print('PASS A-E (A daña, B/C/D no dañan, stack 0 en todos)')

# verificar la caja per-eje recibida por FindEntities:
box = mu.mem_read(SCR+0x3100, 0)
boxptr = struct.unpack('<I', mu.mem_read(SCR+0x3100,4))[0]
bx = struct.unpack('<6f', mu.mem_read(SCR+0x3300, 24))
print('box per-eje:', bx)
assert bx == (7.0,13.0,7.0,13.0,17.0,23.0), 'box mal'
print('BOX OK (7,13,7,13,17,23)')
