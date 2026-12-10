#!/usr/bin/env python3
"""
S107e — AUDIT the v58 port's import mapping (imp_map) inside the ACTUAL
entitiesmp.dll. For each of the 508 ported imports:
   1085 IAT slot -> name (from portmap 'imports')
   1085 IAT slot -> ['slot', 925-IAT-VA] or ['stub', ...] (from 'imp_map')
Verify that the 925 IAT slot VA holds an import with the SAME name.
Any mismatch = candidate root cause of the heap corruption (0xc0000374).
"""
import json
import pefile
from collections import Counter

PM = "/home/z/my-project/Serverfiles-RiXGames-V925/portmap-v58.json"
DLL = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

pm = json.load(open(PM))
pe = pefile.PE(DLL)
data = open(DLL, "rb").read()

# Build 925 IAT slot map: VA of each FirstThunk entry -> "Dll!name"
iat_map = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            name = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
            iat_map[imp.address] = f"{dll}!{name}"
print(f"925 IAT slots: {len(iat_map)}")

imports = pm["imports"]   # 1085 iat va -> "Dll!name"
imp_map = pm["imp_map"]   # 1085 iat va -> ['slot', va] | other forms

def norm(s):
    # strip decorations for comparison: ??0CEntityEvent@@QAE@J@Z etc.
    # compare the raw decorated string; allow case differences in dll name only
    return s.replace(".dll", "").strip()

def same_import(a, b):
    if a == b:
        return True
    da, na = a.split("!", 1)
    db, nb = b.split("!", 1)
    if da.lower() != db.lower():
        return False
    return na == nb

mismatch, stubs, others, ok = [], [], [], 0
for va1085, target in imp_map.items():
    name1085 = imports.get(va1085, "???")
    if isinstance(target, list) and target[0] == "slot":
        slot925 = int(target[1], 16) if isinstance(target[1], str) else target[1]
        got = iat_map.get(slot925)
        if got is None:
            mismatch.append((va1085, name1085, f"slot {hex(slot925)} NOT A 925 IAT SLOT"))
        elif same_import(name1085, got):
            ok += 1
        else:
            mismatch.append((va1085, name1085, f"slot->{got}"))
    else:
        others.append((va1085, name1085, target))

print(f"imp_map total: {len(imp_map)}  ok: {ok}  mismatch: {len(mismatch)}  other-forms: {len(others)}")
print("\n=== MISMATCHES (candidate bug sites) ===")
for va, exp, got in mismatch:
    print(f"  1085 iat {va}  expected {exp}  got {got}")
print("\n=== OTHER FORMS (stubs etc.) ===")
for va, name, t in others:
    print(f"  1085 iat {va}  {name}  -> {t}")
