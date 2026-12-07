#!/usr/bin/env python3
"""S96b - RE: the retail summon path in rix.exe (fn1 0x4127D0 / fn2 0x412B10)
vs our RiXGM recipe, hunting why CNpcAlistar / CNpcBlackstar crash the game
while CNpcAngelKnight1Exp (slot 156) spawns fine.

fn1/fn2 = vt[166]/vt[167] field-state handlers (the equipped-cell summon
render path): message -> GetCreatureStr -> CreateEventCreature.
We need: (a) what they do AFTER CreateEventCreature (pool registration?
summoner set?), (b) how the 0x309 RECEIVE side re-creates the entity
(the receiver might crash), (c) the CNetMessage write path bounds.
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

def dis(fnva, maxlen=0x300, maxins=200, label=""):
    off = va2off(secs, fnva - base)
    print(f"\n=== {label} VA 0x{fnva:08X} file 0x{off:X} ===")
    code = d[off:off+maxlen]
    n = 0
    for ins in md.disasm(code, fnva):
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
        print(line + ann)
        n += 1
        if ins.mnemonic == "ret" and n > 8:
            break
        if n > maxins:
            print("... (truncated)")
            break

# fn1: the vt[166] summon render handler
dis(0x4127D0, 0x260, 130, "fn1 vt[166] summon handler (retail cell summon)")
# fn2: the vt[167] handler (peer summon?)
dis(0x412B10, 0x260, 130, "fn2 vt[167] handler")

# The interesting continuation of fn1: after 0x4129E9 (the entity-name
# lookup failed or succeeded). Dump 0x4129C6..0x412B10 raw.
print("\n=== fn1 continuation 0x4129C6..0x412B10 ===")
dis(0x4129C6, 0x250, 140, "fn1 tail (GetCreatureStr + CreateEventCreature site)")
