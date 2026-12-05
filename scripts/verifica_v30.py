#!/usr/bin/env python3
"""S57 verifica_v30 — bateria estatica+dinamica del paquete v30 (SWORDHIT).

Verifica el ZIP EMBARCADO (no los archivos sueltos): DLL, stub, modelos,
lineage vivo (v11/v13/XCU/Exp), regeneracion determinista, emulacion unicorn,
memoria limpia, manifiesto. ALL PASS obligatorio antes de entregar.
"""
import struct, hashlib, zipfile, subprocess, tempfile, os, sys, re
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ZIP = '/home/z/my-project/download/RiXGames-AngelKnightExp-BOSS-v30-SWORDHIT.zip'
ORIG = '/home/z/my-project/work/repo/entitiesmp_orig.dll'
V27ZIP = '/home/z/my-project/download/RiXGames-AngelKnightExp-BOSS-v27-HITBOX.zip'
V30_MD5 = '52729380ea250dfc6a57d942b6018e0e'
STUB_MD5 = '24c1ed5a1086adc2defed7f07a4ff83c'
MICHAEL_ORIG_MD5 = '842791c91fea65b3c96257d3fe85e19a'
SWORD_MD5 = '7bb1368fc869fa4f68c567ec68179e18'
SWORD_B_MD5 = '97e81f5e7d3605bef532f0b22d5796c3'
IMAGE_BASE = 0x35000000

PASS = []
def check(name, cond, detail=''):
    PASS.append((name, bool(cond)))
    print(f'  [{"PASS" if cond else "FALLO"}] {name}' + (f' — {detail}' if detail and not cond else ''))

zf = zipfile.ZipFile(ZIP)
names = zf.namelist()
dll = zf.read('entitiesmp.dll')
orig = open(ORIG, 'rb').read()

# ---------- A. DLL ----------
print('== A. entitiesmp.dll v30 ==')
check('A1 MD5 v30', hashlib.md5(dll).hexdigest() == V30_MD5)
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
eo = rva2off(exp_rva)
nfun, nnames = struct.unpack_from('<II', dll, eo + 0x14)[0:2]
check('A4 exports 7053', nnames == 7053, f'got {nnames}')
def va2off(va):
    return rva2off(va - IMAGE_BASE)
# vtable slots
VT = 0x354e5034
vto = va2off(VT)
slot73 = struct.unpack_from('<I', dll, vto + 73 * 4)[0]
check('A5 vt[73] -> stub 0x359a9900', slot73 == 0x359a9900, hex(slot73))
slots = {68: 0x3515c840, 104: 0x3515c520, 130: 0x3515f5a0, 157: 0x3515c170, 158: 0x3515c1e0}
for i, expv in slots.items():
    got = struct.unpack_from('<I', dll, vto + i * 4)[0]
    check(f'A6 vt[{i}] retail', got == expv, hex(got))
# stub bytes + zona
so = va2off(0x359a9900)
stub = dll[so:so + 208]
check('A7 stub 208B MD5', hashlib.md5(stub).hexdigest() == STUB_MD5)
check('A8 zona antes del stub en ceros', all(b == 0 for b in dll[so - 0xb0:so]))
check('A9 zona despues del stub en ceros', all(b == 0 for b in dll[so + 208:so + 0x13a]))
# disasm del stub (listing embebido e independiente)
md = Cs(CS_ARCH_X86, CS_MODE_32)
EXPECT = [
    ('cmp', 'dword ptr [ecx + 0x7c4], 1'), ('jne', None),
    ('cmp', 'dword ptr [ecx + 0x7d0], 0'), ('jne', None),
    ('mov', 'eax, dword ptr [ecx + 0x368]'), ('test', 'eax, eax'), ('je', None),
    ('mov', 'edx, dword ptr [ecx + 0x364]'), ('test', 'edx, edx'), ('je', None),
    ('cmp', 'dword ptr [edx + 0x38ac], 0x9c'), ('jne', None),
    ('push', 'ebp'), ('mov', 'ebp, esp'),
    ('push', 'ebx'), ('push', 'esi'), ('push', 'edi'), ('push', 'ecx'),
    ('mov', 'ebx, ecx'), ('mov', 'esi, eax'),
    ('push', 'esi'), ('mov', 'ecx, ebx'), ('call', '0x35166b20'),
    ('test', 'eax, eax'), ('je', None),
    ('push', 'esi'), ('mov', 'ecx, ebx'), ('call', '0x3516a2f0'),
    ('push', '0x40800000'), ('fld', 'dword ptr [esp]'), ('add', 'esp, 4'),
    ('fcom', 'st(1)'), ('fnstsw', 'ax'), ('test', 'ah, 1'), ('jne', None),
    ('fstp', 'st(0)'),
    ('sub', 'esp, 0x78'), ('mov', 'edi, esp'), ('mov', 'ecx, edi'),
    ('call', '0x35004c90'),
    ('push', '1'), ('push', 'edi'), ('mov', 'ecx, ebx'), ('call', '0x35168980'),
    ('mov', 'dword ptr [edi + 0x50], 0x72'),
    ('push', 'edi'), ('push', 'ebx'), ('mov', 'ecx, esi'),
    ('mov', 'edx, dword ptr [ecx]'), ('mov', 'edx, dword ptr [edx + 0x110]'),
    ('call', 'edx'),
    ('mov', 'dword ptr [ebx + 0x368], 0'), ('add', 'esp, 0x78'),
    ('jmp', None),
    ('fstp', 'st(0)'),
    ('mov', 'ecx, dword ptr [ebp - 0x10]'),
    ('pop', 'edi'), ('pop', 'esi'), ('pop', 'ebx'),
    ('mov', 'esp, ebp'), ('pop', 'ebp'),
    ('jmp', '0x3515b1c0'),
]
dis = list(md.disasm(stub, 0x359a9900))
ok = len(dis) == len(EXPECT)
if ok:
    for (g, (m, o)) in zip(dis, EXPECT):
        if g.mnemonic != m or (o is not None and g.op_str != o):
            ok = False
            break
    jmp_ok = dis[-1].mnemonic == 'jmp' and int(dis[-1].op_str, 16) == 0x3515b1c0
else:
    jmp_ok = False
check('A10 disasm stub == listing (62 instr)', ok and jmp_ok, f'{len(dis)} instr')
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
zones = [(so, so + 208), (slot_off, slot_off + 4)]
inside = all(any(z0 <= a and b <= z1 for z0, z1 in zones) for a, b in diffs)
check('A11 diff solo en las 2 zonas', inside, f'{len(diffs)} fragmentos')
rsec = [s for s in secs if s[0] == '.reloc'][0]
tsec = [s for s in secs if s[0] == '.text'][0]
check('A12 .reloc byte-identico', dll[rsec[3]:rsec[3]+rsec[4]] == orig[rsec[3]:rsec[3]+rsec[4]])
check('A13 .text byte-identico', dll[tsec[3]:tsec[3]+tsec[4]] == orig[tsec[3]:tsec[3]+tsec[4]])
check('A14 headers byte-identicos', dll[:opt] == orig[:opt])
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
check('A15 reloc HIGHLOW cubre el slot vt[73]', covered)
# lineage vivo
def region_eq(a, b, ln):
    return dll[va2off(a):va2off(a) + ln] == orig[va2off(b):va2off(b) + ln]
check('A16 wrapper veneno v11 @0x9a9700 intacto', region_eq(0x359a9700, 0x359a9700, 0xb0))
check('A17 stub melee v13 @0x9a9800 intacto', region_eq(0x359a9800, 0x359a9800, 0x50))
c1 = dll[va2off(0x35172f7b):va2off(0x35172f7b) + 5]
c2 = dll[va2off(0x35173114):va2off(0x35173114) + 5]
check('A18 call sites melee -> 0x9a9800', c1[0] == 0xe8 and c2[0] == 0xe8 and
      struct.unpack('<i', c1[1:5])[0] == 0x359a9800 - 0x35172f80 and
      struct.unpack('<i', c2[1:5])[0] == 0x359a9800 - 0x35173119)
check('A19 nodos XCU @0x9a9b00..48 intactos', region_eq(0x359a9b00, 0x359a9b00, 0x48))
check('A20 record Exp @0x9a94c0 intacto (ID 1216)', region_eq(0x359a94c0, 0x359a94c0, 0x60) and
      struct.unpack_from('<I', dll, va2off(0x359a94e8))[0] == 1216)
rain_cmp = dll[va2off(0x35158ad5):va2off(0x35158ad5) + 3]
check('A21 lluvia intacta (cmp eax,0xa)', rain_cmp == bytes([0x83, 0xf8, 0x0a]))
check('A22 Main retail @0x15b1c0 intacto', region_eq(0x3515b1c0, 0x3515b1c0, 0x118))

# regeneracion determinista
with tempfile.TemporaryDirectory() as td:
    dst = os.path.join(td, 'rt.dll')
    sbn = os.path.join(td, 'rt_stub.bin')
    env = dict(os.environ, V30_DST=dst, V30_STUBBIN=sbn)
    r = subprocess.run([sys.executable, 'scripts/fix_v30_swordhit.py'],
                       cwd='/home/z/my-project/work/repo', env=env,
                       capture_output=True, text=True)
    check('A23 regeneracion determinista (byte-exacta)', r.returncode == 0 and
          open(dst, 'rb').read() == dll)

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
# diff vs v27 = exactamente 2 lineas
v27 = zipfile.ZipFile(V27ZIP)
for zpath, v27name, fn in (
        ('modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc',
         'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc', 'sword'),
        ('modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc',
         'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc', 'sword_b')):
    a = v27.read(v27name).decode('ascii').split('\n')
    b = zf.read(zpath).decode('ascii').split('\n')
    d = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    check(f'B7 {fn} diff vs v27 = 2 lineas', len(a) == len(b) and d == [9, 12], f'{d}')

# ---------- C. Emulacion ----------
print('== C. emulacion unicorn ==')
r = subprocess.run([sys.executable, 'scripts/emu_v30_sword.py'],
                   cwd='/home/z/my-project/work/repo', capture_output=True, text=True)
check('C1 emu 12/12 ALL PASS', r.returncode == 0 and 'ALL PASS' in r.stdout,
      r.stdout[-200:] if r.returncode else '')

# ---------- D. Paquete ----------
print('== D. paquete ==')
need = ['entitiesmp.dll', 'LEEME-AngelKnightExp-BOSS-v30.txt', 'MANIFIESTO-MD5-v30.txt',
        'modelssv/npc/michael/michael.smc',
        'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc',
        'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc',
        'scripts/fix_v30_swordhit.py', 'scripts/fix_v30_restore_smc.py',
        'scripts/emu_v30_sword.py', 'scripts/verifica_v30.py',
        'memory/CACHE.md', 'memory/LEARNING.md', 'memory/WORKLOG.md',
        'memory/DICCIONARIO-HEX.txt', 'memory/DICCIONARIO-MODELOS-COLISION.txt']
check('D1 archivos esperados presentes', all(n in names for n in need),
      str([n for n in need if n not in names]))
leeme = zf.read('LEEME-AngelKnightExp-BOSS-v30.txt').decode('utf-8', errors='replace')
check('D2 LEEME menciona v30/instalacion/MD5s', all(s in leeme for s in
      ('v30', 'entitiesmp.dll', 'modelssv', V30_MD5, MICHAEL_ORIG_MD5)))
bad = []
for n in names:
    if n.endswith('.md') or n.endswith('.txt'):
        t = zf.read(n).decode('utf-8', errors='replace')
        # OJO (leccion de la propia memoria, linea 2765 de LEARNING): "TODO"
        # solo es espanol legitimo y "FIXME/XXX" aparece CITADO en lecciones.
        # Docs entregables: patrones estrictos. Memoria: solo marcadores de
        # conflicto (es un registro historico que cita texto de usuario).
        if n.startswith('memory/'):
            pats = ('<<<<<<<', '>>>>>>>', '【')
        else:
            pats = ('<<<<<<<', '>>>>>>>', '【', 'TODO:', 'XXX', 'por-completar')
        for pat in pats:
            if pat in t:
                bad.append((n, pat))
check('D3 memoria+docs sin conflictos/placeholders', not bad, str(bad))
man = zf.read('MANIFIESTO-MD5-v30.txt').decode('utf-8', errors='replace')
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
check('D5 DLL del zip == v30 build', hashlib.md5(dll).hexdigest() == V30_MD5)

n = len(PASS)
good = sum(1 for _, c in PASS if c)
print()
print(f'RESULTADO: {good}/{n} — ' + ('ALL PASS' if good == n else 'HAY FALLOS'))
exit(0 if good == n else 1)
