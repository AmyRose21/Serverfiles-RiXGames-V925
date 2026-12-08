#!/usr/bin/env python3
"""S100b — locate CNpcBullBase_DLLClass + component records in 1085 EntitiesMP."""
import struct

D1085 = "/home/z/my-project/uploads-1085/game1085/Bin/entitiesmp.dll"
D925  = "/home/z/my-project/repo-rix925/entitiesmp.dll"

class PE:
    def __init__(s, path):
        s.buf = open(path, "rb").read()
        b = s.buf
        pe = struct.unpack_from("<I", b, 0x3C)[0]
        s.imgbase = struct.unpack_from("<I", b, pe + 24 + 28)[0]
        n = struct.unpack_from("<H", b, pe + 6)[0]
        optsz = struct.unpack_from("<H", b, pe + 20)[0]
        base = pe + 24 + optsz
        s.secs = []
        for i in range(n):
            off = base + i * 40
            name = b[off:off+8].rstrip(b"\0").decode("latin1")
            vsz, va, rsz, raw = struct.unpack_from("<IIII", b, off + 8)
            s.secs.append((name, va, vsz, raw, rsz))
        s.exp_rva, s.exp_sz = struct.unpack_from("<II", b, pe + 24 + 96)
    def r2o(s, rva):
        for name, va, vsz, raw, rsz in s.secs:
            if va <= rva < va + max(vsz, rsz):
                if rva - va >= rsz: return None
                return raw + (rva - va)
        return None
    def rdstr(s, rva, maxn=200):
        o = s.r2o(rva)
        if o is None: return None
        e = s.buf.find(b"\0", o, o + maxn)
        return s.buf[o:e].decode("latin1", "replace")
    def exports(s):
        out = []
        if s.exp_rva == 0: return out
        off = s.r2o(s.exp_rva)
        if off is None: return out
        n_funcs, n_names = struct.unpack_from("<II", s.buf, off + 20)
        names_rva = struct.unpack_from("<I", s.buf, off + 32)[0]
        ordbase = struct.unpack_from("<I", s.buf, off + 16)[0]
        no = s.r2o(names_rva)
        if no is None: return out
        for i in range(min(n_names, 100000)):
            try:
                nrva = struct.unpack_from("<I", s.buf, no + i * 4)[0]
            except struct.error:
                break
            nm = s.rdstr(nrva)
            if nm: out.append((nm, nrva))
        return out

def analyze(path, tag, want):
    p = PE(path)
    print(f"\n===== {tag} {len(p.buf):,} B base 0x{p.imgbase:X} exports_rva 0x{p.exp_rva:X} =====")
    ex = p.exports()
    print("exports:", len(ex))
    for nm, rva in ex:
        if any(w in nm for w in want):
            print(f"  {nm}  namerva 0x{rva:X}")
    return p, ex

if __name__ == "__main__":
    want = ("BullBase", "Alistar", "Blackstar", "TaurusBase", "NpcBase")
    p925, e925 = analyze(D925, "925", want)
    p1085, e1085 = analyze(D1085, "1085", want)
