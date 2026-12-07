#!/usr/bin/env python3
"""s98m: dump the FULL export names of the key addresses (the previous
truncation hid the name prefixes), and find the vtables containing
0x3527EC80 to identify the owning class."""
import struct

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

ENT="/home/z/my-project/work/s98/entitiesmp.dll"; EB=0x35000000
d,b,secs = load(ENT)

pe = struct.unpack_from("<I", d, 0x3C)[0]
exp_rva = struct.unpack_from("<I", d, pe+0x78)[0]
off = va2off(secs, exp_rva)
nfun, nnames = struct.unpack_from("<II", d, off+0x14)
aof = struct.unpack_from("<I", d, off+0x1C)[0]
aon = struct.unpack_from("<I", d, off+0x20)[0]
aoord = struct.unpack_from("<I", d, off+0x24)[0]
names_off = va2off(secs, aon); ords_off = va2off(secs, aoord); funcs_off = va2off(secs, aof)

targets = {0x3533BB20:"?", 0x3527EC80:"?", 0x3533B640:"?", 0x3533B6C0:"?",
           0x3533B720:"?", 0x3533B7C0:"?", 0x351677B0:"?", 0x3533B870:"?",
           0x3533CEB0:"?", 0x353A5670:"?", 0x351845B0:"?", 0x351677B0:"?"}
for i in range(nnames):
    no = struct.unpack_from("<I", d, names_off+4*i)[0]
    if no==0: continue
    o = va2off(secs, no)
    if o is None: continue
    nm = d[o:o+250].split(b"\0")[0].decode(errors="replace")
    ordn = struct.unpack_from("<H", d, ords_off+2*i)[0]
    fva = EB + struct.unpack_from("<I", d, funcs_off+4*ordn)[0]
    if fva in targets:
        print(f"0x{fva:08X}  {nm}")
