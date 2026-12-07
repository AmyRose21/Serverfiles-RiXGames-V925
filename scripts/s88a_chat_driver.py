#!/usr/bin/env python3
"""S88a — Who drives the chat WINDOW?
PrintChatMessage (S87) only: fills cmd_strChat* globals + counter, runs
cmd_cmdOnChat shell command, CPrintF to console. The user reports NOTHING
shows in-game. So: WHO consumes the globals? That consumer is the real
chat-window display path.
Plan:
  1. dump the shell declaration strings for the chat globals;
  2. check if the chat globals are EXPORTED by engine.dll;
  3. scan ALL repo modules for imports of them;
  4. scan engine.dll .text for every xref to each global (R/W);
  5. dump the interesting reader functions.
"""
import os
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
ENG = os.path.join(REPO, "engine.dll")

BASE = 0x36000000
CHAT_GLOBALS = {
    0x36331844: "cmd_strChatSender",
    0x36331848: "cmd_strChatMessage",
    0x3633173c: "chat counter",
    0x3633184c: "cmd_cmdOnChat",
}

STRS = [0x3627a3f8, 0x3628e643, 0x3628e7d8, 0x3628e646, 0x3628e647,
        0x3628e655, 0x3628e7dc]

pe = pefile.PE(ENG)
data = open(ENG, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)


def rva2off(p, rva):
    for s in p.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def cstr(va, maxlen=80):
    off = rva2off(pe, va - BASE)
    if off is None:
        return "<no section>"
    out = []
    while off < len(data) and len(out) < maxlen:
        c = data[off]
        if c == 0:
            break
        out.append(chr(c) if 32 <= c < 127 else f"\\x{c:02x}")
        off += 1
    return "".join(out)


print("=== strings used by PrintChatMessage ===")
for va in STRS:
    print(f"  0x{va:08X}: {cstr(va)!r}")

# ---- 1. shell declarations around the DeclareSymbol calls -----------------
# find in engine .text the push of each global VA followed by DeclareSymbol
text = next(s for s in pe.sections if s.Name.rstrip(b"\0") == b".text")
toff, tsize, tva = text.PointerToRawData, text.SizeOfRawData, text.VirtualAddress
tdata = data[toff:toff + tsize]

# ---- 2. exports check -------------------------------------------------------
exports_by_rva = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports_by_rva[exp.address] = exp.name.decode(errors="replace")
print("\n=== are chat globals exported? ===")
for gva, gname in CHAT_GLOBALS.items():
    rva = gva - BASE
    nm = exports_by_rva.get(rva)
    print(f"  0x{gva:08X} {gname:20s} -> {'EXPORTED: ' + nm if nm else 'not exported'}")

# ---- 3. who imports them (all repo modules) --------------------------------
print("\n=== importers of chat globals ===")
mods = ["rix.exe", "entitiesmp.dll", "gameguimp.dll", "enginegui.dll",
        "gamemp.dll", "version.dll"]
eng_exports_by_name = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        eng_exports_by_name[exp.name.decode(errors="replace")] = exp.address
wanted_rvas = {gva - BASE for gva in CHAT_GLOBALS}
for m in mods:
    path = os.path.join(REPO, m)
    if not os.path.isfile(path):
        continue
    try:
        p2 = pefile.PE(path, fast_load=True)
        p2.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
        for entry in p2.DIRECTORY_ENTRY_IMPORT:
            dll = entry.dll.decode(errors="replace").lower()
            if "engine" not in dll:
                continue
            for imp in entry.imports:
                if imp.name:
                    nm = imp.name.decode(errors="replace")
                    if nm in eng_exports_by_name and eng_exports_by_name[nm] in wanted_rvas:
                        print(f"  {m} imports {nm} IAT 0x{imp.address:08X}")
    except Exception:
        pass

# ---- 4. xrefs inside engine.dll .text --------------------------------------
print("\n=== engine.dll internal xrefs to chat globals ===")
xrefs = {gva: [] for gva in CHAT_GLOBALS}
# absolute references: opcode bytes contain the VA little-endian
for gva in CHAT_GLOBALS:
    needle = gva.to_bytes(4, "little")
    start = 0
    while True:
        i = tdata.find(needle, start)
        if i < 0:
            break
        va = BASE + tva + i
        xrefs[gva].append(va)
        start = i + 1
for gva, refs in xrefs.items():
    print(f"  {CHAT_GLOBALS[gva]} (0x{gva:08X}): {len(refs)} refs")
    for r in refs:
        print(f"      0x{r:08X}")
