#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_package.py — S75: MANIFEST + repo install + zip + final verification.
"""
import os, shutil, subprocess, hashlib, zipfile, sys, struct
import pefile

R = "/home/z/repos/Serverfiles-RiXGames-V925"
W = "/home/z/my-project/work/s75"
OUT_ZIP = "/home/z/my-project/download/RiXGames-BerserkerWolf-PALADIN-FIX-GHOST-v45.zip"
STAGE = "/home/z/my-project/work/s75_stage"

def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

V45 = f"{W}/entitiesmp_v45.dll"
LEEME = f"{W}/LEEME-BerserkerWolf-PALADIN-FIX-GHOST-v45.txt"

m_v45 = md5(V45)
assert m_v45 == "f8a548a862e61599242dd724db34818e", m_v45

# rollback = the verified local v44 build (identical to the delivered v44)
v44_bytes = open("/home/z/my-project/work/s74/entitiesmp_v44.dll", "rb").read()
assert hashlib.md5(v44_bytes).hexdigest() == "ca2a2d8e9a85cfe8078586474273f408"

manifest = f"""MANIFEST-MD5-v45 — RiXGames — Rakion v925 — entitiesmp.dll (S75 GHOSTFIX)
=========================================================================
entitiesmp.dll (v45 ENTREGA: ghostfix lobo+paladin)  {m_v45}
entitiesmp-v44-ROLLBACK.dll (tu v44 timersync)       ca2a2d8e9a85cfe8078586474273f408
creatures.dat — SIN CAMBIOS (v39)                     6b176e86ebcb497b2d75e1fe4fc6e0d5

CAMBIOS v44 -> v45 (todo lo demas BYTE-IDENTICO):
  + CAVE_C_NDEDUP @ VA 0x359BBC00 (file 0x6EF800, 160B) — variante C sin el
    chequeo IsAnimationPlaying (el fantasma); locks freeze/stun conservados
  + CAVE_D_ANGEL @ VA 0x359BBE00 (file 0x6EFA00, ~108B) — gate [esi+0x38ac]==0x9C;
    boss => speed=[0x814]x1.35 (dword compartido 0x6EF268 via truco EIP) + C_NDEDUP;
    no-boss => wrapper D retail (byte-exacto, con pop esi/pop ebp antes del jmp)
  ~ CAVE_D (lobo): call interno a C (VA 0x359BB4CC) -> CAVE_C_NDEDUP
  ~ 2 sites del boss: 0x351A96C7 + 0x351A9940 (E8, mismo tamano) -> CAVE_D_ANGEL
  ~ .exp2 header VirtualSize/SizeOfRawData 0x12C00 -> 0x13000

VERIFICACION: estatica 38/38 + emulacion unicorn 14/14 (incluida la prueba
  A/B: con la anim "playing", C RETAIL descarta el play [reproduce el bug] y
  C_NDEDUP lo ejecuta [el fix]; locks freeze/stun intactos; velocidades
  1.25/1.35; retune live; regresion v44 2.0->1.4815/1.6; estabilidad)
"""
with open(f"{W}/MANIFEST-MD5-v45.txt", "w", encoding="utf-8") as f:
    f.write(manifest)
print("[ok] MANIFEST (rollback md5 se completa abajo)")

# ---------------- repo install ----------------
shutil.copyfile(V45, f"{R}/entitiesmp.dll")
shutil.copyfile(LEEME, f"{R}/LEEME-BerserkerWolf-PALADIN-FIX-GHOST-v45.txt")
shutil.copyfile(f"{W}/MANIFEST-MD5-v45.txt", f"{R}/MANIFEST-MD5-v45.txt")
for f in sorted(os.listdir("/home/z/my-project/scripts")):
    if f.startswith("s75_") or f.startswith("v45_"):
        shutil.copyfile(f"/home/z/my-project/scripts/{f}", f"{R}/scripts/{f}")
repo_w75 = f"{R}/work/s75"
os.makedirs(repo_w75, exist_ok=True)
for f in ("entitiesmp_v45.dll", "v45_static_verify.txt", "v45_unicorn_battery.txt",
          "LEEME-BerserkerWolf-PALADIN-FIX-GHOST-v45.txt", "MANIFEST-MD5-v45.txt"):
    shutil.copyfile(f"{W}/{f}", f"{repo_w75}/{f}")
print("[ok] repo: entitiesmp.dll = v45 + LEEME + MANIFEST + scripts + work/s75")

# ---------------- zip ----------------
if os.path.exists(STAGE):
    shutil.rmtree(STAGE)
os.makedirs(STAGE)
shutil.copyfile(V45, f"{STAGE}/entitiesmp.dll")
with open(f"{STAGE}/entitiesmp-v44-ROLLBACK.dll", "wb") as f:
    f.write(v44_bytes)
shutil.copyfile(LEEME, f"{STAGE}/LEEME.txt")
shutil.copyfile(f"{W}/MANIFEST-MD5-v45.txt", f"{STAGE}/MANIFEST-MD5-v45.txt")
shutil.copytree(f"{R}/memory", f"{STAGE}/memory")
os.makedirs(f"{STAGE}/scripts")
for f in sorted(os.listdir("/home/z/my-project/scripts")):
    if f.startswith("s75_") or f.startswith("v45_"):
        shutil.copyfile(f"/home/z/my-project/scripts/{f}", f"{STAGE}/scripts/{f}")
os.makedirs(f"{STAGE}/work/s75")
for f in ("v45_static_verify.txt", "v45_unicorn_battery.txt"):
    shutil.copyfile(f"{W}/{f}", f"{STAGE}/work/s75/{f}")

os.makedirs("/home/z/my-project/download", exist_ok=True)
if os.path.exists(OUT_ZIP):
    os.remove(OUT_ZIP)
with zipfile.ZipFile(OUT_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, _, files in os.walk(STAGE):
        for f in sorted(files):
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, STAGE))
print(f"[ok] zip {OUT_ZIP} ({os.path.getsize(OUT_ZIP)/1e6:.1f} MB)")

# ---------------- final verification ----------------
print("\n===== VERIFICACION FINAL DEL ZIP =====")
with zipfile.ZipFile(OUT_ZIP) as z:
    names = z.namelist()
    print(f"archivos: {len(names)}")
    for n in sorted(names):
        if n.count("/") == 0:
            print("  ", n)
    v44_md5 = hashlib.md5(z.read("entitiesmp-v44-ROLLBACK.dll")).hexdigest()
    expect = {"entitiesmp.dll": m_v45,
              "entitiesmp-v44-ROLLBACK.dll": "ca2a2d8e9a85cfe8078586474273f408"}
    ok = True
    for n, m in expect.items():
        got = hashlib.md5(z.read(n)).hexdigest()
        print(f"  MD5 {n}: {'OK' if got == m else 'MISMATCH ' + got}")
        ok &= got == m
    # fix manifest md5 line if it had the placeholder (rewrite cleanly)
    for core in ("memory/CACHE.md", "memory/LEARNING.md", "memory/WORKLOG.md",
                 "memory/HEXDICT.txt", "work/s75/v45_static_verify.txt",
                 "work/s75/v45_unicorn_battery.txt"):
        if core not in names:
            print(f"  [FALTA] {core}"); ok = False
    extra = [n for n in names if n not in (
        "entitiesmp.dll", "entitiesmp-v44-ROLLBACK.dll", "LEEME.txt",
        "MANIFEST-MD5-v45.txt") and not n.startswith(("memory/", "scripts/", "work/"))]
    if extra:
        print(f"  [EXTRA] {extra}"); ok = False
    blob = z.read("entitiesmp.dll")
    pe = pefile.PE(data=blob)
    exp2 = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".exp2"][0]
    assert len(blob) == 0x6EFC00 and exp2.Misc_VirtualSize == 0x13000
    cave = blob[0x6EF800:0x6EF800+160]
    assert struct.unpack_from("<I", cave, 0)[0] != 0  # decodable prologue
    # gate 0x9C en CAVE_D_ANGEL
    da = blob[0x6EFA00:0x6EFA00+20]
    assert bytes.fromhex("81beac3800009c") in da[:16], da[:16].hex()
    print("  caves + gate dentro del zip: OK")
    print("\n[ZIP OK]" if ok else "\n[ZIP FAIL]")
    sys.exit(0 if ok else 1)
