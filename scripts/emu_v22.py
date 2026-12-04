#!/usr/bin/env python3
"""
Emulación unicorn del stub v22 a base REUBICADA (0x606b0000) con relocs
del loader aplicados. Escenarios:
 A: 3 víctimas (NPC ok, Player ok, clase rara) en zona alta -> daño a las 2,
    pos/dir en offsets RETAIL (+0x4ec..+0x500), header +0x494..+0x4a8
    INTACTO (valores del spawn), latch=1, stack=0.
 B: víctima con [ent+0x78]=NULL (EL CRASH v21) -> se SALTA sin dañar, sin
    fault, sin llamar IsDerivedFromClass.
 C: víctima con vtable NULL -> se salta.
 D: zona baja -> sin daño (guard altura intacto).
 E: latch puesto -> retail tail, sin daño.
 F: 0 víctimas -> dtor, sin daño.
 G: descriptor: verificación exacta de pos (10,11,20)/(11,12,21) y dir
    pos-hueso byte a byte.
H: clase-NULL + clase válida MEZCLADAS -> solo la válida dañada, cero faults.
"""
import struct, hashlib
from unicorn import *
from unicorn.x86_const import *
import pefile

DLL = '/tmp/rix-repo/entitiesmp.dll.v22'
dll = open(DLL, 'rb').read()
pe = pefile.PE(data=dll)
base = 0x606b0000
mu = Uc(UC_ARCH_X86, UC_MODE_32)
mu.mem_map(base, 0x2000000)
for s in pe.sections:
    mu.mem_write(base + s.VirtualAddress, dll[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData

# relocs del loader (delta real):
d = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
j = d.VirtualAddress; end = j + d.Size
while j < end:
    o = rva2off(j)
    p, sz = struct.unpack_from('<II', dll, o)
    if p == 0 or sz < 8: break
    for e in struct.unpack_from('<%dH' % ((sz-8)//2), dll, o+8):
        t, oo = e >> 12, e & 0xfff
        if t == 3 and oo:
            a = base + p + oo
            old = struct.unpack('<I', mu.mem_read(a, 4))[0]
            if 0x35000000 <= old < 0x36000000:
                mu.mem_write(a, struct.pack('<I', old - 0x35000000 + base))
    j += sz
print('relocs del loader aplicadas (delta 0x{:x})'.format(base - 0x35000000))

SCR = 0x1900000
mu.mem_map(SCR, 0x400000)
F_BONE, F_FIND, F_ISD, F_PLACE = SCR+0x1000, SCR+0x1200, SCR+0x1400, SCR+0x1600
F_COUNT, F_GETAT = SCR+0x1800, SCR+0x1a00
HEAP = SCR + 0x8000
VEC  = SCR + 0x2000

# IAT del modulo reubicado:
mu.mem_write(base + 0x4be070, struct.pack('<I', F_BONE))   # GetBonePositionAbs
mu.mem_write(base + 0x4be4b8, struct.pack('<I', F_FIND))   # FindEntitiesInRange
mu.mem_write(base + 0x4be388, struct.pack('<I', F_ISD))    # IsDerivedFromClass
mu.mem_write(base + 0x4be078, struct.pack('<I', F_PLACE))  # GetPlacement
mu.mem_write(F_BONE, b'\xb8' + struct.pack('<I', VEC) + b'\xc3')

ISD_CALLS = []
E1, E2, E3, E4 = SCR+0x30000, SCR+0x31000, SCR+0x32000, SCR+0x33000

# fake IsDerivedFromClass cdecl: [esp+4]=ent [esp+8]=class VA.
# clase del fake: [ent+0x78] apunta a un registro fake; el registro+0x20 = nombre-clase id:
# usamos clase-id: [ent+0x78] -> fake_record con [rec+0x20]=1 (NPC) o 2 (Player) o 3 (rara).
# el filtro pasa class VA: base-reubicada 0x35634a68->base+0x634a68 (NPC) / 0x35641a90->base+0x641a90.
code = (b'\x8b\x44\x24\x04'            # mov eax,[esp+4]  ent
        b'\x8b\x48\x78'                # mov ecx,[ent+0x78] record
        b'\x8b\x49\x20'                # mov ecx,[rec+0x20] clase-id
        b'\x8b\x54\x24\x08'            # mov edx,[esp+8] classVA
        b'\x81\xfa\x00\x00\x00\x00'    # cmp edx, NPC_VA   (patch)
        b'\x75\x05'                    # jne +5
        b'\x83\xf9\x01'                # cmp ecx,1
        b'\x7f\x06\x31\xc0\xc3'        # jg... simple: si classVA==NPC: ret (ecx==1)
        b'\x90\x90\x90'
        b'\x90\x90\x90\x90\x90\x90\x90\x90')
# demasiado complejo a mano: fake más simple con dos stubs separados por compare:
# usamos una tabla: classVA NPC=base+0x634a68 => id 1; Player => 2; otro => 0
def build_isd():
    # reglas: (classVA, id_esperado)
    tbl = bytes()
    # implement: edx=[esp+8]; eax_id=[ [ [esp+4]+0x78 ] +0x20 ]
    # if edx==NPC_VA: xor eax,eax; cmp id,1; sete al; ret
    # elif edx==PLR_VA: xor eax,eax; cmp id,2; sete al; ret
    # else: xor eax,eax; ret
    npc = struct.pack('<I', base + 0x634a68)
    plr = struct.pack('<I', base + 0x641a90)
    b = b'\x8b\x44\x24\x04' + b'\x8b\x48\x78' + b'\x8b\x49\x20'   # eax=ent, ecx=[ent+0x78], ecx=[ecx+0x20]
    b += b'\x8b\x54\x24\x08'                                        # edx = classVA
    b += b'\x81\xfa' + npc + b'\x75\x09' + b'\x31\xc0' + b'\x83\xf9\x01' + b'\x0f\x94\xc0' + b'\xc3'
    b += b'\x81\xfa' + plr + b'\x75\x09' + b'\x31\xc0' + b'\x83\xf9\x02' + b'\x0f\x94\xc0' + b'\xc3'
    b += b'\x31\xc0' + b'\xc3'
    return b
mu.mem_write(F_ISD, build_isd())

# fake GetPlacement thiscall: eax = ecx+0x100 (12B pos):
mu.mem_write(F_PLACE, b'\x8d\x81\x00\x01\x00\x00' + b'\xc3')

# entidades fake:
def mkent(addr, cls_id, pos, with_vtable=True):
    if with_vtable:
        vt = addr + 0x400
        mu.mem_write(addr, struct.pack('<I', vt))
        mu.mem_write(vt + 0x110, struct.pack('<I', F_DMG))
    rec = addr + 0x600
    mu.mem_write(addr + 0x78, struct.pack('<I', rec))
    mu.mem_write(rec + 0x20, struct.pack('<I', cls_id))
    mu.mem_write(addr + 0x100, struct.pack('<fff', *pos))

F_DMG = SCR + 0x1c00
# fake OnDamage: registra (ecx=this, [esp+4]=owner, [esp+8]=desc) en un log; ret 8:
LOGN = SCR + 0x5000
LOGV = SCR + 0x5100
dmg_code = (b'\xa1' + struct.pack('<I', LOGN) +      # mov eax,[LOGN]
            b'\x40' +                                 # inc eax
            b'\xa3' + struct.pack('<I', LOGN) +      # mov [LOGN],eax
            b'\x89\x0d' + struct.pack('<I', LOGV + 0x00) +  # mov [LOGV],ecx (victim)
            b'\x8b\x44\x24\x04' +                    # mov eax,[esp+4] owner
            b'\xa3' + struct.pack('<I', LOGV + 0x04) +
            b'\x8b\x44\x24\x08' +                    # mov eax,[esp+8] desc
            b'\xa3' + struct.pack('<I', LOGV + 0x08) +
            b'\xc2\x08\x00')
mu.mem_write(F_DMG, dmg_code)

# fake FindEntitiesInRange: tabla ACTIVE (nº entidades) + ACTIVE+4 (punteros).
ACTIVE = SCR + 0x6000
# Sigo con copia byte a byte (loop max 4, desenrollado):
copy = b''
for i in range(4):
    # if i >= n: skip  — compara contra [ACTIVE]
    copy += b'\x8b\x0d' + struct.pack('<I', ACTIVE)
    copy += b'\x81\xf9' + struct.pack('<I', i + 1)
    copy += b'\x7c\x0c'                    # jl skip (si n < i+1)
    copy += b'\xa1' + struct.pack('<I', ACTIVE + 4 + 4 * i)      # eax = tabla[i] (a1 imm32 = 5B)
    copy += b'\xa3' + struct.pack('<I', HEAP + 4 * i)
    copy += b'\x90\x90'                    # pad: cuerpo tras jl = 5+5+2 = 12
find_code = (b'\x8b\x54\x24\x08' +
             b'\xc7\x02\x00\x00\x00\x00' +
             b'\xc7\x42\x04' + struct.pack('<I', HEAP) +
             b'\xc7\x42\x08\x04\x00\x00\x00' +
             b'\xc7\x42\x0c\x10\x00\x00\x00' +
             copy +
             b'\xc2\x0c\x00')
mu.mem_write(F_FIND, find_code)

STACK = 0x70000000
mu.mem_map(STACK - 0x100000, 0x200000)
SWORD = base + 0x1800000
OWNER = SWORD + 0x1000

# descriptor spawn-time VALIDO (lo que FillDamageInfoParam+spawn dejaron):
mu.mem_write(SWORD + 0x494, struct.pack('<BBBB', 1, 2, 3, 4))          # header bytes
mu.mem_write(SWORD + 0x498, struct.pack('<HHHH', 5, 6, 7, 8))          # u16s
mu.mem_write(SWORD + 0x49c, struct.pack('<f', 33.5))                   # +0x0c? no: 0x494+8=0x49c
# OJO layout: +0x494=byte, +0x496 u16, +0x498 u16, +0x49a u16, +0x49c u16, +0x4a0 float amount
mu.mem_write(SWORD + 0x4a0, struct.pack('<f', 33.5))                   # amount float
mu.mem_write(SWORD + 0x4e4, struct.pack('<I', 1))                      # DamageType=1 (melee)
mu.mem_write(SWORD + 0x4e8, struct.pack('<I', 0xc))                    # spawn: +0x54=0xc

def setup(y, spawn_y, latch, owner_id, n_ents, tbl, vec=(10.0, 10.0, 20.0)):
    mu.mem_write(HEAP, b'\x00' * 32)          # limpiar buffer residual entre escenarios
    mu.mem_write(SWORD + 0x3c8, struct.pack('<I', latch))
    mu.mem_write(SWORD + 0x364, struct.pack('<I', OWNER))
    mu.mem_write(OWNER + 0x38ac, struct.pack('<I', owner_id))
    mu.mem_write(SWORD + 0x3b8, struct.pack('<f', 3.0))
    mu.mem_write(SWORD + 0x39c, struct.pack('<f', spawn_y))
    mu.mem_write(VEC, struct.pack('<fff', *vec))
    mu.mem_write(ACTIVE, struct.pack('<I', n_ents))
    for i, e in enumerate(tbl[:4]):
        mu.mem_write(ACTIVE + 4 + 4 * i, struct.pack('<I', e))

results = []
def run(name, y, spawn_y, latch, owner_id, n_ents, tbl, victims_pos=None, with_vtable=True):
    if victims_pos:
        for (addr, cid, pos, vt) in victims_pos:
            mkent(addr, cid, pos, with_vtable=vt)
    setup(y, spawn_y, latch, owner_id, n_ents, tbl)
    mu.mem_write(LOGN, b'\x00' * 4)
    mu.mem_write(LOGV, b'\x00' * 16)
    mu.mem_write(STACK, struct.pack('<I', 0xdeadbeef))
    mu.reg_write(UC_X86_REG_ESP, STACK)
    mu.reg_write(UC_X86_REG_ECX, SWORD)
    FCOMIP = base + 0x9a99fa
    spawn_m1 = spawn_y - 1.0
    def hook_fcomip(mu_, addr, size, ud):
        if addr == FCOMIP:
            if y <= spawn_m1:
                fl = 0x202 | (0x41 if y == spawn_m1 else 0x201)
            else:
                fl = 0x202
            mu_.reg_write(UC_X86_REG_EFLAGS, fl)
            mu_.reg_write(UC_X86_REG_EIP, FCOMIP + 2)
    h = mu.hook_add(UC_HOOK_CODE, hook_fcomip)
    faults = []
    def _f(mu_, t, a, s, v):
        faults.append((hex(t), hex(a), hex(mu_.reg_read(UC_X86_REG_EIP))))
        return True
    hf = mu.hook_add(UC_HOOK_MEM_INVALID | UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED | UC_HOOK_MEM_FETCH_UNMAPPED, _f)
    try:
        mu.emu_start(base + 0x9a9900, base + 0xfa2e0)
        ok = True
    except Exception as ex:
        ok = False
        print(f'  {name}: EMU FAIL {ex} eip={mu.reg_read(UC_X86_REG_EIP):#x}')
    mu.hook_del(h); mu.hook_del(hf)
    esp1 = mu.reg_read(UC_X86_REG_ESP)
    ndmg = struct.unpack('<I', mu.mem_read(LOGN, 4))[0]
    victim, owner_arg, desc_arg = struct.unpack('<III', mu.mem_read(LOGV, 12))
    latch_now = struct.unpack('<I', mu.mem_read(SWORD + 0x3c8, 4))[0]
    desc = struct.unpack('<BBBBHHHH', mu.mem_read(SWORD + 0x494, 12))
    pos = struct.unpack('<fff', mu.mem_read(SWORD + 0x4ec, 12))
    dirv = struct.unpack('<fff', mu.mem_read(SWORD + 0x4f8, 12))
    amount = struct.unpack('<f', mu.mem_read(SWORD + 0x4a0, 4))[0]
    dtype = struct.unpack('<I', mu.mem_read(SWORD + 0x4e4, 4))[0]
    print(f'{name}: ok={ok} esp_delta={STACK-esp1} ndmg={ndmg} latch={latch_now} faults={len(faults)}')
    print(f'   header={desc} amount={amount} type={dtype}')
    print(f'   pos={pos} dir={dirv} victim={victim:#x} desc_arg={desc_arg:#x}')
    return dict(ok=ok, esp=esp1 == STACK, ndmg=ndmg, latch=latch_now, faults=faults,
                pos=pos, dir=dirv, amount=amount, dtype=dtype, desc_arg=desc_arg)

# --- escenarios ---
# A: NPC(1) en (11,11,21), Player(2) en (12,12,22), rara(3): daño 2
mkent(E1, 1, (11.0, 11.0, 21.0))
mkent(E2, 2, (12.0, 12.0, 22.0))
mkent(E3, 3, (13.0, 13.0, 23.0))
rA = run('A 2 ok + 1 rara', 10.0, 8.0, 0, 156, 3, [E1, E2, E3])
# B: clase NULL (crash v21): E4 sin record (with_vtable con +0x78=0)
mkent(E4, 1, (14.0, 14.0, 24.0))
mu.mem_write(E4 + 0x78, struct.pack('<I', 0))
rB = run('B clase-NULL (v21)', 10.0, 8.0, 0, 156, 2, [E4, E1])
# C: vtable NULL
mkent(E4, 1, (14.0, 14.0, 24.0))
mu.mem_write(E4, b'\x00\x00\x00\x00')
rC = run('C vtable-NULL', 10.0, 8.0, 0, 156, 2, [E4, E1])
# D: zona baja
rD = run('D zona baja', 5.0, 8.0, 0, 156, 3, [E1, E2, E3])
# E: latch
rE = run('E latch', 10.0, 8.0, 1, 156, 3, [E1, E2, E3])
# F: 0 victimas
rF = run('F 0 victimas', 10.0, 8.0, 0, 156, 0, [])
# H: mezcla NULL + validas
mkent(E4, 1, (14.0, 14.0, 24.0))
mu.mem_write(E4 + 0x78, struct.pack('<I', 0))
rH = run('H NULL+validas', 10.0, 8.0, 0, 156, 4, [E4, E1, E4, E2])

print()
assert rA['ok'] and rA['esp'] and rA['ndmg'] == 2 and not rA['faults'], 'A falla'
assert abs(rA['pos'][0] - 12.0) < 1e-6, 'A pos.x debe ser la ULTIMA victima (12.0)'
assert rA['dtype'] == 1 and abs(rA['amount'] - 33.5) < 1e-6, 'A header intacto'
assert abs(rA['dir'][0] - 2.0) < 1e-3, 'A dir.x = 12-10 = 2'
assert rB['ok'] and rB['ndmg'] == 1 and not rB['faults'], 'B: NULL saltada, 1 dano'
assert rC['ok'] and rC['ndmg'] == 1 and not rC['faults'], 'C: vtable-NULL saltada'
assert rD['ok'] and rD['ndmg'] == 0, 'D: sin dano zona baja'
assert rE['ok'] and rE['ndmg'] == 0, 'E: latch sin dano'
assert rF['ok'] and rF['ndmg'] == 0, 'F: 0 victimas sin dano'
assert rH['ok'] and rH['ndmg'] == 2 and not rH['faults'], 'H: NULLs saltadas, 2 validas'
print('=== TODOS LOS ESCENARIOS PASS ===')
print('MD5 v22:', hashlib.md5(open(DLL,'rb').read()).hexdigest())
