#!/usr/bin/env python3
"""S95i - census: readers of FieldInfo+0x135 / +0x136 / +0x137 (and
+0x131 for control) in entitiesmp.dll, engine.dll, rix.exe.

+0x131 GAMETYPE (control - known many readers)
+0x135 ??? (set 0 on room enter)
+0x136 ForbidCreature (set on room enter + ChangeRule)
+0x137 UsePotion

Method: find displacement bytes xx 01 00 00 (0x135/0x136/0x137) in
.text, disassemble a window, keep only instructions whose operand is
[reg + disp] with BYTE size (movzx/cmp/mov byte/test), then print the
containing function's nearest export for entitiesmp/engine (rix: nearest
known handler region).
"""
import capstone, struct, pefile, sys

FILES = {
    "entitiesmp": ("/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll", 0x35000000),
    "engine":     ("/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll",     0x36000000),
    "rix":        ("/home/z/my-project/Serverfiles-RiXGames-V925/rix.exe",        0x00400000),
}
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

for name, (path, expbase) in FILES.items():
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    exps = {}
    if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
        for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if e.name:
                exps[base + e.address] = e.name.decode(errors="replace")
    t = None
    for s in pe.sections:
        if s.Name.rstrip(b"\0") == b".text":
            t = s
    text = t.get_data(); tva = t.VirtualAddress

    def sym_of(va):
        cands = [x for x in exps.items() if x[0] <= va]
        if cands:
            sva, snm = max(cands)
            return snm if va == sva else f"{snm}+0x{va-sva:X}"
        return "sub_%08X" % va

    print(f"\n############ {name} ({path.split('/')[-1]}, base 0x{base:08X}) ############")
    for disp in (0x131, 0x135, 0x136, 0x137):
        needle = struct.pack("<I", disp)
        hits = []
        i = 0
        while True:
            i = text.find(needle, i)
            if i < 0:
                break
            va = base + tva + i
            # disasm window [va-12, va+12)
            win = text[max(0, i-12):i+12]
            winva = va - min(12, i)
            for ins in md.disasm(win, winva):
                if ins.address <= va and va + 4 <= ins.address + ins.size:
                    # byte-size memory access with displacement disp?
                    op = ins.op_str
                    if (f"0x{disp:x}" in op or f"0x{disp:X}" in op) and (
                            ins.mnemonic.startswith("cmp") or
                            ins.mnemonic.startswith("mov") or
                            ins.mnemonic.startswith("test") or
                            ins.mnemonic.startswith("set")):
                        # only [reg+disp] style (not absolute [0x...])
                        if op.startswith("byte ptr [") and "+ 0x" in op:
                            hits.append((va, ins.mnemonic, op, sym_of(va)))
                    break
            i += 1
        print(f"\n--- +0x{disp:X}: {len(hits)} byte-op hits ---")
        for va, mn, op, sym in hits[:40]:
            print(f"  0x{va:08X}  {mn} {op}    <{sym}>")
