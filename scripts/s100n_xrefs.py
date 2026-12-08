#!/usr/bin/env python3
"""S100n: xrefs to the ReadModelInstance-family + CAnimData loaders.
Classify: called from CStock/file loaders, or from CNetworkMessage paths?"""
import pefile, capstone, bisect

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
exps = sorted((e.address, (e.name or b"?").decode()) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address)
addrs = [a for a, _ in exps]
expmap = dict(exps)

def enclosing(rva):
    i = bisect.bisect_right(addrs, rva) - 1
    return expmap[addrs[i]][1] if i >= 0 else "?"

def callers_of(target, maxd=0x3000):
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

# CNetworkMessage::Read body first
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
print("=== CNetworkMessage::Read @? (find via export) ===")
for a, n in exps:
    if "?Read@CNetworkMessage" in n:
        print(f"0x{ib+a:08X} {n}")
        for i in md.disasm(data[a:a+0x50], a):
            print(f"  0x{i.address:08X}: {i.mnemonic} {i.op_str}")

for tgt, label in [(0x41CA0, "ReadModelInstance-family A (MSHI/MICB)"),
                   (0x2B610, "CAnimData ADAT loader"),
                   (0x2BD30, "CAnimObject ANOB loader")]:
    print(f"\n=== callers of {label} 0x{ib+tgt:08X} ===")
    for c in callers_of(tgt):
        print(f"  0x{ib+c:08X} in {enclosing(c)[:100]}")
