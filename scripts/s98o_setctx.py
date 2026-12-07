#!/usr/bin/env python3
"""s98o: disasm rix.exe around 0x593066 / 0x594F8C (SE_SetEntitiesMPData
callers) to see what object is passed = the EntitiesMPData class."""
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
RIX="/home/z/my-project/work/s98/rix.exe"; RB=0x400000
d,b,secs = load(RIX)

for site in (0x593066, 0x594F8C):
    off = va2off(secs, site-0x60)
    if off is None: print("unmapped"); continue
    print(f"\n===== around 0x{site:08X} =====")
    for ins in md.disasm(d[off:off+0x90], site-0x60):
        mark = " <<<" if ins.address==site else ""
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}{mark}")
