#!/usr/bin/env python3
"""S95c - RE: name the callees of CreateEventCreature@CSessionState.

sub_360DA140 (this = _pNetwork+0x11E4 = &CNetworkLibrary::woWorld)
sub_36140870 (this = entity, args [_eeVoid dword], 0)
sub_3602EEF0 / sub_3602EE50 (CTString helpers?)
"""
import capstone, struct, pefile

ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"
pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
exps = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        exps[base + e.address] = e.name.decode()

def sym_of(va):
    cands = [x for x in exps.items() if x[0] <= va]
    if cands:
        sva, snm = max(cands)
        return snm if va == sva else f"{snm}+0x{va-sva:X}"
    return "?"

for target in (0x360DA140, 0x36140870, 0x3602EEF0, 0x3602EE50):
    print(f"\n=== 0x{target:08X} = {sym_of(target)} ===")

secs = {s.Name.rstrip(b'\0').decode(): s for s in pe.sections}
t = secs[".text"]
text = t.get_data(); tva = t.VirtualAddress
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis(va, maxlen=0x150, stoprets=1):
    off = va - base - tva
    code = text[off:off+maxlen]
    rets = 0
    out = []
    for ins in md.disasm(code, va):
        ann = ""
        if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
            try:
                tva2 = int(ins.op_str, 16)
                ann = f"   ; {sym_of(tva2)}"
            except ValueError:
                pass
        out.append(f"  0x{ins.address:08X}  {ins.mnemonic:<7} {ins.op_str}{ann}")
        if ins.mnemonic == "ret":
            rets += 1
            if rets >= stoprets:
                break
    return out

for target in (0x360DA140,):
    print("\n".join(dis(target, 0x180)))

print("\n--- sub_36140870 (entity method, first 0x60) ---")
print("\n".join(dis(0x36140870, 0x60)))

print("\n--- sub_3602EEF0 (first 0x40) ---")
print("\n".join(dis(0x3602EEF0, 0x40)))

print("\n--- sub_3602EE50 (first 0x40) ---")
print("\n".join(dis(0x3602EE50, 0x40)))

# also: the EXPORTED ?CreateEventCreature@CWorld for comparison
for va, nm in sorted(exps.items()):
    if "CreateEventCreature" in nm or "CreateNpc@CWorld" in nm or "CreateEntity@CWorld" in nm:
        print(f"\nEXPORT 0x{va:08X} {nm}")
