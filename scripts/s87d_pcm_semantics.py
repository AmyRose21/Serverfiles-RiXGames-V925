#!/usr/bin/env python3
"""S87d — PrintChatMessage semantics:
  1. disassemble ?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z
     (engine.dll RVA 0x122B50) in full;
  2. scan EntitiesMP.dll (and other repo Bin DLLs) for imports of it;
  3. disassemble the call sites' context to learn the 'type' constants and
     how the CSessionState instance is obtained.
"""
import os
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
ENG = os.path.join(REPO, "engine.dll")
PCM = "?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z"

pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENG, "rb").read()

exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")
name_by_rva = {r: n for n, r in ((n, r) for r, n in exports.items())}
rva_by_name = {n: r for r, n in exports.items()}

md = Cs(CS_ARCH_X86, CS_MODE_32)


def rva2off(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def sym(va):
    r = va - base if va and va >= base else None
    return name_by_rva.get(r) if r is not None else None


# ---- 1. disassemble PrintChatMessage -------------------------------------
rva = rva_by_name[PCM]
off = rva2off(pe, rva)
print(f"### {PCM} RVA=0x{rva:X} VA=0x{base + rva:08X}\n")
code = data[off:off + 1400]
n = 0
pcm_ins_list = []
for ins in md.disasm(code, base + rva):
    tgt = ""
    if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
        t = int(ins.op_str, 16)
        s2 = sym(t)
        if s2:
            tgt = f"   ; {s2}"
    print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{tgt}")
    pcm_ins_list.append(ins)
    n += 1
    if ins.mnemonic == "ret" and n > 10:
        break
    if n > 220:
        break

# ---- 2. scan repo DLLs for imports of PrintChatMessage -------------------
print("\n\n=== importers of PrintChatMessage among repo DLLs ===")
cands = []
for fn in sorted(os.listdir(REPO)):
    if not fn.lower().endswith(".dll"):
        continue
    path = os.path.join(REPO, fn)
    try:
        p2 = pefile.PE(path, fast_load=True)
        p2.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
        for entry in p2.DIRECTORY_ENTRY_IMPORT:
            dll = entry.dll.decode(errors="replace").lower()
            if "engine" not in dll:
                continue
            for imp in entry.imports:
                if imp.name and imp.name.decode(errors="replace") == PCM:
                    cands.append((fn, dll, imp.address))
                    print(f"  {fn} <- {dll}  IAT VA 0x{imp.address:08X}")
    except Exception as e:
        pass

# ---- 3. context of call sites in those DLLs ------------------------------
for fn, dll, iat_va in cands:
    path = os.path.join(REPO, fn)
    p2 = pefile.PE(path)
    d2 = open(path, "rb").read()
    # locate .text
    tsec = next(s for s in p2.sections if s.Name.rstrip(b"\0") == b".text")
    tbase = tsec.VirtualAddress
    toff = tsec.PointerToRawData
    tsz = tsec.SizeOfRawData
    tdata = d2[toff:toff + tsz]
    ib = p2.OPTIONAL_HEADER.ImageBase
    # find E8 rel32 calls targeting PCM address (engine VA)
    tgt_va = base + rva
    hits = []
    for i in range(len(tdata) - 5):
        if tdata[i] == 0xE8:
            rel = int.from_bytes(tdata[i + 1:i + 5], "little", signed=True)
            if ib + tbase + i + 5 + rel == tgt_va:
                hits.append(tbase + i)
    print(f"\n=== {fn}: {len(hits)} direct call(s) to PrintChatMessage ===")
    for h in hits[:3]:
        o = rva2off(p2, h)
        start = o - 150
        c = d2[start:o + 90]
        va = ib + h - 150
        print(f"--- context around 0x{ib + h:08X} ---")
        m = 0
        for ins in md.disasm(c, va):
            mark = " <<<<" if ins.address == ib + h else ""
            print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{mark}")
            m += 1
            if m > 60:
                break
