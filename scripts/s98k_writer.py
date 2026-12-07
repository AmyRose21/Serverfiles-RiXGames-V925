#!/usr/bin/env python3
"""s98k: disasm the function containing the 0x356B0964 writer (0x3533BB26)
to identify the class + its vtable, then dump vtable slot 0x334."""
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

# find function start backwards from 0x3533BB26 (prologue 55 8B EC or 8B FF...)
off = va2off(secs, 0x3533BA40-EB)
print("===== entitiesmp 0x3533BA40 .. 0x3533BB80 =====")
for ins in md.disasm(d[off:off+0x140], 0x3533BA40):
    print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")
