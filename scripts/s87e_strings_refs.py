#!/usr/bin/env python3
"""S87e — strings + indirect callers of PrintChatMessage + CPrintF target."""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import struct

ENG = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENG, "rb").read()

exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")
name_by_rva = {r: n for n, r in ((n, r) for r, n in exports.items())}
rva_by_name = {n: r for r, n in exports.items()}


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def rdstr(va):
    off = rva2off(va - base)
    if off is None:
        return None
    end = data.find(b"\0", off)
    raw = data[off:end]
    try:
        return raw.decode("cp1252")
    except Exception:
        return raw.hex()


print("== string constants used by PrintChatMessage ==")
for va in (0x3627A3F8, 0x3628E643, 0x3628E646, 0x3628E647, 0x3628E655,
           0x3628E7D8, 0x3628E7DC):
    print(f"  0x{va:08X} = {rdstr(va)!r}")

# neighbors for context
print("\n== string table 0x3628E600..0x3628E700 ==")
off = rva2off(0x3628E600 - base)
chunk = data[off:off + 0x100]
cur = 0
while cur < len(chunk):
    end = chunk.find(b"\0", cur)
    if end < 0:
        break
    s = chunk[cur:end]
    if s:
        print(f"  0x{0x3628E600 + cur:08X} = {s.decode('cp1252', errors='replace')!r}")
    cur = end + 1

# ---- indirect references to PrintChatMessage (imm32 = 0x36122B50) --------
PCM_VA = 0x36122B50
print("\n== absolute references to PrintChatMessage (imm32) ==")
pat = struct.pack("<I", PCM_VA)
pos = 0
refs = []
while True:
    i = data.find(pat, pos)
    if i < 0:
        break
    refs.append(i)
    pos = i + 1
for off in refs:
    # which section?
    for s in pe.sections:
        if s.PointerToRawData <= off < s.PointerToRawData + s.SizeOfRawData:
            va = base + s.VirtualAddress + (off - s.PointerToRawData)
            print(f"  file 0x{off:X} -> VA 0x{va:08X} (section {s.Name.rstrip(b'0').decode(errors='replace')})")
            break

# ---- writers of the shell-cmd global 0x3633184C ---------------------------
print("\n== references to globals 0x36331844/48/4C (chat state) ==")
md = Cs(CS_ARCH_X86, CS_MODE_32)
for gv in (0x36331844, 0x36331848, 0x3633184C, 0x3633173C):
    patg = struct.pack("<I", gv)
    pos = 0
    while True:
        i = data.find(patg, pos)
        if i < 0:
            break
        pos = i + 1
        for s in pe.sections:
            if (s.Name.rstrip(b"\0") == b".text"
                    and s.PointerToRawData <= i < s.PointerToRawData + s.SizeOfRawData):
                va = base + s.VirtualAddress + (i - s.PointerToRawData)
                # disassemble a small window backwards to find the instruction
                lo = max(s.PointerToRawData, i - 12)
                code = data[lo:i + 8]
                va0 = base + s.VirtualAddress + (lo - s.PointerToRawData)
                for ins in md.disasm(code, va0):
                    if ins.address <= va < ins.address + ins.size and gv in [
                            int(x, 16) for x in ins.op_str.split() if x.startswith("0x")]:
                        print(f"  0x{va:08X}  {ins.mnemonic} {ins.op_str}")
                        break
                break

# ---- CPrintF quick look ----------------------------------------------------
rva = rva_by_name.get("?CPrintF@@YAXPBDZZ")
print(f"\n== CPrintF RVA=0x{rva:X} first ins ==")
off = rva2off(rva)
for ins in md.disasm(data[off:off + 120], base + rva):
    print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}")
    if ins.mnemonic == "ret":
        break
