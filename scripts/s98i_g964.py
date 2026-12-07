#!/usr/bin/env python3
"""s98i: census readers/writers of entitiesmp global 0x356B0964 (the
object whose vt[0x334] gets the 5-byte cria message from the launcher
0x3527EC80). Identify the object class + the vt[0x334] target."""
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

# find all absolute references to 0x356B0964 in .text
needle = struct.pack("<I", 0x356B0964)
print("=== xrefs to global 0x356B0964 ===")
for name,va,vsz,ro,rsz in secs:
    if name != ".text": continue
    seg = d[ro:ro+rsz]
    i=0
    while True:
        j = seg.find(needle, i)
        if j<0: break
        i=j+1
        va_site = EB+va+j
        # disasm around
        off = va2off(secs, va_site-EB-16)
        for ins in md.disasm(d[off:off+40], va_site-16):
            if ins.address <= va_site < ins.address+ins.size:
                print(f"  0x{va_site:08X} in: 0x{ins.address:08X} {ins.mnemonic} {ins.op_str}")
                break
