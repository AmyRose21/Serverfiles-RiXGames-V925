#!/usr/bin/env python3
"""S88h — full CNet::HandleMessage disassembly with symbol annotation,
looking for the chat-datum branch (opcode 0x304/0x30E) and any call that
formats/displays a chat line on RX.
"""
import os
import re
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
md = Cs(CS_ARCH_X86, CS_MODE_32)

pe = pefile.PE(os.path.join(REPO, "engine.dll"))
EB = pe.OPTIONAL_HEADER.ImageBase
d = open(os.path.join(REPO, "engine.dll"), "rb").read()
exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def cstr(va, maxlen=70):
    off = rva2off(va - EB)
    if off is None:
        return None
    out = []
    while off < len(d) and len(out) < maxlen:
        c = d[off]
        if c == 0:
            break
        out.append(chr(c) if 32 <= c < 127 else f"\\x{c:02x}")
        off += 1
    s = "".join(out)
    return s if s and sum(ch.isalpha() for ch in s) >= 2 else None


START = 0x36117EDA
off = rva2off(START - EB)
size = 2000
count = 0
for ins in md.disasm(d[off:off + size], START):
    extra = ""
    if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
        t = int(ins.op_str, 16)
        if t in exports:
            extra = f"   ; ==> {exports[t]}"
        else:
            s2 = cstr(t)
            if s2:
                extra = f"   ; str? {s2!r}"
    m = re.search(r"0x([0-9a-f]{8})", ins.op_str)
    if not extra and m:
        v = int(m.group(1), 16)
        if v in exports:
            extra = f"   ; {exports[v]}"
        else:
            s2 = cstr(v)
            if s2:
                extra = f"   ; str {s2!r}"
    print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{extra}")
    count += 1
    if ins.mnemonic == "ret" and count > 400:
        break
