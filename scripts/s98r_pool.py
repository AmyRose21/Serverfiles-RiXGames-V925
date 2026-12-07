#!/usr/bin/env python3
"""s98r: census all readers/writers of the session creature pool
(sess+0x294C count / +0x294D array[9]) in entitiesmp — find the cleanup
that removes creatures (the 'al rato se sale' bug). Also census
EDelete/EDestroy event exports."""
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

print("=== sites referencing 0x294C/0x294D (byte disp) in .text ===")
hits=[]
for name,va,vsz,ro,rsz in secs:
    if name != ".text": continue
    seg = d[ro:ro+rsz]
    for pat in (b"\x8a\x89\x4c\x29\x00\x00",   # mov cl,[ecx+0x294C]
                b"\x0f\xb6\x89\x4c\x29\x00\x00",
                b"\x80\xb9\x4c\x29\x00\x00",
                b"\x8a\x81\x4c\x29\x00\x00",
                b"\x88\x81\x4c\x29\x00\x00",
                b"\x0f\xb6\x81\x4c\x29\x00\x00"):
        i=0
        while True:
            j = seg.find(pat, i)
            if j<0: break
            i=j+1
            va_site = EB+va+j
            hits.append(va_site)

# more generic: find "29 4C 00 00" or "4D 29 00 00" disp32 tails near byte ops
for name,va,vsz,ro,rsz in secs:
    if name != ".text": continue
    seg = d[ro:ro+rsz]
    for pat in (b"\x4c\x29\x00\x00", b"\x4d\x29\x00\x00"):
        i=0
        while True:
            j = seg.find(pat, i)
            if j<0: break
            i=j+1
            va_site = EB+va+j
            if va_site not in hits: hits.append(va_site)

hits = sorted(set(hits))
for h in hits:
    off = va2off(secs, h-EB-12)
    if off is None: continue
    insns = list(md.disasm(d[off:off+36], h-12))
    line = " | ".join(f"{i.mnemonic} {i.op_str}" for i in insns if abs(i.address-h)<12)
    print(f"  0x{h:08X}: {line}")
