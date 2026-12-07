#!/usr/bin/env python3
"""s98c: disassemble the neighborhoods of the 0x1F40 sites to identify
the functions: entitiesmp 0x3527ECFC / 0x3533B670 / 0x3533B75F, rix.exe
0x423AC9 (+0x38AC reader) and 0x4AE681 (creature-dat stride)."""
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
md.detail = False

ENT="/home/z/my-project/work/s98/entitiesmp.dll"; EB=0x35000000
RIX="/home/z/my-project/work/s98/rix.exe"; RB=0x400000

def dis(path,base,va,before,after,label):
    d,b,secs = load(path)
    start = va - before
    off = va2off(secs, start-base)
    code = d[off:off+(before+after)]
    print(f"\n===== {label} around 0x{va:08X} =====")
    for ins in md.disasm(code, start):
        mark = " <<<" if ins.address==va else ""
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}{mark}")

# entitiesmp: the function containing 0x3527ECFC (before ButtonsActions 0x3527ED70)
dis(ENT,EB,0x3527ECFC,0x180,0x90,"entitiesmp pre-ButtonsActions (send side?)")
