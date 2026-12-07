#!/usr/bin/env python3
"""s98p: full disasm of ?GetCreatureStr (entitiesmp 0x35345FA0) + the
registry thunk 0x354752D0 + map @0x358F25D0: what happens on a MISS
(slot 8001 = an item id entered as a slot)?"""
import capstone, struct

def load(path):
    d = open(path,"rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe+6)[0]
    optsz = struct.unpack_from("<H", d, pe+20)[0]
    base = struct.unpack_from("<I", d, pe+0x34)[0]
    secs=[]; off = pe+24+optsz
    for i in range(nsec):
        s=d[off:off+40]; name=s[:8].rstrip(b"\0").decode()
        vsz,va,rsz,ro = struct.unpack_from("<IIII",s,8)
        secs.append((name,va,vsz,ro,rsz)); off+=40
    return d,base,secs

def va2off(secs,rva):
    for name,va,vsz,ro,rsz in secs:
        if va <= rva < va+max(vsz,rsz): return ro+(rva-va)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
ENT="/home/z/my-project/work/s98/entitiesmp.dll"; EB=0x35000000
d,b,secs = load(ENT)

def dis(va, n, label):
    off = va2off(secs, va-EB)
    print(f"===== {label} 0x{va:08X} =====")
    for ins in md.disasm(d[off:off+n], va):
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")

dis(0x35345FA0, 0x100, "GetCreatureStr")
dis(0x354752D0, 0x40, "registry thunk")
