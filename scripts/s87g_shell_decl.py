#!/usr/bin/env python3
"""S87g — disassemble the engine shell-symbol declaration function around
0x36107A00-0x36107C60 to get the chat symbol names, and dump the strings."""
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
name_by_rva = {r: n for n, r in ((n, r) for r, n in exports.items())}

md = Cs(CS_ARCH_X86, CS_MODE_32)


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
    if end < 0:
        end = off + 40
    return data[off:end].decode("cp1252", errors="replace")


start_va = 0x36107980
off = rva2off(start_va - base)
code = data[off:off + 0x360]
for ins in md.disasm(code, start_va):
    t = ""
    if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
        r = int(ins.op_str, 16) - base
        if r in name_by_rva:
            t = f"   ; {name_by_rva[r]}"
    s = ""
    if ins.mnemonic == "push" and ins.op_str.startswith("0x"):
        try:
            v = int(ins.op_str, 16)
            st = rdstr(v)
            if st and all(31 < ord(c) < 127 for c in st[:24]) and len(st) > 2:
                s = f'   ; "{st}"'
        except ValueError:
            pass
    print(f"0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{t}{s}")
