#!/usr/bin/env python3
"""S96c - RE: SetEventItem@CNpcBase + Set_Gold_Master_Golem_Level@CNpcBase
(entitiesmp.dll) - what state do they set, and WHO reads it (the crash
hypothesis: CNpcAlistar AI reads event-item state that our spawn leaves
garbage).

Also: find CNpcAlistar's _DLLClass vtable and its think/tick virtuals.
"""
import capstone, struct, sys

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

def exports(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    exp = struct.unpack_from("<I", d, pe + 0x78)[0]
    if exp == 0:
        return {}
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
        out[nm] = base + frva
    return out

d, base, secs = load(ENT)
exp = exports(d, base, secs)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis(fnva, maxlen=0x120, maxins=80, label=""):
    off = va2off(secs, fnva - base)
    if off is None:
        print(f"!!! {label}: VA 0x{fnva:08X} not in image")
        return
    print(f"\n=== {label} VA 0x{fnva:08X} ===")
    code = d[off:off+maxlen]
    n = 0
    for ins in md.disasm(code, fnva):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                t = int(ins.op_str, 16)
                for nm, va in exp.items():
                    if va == t:
                        ann = "  ; " + nm[:70]
                        break
                if not ann:
                    ann = "  ; sub_%08X" % t
            except ValueError:
                pass
        print(f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{ann}")
        n += 1
        if ins.mnemonic == "ret" and n > 4:
            break
        if n > maxins:
            print("... (truncated)")
            break

# locate the exports
targets = {}
for nm, va in exp.items():
    if "SetEventItem" in nm or "Set_Gold_Master_Golem_Level" in nm:
        targets[nm] = va
        print(f"export: {nm} @ 0x{va:08X}")
    if nm.startswith("?SetDefaultProperties@CNpcAlistar") or \
       nm.startswith("?SetDefaultProperties@CNpcBlackstar") or \
       nm.startswith("?SetDefaultProperties@CNpcAngelKnight1Exp") or \
       nm.startswith("?SetDefaultProperties@CNpcNak") or \
       nm.startswith("?SetDefaultProperties@CNpcMasterGolem"):
        print(f"export: {nm} @ 0x{va:08X}")

for nm, va in sorted(targets.items(), key=lambda x: x[1]):
    dis(va, 0x120, 70, nm)
