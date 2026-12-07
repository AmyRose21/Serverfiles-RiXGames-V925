#!/usr/bin/env python3
"""s96r: FINAL crash analysis. Collect every Precache* call site id in
the NPC code region (0x35140000-0x351A0000, entitiesmp) + every id
declared by ctor thunks. Questions:
(1) which ids does NPC/bull code request?
(2) which of those are declared in the Alistar chain (Alistar 1 node,
    BullBase MISSING, CNpcBase 21 nodes - only 3 statically known)?
=> decide whether BullBase+count=0 is a complete fix."""
import struct, bisect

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

def exports():
    exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
    off = va2off(base + exp_rva)
    nfun, nnam = struct.unpack_from("<II", d, off + 0x14)
    aof = struct.unpack_from("<I", d, off + 0x1C)[0]
    aon = struct.unpack_from("<I", d, off + 0x20)[0]
    aoo = struct.unpack_from("<I", d, off + 0x24)[0]
    out = {}
    for i in range(nnam):
        nrva = struct.unpack_from("<I", d, va2off(base + aon + 4*i))[0]
        orda = struct.unpack_from("<H", d, va2off(base + aoo + 2*i))[0]
        frva = struct.unpack_from("<I", d, va2off(base + aof + 4*orda))[0]
        nm = d[va2off(base + nrva):].split(b"\0")[0].decode(errors="replace")
        out[base + frva] = nm
    return out

exp = exports()
starts = sorted(exp.keys())
names = [exp[s] for s in starts]
def who(va):
    j = bisect.bisect_right(starts, va) - 1
    return names[j] if j >= 0 else "?"

SLOTS = {0x354BE258: "SkaModel", 0x354BE25C: "Sound", 0x354BE260: "Class",
         0x354BE4B0: "Texture", 0x354BE4B4: "Model"}

# all call sites with ids
reqs = []
for slot, nm in SLOTS.items():
    pat = b"\xFF\x15" + struct.pack("<I", slot)
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        for name, sva, vsz, ro, rsz in secs:
            if ro <= i < ro + rsz and name == ".text":
                va = sva + (i - ro)
                # find pushed imm32 within 12 bytes before
                o = i
                pre = d[o-12:o]
                idv = None
                k = 0
                while k < len(pre):
                    if pre[k] == 0x68 and k + 5 <= len(pre):
                        idv = struct.unpack_from("<I", pre, k+1)[0]
                        break
                    k += 1
                fn = who(va)
                reqs.append((va, fn, nm, idv))
        i += 1

print(f"total Precache* call sites: {len(reqs)}")
# NPC region filter
npc = [r for r in reqs if 0x35140000 <= r[0] < 0x351A0000 or "CNpc" in r[1] or "CEnemy" in r[1] or "CWatcher" in r[1] or "CPlayer" in r[1]]
print(f"NPC-related call sites: {len(npc)}")
for va, fn, nm, idv in sorted(npc):
    print(f"  0x{va:08X} {nm:9s} id={'0x%X' % idv if idv else '??':>9s}  {fn.split('@@')[0].lstrip('?')[:50]}")

# declared ids via thunks (all classes)
CALL_IAT = struct.pack("<I", 0x354BE218)
sva = ro = rsz = None
for name, vs, vsz, rro, rsz2 in secs:
    if name == ".text":
        sva, ro, rsz = vs, rro, rsz2
declared = {}
i = ro
while True:
    i = d.find(CALL_IAT, i, ro + rsz)
    if i < 0:
        break
    if d[i-7] == 0xB9 and d[i-2] == 0xFF and d[i-1] == 0x15:
        node = struct.unpack_from("<I", d, i-6)[0]
        pre = d[i-7-24:i-7]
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
            f, z, cid, ct = pushes[-4:]
            declared[cid] = (node, ct, f)
    i += 1
print(f"\ndeclared ids (thunk-parsed): {len(declared)}")

# which NPC requests are NOT declared anywhere?
print("\nNPC requests NOT declared by any thunk:")
for va, fn, nm, idv in sorted(npc):
    if idv and idv not in declared:
        print(f"  0x{va:08X} {nm:9s} id=0x{idv:X}  {fn.split('@@')[0].lstrip('?')[:50]}  <<< NOT DECLARED")
