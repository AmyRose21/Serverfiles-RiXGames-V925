#!/usr/bin/env python3
"""S95b (v2) - RE: identify engine globals used by CreateEventCreature."""
import capstone, struct, pefile

ENG = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"
pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
exps = {}
if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            exps[base + e.address] = e.name.decode()
print(f"engine.dll base 0x{base:08X}, {len(exps)} exports")

text = None
for s in pe.sections:
    if s.Name.rstrip(b"\0") == b".text":
        text = s.get_data()
        tva = s.VirtualAddress
print(f".text rva 0x{tva:X} len 0x{len(text):X}")

for g in (0x363316a8, 0x36302a4c):
    near = sorted(((abs(va - g), va, nm) for va, nm in exps.items()))[:10]
    print(f"\n--- global 0x{g:08X} nearest exported symbols (code syms nearby):")
    for dist, va, nm in near:
        print(f"    0x{va:08X} (+{dist:#x}) {nm}")

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for g in (0x363316a8, 0x36302a4c):
    gbytes = struct.pack("<I", g)
    print(f"\n=== xrefs to 0x{g:08X} ===")
    hits = 0
    i = 0
    while True:
        i = text.find(gbytes, i)
        if i < 0:
            break
        va = base + tva + i
        # disassemble a window ending at i+4 to identify the instruction
        win = text[max(0, i-10):i+10]
        winva = base + tva + max(0, i-10)
        best = ""
        for ins in md.disasm(win, winva):
            if ins.address + ins.size > va + 4:
                break
            if ins.address <= va and va + 4 <= ins.address + ins.size:
                best = f"{ins.mnemonic} {ins.op_str}"
                break
        # nearest exported symbol
        sym = ""
        if exps:
            cands = [x for x in exps.items() if x[0] <= va]
            if cands:
                sva, snm = max(cands)
                sym = f"  <{snm}+0x{va-sva:X}>" if va != sva else f"  <{snm}>"
        print(f"  0x{va:08X}  {best or '(mid-insn?)'}{sym}")
        hits += 1
        i += 1
    print(f"  ({hits} refs)")
