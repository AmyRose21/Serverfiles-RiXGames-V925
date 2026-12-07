#!/usr/bin/env python3
"""s98t: census ALL broadcast sites of opcodes 0x306/0x307/0x308/0x309 in
entitiesmp.dll + rix.exe (push imm before SendToOtherClient* calls)."""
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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

for path,base,label in [("/home/z/my-project/work/s98/entitiesmp.dll",0x35000000,"entitiesmp"),
                        ("/home/z/my-project/work/s98/rix.exe",0x400000,"rix.exe")]:
    d,b,secs = load(path)
    print(f"\n########## {label} ##########")
    for name,va,vsz,ro,rsz in secs:
        if name != ".text": continue
        seg = d[ro:ro+rsz]
        for op in (0x306,0x307,0x308,0x309):
            # push imm8? No: 68 06 03 00 00
            pat = b"\x68" + struct.pack("<I", op)
            i=0
            while True:
                j = seg.find(pat, i)
                if j<0: break
                i=j+1
                va_site = base+va+j
                # context: next ~40 bytes
                insns = list(md.disasm(seg[j:j+48], va_site))
                line = "; ".join(f"{x.mnemonic} {x.op_str}" for x in insns[:6])
                print(f"  0x{va_site:08X} push 0x{op:X}  -> {line}")
