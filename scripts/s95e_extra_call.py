#!/usr/bin/env python3
"""S95e - RE: identify entitiesmp 0x351683A0 (the extra thiscall on the
spawned creature at retail golem site 0x3513038E, right after
CreateEventCreature and BEFORE the 0x309 serialize) + the rix.exe call
sites 0x412A0C / 0x412D75 (convention double-check).
"""
import capstone, struct, pefile

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"

def load(path):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    exps = {}
    if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
        for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if e.name:
                exps[base + e.address] = e.name.decode(errors="replace")
    secs = {}
    for s in pe.sections:
        secs[s.Name.rstrip(b"\0").decode(errors="replace")] = s
    return pe, base, exps, secs

def sym_of(exps, va):
    cands = [x for x in exps.items() if x[0] <= va]
    if cands:
        sva, snm = max(cands)
        return snm if va == sva else f"{snm}+0x{va-sva:X}"
    return f"sub_{va:08X}"

pe, base, exps, secs = load(ENT)
print(f"entitiesmp exports: {len(exps)}")
print(f"0x351683A0 = {sym_of(exps, 0x351683A0)}")

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
t = secs[".text"]
text = t.get_data(); tva = t.VirtualAddress

def dis(va, fwd=0x70):
    off = va - base - tva
    out = []
    for ins in md.disasm(text[off:off+fwd], va):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                tv = int(ins.op_str, 16)
                ann = f"   ; {sym_of(exps, tv)}"
            except ValueError:
                pass
        out.append(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
        if ins.mnemonic == "ret":
            break
    return out

print("\n".join(dis(0x351683A0, 0x90)))

# rix.exe call sites
pe2, base2, exps2, secs2 = load(RIX)
t2 = secs2[".text"]
text2 = t2.get_data(); tva2 = t2.VirtualAddress
print("\n=== rix.exe around 0x412A0C (CreateEventCreature call site) ===")
off = 0x4129C0 - base2 - tva2
for ins in md.disasm(text2[off:off+0x120], 0x4129C0):
    ann = ""
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        try:
            tv = int(ins.op_str, 16)
            ann = f"   ; {sym_of(exps2, tv)}"
        except ValueError:
            pass
    mark = " <<<" if 0x412A80 <= ins.address <= 0x412A20 else ""
    print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}{mark}")
    if ins.address > 0x412A30:
        break
