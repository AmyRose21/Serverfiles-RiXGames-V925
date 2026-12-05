#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S68 v38 UNICORN BATTERY — BERSERKER WOLF imparable (patron v37 aplicado
al CNpcBerserkerWolf: vtable runtime .rdata RVA 0x4e6b2c, slot[68] @0x4e6c3c).

Cases (each on 2 ASLR bases):
  berserker_072/070/083 : berserker instance dispatching via its REAL vtable
             slot68 (read from the relocated image = Diablo RD) + DamageInfo
             kinds 0x72 (player weapons), 0x70 (AcidPoison), 0x83 (Stun)
             -> MUST: never enter any of the 5 pain functions nor the shared
             angel RD 0x176b10; HP [this+0x270] set to exactly 1000-100;
             secondary [0x278] to 0-50; kick reached; `ret 8` clean return.
  npc_072/081 : positive control — normal creature (slot68 = REAL shared RD,
             retail) -> MUST reach stagger 0x175690 / Weakening 0x1680c0 via
             the retail CALL with the exact retail return address on stack.
  Extra image checks per base (relocated): berserker slot68 == base+0x1a31d0;
  GoldenWolf slot68 == base+0x169030; WhiteWolf == base+0x171dd0;
  BerserkerWolfBase slot68 == base+0x176b10 (retail shared).

Method (S63/S64/S66 lessons): REAL sections by RVA, REAL HIGHLOW relocs,
mocks ONLY in IAT + engine globals; the REAL retail Diablo RD runs entry to
its final `ret 8`.
"""
import struct, sys
from unicorn import *
from unicorn.x86_const import *
import pefile

DLL = '/home/z/my-project/rakion/work/s68/entitiesmp_v38.dll'
d = open(DLL, 'rb').read()
pe = pefile.PE(data=d)

PAIN = {0x175690:'stagger', 0x167f80:'Tried', 0x168220:'AcidPoison',
        0x1680c0:'Weakening', 0x175410:'Stun'}
ANGEL_RD = 0x176b10
STUB_LO, STUB_HI = 0x9a9a60, 0x9a9af0
DIABLO_RD = 0x1a31d0
BRS_VT       = 0x4e6b2c   # vtable runtime CNpcBerserkerWolf
BRS_VT68     = 0x4e6c3c   # su slot[68]
GOLDEN_VT68  = 0x4f1d84   # CNpcGoldenWolf slot[68]
WHITE_VT68   = 0x50875c   # CNpcWhiteWolf slot[68]
BASE_VT68    = 0x4e69c4   # CNpcBerserkerWolfBase slot[68] (retail compartido)
KICK = 0x16f380

SCRATCH  = 0x50000000
TEB      = 0x7ff00000
SEHFR    = 0x7ff01000

def build(base):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    for s in pe.sections:
        va = s.VirtualAddress; vs = s.Misc_VirtualSize
        maplen = (vs + 0xFFF) // 0x1000 * 0x1000
        mu.mem_map(base+va, maplen)
        mu.mem_write(base+va, d[s.PointerToRawData:s.PointerToRawData+s.SizeOfRawData])
    delta = base - pe.OPTIONAL_HEADER.ImageBase
    rdir = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    ro = None
    for s in pe.sections:
        if s.VirtualAddress <= rdir.VirtualAddress < s.VirtualAddress+s.Misc_VirtualSize:
            ro = s.PointerToRawData + (rdir.VirtualAddress - s.VirtualAddress)
    blob = d[ro:ro+rdir.Size]
    p = 0
    while p < len(blob):
        pg, sz = struct.unpack('<II', blob[p:p+8])
        if pg == 0 and sz == 0: break
        n = (sz-8)//2
        for i in range(n):
            if p+8+2*i+2 > len(blob): break
            e = struct.unpack('<H', blob[p+8+2*i:p+8+2*i+2])[0]
            if (e >> 12) == 3:
                a = base + pg + (e & 0xFFF)
                v = struct.unpack('<I', mu.mem_read(a, 4))[0]
                mu.mem_write(a, struct.pack('<I', v + delta))
        p += sz
    mu.mem_map(0, 0x1000)
    mu.mem_map(TEB, 0x2000)
    mu.mem_write(0, struct.pack('<I', SEHFR))
    mu.mem_write(SEHFR, struct.pack('<II', 0xFFFFFFFF, SCRATCH+0x100))
    mu.mem_map(SCRATCH, 0x800000)
    S = lambda off: SCRATCH+off
    def stub(off, code):
        mu.mem_write(S(off), code)
        return S(off)
    RET0   = stub(0x100, b'\x31\xc0\xc3')
    RET1   = stub(0x110, b'\xb8\x01\x00\x00\x00\xc3')
    RET4   = stub(0x120, b'\xc2\x04\x00')
    RET8   = stub(0x130, b'\xc2\x08\x00')
    RETC4  = stub(0x140, b'\x89\xc8\xc2\x04\x00')
    FLD1R  = stub(0x150, b'\xd9\xe8\xc3')
    FSQRTR = stub(0x160, b'\xd9\xfa\xc3')
    HEAP_PTR = S(0x5f000)
    HEAP = S(0x60000)
    mu.mem_write(HEAP_PTR, struct.pack('<I', HEAP))
    IAT_MOCKS = {
        0x354be2a0: RET8, 0x354be074: RET4, 0x354be248: RET0, 0x354be05c: RET0,
        0x354be058: RET0, 0x354be054: RET0, 0x354be6a0: RET0, 0x354be388: RET0,
        0x354be07c: RET0, 0x354be634: RET1,
        0x354be630: stub(0x190, b'\xb8\x01\x00\x00\x00\xc2\x04\x00'),
        0x354bea44: RET0, 0x354bea3c: RET0, 0x354be6d4: RETC4,
        0x354beb2c: stub(0x170, b'\xc2\x10\x00'),
        0x354be8f8: RET0,
        0x354be5b0: stub(0x180, b'\x8b\x44\x24\x04\x89\x30\xc2\x04\x00'),
        0x354be4bc: stub(0x300, b'\x31\xc0\x31\xf6\xc2\x04\x00'),
        0x354bf2b8: FSQRTR, 0x354be078: RETC4, 0x354be308: RET4,
        0x354be380: stub(0x1a0, b'\xc2\x0c\x00'),
        0x354be23c: RET4, 0x354be238: RET4, 0x354be234: RET4, 0x354be4a0: RET0,
        0x354be22c: RET4, 0x354be230: RET4, 0x354be254: RET0, 0x354be294: RET0,
        0x354be26c: RET0, 0x354be274: RET0, 0x354be28c: RET0, 0x354be498: RET0,
        0x354be3c0: RET0, 0x354be24c: RET0, 0x354be1f0: RET4, 0x354be240: RET1,
        0x354be394: RET0, 0x354be4cc: RET0, 0x354be3b8: RET0, 0x354be3bc: RET0,
        0x354be3c4: RET0, 0x354be49c: RET0, 0x354be61c: RET0, 0x354be6bc: RET0,
        0x354beb30: RET0, 0x354be378: RET0,
        0x354be06c: stub(0x1b0, b'\x31\xc8\xc2\x10\x00'),
        0x354be068: RET8,
        0x354be334: RET4, 0x354be264: stub(0x1c0, b'\xc2\x14\x00'),
        0x354be27c: stub(0x1d0, b'\xc2\x10\x00'),
        0x354be300: RET0, 0x354be304: RET4, 0x354be310: RET4, 0x354be338: RET4,
        0x354be36c: RET0,
        0x354be524: stub(0x1e0, b'\xc2\x0c\x00'),
        0x354be7ac: RET0, 0x354bea1c: RET4, 0x354bea20: RET4, 0x354beb08: RET0,
        0x354beb0c: RET0, 0x354beb10: RET0, 0x354be4c8: RET4, 0x354be224: RET0,
        0x354be21c: RET8, 0x354be438: RET0, 0x354be4fc: RET4, 0x354be58c: RET4,
        0x354be584: stub(0x1f0, b'\xc2\x04\x00'),
        0x354be700: stub(0x200, b'\xc2\x08\x00'),
        0x354be580: RET4, 0x354be934: RET4, 0x354beb20: RET8, 0x354be928: RET0,
    }
    prio_arr = S(0x40000)
    prio_objs = S(0x41000)
    for i in range(4):
        mu.mem_write(prio_arr+i*4, struct.pack('<I', prio_objs+i*0x100))
        mu.mem_write(prio_objs+i*0x100, b'\x00'*0x100)
    mu.mem_write(base + (0x354be920-0x35000000), struct.pack('<I', prio_arr))
    mu.mem_write(base + (0x354be924-0x35000000), struct.pack('<I', 4))
    LP_MOCKS = {
        0x354be910: RET4, 0x354be914: RET0, 0x354be918: RET0,
        0x354be91c: stub(0x2e0,
            b'\xa1' + struct.pack('<I', HEAP_PTR) +
            b'\x8b\x54\x24\x08' +
            b'\x01\x15' + struct.pack('<I', HEAP_PTR) +
            b'\xc3'),
        0x354be92c: RET0, 0x354be930: RET0,
    }
    for slot, target in LP_MOCKS.items():
        mu.mem_write(base + (slot - 0x35000000), struct.pack('<I', target))
    opnew = S(0x210)
    mu.mem_write(opnew,
        b'\xa1' + struct.pack('<I', HEAP_PTR) +
        b'\x8b\x54\x24\x04' +
        b'\x01\x15' + struct.pack('<I', HEAP_PTR) +
        b'\xc3')
    opdel = S(0x260)
    mu.mem_write(opdel, b'\xc3')
    memset_ = S(0x270)
    mu.mem_write(memset_,
        b'\x8b\x7c\x24\x04' + b'\x8b\x44\x24\x08' + b'\x8b\x4c\x24\x0c' +
        b'\xf3\xaa' + b'\x8b\x44\x24\x04' + b'\xc3')
    memmove_ = S(0x2b0)
    mu.mem_write(memmove_,
        b'\x8b\x7c\x24\x04' + b'\x8b\x74\x24\x08' + b'\x8b\x4c\x24\x0c' +
        b'\xf3\xa4' + b'\x8b\x44\x24\x04' + b'\xc3')
    CRT_MOCKS = {
        0x354bf294: opnew, 0x354bf2a4: opdel, 0x354bf280: memset_,
        0x354bf288: memmove_, 0x354bf2cc: RET0, 0x354bf2d4: RET0,
    }
    for slot, target in CRT_MOCKS.items():
        mu.mem_write(base + (slot - 0x35000000), struct.pack('<I', target))
    for slot, target in IAT_MOCKS.items():
        mu.mem_write(base + (slot - 0x35000000), struct.pack('<I', target))
    shell_obj = S(0x1000)
    mu.mem_write(base + (0x354be4c0-0x35000000), struct.pack('<I', shell_obj))
    shell_vt = S(0x2000)
    for i in range(0x300):
        mu.mem_write(shell_vt+i*4, struct.pack('<I', RET0))
    mu.mem_write(shell_vt+0x7b0, struct.pack('<I', RET8))
    world_obj = S(0x3000)
    mu.mem_write(world_obj, struct.pack('<I', shell_vt))
    mu.mem_write(base + (0x356b0964-0x35000000), struct.pack('<I', world_obj))
    timer_obj = S(0x3100)
    timer_inner = S(0x3200)
    mu.mem_write(timer_obj, struct.pack('<I', timer_inner))
    mu.mem_write(timer_inner+0xc, struct.pack('<f', 1000.0))
    mu.mem_write(base + (0x354be280-0x35000000), struct.pack('<I', timer_obj))
    def make_vt(off, slot68_value):
        vt = S(off)
        for i in range(200):
            mu.mem_write(vt+i*4, struct.pack('<I', RET0))
        mu.mem_write(vt+26*4,  struct.pack('<I', RET4))
        mu.mem_write(vt+87*4,  struct.pack('<I', FLD1R))
        mu.mem_write(vt+120*4, struct.pack('<I', RET8))
        mu.mem_write(vt+152*4, struct.pack('<I', RET8))
        mu.mem_write(vt+68*4, struct.pack('<I', slot68_value))
        return vt
    # el valor REAL del slot68 de la vtable berserker (imagen reubicada)
    real_slot68 = struct.unpack('<I', mu.mem_read(base+BRS_VT68, 4))[0]
    brs_vt  = make_vt(0x4000, real_slot68)
    npc_vt  = make_vt(0x5000, base + ANGEL_RD)
    ent_brs = S(0x10000)
    mu.mem_write(ent_brs, b'\x00'*0x4000)
    mu.mem_write(ent_brs+0, struct.pack('<I', brs_vt))
    mu.mem_write(ent_brs+0x7ec, b'\x00'*4)
    ent_att = S(0x14000)
    mu.mem_write(ent_att, b'\x00'*0x4000)
    mu.mem_write(ent_att+0, struct.pack('<I', brs_vt))
    mu.mem_write(ent_att+4, struct.pack('<f', 10.0))
    mu.mem_write(ent_att+8, struct.pack('<f', 0.0))
    mu.mem_write(ent_att+12, struct.pack('<f', 0.0))
    INTERCEPTS = {
        0x15f7c0: 0, 0x1693b0: 0, 0x15e850: 0,
        0x15d5c0: 0, 0x15d560: 0, 0x15d5a0: 0,
        0xb08c0: 0x5A5A5A5A,
        0x15d660: 0, 0x15d500: 0, 0x2a2b0: 0,
        0x15dd50: 0, 0x15dbc0: 0,
        0x344530: 0,
    }
    def _hook(uc, address, size, ud):
        rva = address - base
        if rva in INTERCEPTS:
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, INTERCEPTS[rva])
            uc.reg_write(UC_X86_REG_ESP, esp + 4)
            uc.reg_write(UC_X86_REG_EIP, ret)
    for fn in INTERCEPTS:
        mu.hook_add(UC_HOOK_CODE, _hook, begin=base+fn, end=base+fn+1)
    get_stub, set_stub = S(0x1f0), S(0x200)
    pstate = {}
    reads  = []
    writes = []
    def gs_hook(uc, address, size, ud):
        esp = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        if address == get_stub:
            p = struct.unpack('<I', uc.mem_read(esp+4, 4))[0]
            v = pstate.get(p, 0)
            reads.append((p, v))
            uc.reg_write(UC_X86_REG_EAX, v)
            uc.reg_write(UC_X86_REG_ESP, esp+8)
        else:
            p = struct.unpack('<I', uc.mem_read(esp+4, 4))[0]
            v = struct.unpack('<I', uc.mem_read(esp+8, 4))[0]
            pstate[p] = v
            writes.append((p, v))
            uc.reg_write(UC_X86_REG_ESP, esp+12)
        uc.reg_write(UC_X86_REG_EIP, ret)
    mu.hook_add(UC_HOOK_CODE, gs_hook, begin=get_stub, end=get_stub+1)
    mu.hook_add(UC_HOOK_CODE, gs_hook, begin=set_stub, end=set_stub+1)
    def prop(addr, value_bits):
        pstate[addr] = value_bits
        pstate[addr+4] = 0x13579BDF
    prop(ent_brs+0x270, struct.unpack('<I', struct.pack('<f', 1000.0))[0])
    prop(ent_brs+0x278, 0)
    prop(ent_brs+0x83c, 0)
    prop(ent_brs+0x3920, 0)
    prop(ent_brs+0x3948, 0)
    # slots de imagen reubicada para los checks del juez
    img = {
        'berserker': struct.unpack('<I', mu.mem_read(base+BRS_VT68, 4))[0],
        'golden':    struct.unpack('<I', mu.mem_read(base+GOLDEN_VT68, 4))[0],
        'white':     struct.unpack('<I', mu.mem_read(base+WHITE_VT68, 4))[0],
        'basewolf':  struct.unpack('<I', mu.mem_read(base+BASE_VT68, 4))[0],
    }
    return mu, base, real_slot68, (brs_vt, npc_vt, ent_brs, ent_att, RET0, reads, writes, pstate, img)

def run_case(case, base):
    mu, base, real_slot68, env = build(base)
    brs_vt, npc_vt, ent_brs, ent_att, RET0, reads, writes, pstate, img = env
    if case.startswith('berserker'):
        slot68 = real_slot68
        ent = ent_brs
        exp = 'no-pain'
    else:
        slot68 = base + ANGEL_RD
        ent = ent_brs
        mu.mem_write(ent_brs+0, struct.pack('<I', npc_vt))
        exp = 'pain'
    kind = int(case[-3:], 16)
    di = SCRATCH + 0x20000
    mu.mem_write(di, b'\x00'*0x80)
    mu.mem_write(di+2, struct.pack('<H', 100))
    mu.mem_write(di+4, struct.pack('<H', 50))
    mu.mem_write(di+0x50, struct.pack('<I', kind))
    for o in (0xc, 0x10, 0x14):
        mu.mem_write(di+o, struct.pack('<f', 1.0))
    STACK = SCRATCH + 0x700000
    mu.mem_write(STACK, b'\x00'*0x2000)
    RETADDR = SCRATCH + 0x780000
    mu.mem_write(RETADDR, b'\xf4\xc3')
    def bits2f(b): return struct.unpack('<f', struct.pack('<I', b))[0]
    hp0 = bits2f(pstate.get(ent+0x270, 0))
    sec0 = bits2f(pstate.get(ent+0x278, 0))
    sp = STACK + 0x1000 - 12
    mu.mem_write(sp+0, struct.pack('<I', RETADDR))
    mu.mem_write(sp+4, struct.pack('<I', ent_att))
    mu.mem_write(sp+8, struct.pack('<I', di))
    mu.reg_write(UC_X86_REG_ECX, ent)
    mu.reg_write(UC_X86_REG_ESP, sp)
    hits = []
    def hook_code(uc, address, size, ud):
        a = address - base
        if a in PAIN: hits.append(('pain', a))
        if STUB_LO <= a < STUB_HI: hits.append(('stub', a))
        if a == ANGEL_RD: hits.append(('angel_rd', a))
        if a == KICK: hits.append(('kick', a))
    mu.hook_add(UC_HOOK_CODE, hook_code)
    logs = {}
    try:
        if exp == 'no-pain':
            mu.emu_start(slot68, RETADDR, timeout=30*1000000, count=0)
            logs['returned'] = True
            sp_final = mu.reg_read(UC_X86_REG_ESP)
        else:
            mu.emu_start(slot68, base + {0x72:0x175690, 0x81:0x1680c0}[kind],
                         timeout=30*1000000)
            logs['stopped_at_pain'] = True
            esp = mu.reg_read(UC_X86_REG_ESP)
            sp_final = struct.unpack('<I', mu.mem_read(esp, 4))[0]
    except UcError as e:
        return {'error': f'{e} at pc={hex(mu.reg_read(UC_X86_REG_EIP))}', 'hits': hits}
    hp1 = bits2f(pstate.get(ent+0x270, 0))
    sec1 = bits2f(pstate.get(ent+0x278, 0))
    return {
        'case': case, 'base': hex(base), 'hits': hits,
        'hp': (hp0, hp1, hp0-hp1), 'sec': (sec0, sec1, sec0-sec1),
        'sp_final': sp_final, 'sp_expected_ret': sp+12 if exp=='no-pain' else None,
        'logs': logs, 'writes': list(writes), 'ent': ent, 'img': img,
    }

def judge(case, r):
    if 'error' in r: return False, f"ERROR {r['error']} hits={r['hits']}"
    base = int(r['base'], 16)
    img = r['img']
    # image checks (relocated) — SIEMPRE
    if img['berserker'] != base + DIABLO_RD:
        return False, f"vtable berserker slot68 = {hex(img['berserker'])} != RD Diablo"
    if img['golden'] != base + 0x169030:
        return False, f"GoldenWolf slot68 alterado: {hex(img['golden'])}"
    if img['white'] != base + 0x171dd0:
        return False, f"WhiteWolf slot68 alterado: {hex(img['white'])}"
    if img['basewolf'] != base + ANGEL_RD:
        return False, f"BerserkerWolfBase slot68 = {hex(img['basewolf'])} != retail"
    pains = [h for h in r['hits'] if h[0]=='pain']
    stubs = [h for h in r['hits'] if h[0]=='stub']
    angel = [h for h in r['hits'] if h[0]=='angel_rd']
    kicks = [h for h in r['hits'] if h[0]=='kick']
    if case.startswith('berserker'):
        if pains: return False, f"entered pain fn! {pains}"
        if angel: return False, "entered the SHARED RD (vtable swap ineffective!)"
        if stubs: return False, "executed dead v36 stub!"
        ent = r['ent']
        f900 = struct.unpack('<I', struct.pack('<f', 900.0))[0]
        fm50 = struct.unpack('<I', struct.pack('<f', -50.0))[0]
        wr = r['writes']
        if (ent+0x270, f900) not in wr: return False, f"HP setter never saw 900.0: {[(hex(p),hex(v)) for p,v in wr]}"
        if (ent+0x278, fm50) not in wr: return False, f"secondary setter never saw -50.0"
        if not kicks: return False, "kick not reached"
        if not r['logs'].get('returned'): return False, "did not return to retaddr"
        if r['sp_final'] != r['sp_expected_ret']:
            return False, f"stack unbalanced: {hex(r['sp_final'])} vs {hex(r['sp_expected_ret'])}"
        return True, "imparable OK: no pain fn / RD Diablo ejecutado / HP 900 / sec -50 / kick / ret 8 limpio | golden/white/base retail"
    else:
        kind = int(case[-3:], 16)
        exp_pain = {0x72: 0x175690, 0x81: 0x1680c0}[kind]
        if not r['logs'].get('stopped_at_pain'):
            return False, "stagger NOT reached (positive control failed)"
        if pains: return False, f"unexpected extra pain hits: {pains}"
        if stubs: return False, "executed dead v36 stub!"
        exp_ret = base + {0x72: 0x176c15, 0x81: 0x176cea}[kind]
        if r['sp_final'] != exp_ret:
            return False, f"stack at pain entry {hex(r['sp_final'])} != retail retaddr {hex(exp_ret)}"
        return True, f"control retail OK: reached {PAIN[exp_pain]} via CALL retail (retaddr {hex(exp_ret)})"

def main():
    cases = ['berserker_072', 'berserker_070', 'berserker_083', 'npc_072', 'npc_081']
    n_pass = n_fail = 0
    for base in (0x35000000, 0x37000000):
        for case in cases:
            r = run_case(case, base)
            ok, why = judge(case, r)
            print(f"[{'PASS' if ok else 'FAIL'}] {case} @base {hex(base)} :: {why}")
            n_pass += ok; n_fail += (not ok)
    print(f"\n{n_pass}/{n_pass+n_fail} PASS")
    sys.exit(1 if n_fail else 0)

main()
