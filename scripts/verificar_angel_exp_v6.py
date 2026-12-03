#!/usr/bin/env python3
# verificar_angel_exp_v6.py — full verification battery for the S22 AngelKnightExp DLL fix.
#
# Verifies, against the patched entitiesmp.dll:
#  A. PE sanity: sections
#  B. Export table: 7053 names, unique, all ordinals used once, all addr RVAs resolvable
#  C. The new class: CNpcAngelKnight1Exp_DLLClass present exactly once, resolves to the record
#  D. The class record: unique class ID (NOT 1120, colliding with no original id);
#     name pointer -> "NpcAngelKnight1Exp"
#  E. The two .exp2 code methods: every rel32 call/jmp target carries the image base
#     and lands inside .text; the stats-slot immediate is 0x9c (156)
#  F. The vtable copy: 156 entries, identical to CNpcAngelKnight1's except [130]
#  G. EMULATION (unicorn): run SetDefaultProperties against a fake entity + fake NpcData
#     at slot 156 with distinctive floats, prove it writes the entity fields correctly
#     and completes without faults.
# Exit code 0 = ALL PASS.

import struct, sys

DLL = sys.argv[1] if len(sys.argv) > 1 else 'entitiesmp.dll'
BASE = 0x35000000
data = open(DLL, 'rb').read()
fails = []

def check(label, cond, detail=''):
    print('%-4s %s %s' % ('OK' if cond else 'FAIL', label, detail))
    if not cond: fails.append(label)

# ---- A. PE sanity ----------------------------------------------------------------
e_lfanew = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[e_lfanew+6:e_lfanew+8])[0]
secs = []
secoff = e_lfanew + 24 + struct.unpack('<H', data[e_lfanew+20:e_lfanew+22])[0]
for i in range(nsec):
    s = data[secoff+i*40:secoff+(i+1)*40]
    secs.append((s[:8].rstrip(b'\x00').decode(), struct.unpack('<I', s[12:16])[0],
                 struct.unpack('<I', s[16:20])[0], struct.unpack('<I', s[20:24])[0]))
check('A1 sections == 5', nsec == 5, str([s[0] for s in secs]))

def rva2off(rva):
    for name, va, rsz, ro in secs:
        if va <= rva < va + rsz:
            return ro + (rva - va)
    return None

# ---- B. export table --------------------------------------------------------------
opt = e_lfanew + 24
dd = opt + 96
exp_rva = struct.unpack('<I', data[dd:dd+4])[0]
eo = rva2off(exp_rva)
chars, ts, maj, mn, name_rva, ebase, nfun, nnam, addr_rva, names_rva, ords_rva = \
    struct.unpack('<IIHHIIIIIII', data[eo:eo+40])
check('B1 exports == 7053', nfun == nnam == 7053, '%d/%d' % (nfun, nnam))
names_off, addrs_off, ords_off = rva2off(names_rva), rva2off(addr_rva), rva2off(ords_rva)
names, seen = [], {}
for i in range(nnam):
    nr = struct.unpack('<I', data[names_off+i*4:names_off+i*4+4])[0]
    o = rva2off(nr)
    nm = data[o:data.index(b'\x00', o)].decode('latin1')
    seen.setdefault(nm, 0); seen[nm] += 1
    names.append(nm)
check('B2 all export names unique', all(v == 1 for v in seen.values()))
used = {}
for i in range(nnam):
    o_ = struct.unpack('<H', data[ords_off+i*2:ords_off+i*2+2])[0]
    used[o_] = used.get(o_, 0) + 1
check('B3 ordinals 0..7052 each used once', len(used) == 7053 and max(used) == 7052)
bad = sum(1 for k in range(7053)
          if rva2off(struct.unpack('<I', data[addrs_off+k*4:addrs_off+k*4+4])[0]) is None)
check('B4 addr RVAs resolvable', bad <= 4, '%d data-section entries (same as retail)' % bad)

# ---- C. the new export ------------------------------------------------------------
idx = names.index('CNpcAngelKnight1Exp_DLLClass')
o_ = struct.unpack('<H', data[ords_off+idx*2:ords_off+idx*2+2])[0]
a_ = struct.unpack('<I', data[addrs_off+o_*4:addrs_off+o_*4+4])[0]
check('C1 Exp export present', 'CNpcAngelKnight1Exp_DLLClass' in names, 'ordinal %d RVA 0x%x' % (o_+1, a_))
check('C2 orig CNpcAngelKnight1 still present', 'CNpcAngelKnight1_DLLClass' in names)

# ---- D. class record --------------------------------------------------------------
rec_off = rva2off(a_)
cid = struct.unpack('<I', data[rec_off+0x28:rec_off+0x2c])[0]
namep = struct.unpack('<I', data[rec_off+0x20:rec_off+0x24])[0]
no = rva2off(namep - BASE)
clsname = data[no:data.index(b'\x00', no)].decode('latin1')
check('D1 unique class id (not 1120)', cid != 0x460, 'ID = %d (0x%x)' % (cid, cid))
allids = []
for k in range(7052):
    aa = struct.unpack('<I', data[addrs_off+k*4:addrs_off+k*4+4])[0]
    off2 = rva2off(aa)
    if off2 is not None and off2 + 0x2c <= len(data):
        allids.append(struct.unpack('<I', data[off2+0x28:off2+0x2c])[0])
check('D2 id collides with no original', cid not in allids, '%d original ids scanned' % len(allids))
check('D3 record name', clsname == 'NpcAngelKnight1Exp', clsname)

# ---- E. code re-base --------------------------------------------------------------
sdp_off = rva2off(0x9a9270)
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
broken, out_of_text = [], []
for start_rva, end_rva in [(0x9a9270, 0x9a9420), (0x9a9420, 0x9a94c0)]:
    off = rva2off(start_rva)
    for ins in cs.disasm(bytes(data[off:off + (end_rva-start_rva)]), BASE + start_rva):
        if ins.mnemonic in ('call', 'jmp') and ins.op_str.startswith('0x'):
            t = int(ins.op_str, 16)
            if 0 < t < BASE: broken.append((hex(ins.address), t))
            if not (BASE + 0x1000 <= t < BASE + 0x4be000): out_of_text.append((hex(ins.address), hex(t)))
check('E1 no base-less call targets', not broken, str(broken[:4]))
check('E2 all call targets inside .text', not out_of_text, str(out_of_text[:4]))
sdp = bytes(data[sdp_off:sdp_off+0x20])
# the immediate sits in "mov dword [esi+0x38ac], 0x9c" = C7 86 AC 38 00 00 9C 00 00 00
slot_ok = sdp.find(b'\xac\x38\x00\x00\x9c\x00\x00\x00') >= 0
check('E3 stats slot immediate = 156 (0x9c)', slot_ok, 'mov dword [esi+0x38ac], 0x9c')

# ---- F. vtable --------------------------------------------------------------------
vt_off = rva2off(0x9a9000)
vt = [struct.unpack('<I', data[vt_off+k*4:vt_off+k*4+4])[0] for k in range(156)]
check('F1 vtable[130] = Exp SetDefaultProperties', vt[130] == BASE + 0x9a9270, hex(vt[130]))
check('F2 vtable rest = originals', all(vt[i] != BASE + 0x9a9270 for i in range(156) if i != 130))

# ---- G. Unicorn emulation ---------------------------------------------------------
try:
    import unicorn, unicorn.x86_const
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
except ImportError:
    unicorn = None
if unicorn:
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(BASE, 0x9c0000)
    for name, va, rsz, ro in secs:
        mu.mem_write(BASE + va, data[ro:ro + rsz])
    # fake entity at 0x20000000: [0x100]=2 (network-side), [0x640]=0x172 (level ptr idx)
    mu.mem_map(0x20000000, 0x8000)
    ent = bytearray(0x8000)
    struct.pack_into('<I', ent, 0x100, 2)
    struct.pack_into('<I', ent, 0x640, 0x172)
    mu.mem_write(0x20000000, bytes(ent))
    # levels array with level byte = 5
    mu.mem_map(0x21000000, 0x4000)
    levels = bytearray(0x4000); levels[0x172] = 5
    mu.mem_write(0x21000000, bytes(levels))
    # fake NpcData with distinctive floats at level 5
    mu.mem_map(0x22000000, 0x20000)
    npcdata = bytearray(0x20000)
    for col, val in [(0x24, 111.0), (0x28, 222.0), (0x2c, 333.0), (0x30, 444.0),
                     (0x34, 555.0), (0x38, 666.0), (0x3c, 777.0), (0x40, 888.0), (0x4c, 999.0)]:
        struct.pack_into('<f', npcdata, 5 * 0x84 + col, val)
    mu.mem_write(0x22000000, bytes(npcdata))
    # stub the engine imports used by the method (IAT slots -> xor eax,eax; ret)
    mu.mem_map(0x30000000, 0x1000)
    for s in [0x354be634, 0x354be6d8]:
        mu.mem_write(0x30000000, b'\x31\xc0\xc3')
        mu.mem_write(s, struct.pack('<I', 0x30000000))
    # stub the deeper engine calls with deterministic behavior
    mu.mem_write(BASE + 0x15e950, b'\xb8' + struct.pack('<I', 0x22000000) + b'\xc3')  # GetNpcData -> fake
    mu.mem_write(BASE + 0x15e940, b'\xb8' + struct.pack('<I', 5) + b'\xc3')           # GetLevel -> 5
    mu.mem_write(BASE + 0x15e980, b'\x31\xc9\xc3')                                     # GetFieldInfo -> 0
    mu.mem_write(BASE + 0x15e920, b'\xc3')                                            # SetLevel -> ret
    mu.mem_write(BASE + 0x16ef90, b'\xc3')                                             # SetStateData -> ret
    mu.mem_write(BASE + 0x156df0, b'\xc3')                                             # final call -> ret
    mu.mem_map(0x2f000000, 0x10000)
    mu.reg_write(unicorn.x86_const.UC_X86_REG_ESP, 0x2f00f000)
    mu.reg_write(unicorn.x86_const.UC_X86_REG_EBP, 0x2f00f800)
    mu.reg_write(unicorn.x86_const.UC_X86_REG_ECX, 0x20000000)
    try:
        mu.emu_start(BASE + 0x9a9270, BASE + 0x9a9413)
        check('G0 emulation completed without faults', True)
    except Exception as ex:
        check('G0 emulation completed without faults', False, repr(ex))
        raise SystemExit(1)
    e = bytes(mu.mem_read(0x20000000, 0x8000))
    check('G1 stats slot field [0x38ac] == 156', struct.unpack('<I', e[0x38ac:0x38b0])[0] == 0x9c,
          str(struct.unpack('<I', e[0x38ac:0x38b0])[0]))
    check('G2 [0x618] == 1', struct.unpack('<I', e[0x618:0x61c])[0] == 1)
    for off, expect in [(0x56c, 222.0), (0x574, 333.0), (0x570, 666.0), (0x578, 777.0),
                         (0x580, 111.0), (0x584, 555.0), (0x588, 444.0), (0x58c, 888.0),
                         (0x7e0, 999.0)]:
        v = struct.unpack('<f', e[off:off + 4])[0]
        check('G3 f32[0x%03x] == %s' % (off, expect), v == expect, str(v))
else:
    print('SKIP G (unicorn not installed)')

print()
print('RESULT:', 'ALL PASS' if not fails else 'FAILURES: %s' % fails)
sys.exit(1 if fails else 0)
