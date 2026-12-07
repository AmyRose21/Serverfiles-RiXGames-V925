#!/usr/bin/env python3
"""S87f — who calls PrintChatMessage (dynamic GetProcAddress?) and who
writes the chat shell-command global 0x3633184C."""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import struct

REPO = "/home/z/my-project/repo"
PCM = b"?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z"

md = Cs(CS_ARCH_X86, CS_MODE_32)

# ---- 1. search binaries for the mangled name (dynamic resolution) --------
for fn in ("rix.exe", "EntitiesMP.dll", "GameMP.dll", "EngineGUI.dll",
            "GameGUIMP.dll", "UIToolKit.dll"):
    path = f"{REPO}/{fn}"
    try:
        d = open(path, "rb").read()
    except OSError:
        continue
    i = d.find(PCM)
    print(f"{fn:16s} contains mangled name: {'YES @ file 0x%X' % i if i >= 0 else 'no'}")

# ---- 2. writers of 0x3633184C in engine.dll ------------------------------
ENG = f"{REPO}/engine.dll"
pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENG, "rb").read()
exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")
name_by_rva = {r: n for n, r in ((n, r) for r, n in exports.items())}

text_sec = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
T_RVA, T_OFF, T_SZ = text_sec.VirtualAddress, text_sec.PointerToRawData, text_sec.SizeOfRawData


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def disasm_window(va, back=10, fwd=26, label=""):
    off = rva2off(va - base)
    if off is None:
        print(f"  {label} cannot map VA")
        return
    lo = off - back
    code = data[lo:off + fwd]
    va0 = va - back
    print(f"--- {label} around 0x{va:08X} ---")
    for ins in md.disasm(code, va0):
        t = ""
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            r = int(ins.op_str, 16) - base
            if r in name_by_rva:
                t = f"   ; {name_by_rva[r]}"
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{t}")


for gv in (0x3633184C,):
    pat = struct.pack("<I", gv)
    pos = T_OFF
    hits = []
    while True:
        i = data.find(pat, pos, T_OFF + T_SZ)
        if i < 0:
            break
        hits.append(base + T_RVA + (i - T_OFF))
        pos = i + 1
    print(f"\n== .text refs to 0x{gv:08X}: {len(hits)} ==")
    for va in hits:
        disasm_window(va, 8, 22, "ref")

# ---- 3. also check rix.exe refs to CShell::Execute import usage ----------
# (does rix.exe register a chat shell command? search for 'Chat' shell names)
rix = open(f"{REPO}/rix.exe", "rb").read()
for needle in (b"ChatMessage", b"PrintChatMessage", b"AddChat", b"ChatMsg",
               b"InGameChat", b"PrintChat"):
    i = rix.find(needle)
    while i >= 0:
        # print some context
        s = rix[max(0, i - 40):i + 48]
        print(f"rix.exe {needle.decode()} @0x{i:X}: {s!r}")
        i = rix.find(needle, i + 1)
        if i > 0x400000:
            break
