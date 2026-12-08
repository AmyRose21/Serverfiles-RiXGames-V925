#!/usr/bin/env python3
"""S100c — dump CDLLEntityClass records in the 1085 EntitiesMP: find the
BullBase component array + records and decode them."""
import struct, sys
sys.path.insert(0, "/home/z/my-project/scripts")
from s100b_bull1085 import PE

p = PE("/home/z/my-project/uploads-1085/game1085/Bin/entitiesmp.dll")
buf = p.buf
print("sections:")
for s in p.secs:
    print(f"  {s[0]:8s} VA=0x{s[1]:06x} VS=0x{s[2]:07x} raw=0x{s[3]:06x} rs=0x{s[4]:07x}")

CLASSES = {
    "CNpcAlistar_DLLClass":  0x74FC68,
    "CNpcBase_DLLClass":     0x751DB8,
    "CNpcBlackstar_DLLClass":0x755F70,
    "CNpcBullBase_DLLClass": 0x7542D0,
    "CNpcTaurusBase_DLLClass":0x761CB0,
}

def dump_class(name, rva):
    off = p.r2o(rva)
    if off is None:
        print(f"\n{name}: RVA 0x{rva:X} -> BSS/no raw"); return None
    raw = buf[off:off+0x40]
    d = struct.unpack_from("<16I", raw, 0)
    print(f"\n{name} @ RVA 0x{rva:X} VA 0x{p.imgbase+rva:X} (file 0x{off:X})")
    for i in range(10):
        print(f"   +0x{i*4:02X}: 0x{d[i]:08X}")
    return d

recs = {}
for name, rva in CLASSES.items():
    recs[name] = dump_class(name, rva)

def show_components(name, d):
    if d is None: return
    arr_rva, cnt = d[6], d[7]
    print(f"\n== {name}: comps array RVA 0x{arr_rva:X} count {cnt}")
    if arr_rva == 0:
        print("   (NULL array — same corruption as 925?)"); return
    aoff = p.r2o(arr_rva)
    if aoff is None:
        print("   (array in BSS — runtime-built)"); return
    for i in range(cnt):
        rec = buf[aoff+i*0x18:aoff+(i+1)*0x18]
        t, cid = struct.unpack_from("<II", rec, 0)
        # filename: CTFileName object — likely {char*} or inline; dump raw + try pointers
        fn_raw = rec[8:0x18]
        print(f"   comp[{i}]: type={t} id=0x{cid:X} rest={fn_raw.hex()}")
        # try interpreting rest as {char* name; ...}: SE1 CEntityComponent:
        # +0 type, +4 id, +8 CTFileName (CTString = {char*} 4B) + 4B pad?, +0x10 ptr union
        ptr = struct.unpack_from("<I", rec, 8)[0]
        if 0x35000000 <= ptr < 0x36000000:
            print(f"      filename ptr 0x{ptr:X} -> {p.rdstr(ptr - p.imgbase)!r}")
        ptr2 = struct.unpack_from("<I", rec, 12)[0]
        if 0x35000000 <= ptr2 < 0x36000000 and ptr2 != ptr:
            print(f"      +0xC ptr 0x{ptr2:X} -> {p.rdstr(ptr2 - p.imgbase)!r}")

for name, d in recs.items():
    show_components(name, d)
