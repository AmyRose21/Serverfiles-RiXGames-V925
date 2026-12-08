#!/usr/bin/env python3
"""S100b: Full function containing Engine.dll RVA 0x4CA13 + xrefs + string refs."""
import pefile, capstone

DLL = "/home/z/my-project/repo/engine.dll"
CRASH_RVA = 0x4CA13
pe = pefile.PE(DLL, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

# 1) Find function start: scan back from crash for the previous ret/int3/padding,
#    then take the next prologue. SE1 functions: push ebp; mov ebp,esp; push -1;
def rva2off(r): return r  # memory-mapped image: RVA == offset

# find previous function end (ret / align padding) before crash
start = None
p = CRASH_RVA - 1
while p > CRASH_RVA - 0x2000:
    # CC padding or 90 padding or ret boundary
    if data[p] == 0xCC and data[p-1] in (0xC3, 0x90, 0xCC):
        start = p + 1
        break
    p -= 1
print(f"function start guess: 0x{start:X}")

# dump from start to past the crash
insns = list(md.disasm(data[start:CRASH_RVA + 0x70], start))
print(f"\n=== function 0x{ib+start:08X} .. (crash at 0x{ib+CRASH_RVA:08X}) ===")
for i in insns:
    mark = " <<<CRASH" if i.address == CRASH_RVA else ""
    b = " ".join(f"{x:02X}" for x in i.bytes)
    print(f"0x{i.address:08X}: {b:<22} {i.mnemonic} {i.op_str}{mark}")

# 2) What is at 0x3627e0b8 (pushed before call 0x51bb0)?
t = 0x3627E0B8 - ib
print(f"\n--- .data @0x3627E0B8 (16 dwords) ---")
for k in range(16):
    v = int.from_bytes(data[t+k*4:t+k*4+4], "little")
    print(f"  +0x{k*4:02X}: 0x{v:08X}")

# 3) strings near 0x3627e0b8? dump as ascii
raw = data[t:t+128]
print("ascii:", raw[:64])

# 4) find all callers of this function (E8 rel32 where target==start)
target_va = ib + start
print(f"\n--- xrefs to 0x{target_va:08X} ---")
n = 0
for s in pe.sections:
    if b".text" not in s.Name: continue
    base = s.VirtualAddress
    sz = s.Misc_VirtualSize
    sec = data[base:base+sz]
    for off in range(len(sec) - 5):
        if sec[off] == 0xE8:
            rel = int.from_bytes(sec[off+1:off+5], "little", signed=True)
            dest = ib + base + off + 5 + rel
            if dest == target_va:
                print(f"  call at 0x{ib+base+off:08X}")
                n += 1
print(f"total direct callers: {n}")
