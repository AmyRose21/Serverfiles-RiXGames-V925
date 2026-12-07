#!/usr/bin/env python3
"""s98v: xref the ENpcDisappear ctor 0x3515DCF0 — who fires the NPC
despawn event? Also disasm each caller's context."""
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

for tgt,label in [(0x3515DCF0,"ENpcDisappear ctor"),(0x3515DAE0,"ESpawnNpc ctor")]:
    print(f"=== xrefs to {label} 0x{tgt:08X} ===")
    for src in xrefs(tgt):
        off = va2off(secs, src-EB-0x40)
        insns = list(md.disasm(d[off:off+0x80], src-0x40))
        print(f"\n  caller 0x{src:08X}:")
        for x in insns:
            if x.address > src+0x28: break
            mark = " <<<" if x.address==src else ""
            print(f"    0x{x.address:08X}  {x.mnemonic:9s} {x.op_str}{mark}")
