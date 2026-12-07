#!/usr/bin/env python3
"""S88d — gamemp.dll deep dive: the ChatWindow class, shell commands,
and the functions that add lines to the in-match chat box.
"""
import os
import re
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo"
MOD = os.path.join(REPO, "gamemp.dll")
BASE = None

p = pefile.PE(MOD)
BASE = p.OPTIONAL_HEADER.ImageBase
data = open(MOD, "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

print(f"gamemp.dll ImageBase=0x{BASE:08X}")
for s in p.sections:
    print(f"  {s.Name.decode(errors='replace').rstrip(chr(0)):8s} VA 0x{BASE + s.VirtualAddress:08X} "
          f"VS 0x{s.Misc_VirtualSize:06X} RS 0x{s.SizeOfRawData:06X}")


def rva2off(rva):
    for s in p.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


# ---- all 'user ...' shell declarations ------------------------------------
print("\n=== 'user ...' shell declaration strings ===")
for m in re.finditer(rb"[\x20-\x7e]{6,}", data):
    s = m.group().decode()
    if s.startswith("user "):
        off = m.start()
        # find which section
        va = None
        for sec in p.sections:
            if sec.PointerToRawData <= off < sec.PointerToRawData + sec.SizeOfRawData:
                va = BASE + sec.VirtualAddress + (off - sec.PointerToRawData)
                break
        print(f"  0x{va:08X}: {s!r}")

# ---- RTTI type descriptors (class names) ----------------------------------
print("\n=== RTTI classes (.?AV...) ===")
classes = {}
for m in re.finditer(rb"\.(\?AV[A-Za-z0-9_@?$]+@@)", data):
    raw = m.group(1)
    name = raw.decode(errors="replace")[3:-2]  # strip ?AV and @@
    off = m.start() + 1
    va = None
    for sec in p.sections:
        if sec.PointerToRawData <= off < sec.PointerToRawData + sec.SizeOfRawData:
            va = BASE + sec.VirtualAddress + (off - sec.PointerToRawData)
            break
    classes[va] = name
for va, name in sorted(classes.items()):
    if any(k in name for k in ("Chat", "Say", "Message", "Notice", "Talk", "Console")):
        print(f"  * 0x{va:08X}: {name}")
print(f"  ({len(classes)} classes total)")

# ---- exports ---------------------------------------------------------------
print("\n=== exports ===")
if hasattr(p, "DIRECTORY_ENTRY_EXPORT"):
    for exp in p.DIRECTORY_ENTRY_EXPORT.symbols:
        if exp.name:
            nm = exp.name.decode(errors="replace")
            if re.search(r"Chat|Say|Notice|Message|Window", nm, re.I):
                print(f"  0x{BASE + exp.address:08X}  {nm}")

# ---- imports from engine.dll ----------------------------------------------
print("\n=== engine.dll imports (chat/shell related) ===")
p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
for entry in p.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode(errors="replace").lower()
    if "engine" not in dll:
        continue
    for imp in entry.imports:
        if imp.name:
            nm = imp.name.decode(errors="replace")
            if re.search(r"Chat|Shell|Print|Message|CTString|Session|Notice", nm):
                print(f"  IAT 0x{imp.address:08X}  {nm}")
