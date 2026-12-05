#!/usr/bin/env python3
"""
verifica_v25.py — static battery for the v25 SMC hitbox edit.

Checks (all must PASS):
  1. Both sword SMCs parse: 6 floats, min < max on every axis.
  2. The v25 values are exactly {-1.0,-0.5,-8.0, 1.0,0.5,3.25}.
  3. ONLY the COLISION numbers changed: each file is byte-identical to the
     git HEAD original once the collision tuple is masked out.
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
EXPECT = (-1.0, -0.5, -8.0, 1.0, 0.5, 3.25)
DLL_MD5 = "c486cc10f7a403cc7cb1515fece09308"
ENTRY_RE = re.compile(r'(?m)^(\s*"[^"]+"\s*)\{([^}]*)\}[ \t]*$')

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
    return raw, text, m, vals


def mask(text, m):
    return text[:m.start(2)] + "<COLISION>" + text[m.end(2):]


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


for rel in SMCS:
    path = f"{REPO}/{rel}"
    raw, text, m, vals = parse(path)
    name = rel.split("/")[-1]
    check(f"{name}: 6 floats", len(vals) == 6, str(vals))
    check(f"{name}: min < max", all(a < b for a, b in zip(vals[:3], vals[3:])))
    check(f"{name}: v25 values", vals == EXPECT, str(vals))
    check(f"{name}: ASCII", all(b < 128 for b in raw))
    check(f"{name}: LF only", b"\r\n" not in raw)
    check(f"{name}: no BOM", not raw.startswith(b"\xef\xbb\xbf"))

    orig = subprocess.run(
        ["git", "-C", REPO, "show", f"HEAD:{rel}"],
        capture_output=True, check=True).stdout.decode("latin-1")
    mo = ENTRY_RE.search(orig)
    check(f"{name}: only collision line changed", mask(orig, mo) == mask(text, m))

check("entitiesmp.dll untouched (v24)", md5(f"{REPO}/entitiesmp.dll") == DLL_MD5,
      md5(f"{REPO}/entitiesmp.dll"))

for mem in ["CACHE.md", "LEARNING.md", "WORKLOG.md", "DICCIONARIO-HEX.txt"]:
    t = open(f"{REPO}/memory/{mem}", encoding="utf-8").read()
    check(f"memory/{mem}: no conflict markers",
          "<<<<<<<" not in t and ">>>>>>>" not in t and "\n=======\n" not in t)

# 7. tool round-trip on a temp copy
import shutil, tempfile, os
tmp = tempfile.mkdtemp()
src = f"{REPO}/{SMCS[0]}"
dst = os.path.join(tmp, "roundtrip.smc")
shutil.copy2(src, dst)
subprocess.run([sys.executable, f"{REPO}/scripts/hitbox_smc_tool.py", "set-default", dst],
               check=True, capture_output=True)
raw, text, m, vals = parse(dst)
check("tool round-trip", vals == EXPECT, str(vals))

print("\nRESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
sys.exit(0 if ok else 1)
