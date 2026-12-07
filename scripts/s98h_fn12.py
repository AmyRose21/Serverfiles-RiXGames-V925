#!/usr/bin/env python3
"""s98h: full disasm of rix.exe fn1 0x4127D0 / fn2 0x412B10 (the vt[166]/
[167] summon RX handlers) with IAT annotation, to see the message layout
(item id base 0x1F40) and the post-create steps."""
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

def imports(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    rva = struct.unpack_from("<I", d, pe+0x80)[0]
    off = va2off(secs, rva)
    out={}
    while True:
        oft,tds,fwd,namerva,first = struct.unpack_from("<IIIII", d, off)
        if namerva==0: break
        dll = d[va2off(secs,namerva):].split(b"\0")[0].decode()
        thunk = oft or first; i=0
        while True:
            v = struct.unpack_from("<I", d, va2off(secs, thunk+4*i))[0]
            if v==0: break
            if not (v & 0x80000000):
                ho = va2off(secs, v)
                nm = d[ho+2:].split(b"\0")[0].decode(errors="replace") if ho else "?"
                out[base+first+4*i] = f"{dll}!{nm}"
            i+=1
        off += 20
    return out

RIX="/home/z/my-project/work/s98/rix.exe"; RB=0x400000
d,b,secs = load(RIX)
iat = imports(d, RB, secs)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis(fnva, maxlen, label):
    off = va2off(secs, fnva-RB)
    print(f"\n===== {label} 0x{fnva:08X} =====")
    for ins in md.disasm(d[off:off+maxlen], fnva):
        ann = ""
        if ins.mnemonic=="call" and ins.op_str.startswith("dword ptr ["):
            try:
                t=int(ins.op_str.split("[")[1].rstrip("]"),16)
                if t in iat: ann="  ; "+iat[t]
            except ValueError: pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}{ann}")
        if ins.mnemonic=="ret" and ins.address > fnva+maxlen-8: break

dis(0x4127D0, 0x340, "fn1 (vt[166])")
dis(0x412B10, 0x340, "fn2 (vt[167])")
