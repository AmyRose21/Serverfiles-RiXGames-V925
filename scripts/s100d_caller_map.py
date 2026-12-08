#!/usr/bin/env python3
"""S100d: Map every caller of CTStream::ExpectID_t (0x3604C9C0) to its
enclosing exported function. Then classify: file-loading vs state-reading."""
import pefile, bisect

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()

# export map: (rva, name) sorted
exps = sorted((e.address, (e.name or b"?").decode()) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address)
addrs = [a for a, _ in exps]
print(f"exports: {len(exps)}")

def enclosing(rva):
    i = bisect.bisect_right(addrs, rva) - 1
    if i < 0: return None
    return exps[i]

CALLERS = [0x2B657, 0x2BD7C, 0x3210A, 0x40BB4, 0x40C13, 0x412F6, 0x41380, 0x41435,
           0x41561, 0x415D4, 0x41CE6, 0x41E00, 0x41EC6, 0x41F2B, 0x41F65, 0x4200F,
           0x42114, 0x421E3, 0x42266, 0x42336, 0x42963, 0x429E7, 0x42A88, 0x42B27,
           0x42BEA, 0x42C3B, 0x42D55, 0x4CCA5, 0x4E378, 0x4E3E0, 0x4FEFB, 0x4FFCC]

print("\n--- callers of CTStream::ExpectID_t ---")
seen = {}
for c in CALLERS:
    fn = enclosing(c)
    if fn:
        name = fn[1]
        seen.setdefault(name, []).append(c)
        print(f"call 0x{ib+c:08X} -> in {name}  (fn 0x{ib+fn[0]:08X}, +0x{c-fn[0]:X})")
    else:
        print(f"call 0x{ib+c:08X} -> NO ENCLOSING EXPORT")

print(f"\nunique enclosing functions: {len(seen)}")
for n, cs in seen.items():
    print(f"  {n}: {len(cs)} calls")
