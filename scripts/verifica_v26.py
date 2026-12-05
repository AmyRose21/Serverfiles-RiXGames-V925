#!/usr/bin/env python3
"""
verifica_v26.py — static battery for the v26 SMC hitbox edit.

v26 = v25 taken further (user: "noto la mejora parece... las espadas aun no
alcanzan a los dragones"): the rain sword gets a 20-unit UPWARD column plus
the original 3.25 downward blade, and ALLFRAMESBBOX is widened to the same
values so the model bounding volume never culls the bigger collision box.

Checks (all must PASS):
  1. Both sword SMCs parse: 6 floats, min < max on every axis.
  2. The v26 values are exactly {-1.5,-0.75,-20.0, 1.5,0.75,3.25} in BOTH the
     COLISION entry and the ALLFRAMESBBOX line.
  3. ONLY those two lines changed: each file is byte-identical to the git HEAD
     original once both tuples are masked out.
  4. Files stay ASCII + LF (no CRLF, no BOM, no encoding drift).
  5. The DLL is untouched: entitiesmp.dll MD5 == c486cc10... (v24).
  6. The memory pack has no leftover conflict markers.
  7. The editor tool round-trips the file (read -> set-default -> read).
"""
import hashlib
import re
import subprocess
import sys

REPO = "/home/z/my-project/work/repo"
SMCS = [
    "datos de rakion/modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc",
    "datos de rakion/modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc",
]
EXPECT = (-1.5, -0.75, -20.0, 1.5, 0.75, 3.25)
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
    check(f"{name}: v26 values", vals == EXPECT and bvals == EXPECT, f"{vals}")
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

# 7. tool round-trip on a temp copy
import shutil, tempfile, os
tmp = tempfile.mkdtemp()
dst = os.path.join(tmp, "roundtrip.smc")
shutil.copy2(f"{REPO}/{SMCS[0]}", dst)
subprocess.run([sys.executable, f"{REPO}/scripts/hitbox_smc_tool.py", "set-default", dst],
               check=True, capture_output=True)
raw, text, m, bm, vals, bvals = parse(dst)
check("tool round-trip", vals == EXPECT and bvals == EXPECT, f"{vals}")

print("\nRESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
sys.exit(0 if ok else 1)
