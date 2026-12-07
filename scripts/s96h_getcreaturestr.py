#!/usr/bin/env python3
"""s96h: GetCreatureStr (entitiesmp 0x35345FA0) - WHERE does the class
name come from for slot 142 (Alistar)? Disassemble the function + the
registry thunk 0x354752D0 + the static map @0x358F25D0."""
import capstone, struct, bisect

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

def load(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 0x34)[0]
    secs = []
    off = pe + 24 + optsz
    for i in range(nsec):
        s = d[off:off+40]
        name = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((name, va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def va2off(secs, rva):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

d, base, secs = load(ENT)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis(va, fwd=0x180, label=""):
    print(f"\n=== {label} 0x{va:08X} ===")
    off = va2off(secs, va - base)
    if off is None:
        print("NOT MAPPED"); return
    code = d[off:off+fwd]
    n = 0
    for ins in md.disasm(code, va):
        print(f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}")
        n += 1
        if ins.mnemonic == "ret" and n > 4:
            break
        if n > 120:
            print("...(truncated)")
            break

dis(0x35345FA0, 0x180, "GetCreatureStr (cdecl sret)")
dis(0x354752D0, 0x80, "registry thunk")

# dump the static map head @0x358F25D0 (.data?)
off = va2off(secs, 0x358F25D0 - base)
print(f"\n=== static @0x358F25D0 (file 0x{off:X}) first 0x40 bytes ===")
raw = d[off:off+0x40]
for k in range(0, 0x40, 16):
    print(f"+0x{k:02X}: " + " ".join(f"{b:02X}" for b in raw[k:k+16]))
