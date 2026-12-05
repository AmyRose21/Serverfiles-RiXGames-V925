#!/usr/bin/env python3
"""
verifica_v28.py — static battery for the v28 SMC FIRE-box edit.

S55 finding: the falling sword NEVER damages anything (FreeFall::Main 0x15b1c0
has zero enemy-damage code; it is a cosmetic faller). The damage comes from the
CIceWind entity — the "fire" spawned by Fire (0x15c1e0) with {target, range
50.0, DamageInfo 0x72} — whose own model box (IceWind.smc COLISION "Stand",
1x2x1) is "the damaging projectile body". The v25-v27 sword-box edits never
touched a damage volume; v28 widens THE FIRE's box instead: both IceWind
variants get "Stand" + ALLFRAMESBBOX = {-8,-23.5,-23.5, 8,23.5,23.5}
(X 16 wide, Y 47 tall, Z 47 long).

Checks (all must PASS):
  1. Both IceWind SMCs parse: 6 floats, min < max on every axis.
  2. The v28 values are exactly {-8,-23.5,-23.5, 8,23.5,23.5} in BOTH the
     COLISION entry and the ALLFRAMESBBOX line.
  3. ONLY those two lines changed: each file is byte-identical to the git HEAD
     original once both tuples are masked out.
  4. Files stay ASCII + LF (no CRLF, no BOM, no encoding drift).
  5. The DLL is untouched: entitiesmp.dll MD5 == c486cc10... (v24).
  6. The memory pack has no leftover conflict markers.
  7. The editor tool round-trips the file (read -> set-fire -> read).

KNOWN RISK (rule #65, grows with L): L = maxZ-minZ = 47 is ALSO the
sector-sample distance of ShouldHit. If ALL fire damage stops, the sample left
the current sector: step the box down (Y/Z -16, then -12) one line pair per
file until hits return. Never touch the DLL.
"""
import hashlib
import re
import subprocess
import sys

REPO = "/home/z/my-project/work/repo"
SMCS = [
    "datos de rakion/modelssv/npc/icewind/icewind.smc",
    "datos de rakion/modelssv/npc/icewind/redicewind.smc",
]
EXPECT = (-8.0, -23.5, -23.5, 8.0, 23.5, 23.5)
DLL_MD5 = "c486cc10f7a403cc7cb1515fece09308"
ENTRY_RE = re.compile(r'(?m)^(\s*"[^"]+"\s*)\{([^}]*)\}[ \t]*$')
BBOX_RE = re.compile(r'(?m)^(\s*ALLFRAMESBBOX[ \t]+)([-\d.eE,]+);')

ok = True


def check(label, cond, detail=""):
    global ok
    print(f"[{'PASS' if cond else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not cond:
        ok = False


def parse(path):
    raw = open(path, "rb").read()
    text = raw.decode("latin-1")
    m = ENTRY_RE.search(text)
    vals = tuple(float(x) for x in m.group(2).strip().rstrip(";").split(","))
    bm = BBOX_RE.search(text)
    bvals = tuple(float(x) for x in bm.group(2).split(",")) if bm else None
    return raw, text, m, bm, vals, bvals


def mask(text, m, bm):
    t = text[:m.start(2)] + "<COLISION>" + text[m.end(2):]
    if bm:
        t = t[:bm.start(2)] + "<BBOX>" + t[bm.end(2):]
    return t


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


for rel in SMCS:
    path = f"{REPO}/{rel}"
    raw, text, m, bm, vals, bvals = parse(path)
    name = rel.split("/")[-1]
    check(f"{name}: 6 floats", len(vals) == 6 and len(bvals) == 6, f"{vals} / {bvals}")
    check(f"{name}: min < max", all(a < b for a, b in zip(vals[:3], vals[3:])))
    check(f"{name}: v28 values", vals == EXPECT and bvals == EXPECT, f"{vals}")
    check(f"{name}: ASCII", all(b < 128 for b in raw))
    check(f"{name}: LF only", b"\r\n" not in raw)
    check(f"{name}: no BOM", not raw.startswith(b"\xef\xbb\xbf"))

    orig = subprocess.run(
        ["git", "-C", REPO, "show", f"HEAD:{rel}"],
        capture_output=True, check=True).stdout.decode("latin-1")
    mo = ENTRY_RE.search(orig)
    bmo = BBOX_RE.search(orig)
    check(f"{name}: only collision + bbox lines changed",
          mask(orig, mo, bmo) == mask(text, m, bm))

check("entitiesmp.dll untouched (v24)", md5(f"{REPO}/entitiesmp.dll") == DLL_MD5,
      md5(f"{REPO}/entitiesmp.dll"))

for mem in ["CACHE.md", "LEARNING.md", "WORKLOG.md", "DICCIONARIO-HEX.txt"]:
    t = open(f"{REPO}/memory/{mem}", encoding="utf-8").read()
    check(f"memory/{mem}: no conflict markers",
          "<<<<<<<" not in t and ">>>>>>>" not in t and "\n=======\n" not in t)

# 7. tool round-trip on a temp copy (set-fire preset)
import shutil, tempfile, os
tmp = tempfile.mkdtemp()
dst = os.path.join(tmp, "roundtrip.smc")
shutil.copy2(f"{REPO}/{SMCS[0]}", dst)
subprocess.run([sys.executable, f"{REPO}/scripts/hitbox_smc_tool.py", "set-fire", dst],
               check=True, capture_output=True)
raw, text, m, bm, vals, bvals = parse(dst)
check("tool round-trip (set-fire)", vals == EXPECT and bvals == EXPECT, f"{vals}")

print("\nRESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
sys.exit(0 if ok else 1)
