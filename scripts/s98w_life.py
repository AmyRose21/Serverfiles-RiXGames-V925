#!/usr/bin/env python3
"""s98w: (a) find the function containing the lifetime check 0x3525969D;
(b) census writers/readers of npc+0x7E0 (lifetime) and +0x39B4 (spawn
time); (c) disasm Set_Gold_Master_Golem_Level + SetEventItem exports."""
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

# find function start of 0x3525969D: scan back for 55 8B EC after int3 padding
off = va2off(secs, 0x3525969D-EB)
back = d[:off]
i = off
while True:
    i -= 1
    if back[i-1:i+2] == b"\x55\x8b\xec" or back[i-1:i+4] == b"\xcc\xcc\xcc\xcc":
        break
fnstart = EB + 0x35259000  # fallback
# simpler: search backwards for "CC CC" then next byte is fn start
j = off
while d[j-1] == 0xCC: j -= 1
fnstart_va = 0x3525969D - (off - j)
print(f"function containing 0x3525969D starts at 0x{fnstart_va:08X}")

def dis(va, n, label):
    o = va2off(secs, va-EB)
    print(f"===== {label} 0x{va:08X} =====")
    for ins in md.disasm(d[o:o+n], va):
        print(f"  0x{ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")

dis(fnstart_va, 0x60, "fn head (lifetime tick?)")

# Set_Gold_Master_Golem_Level + SetEventItem exports
pe = struct.unpack_from("<I", d, 0x3C)[0]
exp_rva = struct.unpack_from("<I", d, pe+0x78)[0]
o = va2off(secs, exp_rva)
nfun, nnames = struct.unpack_from("<II", d, o+0x14)
aof = struct.unpack_from("<I", d, o+0x1C)[0]
aon = struct.unpack_from("<I", d, o+0x20)[0]
aoord = struct.unpack_from("<I", d, o+0x24)[0]
names_off = va2off(secs, aon); ords_off = va2off(secs, aoord); funcs_off = va2off(secs, aof)
want = {}
for i in range(nnames):
    no = struct.unpack_from("<I", d, names_off+4*i)[0]
    if no==0: continue
    oo = va2off(secs, no)
    if oo is None: continue
    nm = d[oo:oo+250].split(b"\0")[0].decode(errors="replace")
    if "Set_Gold_Master_Golem_Level" in nm or "SetEventItem" in nm or "SetLifeTime" in nm or "LifeTime" in nm.replace("??0","") or "SetSummoner" in nm:
        ordn = struct.unpack_from("<H", d, ords_off+2*i)[0]
        fva = EB + struct.unpack_from("<I", d, funcs_off+4*ordn)[0]
        want[fva] = nm
        print(f"EXPORT 0x{fva:08X}  {nm}")

for fva,nm in want.items():
    dis(fva, 0x60, nm)
