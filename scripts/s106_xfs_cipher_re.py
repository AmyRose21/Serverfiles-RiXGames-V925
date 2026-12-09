#!/usr/bin/env python3
"""S106: RE the 1085 engine.dll XFS whole-file cipher (DICCIONARIO-DEMON-AMELIA §6).
Addresses from the S101 census (VAs, image base 0x36000000):
  factory   0x361C9A90 -> creates the encrypted xDeviceFile-derived reader (vtable 0x36301C58)
  load      0x361C9960 -> 0x361FAE70 -> 0x36200440 (block-cache reader)
  tables    0x362FE9D0..0x363005D0 : 8 x 256-dword cipher tables
  setXFS    rva 0x28F00 (plain XFS2 header parse — shows the encrypted/plain decision)
This script: verify base, dump tables, disassemble the chain, save to rakion-work/s106_cipher/.
"""
import os
import struct

import capstone
import pefile

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
OUT = "/home/z/my-project/rakion-work/s106_cipher"
os.makedirs(OUT, exist_ok=True)

pe = pefile.PE(ENG)
BASE = pe.OPTIONAL_HEADER.ImageBase
print(f"engine.dll ImageBase={BASE:#x} SizeOfImage={pe.OPTIONAL_HEADER.SizeOfImage:#x}")
assert BASE == 0x36000000, "unexpected base — dictionary RVAs need re-derivation"


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(f"rva {rva:#x} not in any section")


DATA = pe.__data__
assert DATA is not None


def read(rva, n):
    off = rva2off(rva)
    return DATA[off:off + n]


# ---------------------------------------------------------------- tables
TABLES_RVA = 0x2FE9D0
tables_raw = read(TABLES_RVA, 8 * 256 * 4)
tables = [list(struct.unpack_from("<256I", tables_raw, i * 1024)) for i in range(8)]
with open(f"{OUT}/cipher_tables.txt", "w") as f:
    for ti, t in enumerate(tables):
        f.write(f"TABLE {ti} @rva {TABLES_RVA + ti * 1024:#x}\n")
        for r in range(0, 256, 16):
            f.write("  " + " ".join(f"{v:08x}" for v in t[r:r + 16]) + "\n")
print("tables dumped ->", f"{OUT}/cipher_tables.txt")
uniq = {v for t in tables for v in t}
print(f"unique dword values across all 8 tables: {len(uniq)}; sample table0[0..15]: {[hex(v) for v in tables[0][:16]]}")
# are they byte-substitution tables (values 0..255) or keystream-ish?
maxv = max(uniq)
print(f"max value = {maxv:#x}  min = {min(uniq):#x}")
bytes8 = []
for ti, t in enumerate(tables):
    b = set()
    for v in t:
        b.add(v & 0xFF)
        if v > 0xFF:
            b.add((v >> 8) & 0xFF)
    bytes8.append(len(b))
print("distinct low-byte values per table:", bytes8)

# ---------------------------------------------------------------- vtable
VT_RVA = 0x301C58
vt_raw = read(VT_RVA, 64 * 4)
vt = struct.unpack("<64I", vt_raw)
with open(f"{OUT}/vtable_0x36301C58.txt", "w") as f:
    for i, va in enumerate(vt):
        if 0x36000000 <= va < 0x36000000 + pe.OPTIONAL_HEADER.SizeOfImage:
            f.write(f"slot[{i:2}] VA {va:#x} rva {va - BASE:#x}\n")
        else:
            f.write(f"slot[{i:2}] raw {va:#x} (not code)\n")
            break
print("vtable dumped ->", f"{OUT}/vtable_0x36301C58.txt")

# ---------------------------------------------------------------- disasm
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

FUNCS = {
    "factory_0x361C9A90": 0x1C9A90,
    "load_0x361C9960": 0x1C9960,
    "mid_0x361FAE70": 0x1FAE70,
    "reader_0x36200440": 0x200440,
    "setXFS_rva28F00": 0x28F00,
    "ctor_vt_slot0": None,  # filled from vtable below
}

# disassemble each function until int3 padding or 600 instrs
def disasm(rva, name, maxn=600):
    code = read(rva, 4096)
    out = [f"==== {name} @ rva {rva:#x} (VA {BASE + rva:#x}) ===="]
    n = 0
    for ins in md.disasm(code, BASE + rva):
        out.append(f"{ins.address:08x}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
        n += 1
        if ins.mnemonic == "int3" or n >= maxn:
            out.append(f"-- stop ({ins.mnemonic}) after {n} --")
            break
    return "\n".join(out)

alltxt = []
for name, rva in FUNCS.items():
    if rva is None:
        continue
    alltxt.append(disasm(rva, name))

# also disassemble first 12 vtable slots (the class methods)
vt_slots = []
for i, va in enumerate(vt[:16]):
    if 0x36000000 <= va < 0x36000000 + pe.OPTIONAL_HEADER.SizeOfImage:
        vt_slots.append((i, va - BASE))
with open(f"{OUT}/vtable_slots_disasm.txt", "w") as f:
    for i, rva in vt_slots:
        f.write(disasm(rva, f"vt_slot{i}", 260) + "\n\n")
print(f"vtable slots disassembled: {[rva for _, rva in vt_slots]}")

with open(f"{OUT}/functions_disasm.txt", "w") as f:
    f.write("\n\n".join(alltxt))
print("functions disassembled ->", f"{OUT}/functions_disasm.txt")

# quick cross-refs: find references to the tables rva inside code
target_dwords = [BASE + TABLES_RVA + i * 1024 for i in range(8)]
img = pe.get_memory_mapped_image()
hits = []
for i in range(0, len(img) - 4, 1):
    v = struct.unpack_from("<I", img, i)[0]
    if v in target_dwords or (BASE + TABLES_RVA) <= v < (BASE + TABLES_RVA + 8 * 1024):
        # convert file offset to rva
        for s in pe.sections:
            if s.PointerToRawData <= i < s.PointerToRawData + s.SizeOfRawData:
                hits.append((s.VirtualAddress + (i - s.PointerToRawData), v))
                break
print(f"code/data refs to table range: {len(hits)}")
with open(f"{OUT}/table_xrefs.txt", "w") as f:
    for rva, v in hits[:200]:
        f.write(f"ref at rva {rva:#x} -> {v:#x}\n")
print("done")
