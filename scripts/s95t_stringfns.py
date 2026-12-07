#!/usr/bin/env python3
"""S95t - full bodies of StringFree (0x3602EE50), StringDuplicate
(0x3602EEF0 tail), CTString dtor, and GetCreatureStr (entitiesmp
0x35345FA0) - to design the correct ownership flow:
  GetCreatureStr(cls) -> CreateEventCreature(session, pl, cls[0])
  [engine frees cls]  -> we must NOT dtor after a handed-off call.
"""
import capstone, pefile

ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"
ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

def body(path, va, fwd, label):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    exps = {}
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            exps[base + e.address] = e.name.decode(errors="replace")
    t = None
    for s in pe.sections:
        if s.Name.rstrip(b"\0") == b".text":
            t = s
    text = t.get_data(); tva = t.VirtualAddress
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    print(f"\n=== {label} @0x{va:08X} ===")
    off = va - base - tva
    for ins in md.disasm(text[off:off+fwd], va):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                tv = int(ins.op_str, 16)
                cands = [x for x in exps.items() if x[0] <= tv]
                ann = f"  ; {max(cands)[1]}" if cands else f""
            except ValueError:
                pass
        if ins.mnemonic == "call" and ins.op_str.startswith("dword ptr ["):
            ann = "  ; IAT"
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
        if ins.mnemonic == "ret":
            break

# StringFree full
body(ENG, 0x3602EE50, 0x60, "StringFree (engine)")
# CTString dtor: find by name
pe = pefile.PE(ENG)
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name and b"??1CTString" in e.name:
        body(ENG, pe.OPTIONAL_HEADER.ImageBase + e.address, 0x50, e.name.decode())
# GetCreatureStr (entitiesmp)
body(ENT, 0x35345FA0, 0xC0, "GetCreatureStr (entitiesmp)")
