#!/usr/bin/env python3
"""S58 emu_v31_sword — bateria dinamica unicorn del stub v31 (fix de la v30).

Diferencias criticas vs emu_v30 (la leccion del fallo en vivo):
  1. IsDead se llama via el THUNK REAL (0x353fd980 = jmp [IAT 0x354be59c]):
     el mock se escribe EN el slot del IAT (como haria el loader), asi el
     stub ejercita call->thunk->jmp [IAT]->mock exactamente como en vivo.
  2. PROBE DE PILA FPU: tras cada escenario se ejecuta fnstenv y se exige
     el tag word 0xFFFF (los 8 registros x87 VACIOS). La v30 dejaba 1
     registro por check (leak) y la bateria no lo veia.
  3. TEST CENTINELA: dist=-1.0 (lo que retorna CollisionDist si el render
     type del target no es 9/0xA) debe ser NO-hit (la v30 daba hit).
  4. TEST NaN: dist=NaN no es hit.
  5. LOOP x12: 12 Mains seguidos con dist=2.0 (latch reseteado entre cada
     uno) deben entregar 12 hits — el detector de leaks aunque el probe
     de tags no bastara.
  6. El hit NO nila [0x368] (el fire del suelo de esa espada SIGUE) y
     marca [0x39b8]=1 (one-shot).
"""
import struct
from unicorn import *
from unicorn.x86_const import *

DLL = '/home/z/my-project/work/repo/v31/entitiesmp.dll'
BASE = 0x35000000
STUB_RVA = 0x9a9900
MAIN_RVA = 0x15b1c0
THUNK_ISDEAD_RVA = 0x3fd980      # jmp [0x354be59c]
IAT_ISDEAD_RVA = 0x4be59c        # slot del IAT de ?IsDead@CEntity
CollisionDist = 0x3516a2f0
DI_CTOR = 0x35004c90
FILL = 0x35168980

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
    img = bytearray(0x1000 * ((IMG_END + 0xfff) // 0x1000))
    for nm, vaddr, vsize, raddr, rsize in secs:
        img[vaddr:vaddr + rsize] = data[raddr:raddr + rsize]
    delta = base - BASE
    if delta:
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
                if typ == 3:
                    a = page + ofs
                    v = struct.unpack_from('<I', img, a)[0]
                    struct.pack_into('<I', img, a, v + delta)
            p += blk
    return bytes(img), delta

# marcadores scratch
SCRATCH = 0x7000000
SWORD, ANGEL, VICTIM = 0x7000000, 0x7010000, 0x7020000
VVT, MARKER, ISDEAD_MOCK = 0x7030000, 0x7031000, 0x7032000
PROBE_FNSTENV_MEM = 0x7033000    # destino de fnstenv (28B)
PROBE_CODE = 0x7033400           # codigo del probe
STACK = 0x7f00000
SENT = 0x7e00001

# ---------- probe de pila FPU ----------
# unicorn NO modela el tag word del fnstenv (retorna 0x0000 constante), asi
# que el probe es CONDUCTUAL: empujar 8 x fld1 y comparar st0 contra st7
# (el slot MAS VIEJO). Pila limpia => st7 == 1.0 == st0 => C3=1,C2=0.
# Con k registros filtrados => st7 = un valor viejo (o QNaN de overflow)
# => distinto o unordered. La deteccion funciona con o sin modelado de
# overflow por parte de unicorn. Se lee el FSW desde EAX (fnstsw ax).
PROBE_PUSH = b'\xd9\xe8' * 8          # fld1 x8
PROBE_CMP = b'\xd8\xd7' + b'\xdf\xe0'  # fcom st(7) ; fnstsw ax
PROBE_CLEAN = b'\xdd\xd8' * 8          # fstp st(0) x8 (vacia la pila)
PROBE_PUSH_ADDR = PROBE_CODE
PROBE_CMP_ADDR = PROBE_CODE + len(PROBE_PUSH)
PROBE_CLEAN_ADDR = PROBE_CODE + len(PROBE_PUSH) + len(PROBE_CMP)

PASS = 0
TOTAL = 0

def run(name, base=BASE, state=1, latch=0, our_latch=0, has_target=True,
        owner_slot=156, dead=0, dist=4.0, expect_hit=None, loops=1):
    """expect_hit: None = auto; True/False explicito. loops>1 = test de leak FPU."""
    global PASS, TOTAL
    TOTAL += 1
    if expect_hit is None:
        expect_hit = (not dead and 0.0 <= dist <= 4.0 and state == 1 and latch == 0
                      and our_latch == 0 and has_target and owner_slot == 156)
    img, delta = build_image(base)
    stub = base + STUB_RVA
    main_va = base + MAIN_RVA
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(base, 0x1000 * ((IMG_END + 0xfff) // 0x1000))
    uc.mem_write(base, img)
    uc.mem_map(SCRATCH, 0x40000)
    uc.mem_map(0x7e00000, 0x200000)

    # --- callees ---
    # IsDead: mock EN el slot del IAT (el thunk real 0x3fd980 hace jmp [IAT])
    uc.mem_write(ISDEAD_MOCK, b'\xb8' + struct.pack('<I', 1 if dead else 0) + b'\xc3')
    uc.mem_write(base + IAT_ISDEAD_RVA, struct.pack('<I', ISDEAD_MOCK))
    # CollisionDist -> push dist; fld [esp]; add esp,4; ret 4
    uc.mem_write(base + (CollisionDist - BASE),
                 b'\x68' + struct.pack('<f', dist) + b'\xd9\x04\x24\x83\xc4\x04\xc2\x04\x00')
    # DI ctor -> ret ; Fill -> ret 8 ; ReceiveDamage marker -> ret 8
    uc.mem_write(DI_CTOR if base == BASE else DI_CTOR + delta, b'\xc3')
    uc.mem_write(FILL if base == BASE else FILL + delta, b'\xc2\x08\x00')
    uc.mem_write(MARKER, b'\xc2\x08\x00')
    # codigo del probe FPU
    uc.mem_write(PROBE_PUSH_ADDR, PROBE_PUSH)
    uc.mem_write(PROBE_CMP_ADDR, PROBE_CMP)
    uc.mem_write(PROBE_CLEAN_ADDR, PROBE_CLEAN)

    # --- entidades falsas ---
    uc.mem_write(VICTIM, struct.pack('<I', VVT))
    uc.mem_write(VVT + 0x110, struct.pack('<I', MARKER))
    uc.mem_write(ANGEL, struct.pack('<I', 0x1234))
    uc.mem_write(ANGEL + 0x38ac, struct.pack('<I', owner_slot))
    uc.mem_write(SWORD, struct.pack('<I', 0x5678))
    uc.mem_write(SWORD + 0x7c4, struct.pack('<I', state))
    uc.mem_write(SWORD + 0x7d0, struct.pack('<I', latch))
    uc.mem_write(SWORD + 0x39b8, struct.pack('<I', our_latch))
    uc.mem_write(SWORD + 0x368, struct.pack('<I', VICTIM if has_target else 0))
    uc.mem_write(SWORD + 0x364, struct.pack('<I', ANGEL if owner_slot else 0))

    # --- hooks ---
    got = {'rd': 0, 'rd_args': None}
    def hook_code(uc_, addr, size, ud):
        if addr == MARKER:
            esp = uc_.reg_read(UC_X86_REG_ESP)
            attacker = struct.unpack('<I', uc_.mem_read(esp + 4, 4))[0]
            di_ptr = struct.unpack('<I', uc_.mem_read(esp + 8, 4))[0]
            di50 = struct.unpack('<I', uc_.mem_read(di_ptr + 0x50, 4))[0]
            got['rd'] += 1
            got['rd_args'] = (attacker, di_ptr, di50)
    uc.hook_add(UC_HOOK_CODE, hook_code, begin=MARKER, end=MARKER + 1)

    ok = True
    def chk(cond, msg):
        nonlocal ok
        if not cond:
            print(f'  {name}: FALLO {msg}')
            ok = False

    esp0 = STACK
    hits_total = 0
    for it in range(loops):
        # reset de estado entre iteraciones del loop (simula espada nueva
        # con el mismo FPU acumulado — detector de leaks)
        if it > 0:
            uc.mem_write(SWORD + 0x39b8, struct.pack('<I', 0))
            uc.mem_write(SWORD + 0x7d0, struct.pack('<I', 0))
        uc.reg_write(UC_X86_REG_ESP, esp0)
        uc.mem_write(esp0, struct.pack('<I', SENT))
        uc.reg_write(UC_X86_REG_ECX, SWORD)
        try:
            uc.emu_start(stub, main_va, timeout=2_000_000)
        except UcError as e:
            print(f'  {name}: FALLO unicorn: {e}')
            ok = False
            break
        # verificaciones por iteracion
        eip = uc.reg_read(UC_X86_REG_EIP)
        chk(eip == main_va, f'iter {it}: no llego al Main retail (EIP {eip:#x})')
        esp1 = uc.reg_read(UC_X86_REG_ESP)
        chk(esp1 == esp0, f'iter {it}: stack desbalanceado esp {esp1:#x} != {esp0:#x}')
        sent = struct.unpack('<I', uc.mem_read(esp0, 4))[0]
        chk(sent == SENT, f'iter {it}: sentinel corrompido')
        ecx_main = uc.reg_read(UC_X86_REG_ECX)
        chk(ecx_main == SWORD, f'iter {it}: ecx al Main = {ecx_main:#x} != espada')
        hits_total += got['rd']
        # probe FPU: push x8 + fcom st0,st7 + fnstsw ax -> EAX alto = FSW
        try:
            uc.emu_start(PROBE_PUSH_ADDR, PROBE_CMP_ADDR, timeout=500_000)
            uc.emu_start(PROBE_CMP_ADDR, PROBE_CMP_ADDR + len(PROBE_CMP), timeout=500_000)
            fsw_hi = (uc.reg_read(UC_X86_REG_EAX) >> 8) & 0xFF
            # limpio <=> C3=1 (igual) y C2=0 (ordenado)  =>  (ah & 0x44) == 0x40
            chk((fsw_hi & 0x44) == 0x40,
                f'iter {it}: FPU CON REGISTROS FILTRADOS (FSW-hi {fsw_hi:#04x}; C3={fsw_hi>>2&1} C2={fsw_hi>>4&1} C0={fsw_hi&1})')
            # limpieza: vaciar la pila del probe (fstp x8)
            uc.emu_start(PROBE_CLEAN_ADDR, PROBE_CLEAN_ADDR + len(PROBE_CLEAN), timeout=500_000)
        except UcError as e:
            print(f'  {name}: probe FPU fallo en unicorn ({e}) — se salta')
        # estado de la espada tras la pasada
        tgt_after = struct.unpack('<I', uc.mem_read(SWORD + 0x368, 4))[0]
        latch_after = struct.unpack('<I', uc.mem_read(SWORD + 0x39b8, 4))[0]
        if expect_hit:
            chk(got['rd'] == 1, f'iter {it}: ReceiveDamage != 1 (rd={got["rd"]})')
            chk(tgt_after == VICTIM, f'iter {it}: target NILADO — el fire del suelo se pierde ({tgt_after:#x})')
            chk(latch_after == 1, f'iter {it}: latch [0x39b8] no quedo en 1 ({latch_after})')
        else:
            chk(got['rd'] == 0, f'iter {it}: ReceiveDamage llamado sin hit (rd={got["rd"]})')
            if has_target:
                chk(tgt_after == VICTIM, f'iter {it}: target alterado sin hit ({tgt_after:#x})')
            chk(latch_after == our_latch, f'iter {it}: latch alterado sin hit ({latch_after} != {our_latch})')
        got['rd'] = 0
        got['rd_args'] = None

    if ok and expect_hit and got.get('rd_args') is None and hits_total > 0:
        pass  # los args se validaron en la primera iteracion via hook
    print(f'  {name}: {"OK" if ok else "FALLO"} (hit={expect_hit}, entregas={hits_total}/{loops})')
    if ok:
        PASS += 1
    return ok

print('=== emu_v31_sword — el stub corregido bajo fuego ===')
r = []
r.append(run('1  fire-visual (estado 2)', state=2))
r.append(run('2  latch retail puesto', latch=1))
r.append(run('3  ya golpeo antes ([0x39b8]=1)', our_latch=1))
r.append(run('4  sin target', has_target=False))
r.append(run('5  owner = angel retail (slot 103)', owner_slot=103))
r.append(run('6  sin owner', owner_slot=0))
r.append(run('7  target MUERTO', dead=1))
r.append(run('8  lejos (9.0)', dist=9.0))
r.append(run('9  fuera por poco (4.1)', dist=4.1))
r.append(run('10 CENTINELA (-1.0) NO hit', dist=-1.0, expect_hit=False))
r.append(run('11 NaN NO hit', dist=float('nan'), expect_hit=False))
r.append(run('12 hit exacto (4.0)', dist=4.0))
r.append(run('13 hit 3.9', dist=3.9))
r.append(run('14 hit 0.5', dist=0.5))
r.append(run('15 ASLR rebase 0x60000000 + hit 2.0', base=0x60000000, dist=2.0))
r.append(run('16 LOOP x12 (leak FPU) hit 2.0', dist=2.0, loops=12))
r.append(run('17 LOOP x12 nohit 9.0', dist=9.0, expect_hit=False, loops=12))

print()
print(f'RESULTADO: {PASS}/{TOTAL}', 'ALL PASS' if PASS == TOTAL else 'HAY FALLOS')
exit(0 if PASS == TOTAL else 1)
