#!/usr/bin/env python3
"""s98x: locate the true function containing the 0x3525969D lifetime
check; disasm its head + the lifetime gate fully. Also census writers of
+0x7E0 (fld/fstp / mov [reg+0x7E0]) to find who sets the lifetime."""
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

# find true fn start: last 0xCC padding before 0x3525969D
target_off = va2off(secs, 0x35259600-EB)
# scan back from 0x3525969D
o = va2off(secs, 0x3525969D-EB)
j = o
while j > 0 and d[j-1] == 0xCC:
    j -= 1
fnstart = EB + (j - va2off(secs, 0x0)) if False else None
# compute VA: j is a file offset; convert back
# easier: disasm backwards by scanning forward from a known-good start
# use the section: .text VA 0x35001000 raw offset = rva
rva0 = 0x35259000-EB
# find padding-terminated fn start near 0x35259500..0x35259600
for probe in range(0x35259500, 0x352596A0):
    po = va2off(secs, probe-EB)
    if d[po-1] == 0xCC and d[po] == 0x55:  # push ebp after padding
        ins = list(md.disasm(d[po:po+6], probe))
        if ins and ins[0].mnemonic=="push" and ins[1].mnemonic=="mov":
            print(f"fn candidate start 0x{probe:08X}")
            fnstart = probe
            break

def dis(va, n, label):
    o = va2off(secs, va-EB)
    print(f"===== {label} 0x{va:08X} =====")
    for ins in md.disasm(d[o:o+n], va):
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")

if fnstart:
    dis(fnstart, 0xB0, "the lifetime-tick fn (head)")

# writers of [reg+0x7E0] float: D9 87 E0 07 00 00 (fstp dword [edi+0x7E0]) etc
print("\n=== writers of +0x7E0 (fstp/mov to [reg+0x7E0]) ===")
for name,va,vsz,ro,rsz in secs:
    if name != ".text": continue
    seg = d[ro:ro+rsz]
    for pat in (b"\xd9\x87\xe0\x07\x00\x00", b"\xd9\x86\xe0\x07\x00\x00",
                b"\xd9\x83\xe0\x07\x00\x00", b"\xd9\x82\xe0\x07\x00\x00",
                b"\x89\x87\xe0\x07\x00\x00", b"\x89\x86\xe0\x07\x00\x00",
                b"\x89\x83\xe0\x07\x00\x00", b"\x89\x82\xe0\x07\x00\x00",
                b"\x89\x81\xe0\x07\x00\x00", b"\xd9\x81\xe0\x07\x00\x00",
                b"\xd9\x9e\xe0\x07\x00\x00", b"\x89\x9e\xe0\x07\x00\x00"):
        i=0
        while True:
            j2 = seg.find(pat, i)
            if j2<0: break
            i=j2+1
            va_site = EB+va+j2
            off2 = va2off(secs, va_site-EB-10)
            insns = list(md.disasm(d[off2:off2+26], va_site-10))
            line = "; ".join(f"{x.mnemonic} {x.op_str}" for x in insns if x.address>=va_site-10)
            print(f"  0x{va_site:08X}: {line[:160]}")
