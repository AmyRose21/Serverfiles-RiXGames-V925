#!/usr/bin/env python3
"""s96k: compare the CDLLEntityClass objects (the *_DLLClass exports):
CNpcAlistar (CRASHES) vs CNpcAngelKnight1Exp (works) vs CNpcMasterGolem
(works). Layout from RE: +0x18 = component-array ptr, +0x1c = count,
+0x2c = parent class. Also dump the .exp2 component-node region
0x359a9b00.. and scan for Alistar component declarations.
"""
import struct

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
d = open(ENT, "rb").read()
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

def va2off(va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

def rd(va, n):
    o = va2off(va)
    return d[o:o+n] if o is not None else None

def rd32(va):
    b = rd(va, 4)
    return struct.unpack("<I", b)[0] if b else None

def cstr(va):
    o = va2off(va)
    if o is None: return None
    return d[o:o+96].split(b"\0")[0].decode(errors="replace")

# Find the DLLClass exports via the export directory
def exports():
    exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
    # rva->off
    def rva2off(rva):
        for name, sva, vsz, ro, rsz in secs:
            if sva-base <= rva < sva-base + max(vsz, rsz):
                return ro + (rva - (sva - base))
        return None
    off = rva2off(exp_rva)
    nfun, nnam = struct.unpack_from("<II", d, off + 0x14)
    aof = struct.unpack_from("<I", d, off + 0x1C)[0]
    aon = struct.unpack_from("<I", d, off + 0x20)[0]
    aoo = struct.unpack_from("<I", d, off + 0x24)[0]
    out = {}
    for i in range(nnam):
        nrva = struct.unpack_from("<I", d, rva2off(aon + 4*i))[0]
        orda = struct.unpack_from("<H", d, rva2off(aoo + 2*i))[0]
        frva = struct.unpack_from("<I", d, rva2off(aof + 4*orda))[0]
        nm = d[rva2off(nrva):].split(b"\0")[0].decode(errors="replace")
        out[nm] = base + frva
    return out

exp = exports()

# direct: match names we care about
want = {}
for nm, va in exp.items():
    if "_DLLClass" in nm:
        for key in ("Alistar", "Blackstar", "AngelKnight1Exp", "MasterGolem", "Nak1", "Panzer1"):
            if key in nm:
                want[key] = (nm, va)

for key, (nm, va) in sorted(want.items()):
    print(f"=== {nm} @ 0x{va:08X} ===")
    raw = rd(va, 0x40)
    if raw is None:
        print("  (not mapped)")
        continue
    # +0x10? +0x18 comps ptr, +0x1c count, +0x2c parent
    for k in range(0, 0x40, 4):
        v = struct.unpack_from("<I", raw, k)[0]
        extra = ""
        if k == 0x18: extra = "  <- components array ptr"
        if k == 0x1c: extra = "  <- component count"
        if k == 0x2c: extra = "  <- parent class"
        # annotate pointers to strings
        if 0x354be000 <= v < 0x35900000 and v != 0:
            s = cstr(v)
            if s and len(s) > 3 and s.isprintable():
                extra += f"  str={s[:48]!r}"
        print(f"  +0x{k:02X}: 0x{v:08X}{extra}")
    # resolve parent name
    pv = rd32(va + 0x2c)
    if pv:
        pn = None
        for nm2, va2 in exp.items():
            if va2 == pv:
                pn = nm2
                break
        print(f"  parent 0x{pv:08X} = {pn}")
    print()
