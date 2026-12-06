#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s77_package.py — S77: MANIFEST + repo install + zip v47 + verificacion final."""
import os, shutil, hashlib, zipfile, sys, struct
import pefile

R = "/home/z/repos/Serverfiles-RiXGames-V925"
W = "/home/z/my-project/work/s77"
OUT_ZIP = "/home/z/my-project/download/RiXGames-PALADIN-CLOCK-POQUITIN-v47.zip"
STAGE = "/home/z/my-project/work/s77_stage"

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

V47 = f"{W}/entitiesmp_v47.dll"
V45 = "/home/z/my-project/work/s75/entitiesmp_v45.dll"
LEEME = f"{W}/LEEME-PALADIN-CLOCK-POQUITIN-v47.txt"

m_v47 = md5(V47)
assert m_v47 == "c78a19bc86da49e7d1f4f6ed01073d1e", m_v47
m_v45 = md5(V45)
assert m_v45 == "f8a548a862e61599242dd724db34818e", m_v45

with open(f"{W}/MANIFEST-MD5-v47.txt", "w", encoding="utf-8") as f:
    f.write(f"""MANIFEST-MD5-v47 — RiXGames — Rakion v925 — entitiesmp.dll (S77 TEST 2)
========================================================================
entitiesmp.dll (v47: clock "un poquitin antes", BETA=1.10)  {m_v47}
entitiesmp-v45-ROLLBACK.dll (v45 estable)                     {m_v45}
creatures.dat — SIN CAMBIOS (v39)                6b176e86ebcb497b2d75e1fe4fc6e0d5

CAMBIOS v46 -> v47 (SOLO 4 BYTES — todo lo demas byte-identico):
  ~ dword BETA_CLOCK @ file 0x6EF450: 2.0f (00 00 00 40) -> 1.10f (CD CC 8C 3F)
  => clock = len/(1.35 x 1.10) = 90.9% del anim x1.35 (margen ~3 frames
  a 30fps). El swing se ve completo y el estado se libera ANTES de que
  acabe el anim: sin ventana muerta (la carrera de cuantizacion de frames
  que dejaba el timer vivo 1-3 frames tras el fin del anim en v44/v45).
  DATO CONFIRMADO (test del usuario con v46 BETA=2.0): el estado de ataque
  termina cuando muere el ETimer — la FSM no espera el fin del anim.
  Lobo/retail knights/ghostfix v45/header: SIN CAMBIOS.

VERIFICACION: estatica 13/13 + unicorn 10/10 (baked 1.10 = 90.9% del anim;
BETA=1.0 = v45 exacto; retunes 1.05/1.25; retail passthrough; lobo intacto;
ghostfix vivo; estabilidad).
""")

# ---- repo install (v47 como build actual) ----
shutil.copyfile(V47, f"{R}/entitiesmp.dll")
assert md5(f"{R}/entitiesmp.dll") == m_v47
shutil.copyfile(LEEME, f"{R}/LEEME-PALADIN-CLOCK-POQUITIN-v47.txt")
shutil.copyfile(f"{W}/MANIFEST-MD5-v47.txt", f"{R}/MANIFEST-MD5-v47.txt")
repo_w77 = f"{R}/work/s77"
os.makedirs(repo_w77, exist_ok=True)
for f in ("entitiesmp_v47.dll", "v47_static_verify.txt", "v47_unicorn_battery.txt",
          "LEEME-PALADIN-CLOCK-POQUITIN-v47.txt", "MANIFEST-MD5-v47.txt"):
    shutil.copyfile(f"{W}/{f}", f"{repo_w77}/{f}")
for f in sorted(os.listdir("/home/z/my-project/scripts")):
    if f.startswith(("s77_", "v47_")):
        shutil.copyfile(f"/home/z/my-project/scripts/{f}", f"{R}/scripts/{f}")
print("[ok] repo: entitiesmp.dll v47 + LEEME + MANIFEST + scripts + work/s77")

# ---- zip ----
if os.path.exists(STAGE):
    shutil.rmtree(STAGE)
os.makedirs(STAGE)
shutil.copyfile(V47, f"{STAGE}/entitiesmp.dll")
shutil.copyfile(V45, f"{STAGE}/entitiesmp-v45-ROLLBACK.dll")
shutil.copyfile(LEEME, f"{STAGE}/LEEME.txt")
shutil.copyfile(f"{W}/MANIFEST-MD5-v47.txt", f"{STAGE}/MANIFEST-MD5-v47.txt")
shutil.copytree(f"{R}/memory", f"{STAGE}/memory")
os.makedirs(f"{STAGE}/scripts")
for f in sorted(os.listdir("/home/z/my-project/scripts")):
    if f.startswith(("s77_", "v47_")):
        shutil.copyfile(f"/home/z/my-project/scripts/{f}", f"{STAGE}/scripts/{f}")
os.makedirs(f"{STAGE}/work/s77")
for f in ("v47_static_verify.txt", "v47_unicorn_battery.txt"):
    shutil.copyfile(f"{W}/{f}", f"{STAGE}/work/s77/{f}")

os.makedirs("/home/z/my-project/download", exist_ok=True)
if os.path.exists(OUT_ZIP):
    os.remove(OUT_ZIP)
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, _, files in os.walk(STAGE):
        for f in sorted(files):
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, STAGE))
print(f"[ok] zip {OUT_ZIP} ({os.path.getsize(OUT_ZIP)/1e6:.1f} MB)")

# ---- verificacion final ----
print("\n===== VERIFICACION FINAL DEL ZIP =====")
with zipfile.ZipFile(OUT_ZIP) as z:
    names = z.namelist()
    print(f"archivos: {len(names)}")
    for n in sorted(names):
        if n.count("/") == 0:
            print("  ", n)
    ok = True
    for n, m in (("entitiesmp.dll", m_v47),
                 ("entitiesmp-v45-ROLLBACK.dll", m_v45)):
        got = hashlib.md5(z.read(n)).hexdigest()
        print(f"  MD5 {n}: {'OK' if got == m else 'MISMATCH'}")
        ok &= got == m
    for core in ("memory/CACHE.md", "memory/LEARNING.md", "memory/WORKLOG.md",
                 "memory/HEXDICT.txt", "work/s77/v47_static_verify.txt",
                 "work/s77/v47_unicorn_battery.txt"):
        if core not in names:
            print(f"  [FALTA] {core}"); ok = False
    blob = z.read("entitiesmp.dll")
    pe = pefile.PE(data=blob)
    exp2 = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".exp2"][0]
    assert len(blob) == 0x6EFC00 and exp2.Misc_VirtualSize == 0x13000
    bv = struct.unpack_from("<f", blob, 0x6EF450)[0]
    assert abs(bv - 1.10) < 1e-6, bv
    cave = blob[0x6EF400:0x6EF43F]
    assert cave.count(bytes.fromhex("D83424")) == 2
    assert bytes.fromhex("81B9AC3800009C000000") in cave[:12]
    assert struct.unpack_from("<f", blob, 0x6EF268)[0] != 0
    print(f"  BETA=1.10 + cave 2 fdiv + gate 0x9C dentro del zip: OK")
    assert hashlib.md5(z.read("entitiesmp.dll")).hexdigest() != \
           hashlib.md5(z.read("entitiesmp-v45-ROLLBACK.dll")).hexdigest()
    print("  entrega != rollback: OK")
    print("\n[ZIP OK]" if ok else "\n[ZIP FAIL]")
    sys.exit(0 if ok else 1)
