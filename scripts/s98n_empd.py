#!/usr/bin/env python3
"""s98n: in rix.exe find the IAT import of SE_SetEntitiesMPData and its
callers -> what object is passed -> its vtable -> slot 0x334 target."""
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
    off = va2off(secs, rva); out={}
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

# find IAT slot for SE_SetEntitiesMPData
slots = {va:nm for va,nm in iat.items() if "SE_SetEntitiesMPData" in nm or "SpawnNPC_n" in nm}
print("IAT slots:", {hex(k):v for k,v in slots.items()})

# find all callers (FF 15 xx) of those slots
for slot,name in slots.items():
    needle = b"\xFF\x15" + struct.pack("<I", slot)
    i=0
    print(f"\ncallers of {name} (IAT 0x{slot:08X}):")
    while True:
        j = d.find(needle, i)
        if j<0: break
        i=j+1
        # file off -> VA
        for sname,va,vsz,ro,rsz in secs:
            if ro <= j < ro+rsz:
                va_site = RB+va+(j-ro)
                print(f"  call at 0x{va_site:08X}")
                # disasm 30 bytes before
                off2 = va2off(secs, va_site-0x40)
                if off2 is None: continue
                for ins in md.disasm(d[off2:off2+0x50], va_site-0x40):
                    print(f"    0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")
