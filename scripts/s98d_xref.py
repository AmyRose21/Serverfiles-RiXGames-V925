#!/usr/bin/env python3
"""s98d: xref the cría-launcher 0x3527EC80 (who calls it), disasm the
loop body 0x351677B0, the entitiesmp 0x3533B670/0x3533B75F pair, and
the rix.exe 0x423AC9 function (+0x38AC -> item id)."""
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
RIX="/home/z/my-project/work/s98/rix.exe"; RB=0x400000

def dis(path,base,va,n,label,tail=0):
    d,b,secs = load(path)
    off = va2off(secs, va-base)
    code = d[off:off+n]
    print(f"\n===== {label} 0x{va:08X} =====")
    for ins in md.disasm(code, va):
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")
        if ins.mnemonic in ("ret",) and ins.address > va+n-tail-5: break

def xrefs(path,base,target,label):
    d,b,secs = load(path)
    print(f"\n===== xrefs to 0x{target:08X} in {label} =====")
    # E8/E9 rel32
    for name,va,vsz,ro,rsz in secs:
        if name not in (".text",): continue
        seg = d[ro:ro+rsz]
        for i in range(len(seg)-5):
            op = seg[i]
            if op in (0xE8,0xE9):
                rel = struct.unpack_from("<i", seg, i+1)[0]
                src = base+va+i
                dst = src+5+rel
                if dst == target:
                    print(f"  {op:02X} call/jmp at 0x{src:08X}")

xrefs(ENT,EB,0x3527EC80,"entitiesmp (launcher 0x3527EC80)")
xrefs(ENT,EB,0x351677B0,"entitiesmp (loopbody 0x351677B0)")
