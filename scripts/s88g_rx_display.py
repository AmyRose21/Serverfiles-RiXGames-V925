#!/usr/bin/env python3
"""S88g — RX chat path in engine.dll:
  1. who references the chat CPrintF format '%s: ^o^cFFFFFF%s^r\\n' (0x3628E7DC)?
  2. disassemble CNet::HandleMessage (0x36117CD0) - the datagram RX entry.
  3. in gamemp.dll, who references 'ETRSsay: ' / 'ETRSno messages' and
     CON_GetLastLine - the ChatWindow renderer.
"""
import os
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
md = Cs(CS_ARCH_X86, CS_MODE_32)


def load(modname):
    p = pefile.PE(os.path.join(REPO, modname))
    d = open(os.path.join(REPO, modname), "rb").read()
    return p, d


def rva2off(p, rva):
    for s in p.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def cstr(p, d, va, maxlen=90):
    off = rva2off(p, va - p.OPTIONAL_HEADER.ImageBase)
    if off is None:
        return None
    out = []
    while off < len(d) and len(out) < maxlen:
        c = d[off]
        if c == 0:
            break
        out.append(chr(c) if 32 <= c < 127 else f"\\x{c:02x}")
        off += 1
    return "".join(out)


def find_dword_refs(p, d, target_va):
    t = next(s for s in p.sections if s.Name.rstrip(b"\0") == b".text")
    tdata = d[t.PointerToRawData:t.PointerToRawData + t.SizeOfRawData]
    tva = p.OPTIONAL_HEADER.ImageBase + t.VirtualAddress
    needle = struct.pack("<I", target_va)
    refs, i = [], 0
    while True:
        i = tdata.find(needle, i)
        if i < 0:
            break
        refs.append(tva + i)
        i += 1
    return refs


def disasm(p, d, va, size, label, iat=None):
    print(f"\n--- {label} @ 0x{va:08X} ---")
    off = rva2off(p, va - p.OPTIONAL_HEADER.ImageBase)
    if off is None:
        print("  <no section>")
        return
    for ins in md.disasm(d[off:off + size], va):
        extra = ""
        op = ins.op_str
        m = re.search(r"0x([0-9a-f]{8})", op)
        if m:
            v = int(m.group(1), 16)
            if iat and v in iat:
                extra = f"   ; {iat[v]}"
            else:
                s2 = cstr(p, d, v)
                if s2 and len(s2) >= 3 and any(ch.isalnum() for ch in s2):
                    extra = f"   ; str {s2!r}"
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {op}{extra}")


# ---- engine.dll: refs to the chat CPrintF format --------------------------
pe, de = load("engine.dll")
EB = pe.OPTIONAL_HEADER.ImageBase
exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")


def esym(va):
    return exports.get(va - EB)


print("=== refs to chat format 0x3628E7DC in engine.dll ===")
for r in find_dword_refs(pe, de, 0x3628E7DC):
    print(f"  0x{r:08X}")
    # find enclosing function start (walk back to int3 padding)
    off = rva2off(pe, r - EB)
    back = 0
    while back < 600:
        if de[off - back - 1] == 0xCC and de[off - back] == 0x55:
            break
        back += 1
    fstart = r - back - 1 if back < 600 else r - 0x40
    nm = esym(fstart)
    print(f"    enclosing func ~0x{fstart:08X} {nm or '?'}")
    disasm(pe, de, fstart, 400, f"function @0x{fstart:08X}")

# ---- engine.dll: CNet::HandleMessage --------------------------------------
print("\n\n=== CNet::HandleMessage 0x36117CD0 (first 700B) ===")
disasm(pe, de, 0x36117CD0, 700, "CNet::HandleMessage")
