#!/usr/bin/env python3
"""s98l: find callers of the setter 0x3533BB20 (writes 0x356B0964) to
identify the object class + vtable; then dump vtable slot 0x334."""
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

def xrefs(target):
    out=[]
    for name,va,vsz,ro,rsz in secs:
        if name not in (".text",): continue
        seg = d[ro:ro+rsz]
        for i in range(len(seg)-5):
            if seg[i] in (0xE8,0xE9):
                rel = struct.unpack_from("<i", seg, i+1)[0]
                src = EB+va+i
                if src+5+rel == target: out.append((src, seg[i]))
    return out

print("callers of setter 0x3533BB20:", [hex(s) for s,_ in xrefs(0x3533BB20)])

# the engine IAT imports: maybe the setter is called via IAT from rix? check exports of entitiesmp for the setter name
# dump export names near it
pe = struct.unpack_from("<I", d, 0x3C)[0]
exp_rva = struct.unpack_from("<I", d, pe+0x78)[0]
nsec = struct.unpack_from("<H", d, pe+6)[0]
optsz = struct.unpack_from("<H", d, pe+20)[0]
off = va2off(secs, exp_rva)
nfun, nnames = struct.unpack_from("<II", d, off+0x14)
aof = struct.unpack_from("<I", d, off+0x1C)[0]
aon = struct.unpack_from("<I", d, off+0x20)[0]
aoord = struct.unpack_from("<I", d, off+0x24)[0]
names_off = va2off(secs, aon)
ords_off = va2off(secs, aoord)
funcs_off = va2off(secs, aof)
targets = {0x3533BB20, 0x3527EC80, 0x3533B640, 0x3533B6C0, 0x3533B720, 0x3533B7C0, 0x351677B0}
for i in range(nnames):
    no = struct.unpack_from("<I", d, names_off+4*i)[0]
    nm = d[no:no+200].split(b"\0")[0].decode(errors="replace") if no else "?"
    # name offsets are RVAs
    ordn = struct.unpack_from("<H", d, ords_off+2*i)[0]
    fva = EB + struct.unpack_from("<I", d, funcs_off+4*ordn)[0]
    if fva in targets:
        print(f"EXPORT 0x{fva:08X}  {nm}")
