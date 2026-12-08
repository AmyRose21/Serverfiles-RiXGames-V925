#!/usr/bin/env python3
"""
S100 — Find CNpcBullBase_DLLClass in the Rakion 1085 EntitiesMP.dll and dump
its component records. Then compare with the 925 to design the v52 transplant.

1085 EntitiesMP.dll facts (from the client): Bin/entitiesmp.dll 8,497,664 B.
Class registry: each *_DLLClass export = CDLLEntityClass record. Rakion layout
(binary-proven on 925): props arr @+0x00/count @+0x04, handlers @+0x08/+0x0C,
??? @+0x10/+0x14, COMPONENTS array @+0x18 / count @+0x1C, base class @+0x2C.
Component record: 24 bytes (stride proven by engine walker: +4 first, +0x18).
"""
import struct, sys

D925 = "/home/z/my-project/repo-rix925/entitiesmp.dll"
D1085 = "/home/z/my-project/uploads-1085/game1085/Bin/entitiesmp.dll"

def pe_sections(buf):
    pe = struct.unpack_from("<I", buf, 0x3C)[0]
    n = struct.unpack_from("<H", buf, pe + 6)[0]
    optsz = struct.unpack_from("<H", buf, pe + 20)[0]
    magic = struct.unpack_from("<H", buf, pe + 24)[0]
    base = pe + 24 + optsz
    secs = []
    for i in range(n):
        off = base + i * 40
        name = buf[off:off+8].rstrip(b"\0").decode("latin1")
        vsz, va, rsz, raw = struct.unpack_from("<IIII", buf, off + 8)
        secs.append((name, va, vsz, raw, rsz))
    imgbase = struct.unpack_from("<I", buf, pe + 24 + 28)[0]
    return imgbase, secs

def make_rva2off(secs):
    def f(rva):
        for name, va, vsz, raw, rsz in secs:
            if va <= rva < va + max(vsz, rsz):
                if rva - va >= rsz:
                    return None  # BSS
                return raw + (rva - va)
        return None
    return f

def exports(buf, imgbase, secs):
    """Return list of (name, rva) from the export directory."""
    pe = struct.unpack_from("<I", buf, 0x3C)[0]
    exp_rva, _ = struct.unpack_from("<II", buf, pe + 24 + 96)
    if exp_rva == 0:
        return []
    r2o = make_rva2off(secs)
    off = r2o(exp_rva)
    n_names = struct.unpack_from("<I", buf, off + 24)[0]
    names_rva = struct.unpack_from("<I", buf, off + 32)[0]
    no = r2o(names_rva)
    out = []
    for i in range(n_names):
        nrva = struct.unpack_from("<I", buf, no + i * 4)[0]
        o = r2o(nrva)
        end = buf.find(b"\0", o, o + 200)
        out.append((buf[o:end].decode("latin1"), nrva))
    return out

def main():
    for path, tag in ((D925, "925"), (D1085, "1085")):
        buf = open(path, "rb").read()
        imgbase, secs = pe_sections(buf)
        r2o = make_rva2off(secs)
        print(f"\n===== {tag}: {path.split('/')[-1]}  {len(buf):,} B  base 0x{imgbase:X} =====")
        for s in secs:
            print(f"  {s[0]:8s} VA=0x{s[1]:06x} VS=0x{s[2]:07x} raw=0x{s[3]:06x} rs=0x{s[4]:07x}")
        ex = exports(buf, imgbase, secs)
        print(f"  exports: {len(ex)}")
        bull = [(n, r) for n, r in ex if "bull" in n.lower()]
        print(f"  bull exports: {bull}")
        # find the class-name string 'NpcBullBase' & 'Bull' references
        for probe in (b"NpcBullBase", b"NpcAlistar", b"NpcBlackstar", b"CNpcBullBase"):
            hits = []
            start = 0
            while True:
                i = buf.find(probe, start)
                if i < 0: break
                hits.append(i)
                start = i + 1
            print(f"  str {probe!r}: {len(hits)} hits @ file {[hex(h) for h in hits[:8]]}")

if __name__ == "__main__":
    main()
