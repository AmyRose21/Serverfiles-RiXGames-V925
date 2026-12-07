#!/usr/bin/env python3
"""s96j: THE CRASH SITE. WER report: Engine.dll + 0x145970, exception
0xC0000005 (access violation). Engine image base = 0x36000000 ->
crash VA = 0x36145970. Disassemble around it, identify the containing
function (nearest export), every dereference, and reconstruct WHY."""
import capstone, struct, bisect

ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"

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

d, base, secs = load(ENG)
exp = exports(d, base, secs)
starts = sorted(exp.keys())
names = [exp[s] for s in starts]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

CRASH_VA = 0x36145970   # engine base 0x36000000 + WER offset 0x145970

def who(va):
    j = bisect.bisect_right(starts, va) - 1
    if j < 0:
        return "?"
    fn_start = starts[j]
    return names[j], fn_start

name, fstart = who(CRASH_VA)
print(f"crash VA 0x{CRASH_VA:08X} -> {name}")
print(f"function start 0x{fstart:08X} (+0x{CRASH_VA-fstart:X} into it)")

# imports for annotation
def imports(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    rva = struct.unpack_from("<I", d, pe + 0x80)[0]
    off = va2off(secs, rva)
    out = {}
    while True:
        oft, tds, fwd, namerva, first = struct.unpack_from("<IIIII", d, off)
        if namerva == 0:
            break
        dll = d[va2off(secs, namerva):].split(b"\0")[0].decode()
        thunk = oft or first
        i = 0
        while True:
            v = struct.unpack_from("<I", d, va2off(secs, thunk + 4*i))[0]
            if v == 0:
                break
            if not (v & 0x80000000):
                ho = va2off(secs, v)
                nm = d[ho+2:].split(b"\0")[0].decode(errors="replace") if ho else "?"
                out[base + first + 4*i] = f"{dll}!{nm}"
            i += 1
        off += 20
    return out

iat = imports(d, base, secs)

# find the function start precisely: scan back for CC CC or alignment
off = va2off(secs, CRASH_VA - base)
# walk back to int3 padding
i = off
while i > 0 and not (d[i-1] == 0xCC and d[i] != 0xCC):
    i -= 1
real_start_off = i
real_start = None
for nme, sva, vsz, ro, rsz in secs:
    if ro <= real_start_off < ro + rsz:
        real_start = base + sva + (real_start_off - ro)
print(f"real function start (int3 scan): 0x{real_start:08X}")

# disassemble from real start to past the crash
lo = real_start
off_lo = va2off(secs, lo - base)
code = d[off_lo:off_lo + (CRASH_VA - lo) + 0x100]
n = 0
for ins in md.disasm(code, lo):
    line = f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}"
    ann = ""
    if ins.mnemonic == "call":
        if ins.op_str.startswith("dword ptr ["):
            try:
                tgt = int(ins.op_str.split("[")[1].rstrip("]"), 16)
                if tgt in iat:
                    ann = "  ; " + iat[tgt]
            except ValueError:
                pass
        elif ins.op_str.startswith("0x"):
            try:
                t = int(ins.op_str, 16)
                w = who(t)
                ann = f"  ; {w[0].split('@@')[0].lstrip('?')[:60]}" if w else ""
            except ValueError:
                pass
    mark = "  <<<<<< CRASH" if ins.address == CRASH_VA else ""
    print(line + ann + mark)
    n += 1
    if ins.address > CRASH_VA + 0x40:
        break
    if n > 300:
        print("...(truncated)")
        break
