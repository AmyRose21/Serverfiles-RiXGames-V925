#!/usr/bin/env python3
"""S87b — deep RE: resolve the SendChatDataInGame branch functions, the
globals it touches, and find who displays received chat (PrintChatMessage
xrefs + receive handler)."""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ENG = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENG, "rb").read()

exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")
rva_by_name = {n: r for r, n in exports.items()}
name_by_rva = {r: n for n, r in rva_by_name.items()}


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def va2rva(va):
    return va - base if va and va >= base else None


def sym(va):
    r = va2rva(va)
    if r is None:
        return None
    if r in name_by_rva:
        return name_by_rva[r]
    # data symbol? exact rva of exported data
    return None


# interesting targets from s87 pass 1
TARGETS = {
    0x3630FEC0: "global A (ecx before +0x28 test)",
    0x363091E0: "stack cookie global",
    0x361D8560: "fn B (this=global A, 0x30E, &msg)",
    0x361D8670: "fn C (this=global A, slot)",
    0x3628D784: "ushort ref passed to SendData_Unreliable",
    0x36117680: "CNet::SendData_Unreliable",
}

print("== resolve interesting addresses ==")
for va, desc in TARGETS.items():
    n = sym(va)
    # also try: exported DATA at that exact rva
    print(f"  0x{va:08X} {desc:42s} -> {n or '(not exported)'}")

# what data symbols do we have near 0x3630FEC0?
print("\n== exported data in 0x36300000-0x36320000 ==")
for r, n in sorted(exports.items()):
    if 0x30FEC0 - 0x2000 <= r <= 0x30FEC0 + 0x2000 and any(
            n.startswith(p) for p in ("?_p", "?g_", "_p", "??_")):
        print(f"  0x{base + r:08X}  {n}")

print("\n== all exports with RVA in [0x1D8000..0x1D9000) (fn B/C neighborhood) ==")
for r, n in sorted(exports.items()):
    if 0x1D8400 <= r < 0x1D8800:
        print(f"  0x{base + r:08X}  {n}")

# ---- disassemble fn B and fn C -------------------------------------------
md = Cs(CS_ARCH_X86, CS_MODE_32)


def disasm_at(va, label, max_insn=90):
    rva = va2rva(va)
    off = rva2off(rva)
    print(f"\n### {label} @ 0x{va:08X}")
    code = data[off:off + 700]
    n = 0
    for ins in md.disasm(code, va):
        tgt = ""
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            s2 = sym(t)
            if s2:
                tgt = f"   ; {s2}"
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{tgt}")
        n += 1
        if n >= max_insn:
            break


disasm_at(0x361D8560, "fn B (globalA::?(0x30E, &msg))")
disasm_at(0x361D8670, "fn C (globalA::?(slot))")

# ---- dump the ushort at 0x3628D784 ---------------------------------------
off = rva2off(0x3628D784 - base)
print(f"\nushort @0x3628D784 = 0x{int.from_bytes(data[off:off+2], 'little'):04X}")
# and a peek at surrounding bytes (maybe a string)
print("bytes around:", data[off - 16:off + 16].hex())
