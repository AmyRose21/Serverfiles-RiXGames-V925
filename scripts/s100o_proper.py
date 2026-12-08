#!/usr/bin/env python3
"""S100o: proper caller resolution via function-start boundary scan."""
import pefile, capstone, bisect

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

for tgt, label in [(0x41CA0, "ReadModelInstance-family A"),
                   (0x41E80, "ReadModelInstance-family B (MSHI)"),
                   (0x2B610, "CAnimData ADAT loader"),
                   (0x2BD30, "CAnimObject ANOB loader"),
                   (0x40B00, "MTEX loader"),
                   (0x412B0, "BRSI/MESH loader"),
                   (0x413F0, "SKEL loader")]:
    print(f"\n=== callers of {label} (fn 0x{ib+tgt:08X}) ===")
    for c in callers_of(tgt):
        s = fn_start(c)
        nm = expmap.get(s, f"(non-exported fn 0x{ib+s:08X})") if s else "?"
        print(f"  call 0x{ib+c:08X} in {nm[:110]}")
