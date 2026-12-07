#!/usr/bin/env python3
"""S88b — RX path: who calls PrintChatMessage inside engine.dll,
and what are the refs at 0x36274E40 / 0x36277A41?
Also dump the shell-symbol declaration block around 0x36107xxx.
"""
import os
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
ENG = os.path.join(REPO, "engine.dll")
BASE = 0x36000000
PCM_VA = 0x36122B50

pe = pefile.PE(ENG)
data = open(ENG, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

for s in pe.sections:
    print(f"  {s.Name.decode(errors='replace').rstrip(chr(0)):8s} VA 0x{BASE + s.VirtualAddress:08X} "
          f"VS 0x{s.Misc_VirtualSize:06X} RS 0x{s.SizeOfRawData:06X}")


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def cstr(va, maxlen=100):
    off = rva2off(va - BASE)
    if off is None:
        return "<out>"
    out = []
    while off < len(data) and len(out) < maxlen:
        c = data[off]
        if c == 0:
            break
        out.append(chr(c) if 32 <= c < 127 else f"\\x{c:02x}")
        off += 1
    return "".join(out)


exports_by_rva = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports_by_rva[exp.address] = exp.name.decode(errors="replace")


def sym(va):
    return exports_by_rva.get(va - BASE)


def disasm(va, size, label=""):
    print(f"\n--- {label} @ 0x{va:08X} ---")
    off = rva2off(va - BASE)
    if off is None:
        print("  <no section>")
        return
    for ins in md.disasm(data[off:off + size], va):
        extra = ""
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            s2 = sym(t)
            if s2:
                extra = f"   ; {s2}"
        if "0x362" in ins.op_str or "0x363" in ins.op_str:
            for tok in ins.op_str.replace(",", " ").split():
                if tok.startswith("0x36"):
                    try:
                        sv = cstr(int(tok, 16))
                        if sv and not sv.startswith("<") and any(ch.isalpha() for ch in sv):
                            extra += f"   ; str {sv!r}"
                    except ValueError:
                        pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{extra}")


text = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
tdata = data[text.PointerToRawData:text.PointerToRawData + text.SizeOfRawData]
tstart_va = BASE + text.VirtualAddress

# find E8 rel32 calls to PCM
print("\n=== internal callers of PrintChatMessage (E8 rel32) ===")
callers = []
i = 0
while True:
    i = tdata.find(b"\xe8", i)
    if i < 0:
        break
    va = tstart_va + i
    if i + 5 <= len(tdata):
        rel = int.from_bytes(tdata[i + 1:i + 5], "little", signed=True)
        if va + 5 + rel == PCM_VA:
            callers.append(va)
    i += 1
for c in callers:
    print(f"  call at 0x{c:08X}")

# disassemble generous context around each caller (function window)
for c in callers:
    disasm(c - 260, 340, f"context of call at 0x{c:08X}")

# the mystery refs
print("\n\n=== section of 0x36274E40 / 0x36277A41 ===")
for va in (0x36274E40, 0x36277A41):
    rva = va - BASE
    sec = None
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            sec = s.Name.decode(errors="replace").rstrip(chr(0))
    print(f"  0x{va:08X} in section {sec}")

disasm(0x36274E00, 120, "ref zone A")
disasm(0x36277A00, 120, "ref zone B")

# shell declaration block - find declaration strings pushed near DeclareSymbol calls
print("\n=== shell declarations around 0x36107900-0x36107C00 ===")
off = rva2off(0x36107900 - BASE)
for ins in md.disasm(data[off:off + 0x320], 0x36107900):
    line = f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}"
    if ins.mnemonic == "push" and ins.op_str.startswith("0x362"):
        sv = cstr(int(ins.op_str, 16))
        if sv and not sv.startswith("<"):
            line += f"   ; {sv!r}"
    print(line)
