#!/usr/bin/env python3
"""S57 emu_v30_sword — bateria dinamica unicorn del stub SwordRainHit_Main.

Ejecuta el stub REAL del DLL v30 (imagen mapeada + callees parcheados SOLO en
memoria con marcadores) en 11 escenarios + 1 escenario ASLR (rebase completo
con relocs del loader aplicados). Regla #28: ejecutarlo antes de embarcar.
"""
import struct
from unicorn import *
from unicorn.x86_const import *

DLL = '/home/z/my-project/work/repo/v30/entitiesmp.dll'
BASE = 0x35000000
STUB_RVA = 0x9a9900
MAIN_RVA = 0x15b1c0
IsValidForEnemy = 0x35166b20
CollisionDist = 0x3516a2f0
DI_CTOR = 0x35004c90
FILL = 0x35168980
VT73_SLOT_RVA = 0x4e5158
VTABLE_RVA = 0x4e5034

data = open(DLL, 'rb').read()
pe = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, pe + 6)[0]
opt_size = struct.unpack_from('<H', data, pe + 20)[0]
opt = pe + 24
reloc_rva, reloc_size = struct.unpack_from('<II', data, opt + 96 + 5 * 8)
secs = []
for i in range(nsec):
    off = opt + opt_size + i * 40
    nm = data[off:off+8].rstrip(b'\x00').decode()
    vsize, vaddr, rsize, raddr = struct.unpack_from('<IIII', data, off + 8)
    secs.append((nm, vaddr, vsize, raddr, rsize))
IMG_END = max(vaddr + max(vsize, rsize) for _, vaddr, vsize, _, rsize in secs)

def build_image(base):
    """imagen mapeada con relocs aplicados (simula el loader); retorna bytes."""
    img = bytearray(0x1000 * ((IMG_END + 0xfff) // 0x1000))
    for nm, vaddr, vsize, raddr, rsize in secs:
        img[vaddr:vaddr + rsize] = data[raddr:raddr + rsize]
    delta = base - BASE
    if delta:
        # walk .reloc
        roff = None
        for nm, vaddr, vsize, raddr, rsize in secs:
            if nm == '.reloc':
                roff = raddr
        p = roff
        end = roff + reloc_size
        while p < end:
            page, blk = struct.unpack_from('<II', data, p)
            if blk == 0:
                break
            n = (blk - 8) // 2
            for k in range(n):
                e = struct.unpack_from('<H', data, p + 8 + 2 * k)[0]
                typ, ofs = e >> 12, e & 0xfff
                if typ == 3:  # HIGHLOW
                    a = page + ofs
                    v = struct.unpack_from('<I', img, a)[0]
                    struct.pack_into('<I', img, a, v + delta)
            p += blk
    return bytes(img), delta

# marcadores scratch
SCRATCH = 0x7000000
SWORD, ANGEL, VICTIM = 0x7000000, 0x7010000, 0x7020000
VVT, MARKER = 0x7030000, 0x7031000
STACK = 0x7f00000
SENT = 0x7e00001

def run(name, base=BASE, state=1, latch=0, has_target=True, owner_slot=156,
        valid=True, dist=4.0, expect_hit=None):
    """expect_hit: None = NO hit; True = hit; False explicito"""
    if expect_hit is None:
        expect_hit = (valid and dist <= 4.0 and state == 1 and latch == 0
                      and has_target and owner_slot == 156)
    img, delta = build_image(base)
    stub = base + STUB_RVA
    main_va = base + MAIN_RVA
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(base, 0x1000 * ((IMG_END + 0xfff) // 0x1000))
    uc.mem_write(base, img)
    uc.mem_map(SCRATCH, 0x40000)
    # una sola region: 0x7e00000..0x8000000 (sentinel 0x7e00001 + stack 0x7f00000)
    uc.mem_map(0x7e00000, 0x200000)

    # --- patch de callees (solo en memoria) ---
    # IsValidForEnemy -> mov eax, valid; ret 4
    uc.mem_write(base + (IsValidForEnemy - BASE),
                 b'\xb8' + struct.pack('<I', 1 if valid else 0) + b'\xc2\x04\x00')
    # CollisionDist -> push dist; fld [esp]; add esp,4; ret 4
    uc.mem_write(base + (CollisionDist - BASE),
                 b'\x68' + struct.pack('<f', dist) + b'\xd9\x04\x24\x83\xc4\x04\xc2\x04\x00')
    # DI ctor -> ret
    uc.mem_write(DI_CTOR if base == BASE else DI_CTOR + delta, b'\xc3')
    # Fill -> ret 8
    uc.mem_write(FILL if base == BASE else FILL + delta, b'\xc2\x08\x00')
    # ReceiveDamage marker -> ret 8
    uc.mem_write(MARKER, b'\xc2\x08\x00')

    # --- entidades falsas ---
    vvt = VVT
    uc.mem_write(VICTIM, struct.pack('<I', vvt))
    uc.mem_write(vvt + 0x110, struct.pack('<I', MARKER))
    uc.mem_write(ANGEL, struct.pack('<I', 0x1234))         # dummy vtable
    uc.mem_write(ANGEL + 0x38ac, struct.pack('<I', owner_slot))
    uc.mem_write(SWORD, struct.pack('<I', 0x5678))         # dummy vtable
    uc.mem_write(SWORD + 0x7c4, struct.pack('<I', state))
    uc.mem_write(SWORD + 0x7d0, struct.pack('<I', latch))
    uc.mem_write(SWORD + 0x368, struct.pack('<I', VICTIM if has_target else 0))
    uc.mem_write(SWORD + 0x364, struct.pack('<I', ANGEL if owner_slot else 0))

    # --- hooks ---
    got = {'main': 0, 'rd': 0, 'rd_args': None, 'ecx_main': None, 'sentinel_ok': False}
    def hook_code(uc_, addr, size, ud):
        if addr == main_va:
            got['main'] += 1
            got['ecx_main'] = uc_.reg_read(UC_X86_REG_ECX)
            uc_.emu_stop()
        elif addr == MARKER:
            esp = uc_.reg_read(UC_X86_REG_ESP)
            attacker = struct.unpack('<I', uc_.mem_read(esp + 4, 4))[0]
            di_ptr = struct.unpack('<I', uc_.mem_read(esp + 8, 4))[0]
            di50 = struct.unpack('<I', uc_.mem_read(di_ptr + 0x50, 4))[0]
            got['rd'] += 1
            got['rd_args'] = (attacker, di_ptr, di50)
    uc.hook_add(UC_HOOK_CODE, hook_code, begin=main_va, end=main_va + 1)
    uc.hook_add(UC_HOOK_CODE, hook_code, begin=MARKER, end=MARKER + 1)

    # --- ejecutar ---
    esp0 = STACK
    uc.reg_write(UC_X86_REG_ESP, esp0)
    uc.mem_write(esp0, struct.pack('<I', SENT))       # "return address" del engine
    uc.reg_write(UC_X86_REG_ECX, SWORD)
    try:
        uc.emu_start(stub, main_va, timeout=2_000_000)
    except UcError as e:
        print(f'  {name}: FALLO unicorn: {e}')
        return False
    # verificaciones
    ok = True
    def chk(cond, msg):
        nonlocal ok
        if not cond:
            print(f'  {name}: FALLO {msg}')
            ok = False
    eip = uc.reg_read(UC_X86_REG_EIP)
    chk(eip == main_va, f'no llego al Main retail (EIP {eip:#x} != {main_va:#x})')
    esp1 = uc.reg_read(UC_X86_REG_ESP)
    chk(esp1 == esp0, f'stack desbalanceado esp {esp1:#x} != {esp0:#x}')
    sent = struct.unpack('<I', uc.mem_read(esp0, 4))[0]
    chk(sent == SENT, f'sentinel corrompido ({sent:#x})')
    ecx_main = uc.reg_read(UC_X86_REG_ECX)
    chk(ecx_main == SWORD, f'ecx al llegar a Main = {ecx_main:#x} != espada')
    tgt_after = struct.unpack('<I', uc.mem_read(SWORD + 0x368, 4))[0]
    if expect_hit:
        chk(got['rd'] == 1, f'ReceiveDamage no llamado (rd={got["rd"]})')
        if got['rd_args']:
            a, dp, d50 = got['rd_args']
            chk(a == SWORD, f'atacante {a:#x} != espada')
            chk(d50 == 0x72, f'DI+0x50 = {d50:#x} != 0x72')
            chk(dp <= STACK and dp > STACK - 0x100, f'&DI {dp:#x} fuera del frame')
        chk(tgt_after == 0, f'target no nilado ({tgt_after:#x})')
    else:
        chk(got['rd'] == 0, f'ReceiveDamage llamado sin hit (rd={got["rd"]})')
        if has_target:
            chk(tgt_after == VICTIM, f'target alterado sin hit ({tgt_after:#x})')
    print(f'  {name}: {"OK" if ok else "FALLO"} (hit={expect_hit}, rd={got["rd"]}, target_despues={tgt_after:#x})')
    return ok

print('=== emu_v30_sword — 12 escenarios ===')
r = []
r.append(run('1 fire-visual (estado 2)', state=2))
r.append(run('2 latch retail puesto', latch=1))
r.append(run('3 sin target', has_target=False))
r.append(run('4 owner = angel retail (slot 103)', owner_slot=103))
r.append(run('5 sin owner', owner_slot=0))
r.append(run('6 target invalido', valid=False))
r.append(run('7 lejos (9.0)', dist=9.0))
r.append(run('8 hit exacto (4.0)', dist=4.0))
r.append(run('9 hit cercano (0.5)', dist=0.5))
r.append(run('10 hit 3.9', dist=3.9))
r.append(run('11 segundo tick (target nilado)', has_target=False, expect_hit=False))
r.append(run('12 ASLR rebase 0x60000000 + hit 2.0', base=0x60000000, dist=2.0))

print()
print('RESULTADO:', 'ALL PASS' if all(r) else 'HAY FALLOS', f'({sum(r)}/{len(r)})')
exit(0 if all(r) else 1)
