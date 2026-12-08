#!/usr/bin/env python3
"""
S100d — Full component census for Rakion EntitiesMP 925 vs 1085.
Finds every `call [CEntityComponent::ctor]` site, walks back through the
push sequence (filename, 0, id, type) and the mov ecx (record dest), and
reconstructs: class array VA -> [(type, id, filename), ...].
The class-array -> class-name mapping comes from CDLLEntityClass records.
"""
import struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

def census(path, ctor_iat, delta_rdata, label):
    buf = open(path, "rb").read()
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    call_pat = bytes([0xFF, 0x15]) + struct.pack("<I", ctor_iat)
    sites = []
    start = 0
    while True:
        i = buf.find(call_pat, start)
        if i < 0:
            break
        sites.append(i)
        start = i + 1
    print(f"[{label}] {len(sites)} CEntityComponent ctor call sites")

    # for each site, disasm backwards: the pushes appear right before
    # pattern: 68 <str> 6a00 68 <id> 6a03 b9 <record> ff15 <iat>
    comps = {}   # record_va -> (str_va, id, type)
    for s in sites:
        window = buf[s - 30:s]
        ins = list(md.disasm(window, 0))  # offset-agnostic addresses
        # collect from the end
        pushes = []
        movrec = None
        for k in range(len(ins) - 1, -1, -1):
            m = ins[k].mnemonic
            if m == "mov" and ins[k].op_str.startswith("ecx, 0x"):
                movrec = int(ins[k].op_str.split(", ")[1], 16)
            elif m == "push":
                pushes.append(ins[k].op_str)
            if len(pushes) >= 4 and movrec:
                break
        if len(pushes) >= 4 and movrec:
            # pushes in reverse order: [type, id, 0, str]
            try:
                ptype = int(pushes[0], 16)
                pid = int(pushes[1], 16)
                sva = int(pushes[3], 16)
            except ValueError:
                continue
            # read the string
            fo = sva - 0x35000000 - delta_rdata
            name = None
            if 0 < fo < len(buf):
                e = buf.find(b"\x00", fo, fo + 140)
                name = buf[fo:e].decode("latin1", "replace")
            comps[movrec] = (ptype, pid, name, sva)
    print(f"[{label}] {len(comps)} component records reconstructed")
    return buf, comps

def section_of(buf):
    pe = struct.unpack_from("<I", buf, 0x3C)[0]
    n = struct.unpack_from("<H", buf, pe + 6)[0]
    optsz = struct.unpack_from("<H", buf, pe + 20)[0]
    base = pe + 24 + optsz
    secs = []
    for i in range(n):
        off = base + i * 40
        name = buf[off:off+8].rstrip(b"\0").decode("latin1")
        vsz, va, rsz, raw = struct.unpack_from("<IIII", buf, off + 8)
        secs.append((name, va, vsz, raw, rsz))
    return secs

def class_tables(buf, comps):
    """Map class record -> (name, id, base, [records]) using the array pointers."""
    secs = section_of(buf)
    def r2o(rva):
        for name, va, vsz, raw, rsz in secs:
            if va <= rva < va + max(vsz, rsz):
                if rva - va >= rsz:
                    return None
                return raw + (rva - va)
        return None
    def rdstr(va):
        o = r2o(va - 0x35000000)
        if o is None:
            return None
        e = buf.find(b"\x00", o, o + 150)
        return buf[o:e].decode("latin1", "replace")

    # group record VAs into arrays (records are contiguous, stride 0x18)
    arrays = {}
    for rec_va in sorted(comps):
        # find the array start: walk back while comps contains rec_va - 0x18
        start = rec_va
        while (start - 0x18) in comps:
            start -= 0x18
        arrays.setdefault(start, []).append(rec_va)
    # map: find class records (.data) whose +0x18 == array start
    # .data raw region scan for dwords == array starts
    out = {}
    name, va, vsz, raw, rsz = [s for s in secs if s[0] == ".data"][0]
    for arr, recs in arrays.items():
        le = struct.pack("<I", arr)
        i = raw
        while True:
            i = buf.find(le, i, raw + rsz)
            if i < 0:
                break
            # candidate class record at i - 0x18
            crec = i - 0x18
            d = struct.unpack_from("<12I", buf, crec)
            cls = r2o(crec + 0x1000 - 0x1000)  # no-op
            # convert file -> rva
            rva = (crec - raw) + va
            nm = rdstr(d[8]) if d[8] > 0x35000000 else None
            base_nm = None
            if d[11] > 0x35000000:
                # base class record -> its name (+0x20 field)
                bo = r2o(d[11] - 0x35000000 - 0x18 + 0x20 - 0x20 + 0x20 - 0x20)
                bo2 = r2o(d[11] - 0x35000000)
                if bo2:
                    bd = struct.unpack_from("<12I", buf, bo2)
                    base_nm = rdstr(bd[8]) if bd[8] > 0x35000000 else None
            out[nm or f"?@rva0x{rva:X}"] = {
                "id": d[10], "count": d[7], "base": base_nm,
                "comps": [comps[r] for r in recs],
            }
            i += 1
    return out

if __name__ == "__main__":
    # 925: ctor IAT 0x354BE218, rdata delta 0x1200
    buf925, comps925 = census("/home/z/my-project/repo-rix925/entitiesmp.dll",
                             0x354BE218, 0x1200, "925")
    # 1085: ctor IAT 0x3559B228, rdata delta 0xE00
    buf1085, comps1085 = census("/home/z/my-project/uploads-1085/game1085/Bin/entitiesmp.dll",
                               0x3559B228, 0xE00, "1085")

    t925 = class_tables(buf925, comps925)
    t1085 = class_tables(buf1085, comps1085)

    print("\n===== BULL FAMILY + NpcBase — 925 =====")
    for nm in ("NpcBullBase", "NpcBull1", "NpcBull2", "NpcBull3", "NpcBull4",
               "NpcAlistar", "NpcBlackstar", "NpcBase", "NpcTaurusBase", "Ninja Weapon", "NpcDiablo2"):
        if nm in t925:
            e = t925[nm]
            print(f"\n{nm} (id 0x{e['id']:X}, base={e['base']}) — {e['count']} declared")
            for (pt, pi, pn, pv) in e["comps"]:
                print(f"   type={pt} id=0x{pi:X} {pn!r}")
    print("\n===== BULL FAMILY + NpcBase — 1085 =====")
    for nm in ("NpcBullBase", "NpcBull1", "NpcBull2", "NpcBull3", "NpcBull4",
               "NpcAlistar", "NpcBlackstar", "NpcBase", "NpcTaurusBase"):
        if nm in t1085:
            e = t1085[nm]
            print(f"\n{nm} (id 0x{e['id']:X}, base={e['base']}) — {e['count']} declared")
            for (pt, pi, pn, pv) in e["comps"]:
                print(f"   type={pt} id=0x{pi:X} {pn!r}")
