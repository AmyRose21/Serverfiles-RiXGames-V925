#!/usr/bin/env python3
"""S100e: real function boundaries for every ExpectID_t caller + CTStream
layout confirmation via Read_t/Write_t exports."""
import pefile, capstone, bisect

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

exps = sorted((e.address, (e.name or b"?").decode()) for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address)
addrs = [a for a, _ in exps]
expmap = dict(exps)

# real function boundary: walk back to the previous ret(C3)+padding/CC or int3 run
def fn_start(rva):
    p = rva - 1
    while p > rva - 0x3000:
        if data[p] == 0xCC and data[p-1] in (0xCC, 0xC3, 0x90):
            return p + 1
        if data[p] == 0xC3 and data[p+1] in (0xCC, 0x90):
            return p + 2 if data[p+1] == 0x90 else p + 1
        p -= 1
    return None

CALLERS = [0x2B657, 0x2BD7C, 0x3210A, 0x40BB4, 0x40C13, 0x412F6, 0x41380, 0x41435,
           0x41561, 0x415D4, 0x41CE6, 0x41E00, 0x41EC6, 0x41F2B, 0x41F65, 0x4200F,
           0x42114, 0x421E3, 0x42266, 0x42336, 0x42963, 0x429E7, 0x42A88, 0x42B27,
           0x42BEA, 0x42C3B, 0x42D55, 0x4CCA5, 0x4E378, 0x4E3E0, 0x4FEFB, 0x4FFCC]

print("--- caller -> REAL function start -> is it an export? ---")
groups = {}
for c in sorted(CALLERS):
    s = fn_start(c)
    nm = expmap.get(s, None)
    if nm is None:
        i = bisect.bisect_right(addrs, s) - 1
        near = expmap[addrs[i]] if i >= 0 else "?"
        nm = f"(NOT exported; after {near})"
    groups.setdefault(s, []).append(c)
    print(f"call 0x{ib+c:08X} -> fn 0x{ib+s:08X}  {nm}")

print("\n--- grouped ---")
for s, cs in sorted(groups.items()):
    nm = expmap.get(s, "(non-exported)")
    print(f"fn 0x{ib+s:08X} {nm}: {len(cs)} ExpectID_t call(s) at " +
          ", ".join(f"+0x{c-s:X}" for c in sorted(cs)))

# CTStream::Read_t / Write_t exports to confirm +0x14 cursor
print("\n--- CTStream read/write exports ---")
for a, n in exps:
    if "?Read_t@" in n and "CTStream" in n and "ID" not in n:
        print(f"0x{ib+a:08X} {n}")
    if "?Write_t@" in n and "CTStream" in n:
        print(f"0x{ib+a:08X} {n}")
    if "PutID_t" in n or "GetID_t" in n or "ExpectID" in n or "GetDescription" in n:
        print(f"0x{ib+a:08X} {n}")
