#!/usr/bin/env python3
"""S95a - RE: CreateEventCreature (engine.dll 0x36122180) fault paths.

Question: which dereference inside CreateEventCreature can raise SEH
(access violation) when called from the RiXGM panel executor, while the
retail master-golem site (entitiesmp 0x3513032D) works?

Method: full capstone linear disassembly of the function body, annotate
every call/deref, resolve IAT imports used, and compare against the
retail call site preconditions in entitiesmp (golem spawn).
"""
import capstone, struct, sys

ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"
ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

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
    """IAT: rva -> 'dll!name'"""
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    rva = struct.unpack_from("<I", d, pe + 0x80)[0]  # import dir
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
                nm = d[ho+2:].split(b"\0")[0].decode(errors="replace")
                out[base + first + 4*i] = f"{dll}!{nm}"
            i += 1
        off += 20
    return out

d, base, secs = load(ENG)
iat = imports(d, base, secs)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

FUNC_VA = 0x36122180
off = va2off(secs, FUNC_VA - base)
print(f"=== CreateEventCreature@CSessionState VA 0x{FUNC_VA:08X} file 0x{off:X} ===")
code = d[off:off+0x400]
n = 0
depth_ret = 0
for ins in md.disasm(code, FUNC_VA):
    line = f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}"
    ann = ""
    # call to IAT-resolved import
    if ins.mnemonic == "call" and ins.op_str.startswith("dword ptr ["):
        try:
            tgt = int(ins.op_str.split("[")[1].rstrip("]"), 16)
            if tgt in iat:
                ann = "  ; " + iat[tgt]
        except ValueError:
            pass
    # call to direct address (internal engine function or import thunk)
    elif ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        try:
            t = int(ins.op_str, 16)
            if t in iat:
                ann = "  ; " + iat[t]
            else:
                ann = "  ; sub_%08X" % t
        except ValueError:
            pass
    if ins.mnemonic in ("ret",):
        depth_ret += 1
        if depth_ret >= 3:
            print(line + ann)
            break
    print(line + ann)
    n += 1
    if n > 220:
        print("... (truncated)")
        break
