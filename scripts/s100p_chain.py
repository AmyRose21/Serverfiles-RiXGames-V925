#!/usr/bin/env python3
"""S100p: who calls the top-level ReadModelInstance_t (0x36042B90)?
Walk up the call chain to the game layer."""
import pefile, bisect

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
exps = sorted((e.address, (e.name or b"?").decode()) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address)
expmap = dict(exps)

def fn_start(rva):
    p = rva - 1
    while p > rva - 0x3000:
        if data[p] == 0xCC and data[p-1] in (0xCC, 0xC3, 0x90):
            return p + 1
        if data[p] == 0xC3 and data[p+1] in (0xCC, 0x90):
            return p + 1
        p -= 1
    return None

def callers_of(target):
    out = []
    for s in pe.sections:
        if b".text" not in s.Name: continue
        base = s.VirtualAddress
        sec = data[base:base + s.Misc_VirtualSize]
        for off in range(len(sec) - 5):
            if sec[off] == 0xE8:
                rel = int.from_bytes(sec[off+1:off+5], "little", signed=True)
                if base + off + 5 + rel == target:
                    out.append(base + off)
    return out

# level 0
lvl0 = 0x42B90
print(f"=== callers of ReadModelInstance_t 0x{ib+lvl0:08X} ===")
lvl1 = []
for c in callers_of(lvl0):
    s = fn_start(c)
    nm = expmap.get(s, f"(non-exported 0x{ib+s:08X})") if s else "?"
    print(f"  0x{ib+c:08X} in {nm[:110]}")
    if s and s not in lvl1: lvl1.append(s)

for s in lvl1[:8]:
    print(f"\n=== callers of {expmap.get(s, hex(ib+s))[:90]} ===")
    for c in callers_of(s):
        ss = fn_start(c)
        nm = expmap.get(ss, f"(non-exported 0x{ib+ss:08X})") if ss else "?"
        print(f"  0x{ib+c:08X} in {nm[:110]}")
