#!/usr/bin/env python3
"""S100r: the case 0x309 receiver in HandleMessage@CSessionState + CNetMessage
operator>> implementations. Goal: find unbounded cursor reads."""
import pefile, capstone

ENG = "/home/z/my-project/repo/engine.dll"
ENT = "/home/z/my-project/repo/entitiesmp.dll"

def load(dll):
    pe = pefile.PE(dll)
    pe.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
    ib = pe.OPTIONAL_HEADER.ImageBase
    data = pe.get_memory_mapped_image()
    exps = {(e.name or b"?").decode(): e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
    return pe, ib, data, exps

pe, ib, data, exps = load(ENG)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# jump table 0x36126D5C for codes 0x307..0x312 (worklog). Find HandleMessage.
print("HandleMessage@CSessionState:", hex(ib + exps.get("?HandleMessage@CSessionState@@QAEXPAVCNetMessage@@@Z", 0)))
# dump the jump table region
import struct
jt = 0x26D5C
print("\njump table @0x%08X:" % (ib+jt))
for i in range(14):
    va = struct.unpack("<I", data[jt+i*4:jt+i*4+4])[0]
    print(f"  code 0x{0x307+i:03X} -> 0x{va:08X} (rva 0x{va-ib:X})")
