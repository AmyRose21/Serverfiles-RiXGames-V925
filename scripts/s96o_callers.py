#!/usr/bin/env python3
"""s96o: (1) engine callers of ComponentForTypeAndID 0x36145950 and their
NULL handling; (2) all BullBase-derived classes + their own component
counts (why Taurus survives in stages); (3) what base-class arrays look
like (AngelKnightBase/NakBase node dumps) to know what BullBase SHOULD
have had."""
import capstone, struct, bisect

ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"
ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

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

def exports(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
    off = va2off(secs, base + exp_rva)
    nfun, nnam = struct.unpack_from("<II", d, off + 0x14)
    aof = struct.unpack_from("<I", d, off + 0x1C)[0]
    aon = struct.unpack_from("<I", d, off + 0x20)[0]
    aoo = struct.unpack_from("<I", d, off + 0x24)[0]
    out = {}
    for i in range(nnam):
        nrva = struct.unpack_from("<I", d, va2off(secs, base + aon + 4*i))[0]
        orda = struct.unpack_from("<H", d, va2off(secs, base + aoo + 2*i))[0]
        frva = struct.unpack_from("<I", d, va2off(secs, base + aof + 4*orda))[0]
        nm = d[va2off(secs, base + nrva):].split(b"\0")[0].decode(errors="replace")
        out[nm] = base + frva
    return out

# ---- ENGINE: callers of 0x36145950 ----
d, base, secs = load(ENG)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
TARGET = 0x36145950
callers = []
# scan .text for E8 rel32 hitting TARGET
sva, ro, rsz = None, None, None
for name, vs, vsz, rro, rsz2 in secs:
    if name == ".text":
        sva, ro, rsz = vs, rro, rsz2
i = ro
end = ro + rsz
while i < end:
    if d[i] == 0xE8:
        rel = struct.unpack_from("<i", d, i+1)[0]
        va = sva + (i - ro)
        tgt = va + 5 + rel
        if tgt == TARGET:
            callers.append(va)
    i += 1
print(f"engine callers of ComponentForTypeAndID: {len(callers)}")
exp_eng = exports(d, base, secs)
starts = sorted(exp_eng.values())
names_by_start = {v: k for k, v in exp_eng.items()}
for c in callers:
    j = bisect.bisect_right(starts, c) - 1
    fn = names_by_start.get(starts[j], "?") if j >= 0 else "?"
    print(f"  call @0x{c:08X} in {fn[:90]}")
    # disassemble the caller's use of the result (30 instructions after)
    o = va2off(secs, c)
    code = d[o:o+0x60]
    n = 0
    for ins in md.disasm(code, c):
        print(f"    0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}")
        n += 1
        if ins.mnemonic in ("ret", "call") and n > 1:
            break
        if n > 14:
            break
