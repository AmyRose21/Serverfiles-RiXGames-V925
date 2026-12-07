#!/usr/bin/env python3
"""s96p: the per-class Precache function = DLLClass+0x30 (4th func ptr).
Disassemble it for Alistar (0x35155ED0) and BullBase (0x3518A1A0):
it calls PrecacheModel/PrecacheSound/etc with the EXACT component IDs
the class needs -> the 2 missing BullBase components."""
import capstone, struct, bisect

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
d = open(ENT, "rb").read()
pe = struct.unpack_from("<I", d, 0x3C)[0]
base = struct.unpack_from("<I", d, pe + 0x34)[0]
nsec = struct.unpack_from("<H", d, pe + 6)[0]
optsz = struct.unpack_from("<H", d, pe + 20)[0]
secs = []
off = pe + 24 + optsz
for i in range(nsec):
    s = d[off:off+40]
    name = s[:8].rstrip(b"\0").decode()
    vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
    secs.append((name, base+va, vsz, ro, rsz))
    off += 40

def va2off(va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

def imports():
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    rva = struct.unpack_from("<I", d, pe + 0x80)[0]
    off = va2off(base + rva)
    out = {}
    while True:
        oft, tds, fwd, namerva, first = struct.unpack_from("<IIIII", d, off)
        if namerva == 0:
            break
        dll = d[va2off(base+namerva):].split(b"\0")[0].decode()
        thunk = oft or first
        i = 0
        while True:
            v = struct.unpack_from("<I", d, va2off(base+thunk + 4*i))[0]
            if v == 0:
                break
            if not (v & 0x80000000):
                ho = va2off(base+v)
                nm = d[ho+2:].split(b"\0")[0].decode(errors="replace") if ho else "?"
                out[base + first + 4*i] = nm
            i += 1
        off += 20
    return out

iat = imports()
prec_slots = {slot: nm for slot, nm in iat.items() if "Precache" in nm}
print("Precache IAT slots:")
for s, nm in sorted(prec_slots.items()):
    print(f"  0x{s:08X} {nm}")

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis_precache(fnva, label):
    print(f"\n=== {label}: class Precache fn @0x{fnva:08X} ===")
    off = va2off(fnva)
    code = d[off:off+0x100]
    n = 0
    for ins in md.disasm(code, fnva):
        line = f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}"
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("dword ptr ["):
            try:
                tgt = int(ins.op_str.split("[")[1].rstrip("]"), 16)
                if tgt in iat:
                    ann = "  ; " + iat[tgt]
            except ValueError:
                pass
        print(line + ann)
        n += 1
        if ins.mnemonic == "ret" and n > 3:
            break
        if n > 50:
            break

# wait: which DLLClass slot is Precache? check both +0x30 and others for Alistar
# Alistar DLLClass: +0x30=0x35155ED0 +0x34=0x35155BF0 +0x38=0x35155C00 +0x3C=0x35155C10
# BullBase:          +0x30=0x3518A1A0 +0x34=0x351887E0 +0x38=0x351887F0 +0x3C=0x35188800
for label, va in (("Alistar+0x30", 0x35155ED0), ("Alistar+0x34", 0x35155BF0),
                  ("BullBase+0x30", 0x3518A1A0), ("BullBase+0x34", 0x351887E0)):
    dis_precache(va, label)
