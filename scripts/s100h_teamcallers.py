#!/usr/bin/env python3
"""S100h: find every caller of IsRedTeam/IsBlueTeam/IsGrayTeam in entitiesmp
and classify: game-logic vs model/render path. Team reads (+0x26C) near model
or anim setup = the crash suspect."""
import pefile, capstone, bisect

DLL = "/home/z/my-project/repo/entitiesmp.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

exps = sorted((e.address, (e.name or b"?").decode()) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address)
addrs = [a for a, _ in exps]
expmap = dict(exps)
print(f"entitiesmp exports: {len(exps)}")

def enclosing(rva):
    i = bisect.bisect_right(addrs, rva) - 1
    return exps[i] if i >= 0 else None

TARGETS = {}
for a, n in exps:
    if "?IsRedTeam" in n or "?IsBlueTeam" in n or "?IsGrayTeam" in n or "?IsZombieTeam" in n:
        TARGETS[a] = n
        print(f"target: 0x{ib+a:08X} {n}")

# find E8/E9 rel32 references to these + direct [ent+0x26C] reads in exports
print("\n--- callers ---")
for tgt, name in TARGETS.items():
    n = 0
    for s in pe.sections:
        if b".text" not in s.Name: continue
        base = s.VirtualAddress
        sec = data[base:base + s.Misc_VirtualSize]
        for off in range(len(sec) - 5):
            if sec[off] in (0xE8, 0xE9):
                rel = int.from_bytes(sec[off+1:off+5], "little", signed=True)
                if base + off + 5 + rel == tgt:
                    caller_rva = base + off
                    enc = enclosing(caller_rva)
                    cn = enc[1] if enc else "?"
                    # shorten
                    short = cn.split("@@")[0]
                    print(f"  {name.split('@')[0]} called at 0x{ib+caller_rva:08X} in {short[:90]}")
                    n += 1
    print(f"  ({n} refs)")
