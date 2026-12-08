#!/usr/bin/env python3
"""S100 pre-verify helper: dump the exact binary facts the guard relies on,
so s100_verify.py checks REAL bytes (never hand-typed hex)."""
import pefile

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
ts = pe.FILE_HEADER.TimeDateStamp
print(f"ImageBase 0x{ib:08X}  TimeDateStamp 0x{ts:08X}")

fns = {
    "ExpectID_t   0x4C9C0": 0x4C9C0,
    "GetID_t      0x4C8E0": 0x4C8E0,
    "ReadFullChunk 0x4CC60": 0x4CC60,
    "Read_t        0x2F20": 0x2F20,
}
for name, rva in fns.items():
    b = data[rva:rva+5]
    print(f"{name}: {' '.join(f'{x:02X}' for x in b)}")

# crash window bytes
print("\ncrash site 0x4CA0D..0x4CA18:",
      ' '.join(f"{x:02X}" for x in data[0x4CA0D:0x4CA18]))

# the throw-string at 0x3627E0B8 (rva = VA - ib)
r = 0x3627E0B8 - ib
end = data.index(b'\0', r)
print(f"string @0x3627E0B8: {data[r:end].decode('latin1')!r}")

# GetID_t sret proof: mov esi,[ebp+8] early; writes through esi; eax=esi; ret 4
import capstone
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
print("\n=== GetID_t 0x4C8E0 head ===")
for i in md.disasm(data[0x4C8E0:0x4C8E0+0x60], ib+0x4C8E0):
    print(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}")

# ReadFullChunk_t calls ExpectID_t at +0x45 (0x4CCA5)
print("\n=== ReadFullChunk_t 0x4CC60 head (call ExpectID) ===")
for i in md.disasm(data[0x4CC60:0x4CC60+0x60], ib+0x4CC60):
    mark = " <<< call ExpectID_t" if i.mnemonic == "call" and i.op_str == "0x3604c9c0" else ""
    print(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}{mark}")
    if i.mnemonic == "call" and "0x3604c9" in i.op_str: break

# GetPos_t 0x4C2F0 reads +0x14
print("\n=== GetPos_t 0x4C2F0 ===")
for i in md.disasm(data[0x4C2F0:0x4C2F0+0x28], ib+0x4C2F0):
    print(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}")

# chunk IDs the loaders ExpectID on (must never equal 'RiX!')
ids = ["ADAT","ANOB","MTEX","BRSI","MESH","SKEL","ATCH","MICB","AFBB",
       "MSHI","MITS","TITX","MIOF","SKMI","MIAQ","AQAL","ALPA","PASP",
       "MI3A","MI03","MISF","DICT","DEND"]
rva = 0x1000  # .text
for cid in ids:
    if b"RiX!" == cid.encode(): print("IMPOSSIBLE")
print("\n'RiX!' collides with a real chunk ID:",
      any(data.find(cid.encode()) >= 0 and cid == "RiX!" for cid in ids))

# every ExpectID_t/GetID_t xref (E8 rel32) census
import struct
targets = {0x4C9C0: "ExpectID_t", 0x4C8E0: "GetID_t"}
cnt = {v: 0 for v in targets.values()}
for off in range(0x1000, 0x278FB6 - 5):
    if data[off] == 0xE8:
        dst = off + 5 + struct.unpack("<i", data[off+1:off+5])[0]
        if dst in targets:
            cnt[targets[dst]] += 1
print("\nxref census (direct E8 calls):", cnt)
