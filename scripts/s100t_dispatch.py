#!/usr/bin/env python3
"""S100t: inside HandleMessage@CSessionState (0x361260F0) find the 0x309 case
dispatch and disassemble the handler."""
import pefile, capstone, re, struct

ENG = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(ENG, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

FN = 0x1260F0
END = FN + 0x1400
# find cmp reg, 0x309 / 0x307 patterns
blob = data[FN:END]
pats = [
    (bytes.fromhex("3D09030000"), "cmp eax, 0x309"),
    (bytes.fromhex("81F909030000"), "cmp ecx, 0x309"),
    (bytes.fromhex("81FB09030000"), "cmp ebx, 0x309"),
    (bytes.fromhex("81FE09030000"), "cmp esi, 0x309"),
    (bytes.fromhex("81FF09030000"), "cmp edi, 0x309"),
    (bytes.fromhex("6681F90903"), "cmp cx, 0x309"),
    (bytes.fromhex("3D07030000"), "cmp eax, 0x307"),
    (bytes.fromhex("81F907030000"), "cmp ecx, 0x307"),
]
for pat, lbl in pats:
    for m in re.finditer(re.escape(pat), blob):
        print(f"{lbl} at rva 0x{FN+m.start():X}")

# also look for a switch: sub/cmp with a range check then a jmp table via [reg*4+addr]
for m in re.finditer(rb"\xFF\x24\x85(.{4})", blob, re.S):
    off = m.start()
    tbl = struct.unpack("<I", m.group(1))[0]
    print(f"jmp dword [eax*4+0x{tbl:08X}] at rva 0x{FN+off:X}")
