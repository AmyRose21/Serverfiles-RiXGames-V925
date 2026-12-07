#!/usr/bin/env python3
"""s97b: the BullBase deep-dive on the TRUE STOCK entitiesmp v48.
1. PE section map (RVA != file offset - the s97a lesson).
2. Verify CNpcBullBase_DLLClass @ VA 0x35635AC0: array +0x18, count +0x1C.
3. Full orphan scan (s96n logic): every component-node ctor thunk vs every
   DLLClass array -> are BullBase's 2 lost components RECOVERABLE?
4. What component types/ids do the OTHER bull-family classes and the
   sibling bases carry (Taurus chain proof)?
5. Enumerate exactly which component TYPES the walk can be asked for and
   which are covered by CNpcBase's 21 nodes (the count->0 fallback)."""
import struct

ENT = "/home/z/my-project/work/s97/entitiesmp-stock.dll"
d = open(ENT, "rb").read()
BASE = 0x35000000
BULL = 0x35635AC0          # CNpcBullBase_DLLClass VA (S96 RE)

pe = struct.unpack_from("<I", d, 0x3C)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]
optsz = struct.unpack_from("<H", d, pe + 20)[0]
secs = []
off = pe + 24 + optsz
for i in range(nsec):
    s = d[off:off+40]
    name = s[:8].rstrip(b"\0").decode()
    vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
    secs.append((name, va, vsz, ro, rsz))       # va = RVA
    off += 40
print("sections (RVA -> file):")
for name, va, vsz, ro, rsz in secs:
    print(f"  {name:8s} rva 0x{va:08X}..0x{va+max(vsz,rsz):08X} "
          f"raw 0x{ro:08X} (delta {va-ro:+#x})")

def rva2off(rva):
    for name, va, vsz, ro, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            return ro + (rva - va)
    return None

def va2off(va):
    return rva2off(va - BASE)

def cstr(va):
    o = va2off(va)
    if o is None: return None
    return d[o:o+96].split(b"\0")[0].decode(errors="replace")

def rva2off_fix(rva):   # explicit: works for both raw-backed and BSS
    return rva2off(rva)

# ---- 2. BullBase verify --------------------------------------------------
o = va2off(BULL)
arr, cnt = struct.unpack_from("<II", d, o + 0x18)
parent, = struct.unpack_from("<I", d, o + 0x2C)
nm = cstr(struct.unpack_from("<I", d, o)[0]) if struct.unpack_from("<I", d, o)[0] else None
print(f"\nCNpcBullBase_DLLClass @ VA 0x{BULL:08X} (file off 0x{o:X}):")
print(f"  name ptr      : {struct.unpack_from('<I', d, o)[0]:#x} -> {nm!r}")
print(f"  comps array   : 0x{arr:08X}")
print(f"  comps count   : {cnt}")
print(f"  parent        : 0x{parent:08X}")

# ---- 3. exports + DLLClass census ---------------------------------------
exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
eo = rva2off(exp_rva)
nfun, nnam = struct.unpack_from("<II", d, eo + 0x14)
aof = struct.unpack_from("<I", d, eo + 0x1C)[0]
aon = struct.unpack_from("<I", d, eo + 0x20)[0]
aoo = struct.unpack_from("<I", d, eo + 0x24)[0]
exports = {}
for i in range(nnam):
    nrva = struct.unpack_from("<I", d, rva2off(aon + 4*i))[0]
    orda = struct.unpack_from("<H", d, rva2off(aoo + 2*i))[0]
    frva = struct.unpack_from("<I", d, rva2off(aof + 4*orda))[0]
    nm2 = d[rva2off(nrva):].split(b"\0")[0].decode(errors="replace")
    exports[nm2] = BASE + frva

node_owner = {}
dllclasses = {}
broken = []
for nm2, va in exports.items():
    if not nm2.endswith("_DLLClass"):
        continue
    oo = va2off(va)
    a, c = struct.unpack_from("<II", d, oo + 0x18)
    p, = struct.unpack_from("<I", d, oo + 0x2C)
    dllclasses[nm2] = (va, a, c, p)
    if a == 0 and c > 0:
        broken.append((nm2, va, c))
    elif a and 0 < c < 100:
        for k in range(c):
            node_owner[a + 0x18*k] = nm2
print(f"\nDLLClass exports: {len(dllclasses)}; broken (NULL array, count>0): "
      f"{[(n, hex(v), c) for n, v, c in broken]}")

# ---- ctor thunks: mov ecx,imm32 ; call [0x354BE218] ----------------------
CALL_IAT = struct.pack("<I", 0x354BE218)
text = next(s for s in secs if s[0] == ".text")
tva, tro, trsz = text[1], text[3], text[4]
thunks = []
i = tro
end = tro + trsz
while True:
    i = d.find(CALL_IAT, i, end)
    if i < 0: break
    if d[i-7] == 0xB9 and d[i-2] == 0xFF and d[i-1] == 0x15:
        node = struct.unpack_from("<I", d, i-6)[0]
        thunks.append((BASE + tva + (i-7-tro), node))
    i += 1
print(f"ctor thunks: {len(thunks)}")

nodes = {}
for tva2, node in thunks:
    oo = va2off(tva2)
    pre = d[oo-22:oo+7]
    pushes = []
    k = 0
    while k < len(pre):
        b = pre[k]
        if b == 0x68 and k + 5 <= len(pre):
            pushes.append(struct.unpack_from("<I", pre, k+1)[0]); k += 5
        elif b == 0x6A:
            pushes.append(pre[k+1] if pre[k+1] < 128 else pre[k+1]-256); k += 2
        else:
            k += 1
    if len(pushes) >= 4:
        f, z, cid, ctype = pushes[-4:]
        nodes[node] = (tva2, ctype, cid, f, cstr(f) if f else None)
print(f"parsed nodes: {len(nodes)}")

orphans = [(n, *nodes[n]) for n in sorted(nodes) if n not in node_owner]
print(f"\nORPHAN nodes (built, unreferenced): {len(orphans)}")
for n, t, ctype, cid, f, fname in orphans:
    print(f"  node 0x{n:08X} thunk 0x{t:08X}: type={ctype} id=0x{cid:X} "
          f"file={fname!r}")

# neighborhood of any orphan
if orphans:
    lo = min(n for n, *_ in orphans) - 0x40
    hi = max(n for n, *_ in orphans) + 0x40
    print("\norphan neighborhood (VA: type/id/file/owner):")
    for n in sorted(nodes):
        if lo <= n <= hi:
            t, ctype, cid, f, fname = nodes[n]
            print(f"  0x{n:08X}: type={ctype} id=0x{cid:X} "
                  f"file={str(fname)[:44]!r} owner={node_owner.get(n, '*** ORPHAN ***')}")

# ---- 4. bull family + sibling bases -------------------------------------
print("\nbull family / bases (array, count, parent):")
for nm2 in sorted(dllclasses):
    if any(k in nm2 for k in ("Bull", "Alistar", "Blackstar", "Taurus",
                              "IceWind", "NpcBase")):
        va, a, c, p = dllclasses[nm2]
        pn = next((k for k, v in dllclasses.items() if v[0] == p), "?")
        print(f"  {nm2:32s} @0x{va:08X} arr=0x{a:08X} cnt={c:2d} "
              f"parent={pn}")

# ---- 5. CNpcBase's 21 nodes ---------------------------------------------
nb = dllclasses.get("CNpcBase_DLLClass")
if nb:
    va, a, c, p = nb
    print(f"\nCNpcBase_DLLClass arr=0x{a:08X} count={c}:")
    for k in range(c):
        no = va2off(a + 0x18*k)
        ctype, cid, cfile = struct.unpack_from("<IIS"[:0] or "<III", d, no)
        # CEntityComponent = {+0 type, +4 id, +8 file-ptr} 0x18 bytes
        ctype, cid = struct.unpack_from("<II", d, no)
        cfp, = struct.unpack_from("<I", d, no + 8)
        print(f"  node {k:2d} @0x{a+0x18*k:08X}: type={ctype} id=0x{cid:X} "
              f"file={cstr(cfp)!r}")
