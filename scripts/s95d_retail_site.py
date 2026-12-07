#!/usr/bin/env python3
"""S95d - RE: the RETAIL CreateEventCreature@CSessionState call site
(entitiesmp 0x3513032D..0x351303C5, the master-golem spawn).

Goal: see EXACTLY what the 3rd argument is (CTString by value as char*,
or a pointer to a CTString object) -> the convention our typedef must
match. Also the rix.exe sites 0x412A0C / 0x412D75.
"""
import capstone, struct, pefile

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
RIX = "/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe"

def dis_at(path, va, back=0x40, fwd=0xA0):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    for s in pe.sections:
        if s.VirtualAddress <= (va - base) < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            data = s.get_data()
            sva = s.VirtualAddress
            break
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    start = va - back
    off = start - base - sva
    code = data[off:off+back+fwd]
    out = []
    for ins in md.disasm(code, start):
        ann = ""
        if ins.mnemonic == "call":
            try:
                t = int(ins.op_str, 16)
                ann = "  ; call 0x%08X" % t
            except ValueError:
                pass
        out.append(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
    return out

print("=== entitiesmp 0x35130300..0x35130420 (master golem retail spawn) ===")
print("\n".join(dis_at(ENT, 0x35130360, back=0x60, fwd=0xB0)))
