#!/usr/bin/env python3
"""S100a: Locate Engine.dll RVA 0x4CA13 crash site.
Event data: rix.exe crashed in Engine.dll, exc 0xc0000005, offset 0x0004ca13,
right after summoning a creature (S99 team-selector build 2.2-fase9).
Goal: map RVA -> section -> function -> disassembly window -> semantics.
"""
import pefile, capstone, sys

DLL = "/home/z/my-project/repo/engine.dll"
CRASH_RVA = 0x4CA13

pe = pefile.PE(DLL, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
print(f"ImageBase: 0x{ib:08X}  Size: 0x{pe.OPTIONAL_HEADER.SizeOfImage:X}")

for s in pe.sections:
    start, size = s.VirtualAddress, s.Misc_VirtualSize
    if start <= CRASH_RVA < start + size:
        print(f"Section: {s.Name.decode().strip(chr(0))}  "
              f"RVA 0x{start:X}-0x{start+size:X}  "
              f"VA 0x{ib+start:08X}-0x{ib+start+size:08X}  "
              f"raw 0x{s.PointerToRawData:X}  chr 0x{s.Characteristics:08X}")

data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

# Disassemble a wide window around the crash: start a bit before to get context.
# x86 is variable-length; try several back-starts and keep the one whose
# instruction stream lands exactly on 0x4CA13 with a clean decode chain.
def try_decode(start_rva, end_rva):
    out = []
    ok_to = None
    for i in md.disasm(data[start_rva:end_rva], start_rva):
        out.append(i)
        ok_to = i.address + i.size
    return out, ok_to

best = None
for back in range(0, 0x40):
    s = CRASH_RVA - back
    insns, last_end = try_decode(s, CRASH_RVA + 0x80)
    addrs = [i.address for i in insns]
    if CRASH_RVA in addrs:
        best = (back, insns)
        break
if not best:
    print("!! could not align decode onto 0x4CA13")
    sys.exit(1)

back, insns = best
print(f"\n=== window (aligned from -0x{back:X}) ===")
for i in insns:
    mark = " <<<< CRASH" if i.address == CRASH_RVA else ""
    b = " ".join(f"{x:02X}" for x in i.bytes)
    print(f"0x{i.address:08X}: {b:<24} {i.mnemonic} {i.op_str}{mark}")
