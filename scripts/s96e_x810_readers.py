#!/usr/bin/env python3
"""s96e (v2): byte-scan entitiesmp.dll for the +0x810 displacement
(10 08 00 00) preceded by modrm/reg opcodes, then map to containing
export. Plus dump the static strings by scanning .rdata/.data ranges
directly (image base 0x35000000)."""
import struct, bisect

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

def va2off(secs, va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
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
print("sections:", [(n, hex(base+va), hex(vsz)) for n, va, vsz, ro, rsz in secs])
exp = exports(d, base, secs)
starts = sorted(exp.keys())
names = [exp[s] for s in starts]

# byte-scan whole file for 10 08 00 00 with a plausible opcode prefix
pat = b"\x10\x08\x00\x00"
hits = []
i = 0
while True:
    i = d.find(pat, i)
    if i < 0:
        break
    # map file offset to VA
    va = None
    for name, sva, vsz, ro, rsz in secs:
        if ro <= i < ro + rsz:
            va = base + sva + (i - ro)
            secname = name
            break
    if va and secname == ".text":
        # opcode byte(s) before the disp: modrm with mod=10 (disp32)
        prev = d[i-1]
        prev2 = d[i-2]
        # common: 8B/r mov r,[r+disp], 89, 39/3B cmp, C6/C7 mov byte/dword,
        # 83/81 imm grp, F6/F7 test, 0F B6/B7 movzx
        if (prev & 0xC7) == 0x86 or (prev & 0xC7) == 0x82 or (prev2 in (0x0F,) ):
            hits.append((va, d[i-2:i+4].hex()))
    i += 1
print(f"\n=== {len(hits)} [reg+0x810]-ish sites ===")
for va, b in hits:
    j = bisect.bisect_right(starts, va) - 1
    fn = names[j] if j >= 0 else "?"
    fn_short = fn.split("@@")[0].lstrip("?") if "@@" in fn else fn
    print(f"0x{va:08X}  bytes={b}  in {fn_short[:80]}")

# strings: find file offsets for 0x354E56FC etc by scanning .rdata/.data for
# candidate ASCII when treated as VA
def dump_str(modpath, secs, base, va, label):
    dd = open(modpath, "rb").read()
    o = va2off(secs, va)
    if o is None:
        print(f"{label}: VA not mapped")
        return
    s = dd[o:o+80].split(b"\0")[0]
    print(f"{label} @0x{va:08X}: {s!r}")

dump_str(ENT, secs, base, 0x354E56FC, "ent 0x354E56FC (gold-golem arg)")
d2, base2, secs2 = load(RIX)
print("rix sections:", [(n, hex(base2+va), hex(vsz)) for n, va, vsz, ro, rsz in secs2])
dump_str(RIX, secs2, base2, 0x60011C, "rix 0x60011C (fn1 marker)")
dump_str(RIX, secs2, base2, 0x600138, "rix 0x600138 (fn2 marker)")
