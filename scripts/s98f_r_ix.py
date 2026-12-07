#!/usr/bin/env python3
"""s98f: disassemble rix.exe 0x423AC9 function (0x1F40 + npc[+0x38AC])
and the 0x4AE681 site (creatures.dat lookup, stride 0x3710, level*0x84)."""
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

def dis(va, back, fwd, label):
    off = va2off(secs, va-back-RB)
    print(f"\n===== {label} (window @0x{va:08X}) =====")
    for ins in md.disasm(d[off:off+back+fwd], va-back):
        mark = " <<<" if ins.address==va else ""
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}{mark}")

dis(0x423AC9, 0x100, 0x80, "rix 0x423AC9 (npc slot -> item id)")
dis(0x4AE681, 0x120, 0xA0, "rix 0x4AE681 (creatures.dat stride)")
