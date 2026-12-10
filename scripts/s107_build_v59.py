#!/usr/bin/env python3
"""
S107-BUILD-v59 — THE SLOT-FIELD UNIFICATION FIX for the Demon Amelia v58 port.

ROOT CAUSE (binary-proven, session S107):
  The v58 real-class port kept the 1085 object layout. The creature-slot field
  lives at [this+0x3920] in the 1085 layout, but EVERY native 925 consumer
  (CNpcWatcher vision setup, the Cells UI icon lookup, the stats machinery)
  reads the slot at [this+0x38AC] (the 925 layout, 133 native sites).
  Result on the user's machine:
   * the Cells UI bar computed Charged_<garbage>.tex -> "no usa el texture 158"
   * native consumers indexed creatures.dat/NpcData with a garbage slot ->
     OOB reads -> bad pointers/sizes -> HEAP CORRUPTION (0xc0000374) surfacing
     at random (5.4 s startup sessions, 76 s in-play sessions) and building up
     fast when spamming summons ("demon amelia lanza error al spamear").

THE FIX (surgical, length-preserving):
  A) redirect the 24 real [reg+0x3920] displacement sites in the ported .exp2
     code to [reg+0x38AC]  (same disp32 size -> no code shifts, relocs intact).
     The offset 0x38AC is NEVER referenced by the ported closure (0 hits) and
     lies inside the family's own 0x3AC8-byte allocation -> safe to reuse.
  B) clamp the 4 non-158 slot VALUE writes (0xB3=179, 0xB6=182 — 1085 slots,
     out of range for the 925's 160-block creatures.dat) to 158 (0x9E), so
     every family entity reports a valid 925 slot to native consumers.
  C) recompute the PE checksum (offset 0x148) — the s102 standing rule.

Verification: static re-disasm of all sites + full loader check + unicorn
runtime of the patched Initialize at 2 ASLR bases.
"""
import hashlib
import json
import pefile
import struct
import shutil

SRC = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
OUT = "/home/z/my-project/rakion-work/entitiesmp-v59-SLOT-UNIFY.dll"
SITES_JSON = "/home/z/my-project/rakion-work/s107_slot_sites.json"

shutil.copyfile(SRC, OUT)
data = bytearray(open(OUT, "rb").read())
pe = pefile.PE(SRC)
base = pe.OPTIONAL_HEADER.ImageBase

sites = json.load(open(SITES_JSON))
print(f"sites loaded: {len(sites)}")

OLD = struct.pack("<I", 0x3920)
NEW = struct.pack("<I", 0x38AC)
SLOT_OLD_VALUES = {0xB3: 0x9E, 0xB6: 0x9E}   # 179/182 -> 158

patched_disp = 0
patched_val = 0
val_sites = []
for s in sites:
    off = s["file_off"]
    assert data[off:off + 4] == OLD, f"unexpected bytes at {hex(off)}: {data[off:off+4].hex()}"
    data[off:off + 4] = NEW
    patched_disp += 1
    # if this site is a slot VALUE write, clamp the imm32 that follows
    if s["insn"].startswith("mov dword ptr") and ", 0x" in s["insn"]:
        imm = int(s["insn"].split(", 0x")[1], 16)
        if imm in SLOT_OLD_VALUES:
            # bytes layout: opcode.. (c7 86) disp32 (4B at off) then imm32
            imm_off = off + 4
            cur = struct.unpack_from("<I", data, imm_off)[0]
            assert cur == imm, f"imm mismatch at {hex(imm_off)}: {cur:#x} vs {imm:#x}"
            struct.pack_into("<I", data, imm_off, SLOT_OLD_VALUES[imm])
            patched_val += 1
            val_sites.append((s["va"], hex(imm), "-> 0x9e"))

print(f"disp32 redirects: {patched_disp}   slot-value clamps: {patched_val}")
for v in val_sites:
    print("   clamp:", v)

# --- recompute the PE checksum (0x148): standard PE checksum ---
def pe_checksum(buf):
    # skip the existing checksum field at 0x148 (4 bytes)
    checksum = 0
    n = (len(buf) // 4) * 4
    for i in range(0, n, 4):
        if i == 0x148:
            continue
        v = struct.unpack_from("<I", buf, i)[0]
        checksum += v
        checksum = (checksum & 0xFFFFFFFF) + (checksum >> 32)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    return (checksum + len(buf)) & 0xFFFFFFFF

old_sum = struct.unpack_from("<I", data, 0x148)[0]
new_sum = pe_checksum(bytes(data))
struct.pack_into("<I", data, 0x148, new_sum)
print(f"checksum: {hex(old_sum)} -> {hex(new_sum)}")

open(OUT, "wb").write(bytes(data))
md5 = hashlib.md5(bytes(data)).hexdigest()
print(f"\nWROTE {OUT}")
print(f"md5: {md5}")
print(f"size: {len(data)}")
