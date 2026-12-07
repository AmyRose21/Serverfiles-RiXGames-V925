#!/usr/bin/env python3
"""s98u: (a) entitiesmp exports containing Delete/Destroy/Die/Remove/
EDelete; (b) byte writers of sess+0x294C/+0x294D (pool inc/dec/clear)."""
import struct, capstone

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

print("=== exports with Delete/Destroy/EDelete/Remove/Disappear/Recall ===")
for i in range(nnames):
    no = struct.unpack_from("<I", d, names_off+4*i)[0]
    if no==0: continue
    o = va2off(secs, no)
    if o is None: continue
    nm = d[o:o+250].split(b"\0")[0].decode(errors="replace")
    if any(k in nm for k in ("Delete","Destroy","Remove","Disappear","Recall","?Die@","Vanish")):
        ordn = struct.unpack_from("<H", d, ords_off+2*i)[0]
        fva = EB + struct.unpack_from("<I", d, funcs_off+4*ordn)[0]
        print(f"  0x{fva:08X}  {nm}")

# byte writers of +0x294C
print("\n=== byte writers/readers of sess+0x294C / +0x294D (88 / fe / 8a with disp) ===")
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for name,va,vsz,ro,rsz in secs:
    if name != ".text": continue
    seg = d[ro:ro+rsz]
    for pat in (b"\x88\x81\x4c\x29\x00\x00", b"\x88\x88\x4d\x29\x00\x00",
                b"\xfe\x81\x4c\x29\x00\x00", b"\xfe\x88\x4d\x29\x00\x00",
                b"\xc6\x81\x4c\x29\x00\x00", b"\xc6\x80\x4d\x29\x00\x00",
                b"\x88\x89\x4d\x29\x00\x00", b"\x88\x82\x4d\x29\x00\x00",
                b"\x88\x98\x4d\x29\x00\x00", b"\x88\xb0\x4d\x29\x00\x00",
                b"\x88\x90\x4d\x29\x00\x00", b"\x88\x87\x4d\x29\x00\x00",
                b"\x88\x86\x4d\x29\x00\x00"):
        i=0
        while True:
            j = seg.find(pat, i)
            if j<0: break
            i=j+1
            va_site = EB+va+j
            off2 = va2off(secs, va_site-EB-8)
            if off2 is None: continue
            insns = list(md.disasm(d[off2:off2+30], va_site-8))
            line = "; ".join(f"{x.mnemonic} {x.op_str}" for x in insns if x.address >= va_site-8)
            print(f"  0x{va_site:08X}: {line[:150]}")
