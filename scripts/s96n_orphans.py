#!/usr/bin/env python3
"""s96n: enumerate ALL component-node ctor thunks in entitiesmp.dll
(pattern: push file; push 0; push id; push type; mov ecx,NODE; call
[0x354BE218]) and ALL *_DLLClass arrays; find ORPHAN nodes (built but
not referenced by any DLLClass) = the lost BullBase components.
Output: the fix values (array VA, the 2 nodes with their exact bytes)."""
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

def cstr(va):
    o = va2off(va)
    if o is None: return None
    return d[o:o+96].split(b"\0")[0].decode(errors="replace")

def rva2off(rva):
    for name, sva, vsz, ro, rsz in secs:
        if sva-base <= rva < sva-base + max(vsz, rsz):
            return ro + (rva - (sva-base))
    return None

# 1. all exports (for DLLClass list)
exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
off = rva2off(exp_rva)
nfun, nnam = struct.unpack_from("<II", d, off + 0x14)
aof = struct.unpack_from("<I", d, off + 0x1C)[0]
aon = struct.unpack_from("<I", d, off + 0x20)[0]
aoo = struct.unpack_from("<I", d, off + 0x24)[0]
exports = {}
for i in range(nnam):
    nrva = struct.unpack_from("<I", d, rva2off(aon + 4*i))[0]
    orda = struct.unpack_from("<H", d, rva2off(aoo + 2*i))[0]
    frva = struct.unpack_from("<I", d, rva2off(aof + 4*orda))[0]
    nm = d[rva2off(nrva):].split(b"\0")[0].decode(errors="replace")
    exports[nm] = base + frva

# 2. map node VAs -> owning DLLClass (via +0x18 ptr + count)
node_owner = {}
dllclasses = []
for nm, va in exports.items():
    if not nm.endswith("_DLLClass"):
        continue
    dllclasses.append((nm, va))
    o = va2off(va)
    p = struct.unpack_from("<I", d, o + 0x18)[0]
    c = struct.unpack_from("<I", d, o + 0x1c)[0]
    if p and 0 < c < 100:
        for k in range(c):
            node_owner[p + 0x18*k] = nm
print(f"DLLClass exports: {len(dllclasses)}, nodes owned: {len(node_owner)}")

# 3. scan the ctor-thunk region: mov ecx,imm32 + call [0x354BE218]
#    pattern: B9 XX XX XX XX FF 15 18 E2 4B 35
CALL_IAT = struct.pack("<I", 0x354BE218)
text = None
for name, sva, vsz, ro, rsz in secs:
    if name == ".text":
        text = (sva, ro, rsz)
sva, ro, rsz = text
thunks = []
i = ro
end = ro + rsz
while True:
    i = d.find(CALL_IAT, i, end)
    if i < 0:
        break
    # walk back: FF 15 at i-2, mov ecx,imm32 = B9 at i-7 (B9 + imm4 + FF 15)
    if d[i-7] == 0xB9 and d[i-2] == 0xFF and d[i-1] == 0x15:
        node = struct.unpack_from("<I", d, i-6)[0]
        thunk_va = sva + (i-7-ro)
        thunks.append((thunk_va, node))
    i += 1
print(f"ctor thunks (mov ecx,node; call [CEntityComponent-ctor-IAT]): {len(thunks)}")

# 4. parse each thunk's pushes (type,id,file) - scan back up to 24 bytes
nodes = {}
for tva, node in thunks:
    o = va2off(tva)
    blob = d[o:o+30]
    # find the pushes: 68 file 6A 00/68 0 68 id 6A type / or 68 05..
    # parse: sequence of push instructions before mov ecx
    args = []
    j = 0
    # collect push immediates from the 20 bytes before mov ecx (B9)
    pre = d[o-22:o]
    pushes = []
    k = 0
    while k < len(pre):
        b = pre[k]
        if b == 0x68 and k + 5 <= len(pre):       # push imm32
            pushes.append(struct.unpack_from("<I", pre, k+1)[0]); k += 5
        elif b == 0x6A:                            # push imm8
            pushes.append(pre[k+1] if pre[k+1] < 128 else pre[k+1]-256); k += 2
        else:
            k += 1
    # pushes should be [file, 0, id, type] (last 4)
    if len(pushes) >= 4:
        f, z, cid, ctype = pushes[-4:]
        nodes[node] = (tva, ctype, cid, f, cstr(f) if f else None)

print(f"parsed nodes: {len(nodes)}")

# 5. orphans = built nodes with no DLLClass owner
orphans = []
for node, (tva, ctype, cid, f, fname) in sorted(nodes.items()):
    owner = node_owner.get(node)
    if owner is None:
        orphans.append((node, tva, ctype, cid, fname))
print(f"\nORPHAN nodes (built at load, referenced by NO DLLClass): {len(orphans)}")
for node, tva, ctype, cid, fname in orphans:
    print(f"  node 0x{node:08X} (thunk 0x{tva:08X}): type={ctype} id=0x{cid:X} file={fname!r}")

# 6. also list nodes near the orphans (adjacent VAs) to see the array shape
if orphans:
    lo = min(n for n,*_ in orphans) - 0x30
    hi = max(n for n,*_ in orphans) + 0x30
    print(f"\nnode neighborhood 0x{lo:08X}..0x{hi:08X}:")
    for node in sorted(nodes):
        if lo <= node <= hi:
            tva, ctype, cid, f, fname = nodes[node]
            own = node_owner.get(node, "*** ORPHAN ***")
            print(f"  0x{node:08X}: type={ctype} id=0x{cid:X} file={str(fname)[:50]!r} owner={own}")
