#!/usr/bin/env python3
"""s96l: confirm the crash mechanism.
1. Check ALL parent classes of the summonable creatures: does any other
   parent have the NULL-ptr + count>0 pattern? (BullBase crashes; if
   NpcBase/AngelKnightBase/NakBase are fine, the theory is closed.)
2. Resolve entitiesmp IAT slots 0x354BE21C / 0x354BE444 (Alistar's
   SetDefaultProperties calls) and find the IAT slot for
   ComponentForTypeAndID; scan entitiesmp .text for its callers.
"""
import struct

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"

def load(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    base = struct.unpack_from("<I", d, pe + 0x34)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    secs = []
    off = pe + 24 + optsz
    for i in range(nsec):
        s = d[off:off+40]
        name = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((name, base+va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def va2off(secs, va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

def imports(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    rva = struct.unpack_from("<I", d, pe + 0x80)[0]
    off = va2off(secs, base + rva)
    out = {}
    while True:
        oft, tds, fwd, namerva, first = struct.unpack_from("<IIIII", d, off)
        if namerva == 0:
            break
        dll = d[va2off(secs, base+namerva):].split(b"\0")[0].decode()
        thunk = oft or first
        i = 0
        while True:
            v = struct.unpack_from("<I", d, va2off(secs, base+thunk + 4*i))[0]
            if v == 0:
                break
            if not (v & 0x80000000):
                ho = va2off(secs, base+v)
                nm = d[ho+2:].split(b"\0")[0].decode(errors="replace") if ho else "?"
                out[base + first + 4*i] = f"{dll}!{nm}"
            i += 1
        off += 20
    return out

d, base, secs = load(ENT)
iat = imports(d, base, secs)
for slot in (0x354BE21C, 0x354BE444):
    print(f"IAT 0x{slot:08X} = {iat.get(slot)}")

# find the IAT slot that imports ComponentForTypeAndID
comp_slot = None
for slot, name in iat.items():
    if "ComponentForTypeAndID" in name:
        comp_slot = slot
        print(f"ComponentForTypeAndID IAT slot: 0x{slot:08X}")
        break

# scan entitiesmp .text for call dword ptr [comp_slot]
if comp_slot:
    pat = b"\xFF\x15" + struct.pack("<I", comp_slot)
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        for name, sva, vsz, ro, rsz in secs:
            if ro <= i < ro+rsz:
                va = base+sva+(i-ro)
                hits.append(va)
        i += 1
    print(f"entitiesmp callers of ComponentForTypeAndID: {len(hits)}")
    for h in hits[:40]:
        print(f"  0x{h:08X}")

# check parents
print("\n=== parent-class component arrays (crash pattern check) ===")
def check(va, label):
    o = va2off(secs, va)
    raw = d[o:o+0x30]
    p = struct.unpack_from("<I", raw, 0x18)[0]
    c = struct.unpack_from("<I", raw, 0x1c)[0]
    par = struct.unpack_from("<I", raw, 0x2c)[0]
    flag = " *** CRASH PATTERN (null array, count>0) ***" if p == 0 and c > 0 else ""
    print(f"{label:28s} @0x{va:08X}: comps=0x{p:08X} count={c} parent=0x{par:08X}{flag}")
    return par

for label, va in (("CNpcBullBase (Alistar parent)", 0x35635AC0),
                  ("CNpcBase (Golem parent)", 0x35634A68),
                  ("CNpcAngelKnightBase (AK parent)", 0x35633B20),
                  ("CNpcNakBase (Nak parent)", 0x3563BC90)):
    par = check(va, label)
    if par:
        # one more level up
        nm = {0x35634A68:"CNpcBase",0x35635AC0:"CNpcBullBase",0x35633B20:"CNpcAngelKnightBase",0x3563BC90:"CNpcNakBase"}.get(par,"?")
        check(par, f"  {nm} (grandparent)")
