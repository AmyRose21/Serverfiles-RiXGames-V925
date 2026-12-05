#!/usr/bin/env python3
"""S58 verifica_v31 — bateria estatica+dinamica del paquete v31 (SWORDHIT-FIREKEEP).

Verifica el ZIP EMBARCADO (no los archivos sueltos): DLL, stub (sin
IsValidForEnemy, con el thunk de IsDead, con el ftst centinela, con el latch
[0x39b8] y SIN nilar el target), modelos, lineage vivo (v11/v13/XCU/Exp),
regeneracion determinista, emulacion unicorn 17/17 (incluye probe de pila
FPU y loop x12), memoria limpia, manifiesto. ALL PASS antes de entregar.
"""
import struct, hashlib, zipfile, subprocess, tempfile, os, sys, re
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ZIP = '/home/z/my-project/download/RiXGames-AngelKnightExp-BOSS-v31-SWORDHIT-FIREKEEP.zip'
ORIG = '/home/z/my-project/work/repo/entitiesmp_orig.dll'
V30ZIP = '/home/z/my-project/download/RiXGames-AngelKnightExp-BOSS-v30-SWORDHIT.zip'
V27ZIP = '/home/z/my-project/download/RiXGames-AngelKnightExp-BOSS-v27-HITBOX.zip'
V31_MD5 = '67d466cacbc32820ec68cba480acbab6'
STUB_MD5 = '97c6fa81762d203632d9c42dcc301fa3'
MICHAEL_ORIG_MD5 = '842791c91fea65b3c96257d3fe85e19a'
SWORD_MD5 = '7bb1368fc869fa4f68c567ec68179e18'
SWORD_B_MD5 = '97e81f5e7d3605bef532f0b22d5796c3'
IMAGE_BASE = 0x35000000
STUB_VA = 0x359a9900
STUB_LEN = 237

PASS = []
def check(name, cond, detail=''):
    PASS.append((name, bool(cond)))
    print(f'  [{"PASS" if cond else "FALLO"}] {name}' + (f' — {detail}' if detail and not cond else ''))

zf = zipfile.ZipFile(ZIP)
names = zf.namelist()
dll = zf.read('entitiesmp.dll')
orig = open(ORIG, 'rb').read()

# ---------- A. DLL ----------
print('== A. entitiesmp.dll v31 ==')
check('A1 MD5 v31', hashlib.md5(dll).hexdigest() == V31_MD5)
pe = struct.unpack_from('<I', dll, 0x3c)[0]
nsec = struct.unpack_from('<H', dll, pe + 6)[0]
opt_size = struct.unpack_from('<H', dll, pe + 20)[0]
opt = pe + 24
check('A2 image base', struct.unpack_from('<I', dll, opt + 28)[0] == IMAGE_BASE)
secs = []
for i in range(nsec):
    off = opt + opt_size + i * 40
    nm = dll[off:off+8].rstrip(b'\x00').decode()
    vsize, vaddr, rsize, raddr = struct.unpack_from('<IIII', dll, off + 8)
    secs.append((nm, vaddr, vsize, raddr, rsize))
check('A3 secciones', [s[0] for s in secs] == ['.text', '.rdata', '.data', '.reloc', '.exp2'])
exp_rva = struct.unpack_from('<II', dll, opt + 96)[0]
def rva2off(rva):
    for nm, vaddr, vsize, raddr, rsize in secs:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            return raddr + (rva - vaddr)
    return None
eo = rva2off(exp_rva)
_, nnames = struct.unpack_from('<II', dll, eo + 0x14)
check('A4 exports 7053', nnames == 7053, f'got {nnames}')
def va2off(va):
    return rva2off(va - IMAGE_BASE)
# vtable slots
VT = 0x354e5034
vto = va2off(VT)
slot73 = struct.unpack_from('<I', dll, vto + 73 * 4)[0]
check('A5 vt[73] -> stub 0x359a9900', slot73 == STUB_VA, hex(slot73))
slots = {68: 0x3515c840, 104: 0x3515c520, 130: 0x3515f5a0, 157: 0x3515c170, 158: 0x3515c1e0}
for i, expv in slots.items():
    got = struct.unpack_from('<I', dll, vto + i * 4)[0]
    check(f'A6 vt[{i}] retail', got == expv, hex(got))
# stub bytes + zona
so = va2off(STUB_VA)
stub = dll[so:so + STUB_LEN]
check('A7 stub 237B MD5', len(stub) == STUB_LEN and hashlib.md5(stub).hexdigest() == STUB_MD5)
check('A8 zona antes del stub en ceros', all(b == 0 for b in dll[so - 0xb0:so]))
check('A9 zona despues del stub en ceros', all(b == 0 for b in dll[so + STUB_LEN:so + 0x13a]))
# disasm del stub (listing embebido e independiente)
md = Cs(CS_ARCH_X86, CS_MODE_32)
EXPECT = [
    ('cmp', 'dword ptr [ecx + 0x7c4], 1'), ('jne', None),
    ('cmp', 'dword ptr [ecx + 0x7d0], 0'), ('jne', None),
    ('cmp', 'dword ptr [ecx + 0x39b8], 0'), ('jne', None),
    ('mov', 'eax, dword ptr [ecx + 0x368]'), ('test', 'eax, eax'), ('je', None),
    ('mov', 'edx, dword ptr [ecx + 0x364]'), ('test', 'edx, edx'), ('je', None),
    ('cmp', 'dword ptr [edx + 0x38ac], 0x9c'), ('jne', None),
    ('push', 'ebp'), ('mov', 'ebp, esp'),
    ('push', 'ebx'), ('push', 'esi'), ('push', 'edi'), ('push', 'ecx'),
    ('mov', 'ebx, ecx'), ('mov', 'esi, eax'),
    ('mov', 'ecx, esi'), ('call', '0x353fd980'),
    ('test', 'eax, eax'), ('jne', None),
    ('push', 'esi'), ('mov', 'ecx, ebx'), ('call', '0x3516a2f0'),
    ('ftst', None), ('fnstsw', 'ax'), ('test', 'ah, 1'), ('jne', None),
    ('push', '0x40800000'), ('fld', 'dword ptr [esp]'), ('add', 'esp, 4'),
    ('fcom', 'st(1)'), ('fnstsw', 'ax'), ('test', 'ah, 1'), ('jne', None),
    ('fstp', 'st(0)'), ('fstp', 'st(0)'),
    ('sub', 'esp, 0x78'), ('mov', 'edi, esp'), ('mov', 'ecx, edi'),
    ('call', '0x35004c90'),
    ('push', '1'), ('push', 'edi'), ('mov', 'ecx, ebx'), ('call', '0x35168980'),
    ('mov', 'dword ptr [edi + 0x50], 0x72'),
    ('push', 'edi'), ('push', 'ebx'), ('mov', 'ecx, esi'),
    ('mov', 'edx, dword ptr [ecx]'), ('mov', 'edx, dword ptr [edx + 0x110]'),
    ('call', 'edx'),
    ('add', 'esp, 0x78'),
    ('mov', 'dword ptr [ebx + 0x39b8], 1'),
    ('jmp', None),
    ('fstp', 'st(0)'),
    ('fstp', 'st(0)'),
    ('mov', 'ecx, dword ptr [ebp - 0x10]'),
    ('pop', 'edi'), ('pop', 'esi'), ('pop', 'ebx'),
    ('mov', 'esp, ebp'), ('pop', 'ebp'),
    ('jmp', '0x3515b1c0'),
]
dis = list(md.disasm(stub, STUB_VA))
ok = len(dis) == len(EXPECT)
if ok:
    for (g, (m, o)) in zip(dis, EXPECT):
        if g.mnemonic != m or (o is not None and g.op_str != o):
            ok = False
            print(f'    diverge: {g.mnemonic} {g.op_str} != {m} {o}')
            break
    jmp_ok = dis[-1].mnemonic == 'jmp' and int(dis[-1].op_str, 16) == 0x3515b1c0
else:
    jmp_ok = False
check('A10 disasm stub == listing (69 instr)', ok and jmp_ok, f'{len(dis)} instr')
# invariantes criticos de la v31 (regla: lo que mato a la v30 NO debe volver)
txt_ops = [f'{i.mnemonic} {i.op_str}' for i in dis]
check('A11 SIN llamada a IsValidForEnemy (0x35166b20)', not any('0x35166b20' in t for t in txt_ops))
check('A12 IsDead via thunk 0x353fd980', any('call 0x353fd980' in t for t in txt_ops))
check('A13 ftst centinela presente', any(i.mnemonic == 'ftst' for i in dis))
# pops FPU: tras el fcom debe haber 2 fstp en CADA camino (hit/nohit2 y nohit1)
n_fstp = sum(1 for i in dis if i.mnemonic == 'fstp')
check('A14 FPU balanceado: 4 fstp (2+2) + 1 de reserva', n_fstp == 4, f'{n_fstp} fstp')
check('A15 latch [0x39b8]=1 al golpear (target INTACTO)',
      any('mov dword ptr [ebx + 0x39b8], 1' in t for t in txt_ops) and
      not any('mov dword ptr [ebx + 0x368], 0' in t for t in txt_ops))
# diff containment + integridad
diffs = []
i = 0
while i < len(dll):
    if dll[i] != orig[i]:
        j = i
        while j < len(dll) and dll[j] != orig[j]:
            j += 1
        diffs.append((i, j))
        i = j
    else:
        i += 1
slot_off = va2off(0x354e5158)
zones = [(so, so + STUB_LEN), (slot_off, slot_off + 4)]
inside = all(any(z0 <= a and b <= z1 for z0, z1 in zones) for a, b in diffs)
check('A16 diff solo en las 2 zonas', inside, f'{len(diffs)} fragmentos')
rsec = [s for s in secs if s[0] == '.reloc'][0]
tsec = [s for s in secs if s[0] == '.text'][0]
check('A17 .reloc byte-identico', dll[rsec[3]:rsec[3]+rsec[4]] == orig[rsec[3]:rsec[3]+rsec[4]])
check('A18 .text byte-identico', dll[tsec[3]:tsec[3]+tsec[4]] == orig[tsec[3]:tsec[3]+tsec[4]])
check('A19 headers byte-identicos', dll[:opt] == orig[:opt])
# reloc entry del slot
p = rsec[3]
covered = False
while p < rsec[3] + rsec[4]:
    page, blk = struct.unpack_from('<II', dll, p)
    if blk == 0:
        break
    if page == 0x4e5000:
        n = (blk - 8) // 2
        for k in range(n):
            e = struct.unpack_from('<H', dll, p + 8 + 2 * k)[0]
            if (e >> 12) == 3 and page + (e & 0xfff) == 0x4e5158:
                covered = True
    p += blk
check('A20 reloc HIGHLOW cubre el slot vt[73]', covered)
# thunk de IsDead intacto (nuestro rel32 depende de el)
thunk = dll[va2off(0x353fd980):va2off(0x353fd980) + 6]
check('A21 thunk ?IsDead 0x353fd980 = jmp [0x354be59c]',
      thunk == bytes.fromhex('ff259ce54b35'), thunk.hex())
# lineage vivo
def region_eq(a, b, ln):
    return dll[va2off(a):va2off(a) + ln] == orig[va2off(b):va2off(b) + ln]
check('A22 wrapper veneno v11 @0x9a9700 intacto', region_eq(0x359a9700, 0x359a9700, 0xb0))
check('A23 stub melee v13 @0x9a9800 intacto', region_eq(0x359a9800, 0x359a9800, 0x50))
c1 = dll[va2off(0x35172f7b):va2off(0x35172f7b) + 5]
c2 = dll[va2off(0x35173114):va2off(0x35173114) + 5]
check('A24 call sites melee -> 0x9a9800', c1[0] == 0xe8 and c2[0] == 0xe8 and
      struct.unpack('<i', c1[1:5])[0] == 0x359a9800 - 0x35172f80 and
      struct.unpack('<i', c2[1:5])[0] == 0x359a9800 - 0x35173119)
check('A25 nodos XCU @0x9a9b00..48 intactos', region_eq(0x359a9b00, 0x359a9b00, 0x48))
check('A26 record Exp @0x9a94c0 intacto (ID 1216)', region_eq(0x359a94c0, 0x359a94c0, 0x60) and
      struct.unpack_from('<I', dll, va2off(0x359a94e8))[0] == 1216)
rain_cmp = dll[va2off(0x35158ad5):va2off(0x35158ad5) + 3]
check('A27 lluvia intacta (cmp eax,0xa)', rain_cmp == bytes([0x83, 0xf8, 0x0a]))
check('A28 Main retail @0x15b1c0 intacto', region_eq(0x3515b1c0, 0x3515b1c0, 0x118))
check('A29 IsValidForEnemy retail @0x166b20 INTACTO', region_eq(0x35166b20, 0x35166b20, 0x90))

# regeneracion determinista
with tempfile.TemporaryDirectory() as td:
    dst = os.path.join(td, 'rt.dll')
    sbn = os.path.join(td, 'rt_stub.bin')
    env = dict(os.environ, V31_DST=dst, V31_STUBBIN=sbn)
    r = subprocess.run([sys.executable, 'scripts/fix_v31_swordhit.py'],
                       cwd='/home/z/my-project/work/repo', env=env,
                       capture_output=True, text=True)
    check('A30 regeneracion determinista (byte-exacta)', r.returncode == 0 and
          open(dst, 'rb').read() == dll, r.stderr[-200:] if r.returncode else '')

# ---------- B. Modelos ----------
print('== B. modelos .smc (restauraciones) ==')
mic = zf.read('modelssv/npc/michael/michael.smc')
check('B1 michael.smc MD5 original', hashlib.md5(mic).hexdigest() == MICHAEL_ORIG_MD5)
s1 = zf.read('modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc')
s2 = zf.read('modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc')
check('B2 sword_fire.smc MD5 retail', hashlib.md5(s1).hexdigest() == SWORD_MD5)
check('B3 sword_fire_b.smc MD5 retail', hashlib.md5(s2).hexdigest() == SWORD_B_MD5)
for fn, raw in (('sword', s1), ('sword_b', s2)):
    txt = raw.decode('ascii')
    check(f'B4 {fn} caja retail', 'ALLFRAMESBBOX\t-0.5,0,-0.5,0.5,2,0.5;' in txt and
          '"Collision"  {-0.5,-0.15,0.0500001,0.5,0.15,3.25;}' in txt)
    check(f'B5 {fn} sin valores v25-v27', '-47.0' not in txt and '-8.0' not in txt and '-20.0' not in txt)
for fn, raw in (('michael', mic), ('sword', s1), ('sword_b', s2)):
    check(f'B6 {fn} ASCII+LF sin BOM/CR', b'\r' not in raw and b'\xef\xbb\xbf' not in raw[:3] and
          all(b < 128 for b in raw))
check('B7 modelos IDENTICOS a los del zip v30 (sin cambios)',
      mic == zipfile.ZipFile(V30ZIP).read('modelssv/npc/michael/michael.smc') and
      s1 == zipfile.ZipFile(V30ZIP).read('modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc') and
      s2 == zipfile.ZipFile(V30ZIP).read('modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc'))

# ---------- C. Emulacion ----------
print('== C. emulacion unicorn ==')
r = subprocess.run([sys.executable, 'scripts/emu_v31_sword.py'],
                   cwd='/home/z/my-project/work/repo', capture_output=True, text=True)
check('C1 emu 17/17 ALL PASS', r.returncode == 0 and 'ALL PASS' in r.stdout,
      r.stdout[-300:] if r.returncode else '')
# control negativo documentado (regla #81): la bateria contra la v30 debe
# reproducir el fallo del video (cero entregas en las escenas de hit)
neg = subprocess.run(
    ['bash', '-c',
     "sed 's|repo/v31/entitiesmp.dll|repo/v30/entitiesmp.dll|' scripts/emu_v31_sword.py > /tmp/emu_neg.py && python3 /tmp/emu_neg.py; ec=$?; rm -f /tmp/emu_neg.py; exit $ec"],
    cwd='/home/z/my-project/work/repo', capture_output=True, text=True)
check('C2 control negativo: vs v30 reproduce el video (FALLOS esperados)',
      neg.returncode != 0 and 'HAY FALLOS' in neg.stdout and '12/17' in neg.stdout,
      neg.stdout[-200:])

# ---------- D. Paquete ----------
print('== D. paquete ==')
need = ['entitiesmp.dll', 'LEEME-AngelKnightExp-BOSS-v31.txt', 'MANIFIESTO-MD5-v31.txt',
        'modelssv/npc/michael/michael.smc',
        'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc',
        'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc',
        'scripts/fix_v31_swordhit.py', 'scripts/emu_v31_sword.py', 'scripts/verifica_v31.py',
        'memory/CACHE.md', 'memory/LEARNING.md', 'memory/WORKLOG.md',
        'memory/DICCIONARIO-HEX.txt', 'memory/DICCIONARIO-MODELOS-COLISION.txt']
check('D1 archivos esperados presentes', all(n in names for n in need),
      str([n for n in need if n not in names]))
leeme = zf.read('LEEME-AngelKnightExp-BOSS-v31.txt').decode('utf-8', errors='replace')
check('D2 LEEME menciona v31/instalacion/MD5s/v30-superada', all(s in leeme for s in
      ('v31', 'entitiesmp.dll', 'modelssv', V31_MD5, MICHAEL_ORIG_MD5, '52729380')))
bad = []
for n in names:
    if n.endswith('.md') or n.endswith('.txt'):
        t = zf.read(n).decode('utf-8', errors='replace')
        # OJO (leccion de la propia memoria): "TODO" solo es espanol legitimo y
        # "FIXME/XXX" aparece CITADO en lecciones. Docs entregables: patrones
        # estrictos. Memoria: solo marcadores de conflicto (registro historico).
        if n.startswith('memory/'):
            pats = ('<<<<<<<', '>>>>>>>', '【')
        else:
            pats = ('<<<<<<<', '>>>>>>>', '【', 'TODO:', 'XXX', 'por-completar')
        for pat in pats:
            if pat in t:
                bad.append((n, pat))
check('D3 memoria+docs sin conflictos/placeholders', not bad, str(bad))
man = zf.read('MANIFIESTO-MD5-v31.txt').decode('utf-8', errors='replace')
ok = True
for line in man.splitlines():
    m = re.match(r'^(\S+)\s+\.*\s+([0-9a-f]{32})', line.strip())
    if m:
        path, md5s = m.group(1), m.group(2)
        try:
            real = hashlib.md5(zf.read(path)).hexdigest()
        except KeyError:
            continue
        if real != md5s:
            ok = False
            print(f'    MD5 mismatch: {path}: {real} != {md5s}')
check('D4 manifiesto MD5s correctos', ok)
check('D5 DLL del zip == v31 build', hashlib.md5(dll).hexdigest() == V31_MD5)

n = len(PASS)
good = sum(1 for _, c in PASS if c)
print()
print(f'RESULTADO: {good}/{n} — ' + ('ALL PASS' if good == n else 'HAY FALLOS'))
exit(0 if good == n else 1)
