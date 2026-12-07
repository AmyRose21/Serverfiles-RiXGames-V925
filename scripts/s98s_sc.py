#!/usr/bin/env python3
"""s98s: full disasm of SummonCreature 0x35165C30 + the function at
~0x3515EB00 (pool users) to understand pool registration + cleanup."""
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

def dis(va, n, label):
    off = va2off(secs, va-EB)
    print(f"===== {label} 0x{va:08X} =====")
    for ins in md.disasm(d[off:off+n], va):
        ann=""
        if ins.mnemonic=="call" and ins.op_str.startswith("dword ptr ["):
            try:
                t=int(ins.op_str.split("[")[1].rstrip("]"),16)
                # entitiesmp IAT -> engine: read the import name
                pe = struct.unpack_from("<I", d, 0x3C)[0]
                rva = struct.unpack_from("<I", d, pe+0x80)[0]
                o = va2off(secs, rva)
                while True:
                    oft,tds,fwd,namerva,first = struct.unpack_from("<IIIII", d, o)
                    if namerva==0: break
                    thunk = oft or first; i=0
                    while True:
                        v = struct.unpack_from("<I", d, va2off(secs, thunk+4*i))[0]
                        if v==0: break
                        if not (v & 0x80000000):
                            ho = va2off(secs, v)
                            nm = d[ho+2:].split(b"\0")[0].decode(errors="replace") if ho else "?"
                            if EB+first+4*i == t: ann="  ; "+nm
                        i+=1
                    o += 20
            except Exception: pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}{ann}")

dis(0x35165C30, 0x130, "SummonCreature@CNpcBase (head)")
