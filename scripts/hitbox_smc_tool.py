#!/usr/bin/env python3
"""
hitbox_smc_tool.py — read / edit the hitbox volumes of a Rakion .SMC model.

WHY THIS EXISTS (S52/S53/S54/S55, v25-v28)
-----------------------------------------
The AngelKnight sword-rain hitbox is NOT a DLL constant — and (S55 finding)
the falling SWORD is NOT the damager at all.  FreeFall::Main (0x15b1c0) has
zero enemy-damage code: the sword is a cosmetic faller.  At the FIRE_Flag
marker bone its Fire (0x15c1e0) builds EIceWind{owner, target, range=50.0,
DamageInfo 0x72} and spawns the CIceWind entity — the "fire" on the ground.
CIceWind::SetDefaultProperties (0x158bd0) does SetSkaModel(0x56b0a) = the
IceWind.smc beast model, whose COLISION "Stand" box (1x2x1) is the damage
volume ("the damaging projectile body").  The sword's own box only feeds the
ShouldHit sector-sample distance — that is why the v25/v26/v27 sword-box
edits never moved the needle.

    ALLFRAMESBBOX       -0.5,0,-0.5,0.5,2,0.5;
    COLISION
    {
      "Collision"  {-0.5,-0.15,0.0500001,0.5,0.15,3.25;}
    }

The six numbers are {minX, minY, minZ, maxX, maxY, maxZ} in MODEL space.
Model space is Y-up (147 of 178 NPC bboxes have Y as the dominant axis).
The sword blade is +Z and the rain spawns it with pitch 90, so +Z points
DOWN in the world: minZ is the UPWARD reach, maxZ the downward blade.

v25 (first try): {-1.0,-0.5,-8.0, 1.0,0.5,3.25}   -> in-game: "mejora parece",
  the highest flyers were still out of reach.

v26 (second try): {-1.5,-0.75,-20.0, 1.5,0.75,3.25} -> in-game: STILL not enough
  (user: "20 no es suficiente, colocale 47").

v27 default (ALLFRAMESBBOX + COLISION, both widened, column raised to 47):
    {-1.5,-0.75,-47.0, 1.5,0.75,3.25}
  - Z length 3.2 -> 50.25: 47.0 units ABOVE the hilt + the original 3.25
    below (ground impact behaviour unchanged).
  - X 0.5 -> 1.5, Y 0.15 -> 0.75: horizontal forgiveness for the 4.0-unit
    dispersion of the rain.
  - ALLFRAMESBBOX widened to the same values so the model bounding volume
    never culls the bigger collision box (broad-phase safety).

KNOWN COUPLING (documented in S53, RISK GROWS with L): GetCollisionZLength =
maxZ - minZ is also used by ShouldHit as the horizontal sector-sample distance
(eye + dir*L via IAT 0x354beb1c GetSectorFromPoint).  v26 (L=23.25) kept the
hits alive in-game.  If a very tall box ever makes ALL sword hits stop (sample
point leaves the sector), step the box down (-32 / -38) until hits return —
one line, no DLL bytes.

v28 FIRE preset (the fire is the weapon, S55): IceWind.smc + redIceWind.smc
get COLISION "Stand" AND ALLFRAMESBBOX = {-8,-23.5,-23.5, 8,23.5,23.5}:
Y 0..2 -> 47 tall (the column up from the ground fire), Z 1 -> 47 long (the
reach toward the target — the fire spawns oriented at it), X 1 -> 16 wide
(forgiveness).  If ALL fire damage stops, the sector sample broke: step Z/Y
down (-16, then -12).

USAGE
-----
  python hitbox_smc_tool.py check  <file.smc> [more.smc ...]
  python hitbox_smc_tool.py set    <file.smc> --min x,y,z --max x,y,z
                                   [--bbox] [--backup DIR]
  python hitbox_smc_tool.py set-default <file.smc> [--backup DIR]   (v27 sword box)
  python hitbox_smc_tool.py set-fire     <file.smc> [--backup DIR]   (v28 fire box)
  python hitbox_smc_tool.py restore <file.smc> --backup DIR

The editor only rewrites the six numbers of the FIRST COLISION entry (and of
ALLFRAMESBBOX with --bbox / set-default).  Everything else (mesh, textures,
skeleton, animset) is kept byte-for-byte, including LF endings and ASCII.
"""
import argparse
import os
import re
import shutil
import sys

DEFAULT_MIN = (-1.5, -0.75, -47.0)
DEFAULT_MAX = (1.5, 0.75, 3.25)

# v28 (S55): the FIRE is the real damager — the IceWind entity's own box.
FIRE_MIN = (-8.0, -23.5, -23.5)
FIRE_MAX = (8.0, 23.5, 23.5)

# A COLISION entry:  "Name"  {n,n,n,n,n,n;}
ENTRY_RE = re.compile(r'(?m)^(\s*"[^"]+"\s*)\{([^}]*)\}[ \t]*$')
# ALLFRAMESBBOX n,n,n,n,n,n;
BBOX_RE = re.compile(r'(?m)^(\s*ALLFRAMESBBOX[ \t]+)([-\d.eE,]+);')


def _fmt(v):
    s = f"{v:.6g}"
    if "e" not in s and "." not in s:
        s += ".0"
    return s


def _parse_values(text):
    body = text.strip()
    if body.endswith(";"):
        body = body[:-1]
    parts = [p.strip() for p in body.split(",")]
    if len(parts) != 6:
        raise ValueError(f"expected 6 numbers, got {len(parts)}: {body!r}")
    return tuple(float(p) for p in parts)


def read_box(path):
    raw = open(path, "rb").read()
    text = raw.decode("latin-1")
    m = ENTRY_RE.search(text)
    if not m:
        raise ValueError(f"{path}: no COLISION entry found")
    vals = _parse_values(m.group(2))
    name = re.search(r'"([^"]+)"', m.group(1)).group(1)
    bbox_m = BBOX_RE.search(text)
    bbox = _parse_values(bbox_m.group(2)) if bbox_m else None
    return {"path": path, "name": name, "values": vals, "bbox": bbox,
            "raw": raw, "text": text, "match": m, "bbox_match": bbox_m}


def _backup(path, backup_dir):
    if backup_dir:
        os.makedirs(backup_dir, exist_ok=True)
        dst = os.path.join(backup_dir, os.path.basename(path) + ".orig")
        if not os.path.exists(dst):
            shutil.copy2(path, dst)


def set_box(path, vmin, vmax, backup_dir=None, also_bbox=False):
    info = read_box(path)
    _backup(path, backup_dir)
    for v in vmin + vmax:
        if v != v or v in (float("inf"), float("-inf")):
            raise ValueError("non-finite value")
    if not all(a < b for a, b in zip(vmin, vmax)):
        raise ValueError(f"min must be < max per axis: {vmin} vs {vmax}")

    new_body = ",".join(_fmt(v) for v in vmin + vmax) + ";"
    m = info["match"]
    text = info["text"][:m.start(2)] + new_body + info["text"][m.end(2):]

    if also_bbox:
        bm = BBOX_RE.search(text)
        if not bm:
            raise ValueError(f"{path}: no ALLFRAMESBBOX line found")
        # the original ';' after the captured numbers is kept -> no trailing ';'
        text = text[:bm.start(2)] + new_body.rstrip(";") + text[bm.end(2):]

    open(path, "wb").write(text.encode("latin-1"))
    return read_box(path)


def restore(path, backup_dir):
    src = os.path.join(backup_dir, os.path.basename(path) + ".orig")
    if not os.path.exists(src):
        raise FileNotFoundError(src)
    shutil.copy2(src, path)
    return read_box(path)


def _print(info):
    v = info["values"]
    size = tuple(round(b - a, 4) for a, b in zip(v[:3], v[3:]))
    print(f"{info['path']}")
    print(f"  collision '{info['name']}': {v}")
    print(f"  size    : X={size[0]}  Y={size[1]}  Z={size[2]}  (Z length = reach)")
    if info["bbox"] is not None:
        print(f"  allframesbbox: {info['bbox']}")


def main():
    ap = argparse.ArgumentParser(description="Edit the hitbox volumes of a Rakion .SMC")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check")
    p.add_argument("files", nargs="+")

    p = sub.add_parser("set")
    p.add_argument("file")
    p.add_argument("--min", required=True, help="x,y,z")
    p.add_argument("--max", required=True, help="x,y,z")
    p.add_argument("--bbox", action="store_true",
                   help="also set ALLFRAMESBBOX to the same six numbers")
    p.add_argument("--backup", default=None)

    p = sub.add_parser("set-default", help="write the v27 sword box")
    p.add_argument("file")
    p.add_argument("--backup", default=None)

    p = sub.add_parser("set-fire", help="write the v28 fire (IceWind) box")
    p.add_argument("file")
    p.add_argument("--backup", default=None)

    p = sub.add_parser("restore")
    p.add_argument("file")
    p.add_argument("--backup", required=True)

    a = ap.parse_args()
    if a.cmd == "check":
        for f in a.files:
            _print(read_box(f))
    elif a.cmd == "set":
        vmin = tuple(float(x) for x in a.min.split(","))
        vmax = tuple(float(x) for x in a.max.split(","))
        if len(vmin) != 3 or len(vmax) != 3:
            sys.exit("--min/--max need x,y,z")
        _print(set_box(a.file, vmin, vmax, a.backup, also_bbox=a.bbox))
    elif a.cmd == "set-default":
        _print(set_box(a.file, DEFAULT_MIN, DEFAULT_MAX, a.backup, also_bbox=True))
    elif a.cmd == "set-fire":
        _print(set_box(a.file, FIRE_MIN, FIRE_MAX, a.backup, also_bbox=True))
    elif a.cmd == "restore":
        _print(restore(a.file, a.backup))


if __name__ == "__main__":
    main()
