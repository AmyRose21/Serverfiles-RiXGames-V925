#!/usr/bin/env python3
"""s96g: CNpcAlistar class body. SetDefaultProperties@0x35188850 (post-thunk),
find the parent SetDefaultProperties call chain, and dump CNpcAlistar_DLLClass
(export @0x6337F8 RVA? -> .data) to find the class vtable + think functions.
Compare against CNpcAngelKnight1Exp (works) to spot the crash difference."""
import capstone, struct, bisect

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
starts = sorted(exp.keys())
names = [exp[s] for s in starts]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def who(va):
    j = bisect.bisect_right(starts, va) - 1
    return names[j] if j >= 0 else f"sub_{va:X}"

def dis(va, fwd=0x200, label=""):
    print(f"\n=== {label} 0x{va:08X} ===")
    off = va2off(secs, va - base)
    if off is None:
        print("NOT MAPPED"); return
    code = d[off:off+fwd]
    n = 0
    for ins in md.disasm(code, va):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                t = int(ins.op_str, 16)
                w = who(t)
                ann = "  ; " + (w.split("@@")[0].lstrip("?") if "@@" in w else w)[:60]
            except ValueError:
                pass
        print(f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{ann}")
        n += 1
        if ins.mnemonic == "ret" and n > 6:
            break
        if n > 160:
            print("...(truncated)")
            break

# 1. the real SetDefaultProperties of CNpcAlistar
dis(0x35188850, 0x200, "CNpcAlistar::SetDefaultProperties (real body)")

# 2. the DLLClass exports - find them in the export list
for nm, va in exp.items():
    if "Alistar_DLLClass" in nm or "Blackstar_DLLClass" in nm or \
       "AngelKnight1Exp_DLLClass" in nm or "Nak1_DLLClass" in nm or \
       "MasterGolem_DLLClass" in nm:
        print(f"\nexport {nm} @ 0x{va:08X}")
        # dump the DLLClass structure (CDLLEntityClassBase): +0 = vtable,
        # then name ptr, etc. Dump first 0x40 bytes as dwords.
        off = va2off(secs, va - base)
        # NOTE: exports point to the VARIABLE itself? For data exports the
        # export RVA = the data location. Dump 0x40 bytes there.
        raw = d[off:off+0x40]
        for k in range(0, 0x40, 4):
            v = struct.unpack_from("<I", raw, k)[0]
            print(f"  +0x{k:02X}: 0x{v:08X}")
