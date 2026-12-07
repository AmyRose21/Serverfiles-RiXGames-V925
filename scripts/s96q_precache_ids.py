#!/usr/bin/env python3
"""s96q: find every call site of the CEntity::Precache* IAT slots in
entitiesmp; map to the containing export. The pushed IDs (component
hashes) tell us exactly what each class's precache requests. Focus on
the Bull family (CNpcBullBase / Taurus / Alistar / Blackstar code)."""
import capstone, struct, bisect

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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
SLOTS = {
    0x354BE258: "PrecacheSkaModel@CEntity",
    0x354BE25C: "PrecacheSound@CEntity",
    0x354BE260: "PrecacheClass@CEntity",
    0x354BE4B0: "PrecacheTexture@CEntity",
    0x354BE4B4: "PrecacheModel@CEntity",
}
for slot, nm in SLOTS.items():
    pat = b"\xFF\x15" + struct.pack("<I", slot)
    i = 0
    hits = []
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        for name, sva, vsz, ro, rsz in secs:
            if ro <= i < ro + rsz and name == ".text":
                hits.append(sva + (i - ro))
        i += 1
    if not hits:
        continue
    print(f"\n=== {nm} (0x{slot:08X}): {len(hits)} call sites ===")
    for h in hits[:60]:
        fn = who(h)
        # parse the pushed id: look back up to 8 bytes for 68 xx (push imm32)
        o = va2off(h)
        pre = d[o-8:o]
        idv = None
        k = 0
        while k < len(pre):
            if pre[k] == 0x68 and k + 5 <= len(pre):
                idv = struct.unpack_from("<I", pre, k+1)[0]
                break
            k += 1
        print(f"  0x{h:08X} in {fn.split('@@')[0].lstrip('?')[:44]:44s} id=0x{idv:X}" if idv is not None
              else f"  0x{h:08X} in {fn.split('@@')[0].lstrip('?')[:44]}")
