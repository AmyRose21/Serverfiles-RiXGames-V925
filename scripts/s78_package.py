#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s78_package.py — S78: MANIFEST + repo install + zip v48 + verificacion final."""
import os, shutil, hashlib, zipfile, sys, struct
import pefile

R = "/home/z/repos/Serverfiles-RiXGames-V925"
W = "/home/z/my-project/work/s78"
OUT_ZIP = "/home/z/my-project/download/RiXGames-LOBO-PALADIN-CLOCK-MARGIN-v48.zip"
STAGE = "/home/z/my-project/work/s78_stage"

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

V48 = f"{W}/entitiesmp_v48.dll"
V47 = "/home/z/my-project/work/s77/entitiesmp_v47.dll"
LEEME = f"{W}/LEEME-LOBO-PALADIN-CLOCK-MARGIN-v48.txt"

m_v48 = md5(V48)
assert m_v48 == "aaae85aa3b820bea6f2dee361bf915b5", m_v48
m_v47 = md5(V47)
assert m_v47 == "c78a19bc86da49e7d1f4f6ed01073d1e", m_v47

with open(f"{W}/MANIFEST-MD5-v48.txt", "w", encoding="utf-8") as f:
    f.write(f"""MANIFEST-MD5-v48 — RiXGames — Rakion v925 — entitiesmp.dll (S78)
================================================================
entitiesmp.dll (v48: estrategia confirmada aplicada al LOBO)  {m_v48}
entitiesmp-v47-ROLLBACK.dll (v47 confirmado por el usuario)     {m_v47}
creatures.dat — SIN CAMBIOS (v39)                6b176e86ebcb497b2d75e1fe4fc6e0d5

ESTRATEGIA CONFIRMADA (entry #10, test del usuario del v47 paladin):
"exitoso, funciona a la perfeccion" — el margen del clock (muere ~3 frames
antes de que acabe el swing) es la solucion del encadenado.

CAMBIOS v47 -> v48 (todo lo demas BYTE-IDENTICO — mismo tamanio):
  ~ CAVE_TIMER_WOLF @ VA 0x359BBA00 (file 0x6EF600) reescrito in place
    (42B -> 63B, receta v46/v47, gate 0x6A): timer lobo = len/(MULT x BETA)
  + dword NUEVO BETA_WOLF @ file 0x6EF650 (VA 0x359BBA50) = 1.10f
    (1.0 = v47 exacto para el lobo; 1.10 = clock al 90.9% del anim x1.25)
  El diff total = SOLO 0x6EF60B..0x6EF63F + el dword BETA_WOLF.
  PALADIN SIN CAMBIOS (BETA angel 1.10 confirmado @ 0x6EF450 intacto).

VERIFICACION: estatica 18/18 + unicorn 12/12 (lobo baked 1.10: 2.0->1.4545;
BETA_W=1.0->1.6=v47 EXACTO; retunes; paladin regression 1.3468 intacto;
passthrough; ghostfix vivo; estabilidad).
""")

# ---- repo install (v48 como build actual) ----
shutil.copyfile(V48, f"{R}/entitiesmp.dll")
assert md5(f"{R}/entitiesmp.dll") == m_v48
shutil.copyfile(LEEME, f"{R}/LEEME-LOBO-PALADIN-CLOCK-MARGIN-v48.txt")
shutil.copyfile(f"{W}/MANIFEST-MD5-v48.txt", f"{R}/MANIFEST-MD5-v48.txt")
repo_w78 = f"{R}/work/s78"
os.makedirs(repo_w78, exist_ok=True)
for f in ("entitiesmp_v48.dll", "v48_static_verify.txt", "v48_unicorn_battery.txt",
          "LEEME-LOBO-PALADIN-CLOCK-MARGIN-v48.txt", "MANIFEST-MD5-v48.txt"):
    shutil.copyfile(f"{W}/{f}", f"{repo_w78}/{f}")
for f in sorted(os.listdir("/home/z/my-project/scripts")):
    if f.startswith(("s78_", "v48_")):
        shutil.copyfile(f"/home/z/my-project/scripts/{f}", f"{R}/scripts/{f}")
print("[ok] repo: entitiesmp.dll v48 + LEEME + MANIFEST + scripts + work/s78")

# ---- zip ----
if os.path.exists(STAGE):
    shutil.rmtree(STAGE)
os.makedirs(STAGE)
shutil.copyfile(V48, f"{STAGE}/entitiesmp.dll")
shutil.copyfile(V47, f"{STAGE}/entitiesmp-v47-ROLLBACK.dll")
shutil.copyfile(LEEME, f"{STAGE}/LEEME.txt")
shutil.copyfile(f"{W}/MANIFEST-MD5-v48.txt", f"{STAGE}/MANIFEST-MD5-v48.txt")
shutil.copytree(f"{R}/memory", f"{STAGE}/memory")
os.makedirs(f"{STAGE}/scripts")
for f in sorted(os.listdir("/home/z/my-project/scripts")):
    if f.startswith(("s78_", "v48_")):
        shutil.copyfile(f"/home/z/my-project/scripts/{f}", f"{STAGE}/scripts/{f}")
os.makedirs(f"{STAGE}/work/s78")
for f in ("v48_static_verify.txt", "v48_unicorn_battery.txt"):
    shutil.copyfile(f"{W}/{f}", f"{STAGE}/work/s78/{f}")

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
    for n, m in (("entitiesmp.dll", m_v48),
                 ("entitiesmp-v47-ROLLBACK.dll", m_v47)):
        got = hashlib.md5(z.read(n)).hexdigest()
        print(f"  MD5 {n}: {'OK' if got == m else 'MISMATCH'}")
        ok &= got == m
    for core in ("memory/CACHE.md", "memory/LEARNING.md", "memory/WORKLOG.md",
                 "memory/HEXDICT.txt", "work/s78/v48_static_verify.txt",
                 "work/s78/v48_unicorn_battery.txt"):
        if core not in names:
            print(f"  [FALTA] {core}"); ok = False
    blob = z.read("entitiesmp.dll")
    pe = pefile.PE(data=blob)
    exp2 = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".exp2"][0]
    assert len(blob) == 0x6EFC00 and exp2.Misc_VirtualSize == 0x13000
    bw = struct.unpack_from("<f", blob, 0x6EF650)[0]
    ba = struct.unpack_from("<f", blob, 0x6EF450)[0]
    assert abs(bw - 1.10) < 1e-6 and abs(ba - 1.10) < 1e-6, (ba, bw)
    cw = blob[0x6EF600:0x6EF63F]
    ca = blob[0x6EF400:0x6EF43F]
    assert cw.count(bytes.fromhex("D83424")) == 2 and ca.count(bytes.fromhex("D83424")) == 2
    assert bytes.fromhex("81B9AC3800006A000000") in cw[:12]      # gate lobo 0x6A
    assert bytes.fromhex("81B9AC3800009C000000") in ca[:12]     # gate angel 0x9C
    print("  BETA angel=1.10 + BETA_WOLF=1.10 + ambos caves 2 fdiv + gates: OK")
    assert hashlib.md5(z.read("entitiesmp.dll")).hexdigest() != \
           hashlib.md5(z.read("entitiesmp-v47-ROLLBACK.dll")).hexdigest()
    print("  entrega != rollback: OK")
    print("\n[ZIP OK]" if ok else "\n[ZIP FAIL]")
    sys.exit(0 if ok else 1)
