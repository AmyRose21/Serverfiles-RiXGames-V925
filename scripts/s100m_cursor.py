#!/usr/bin/env python3
"""S100m: CTStream layout - Read_t, and every writer of [stream+0x14].
Determines what a garbage cursor means (never-opened vs freed vs EOF-walk)."""
import pefile, capstone

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
exps = {e.address: (e.name or b"?").decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address}

print("=== CTStream::Read_t 0x36002F20 ===")
for i in md.disasm(data[0x2F20:0x2F50], 0x2F20):
    print(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}")

print("\n=== writers of [reg+0x14] in stream-related exports ===")
# scan .text for: mov dword ptr [reg + 0x14], reg2  (89 /r with disp8 0x14)
import struct
sec = None
for s in pe.sections:
    if b".text" in s.Name:
        sec = (s.VirtualAddress, s.Misc_VirtualSize)
base, size = sec
cnt = 0
hits = []
for off in range(size - 8):
    # C7 45 14 imm32 = mov [ebp+0x14], imm   | 89 4x 14 = mov [reg+0x14], reg
    b0 = data[base+off]
    if b0 == 0xC7 and data[base+off+1] in (0x45, 0x46, 0x47) and data[base+off+2] == 0x14:
        hits.append(("imm", base+off))
    elif b0 == 0x89 and (data[base+off+1] & 0xC7) == 0x46 and data[base+off+2] == 0x14:
        # mov [esi/edi/ebx+0x14], reg  (mod=01, rm=110=esi/111=edi/011=ebx)
        rm = data[base+off+1] & 7
        if rm in (3, 6, 7):
            hits.append(("reg", base+off))
# resolve enclosing exports
import bisect
addrs = sorted(exps)
for kind, rva in hits[:400]:
    i = bisect.bisect_right(addrs, rva) - 1
    fn = exps[addrs[i]] if i >= 0 else "?"
    if any(k in fn for k in ("Stream", "Open", "Close", "Read", "Write", "Gro", "File", "Dir")):
        print(f"  [{'imm' if kind=='imm' else 'reg'}] 0x{ib+rva:08X} in {fn[:100]}")
