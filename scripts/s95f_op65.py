#!/usr/bin/env python3
"""S95f - RE: the op-65 room-record handler in rix.exe (GAMETYPE copy site
0x42C3EF) -> map WHICH record bytes land in WHICH FieldInfo offsets.
Question A: does record[261] (creature limit) / [262] (forbid) reach
FieldInfo at runtime? Which offset?
Question B: record[260] = Kind (basic/super/...) -> where stored?
"""
import capstone, struct, pefile

RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"
pe = pefile.PE(RIX)
base = pe.OPTIONAL_HEADER.ImageBase
exps = {}
if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            exps[base + e.address] = e.name.decode(errors="replace")
secs = {}
for s in pe.sections:
    secs[s.Name.rstrip(b"\0").decode(errors="replace")] = s
t = secs[".text"]
text = t.get_data(); tva = t.VirtualAddress

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def dis(va, back, fwd):
    start = va - back
    off = start - base - tva
    out = []
    for ins in md.disasm(text[off:off+back+fwd], start):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                tv = int(ins.op_str, 16)
                cands = [x for x in exps.items() if x[0] <= tv]
                ann = f"  ; {max(cands)[1]}" if cands else f"  ; sub_{tv:08X}"
            except ValueError:
                pass
        out.append(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
    return out

# the known copy site: 0x42C3EF copies record[253] -> FieldInfo+0x131
print("=== rix.exe 0x42C380..0x42C4A0 (op-65 room record -> FieldInfo copy family) ===")
print("\n".join(dis(0x42C3EF, 0x80, 0x120)))
