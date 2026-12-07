#!/usr/bin/env python3
"""S96d - RE: the 0x309 RECEIVER = rix.exe fn2 0x412B10 (vt[167]) tail,
especially around the second CreateEventCreature site 0x412D75.
Question: what does the receiver parse from the wire message, and does
our S95 broadcast (serialize WITHOUT the retail trailing byte) crash it?
Also: does the receiver call SetEventItem too?
"""
import capstone, struct, sys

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

d, base, secs = load(RIX)
iat = imports(d, base, secs)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

off = va2off(secs, 0x412C2D - base)
print("=== fn2 (vt[167]) 0x412C2D..0x412F00 (the receiver tail) ===")
code = d[off:off+0x2D0]
n = 0
for ins in md.disasm(code, 0x412C2D):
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
                ann = "  ; sub_%08X" % t if t not in iat else "  ; " + iat[t]
            except ValueError:
                pass
    if ins.mnemonic in ("push", "cmp", "mov") and "0x309" in ins.op_str:
        ann += "  <<< 0x309"
    print(line + ann)
    n += 1
    if ins.mnemonic == "ret" and n > 20:
        break
    if n > 170:
        print("... (truncated)")
        break
