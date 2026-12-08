#!/usr/bin/env python3
"""
S100 — Map the Bull-family DLLClass records in EntitiesMP.dll v925 (v48 lineage)
and the Engine.dll component walker. Produces the exact binary layout needed
to design the 1085 transplant (v52).
"""
import struct, sys

ENT = "/home/z/my-project/repo-rix925/entitiesmp.dll"      # v48 = v51 base
ENG = "/home/z/my-project/repo-rix925/engine.dll"

data = open(ENT, "rb").read()
print(f"EntitiesMP.dll v925: {len(data):,} bytes")

# ---- PE sections ----
def sections(buf):
    pe = struct.unpack_from("<I", buf, 0x3C)[0]
    n = struct.unpack_from("<H", buf, pe + 6)[0]
    optsz = struct.unpack_from("<H", buf, pe + 20)[0]
    base = pe + 24 + optsz
    out = []
    for i in range(n):
        off = base + i * 40
        name = buf[off:off+8].rstrip(b"\0").decode("latin1")
        vsz, va, rsz, raw = struct.unpack_from("<IIII", buf, off + 8)
        out.append((name, va, vsz, raw, rsz))
    return out

secs = sections(data)
for s in secs:
    print(f"  {s[0]:8s} VA=0x{s[1]:06x} VS=0x{s[2]:06x} raw=0x{s[3]:06x} rs=0x{s[4]:06x}")

def rva2off(rva):
    for name, va, vsz, raw, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            if rva - va >= rsz:      # BSS beyond raw
                return None
            return raw + (rva - va)
    return None

IMAGEBASE = 0x35000000

# ---- Bull-family class records (from S97/S98 memory) ----
CLASSES = {
    "CNpcBullBase_DLLClass":  0x35635AC0,   # THE BROKEN ONE (count=2, array=NULL)
    "CNpcAlistar_DLLClass":   0x356337F8,   # child: 1 comp node (model)
    "CNpcBlackstar_DLLClass": 0x356352E0,   # child
    "CNpcBull1..4 zone":      0x35635720,   # Bull1-4 range
    "CNpcTaurusBase_DLLClass(=proof count0)": 0x3563F7F8,
    "CNpcBase_DLLClass":      0x35634A68,
}

print("\n== CDLLEntityClass dump (Rakion layout: comps array @+0x18, count @+0x1C) ==")
for name, va in CLASSES.items():
    rva = va - IMAGEBASE
    off = rva2off(rva)
    if off is None:
        print(f"{name}: VA 0x{va:08X} -> BSS (no raw bytes)")
        continue
    raw = data[off:off+0x40]
    dwords = struct.unpack_from("<16I", raw, 0)
    print(f"\n{name} @ VA 0x{va:08X} (rva 0x{rva:06X}, file 0x{off:06X})")
    for i in range(8):
        print(f"   +0x{i*4:02X}: 0x{dwords[i]:08X}")
    if name == "CNpcBullBase_DLLClass":
        arr, cnt = dwords[6], dwords[7]
        print(f"   >> comps array ptr = 0x{arr:08X}  count = {cnt}   <-- BROKEN (NULL, 2)")
    if name == "CNpcAlistar_DLLClass":
        arr, cnt = dwords[6], dwords[7]
        print(f"   >> comps array ptr = 0x{arr:08X}  count = {cnt}")
        if arr:
            aoff = rva2off(arr - IMAGEBASE)
            if aoff is None:
                print("   >> array in BSS (runtime-built)")
            else:
                print(f"   >> array at file 0x{aoff:06X}:")
                for i in range(cnt):
                    c = data[aoff+i*0x18:aoff+(i+1)*0x18]
                    t, cid = struct.unpack_from("<II", c, 0)
                    rest = c[8:].hex()
                    print(f"      comp[{i}]: type={t} id=0x{cid:X} rest={rest}")

print("\n== engine.dll: ComponentForTypeAndID walker @ 0x36145950 (WER Engine+0x145970) ==")
eng = open(ENG, "rb").read()
esecs = sections(eng)
def engoff(rva):
    for name, va, vsz, raw, rsz in esecs:
        if va <= rva < va + max(vsz, rsz):
            if rva - va >= rsz: return None
            return raw + (rva - va)
    return None
off = engoff(0x145950)
print(f"walker RVA 0x145950 file 0x{off:06X}")
print("bytes:", eng[off:off+0x90].hex())
