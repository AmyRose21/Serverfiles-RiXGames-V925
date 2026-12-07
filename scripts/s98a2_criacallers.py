#!/usr/bin/env python3
"""s98a2: xref ALL callers of SummonCreature 0x35165C30, SummonMapCreature
0x3515EDE0, SpawnNPC_n-vt slot (the vtable at 0x3550D258), and the loop
body 0x351677B0 — who launches crias, and what CellInfo they build."""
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
        if name != ".text": continue
        seg = d[ro:ro+rsz]
        for i in range(len(seg)-5):
            if seg[i] in (0xE8,0xE9):
                rel = struct.unpack_from("<i", seg, i+1)[0]
                src = EB+va+i
                if src+5+rel == target: out.append(src)
    return out

# also virtual calls: the vtable slot of SpawnNPC_n = 0x3550D258. find the
# vtable base: scan .rdata backwards from 0x3550D258 for the table start
# (previous entries are code pointers). Just report call sites of
# "call [reg+disp]" is hard; instead find who REFERENCES 0x3550D2xx region
# — skip. Focus: direct callers.

for tgt,label in [(0x35165C30,"SummonCreature"),(0x3515EDE0,"SummonMapCreature"),
                  (0x351677B0,"SpawnNPC_n loop body")]:
    print(f"=== callers of {label} 0x{tgt:08X}: {[hex(x) for x in xrefs(tgt)]}")

# disasm the Puppeteer attack step around 0x3520C2F0
off = va2off(secs, 0x3520C2F0-EB)
print("\n===== Puppeteer attack step region 0x3520C2F0 =====")
for ins in md.disasm(d[off:off+0x100], 0x3520C2F0):
    print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")
