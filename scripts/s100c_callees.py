#!/usr/bin/env python3
"""S100c: Identify callees of the crash function + export proximity + globals."""
import pefile, capstone

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dump_fn(rva, n=40, label=""):
    print(f"\n=== fn 0x{ib+rva:08X} {label} ===")
    for i in md.disasm(data[rva:rva+0x140], rva):
        b = " ".join(f"{x:02X}" for x in i.bytes)
        print(f"0x{i.address:08X}: {b:<22} {i.mnemonic} {i.op_str}")
        n -= 1
        if n <= 0: break

# Callees
for rva, lbl in [(0x4ba30, "callee A (this,1)"),
                 (0x4ad10, "callee B (esi, eax)"),
                 (0x51bb0, "callee C (fmt?)")]:
    dump_fn(rva, 28, lbl)

# Globals region 0x3627E080..0x3627E0B8 as bytes + ascii
print("\n--- .rdata/.data 0x3627E060..0x3627E0C0 ---")
base = 0x3627E060 - ib
for off in range(0, 0x60, 16):
    row = data[base+off:base+off+16]
    hexs = " ".join(f"{b:02X}" for b in row)
    asc = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
    print(f"0x{ib+base+off:08X}: {hexs}  |{asc}|")

# Exports nearest the crash function
print("\n--- nearest exports ---")
if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
    exps = sorted((e.address, e.name.decode() if e.name else "?") for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address)
    prev = None
    for a, n in exps:
        if a <= 0x4CA13: prev = (a, n)
        else:
            print("prev:", hex(ib+prev[0]), prev[1] if prev else None)
            print("next:", hex(ib+a), n)
            break
    # how many exports total
    print("total exports:", len(exps))
