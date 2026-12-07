#!/usr/bin/env python3
"""S88c — survey ALL modules: exports and strings matching chat-ish patterns.
The chat WINDOW (Rakion in-match box) is drawn by some GUI layer; find it.
"""
import os
import re
import pefile

REPO = "/home/z/my-project/repo"
MODS = ["engine.dll", "entitiesmp.dll", "gameguimp.dll",
        "enginegui.dll", "gamemp.dll", "rix.exe"]

PAT = re.compile(r"chat|whisper|say|notice|announc|message", re.IGNORECASE)
PAT_IMPL = re.compile(r"Chat|Message|Whisper|Say|Notic|Announc")


def rva2off(p, rva):
    for s in p.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


for m in MODS:
    path = os.path.join(REPO, m)
    if not os.path.isfile(path):
        continue
    print(f"\n================ {m} ================")
    p = pefile.PE(path, fast_load=True)
    p.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
    if hasattr(p, "DIRECTORY_ENTRY_EXPORT"):
        hits = []
        for exp in p.DIRECTORY_ENTRY_EXPORT.symbols:
            if exp.name:
                nm = exp.name.decode(errors="replace")
                if PAT.search(nm):
                    hits.append((exp.address, nm))
        print(f"  -- {len(hits)} export matches --")
        for rva, nm in hits:
            print(f"     0x{rva:08X}  {nm}")

    # string scan (rdata/data sections, ASCII >= 6 chars)
    data = open(path, "rb").read()
    str_hits = set()
    for match in re.finditer(rb"[\x20-\x7e]{6,}", data):
        s = match.group().decode()
        if PAT.search(s):
            # prefer strings that look like identifiers/messages, not mangled C++ noise
            if not s.startswith("?") and "CSession" not in s:
                str_hits.add(s)
    print(f"  -- {len(str_hits)} string matches (first 60) --")
    for s in sorted(str_hits)[:60]:
        print(f"     {s!r}")
