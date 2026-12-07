#!/usr/bin/env python3
"""s96f: the event-item branch: Die@CNpcBase @0x35173877 region,
SetDefaultProperties@CNpcEventDefaultBase @0x351AF4D8 region,
SetDefaultProperties@CNpcAlistar @0x35155C60 (what defaults does the
crashing class set?) + the strings 0x354E56FC / 0x60011C / 0x600138."""
import capstone, struct, bisect

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"

def load(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 0x34)[0]
    secs = []
    off = pe + 24 + optsz
    for i in range(nsec):
        s = d[off:off+40]
        name = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((name, va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def va2off(secs, rva):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

def exports(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    exp = struct.unpack_from("<I", d, pe + 0x78)[0]
    off = va2off(secs, exp)
    nfun, nnam = struct.unpack_from("<II", d, off + 0x14)
    aof = struct.unpack_from("<I", d, off + 0x1C)[0]
    aon = struct.unpack_from("<I", d, off + 0x20)[0]
    aoo = struct.unpack_from("<I", d, off + 0x24)[0]
    out = {}
    for i in range(nnam):
        nrva = struct.unpack_from("<I", d, va2off(secs, aon + 4*i))[0]
        orda = struct.unpack_from("<H", d, va2off(secs, aoo + 2*i))[0]
        frva = struct.unpack_from("<I", d, va2off(secs, aof + 4*orda))[0]
        nm = d[va2off(secs, nrva):].split(b"\0")[0].decode(errors="replace")
        out[base + frva] = nm
    return out

d, base, secs = load(ENT)
exp = exports(d, base, secs)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
starts = sorted(exp.keys())
names = [exp[s] for s in starts]

def who(va):
    j = bisect.bisect_right(starts, va) - 1
    return names[j] if j >= 0 else "?"

def dis(va, back=0x30, fwd=0xC0, label=""):
    print(f"\n=== {label} (0x{va:08X} +/-) ===")
    lo = va - back
    off = va2off(secs, lo - base)
    code = d[off:off+back+fwd]
    for ins in md.disasm(code, lo):
        mark = " <<<<" if ins.address == va else ""
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                t = int(ins.op_str, 16)
                w = who(t)
                ann = f"  ; {w.split('@@')[0].lstrip('?')[:60]}"
            except ValueError:
                pass
        print(f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{ann}{mark}")

def dump_str(path, secs, base, absva, label):
    dd = open(path, "rb").read()
    o = va2off(secs, absva - base)
    if o is None:
        print(f"{label}: NOT MAPPED")
        return
    s = dd[o:o+80].split(b"\0")[0]
    print(f"{label} @0x{absva:08X}: {s!r}")

# 1. the Die@CNpcBase event-item branch
dis(0x35173877, 0x28, 0x90, "Die@CNpcBase event-item branch")
# 2. CNpcEventDefaultBase::SetDefaultProperties
dis(0x351AF4D8, 0x28, 0x90, "SetDefaultProperties@CNpcEventDefaultBase")
# 3. CNpcAlistar::SetDefaultProperties (head - find the parent call)
dis(0x35155C60, 0, 0x140, "SetDefaultProperties@CNpcAlistar")

print("\n=== strings ===")
dump_str(ENT, secs, base, 0x354E56FC, "ent 0x354E56FC (gold-golem push)")
d2, base2, secs2 = load(RIX)
dump_str(RIX, secs2, base2, 0x60011C, "rix 0x60011C (fn1 marker name)")
dump_str(RIX, secs2, base2, 0x600138, "rix 0x600138 (fn2 marker name)")
