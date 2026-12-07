#!/usr/bin/env python3
"""s98e: find 0x3527EC80 as a dword (vtable entry / function table) in
entitiesmp .rdata/.data; disasm the spawner loop body 0x351677B0."""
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

needle = struct.pack("<I", 0x3527EC80)
i=0
print("=== dword 0x3527EC80 occurrences ===")
while True:
    j = d.find(needle, i)
    if j<0: break
    i=j+1
    # file offset -> RVA
    for name,va,vsz,ro,rsz in secs:
        if ro <= j < ro+rsz:
            rva = va + (j-ro)
            print(f"  file 0x{j:X} section {name} VA 0x{EB+rva:08X}")
            # dump neighbors (vtable context): 4 dwords before/after
            ctx = struct.unpack_from("<8I", d, j-16)
            print("    ctx:", " ".join(f"0x{x:08X}" for x in ctx))

# disasm loop body
off = va2off(secs, 0x351677B0-EB)
print("\n===== loop body 0x351677B0 =====")
for ins in md.disasm(d[off:off+0x1A0], 0x351677B0):
    print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")
