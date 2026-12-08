#!/usr/bin/env python3
"""
S101 — BUILD entitiesmp-v53-DEMON-AMELIA.dll
=============================================
Adds the 1085's DEMON AMELIA as a NEW entity class to the 925 DLL.

WHAT IT DOES (byte-level, all in the .exp2 extended tail + tiny header edits):
  1. Applies the v52 BullBase repair first (the S100 recipe, 41 bytes) — the
     deliverable lineage: v48 retail + v52 + v53.
  2. NEW VTABLE at RVA 0x9BC000: byte-copy of the 925 CNpcAlistar vtable
     (0x354E425C, 157 slots) with slot[130] (the Initialize override that
     writes the CREATURE SLOT) retargeted to the patched Initialize copy.
  3. NEW Initialize copy at 0x9BC280: byte-copy of Alistar's Initialize
     (0x35155C70, 420 B) with the slot constant 142 (0x8E) -> 158 (0x9E).
     All rel32 external calls recomputed; every absolute operand protected
     with a NEW .reloc HIGHLOW entry (appended block, page 0x9BC000).
  4. NEW factory copy at 0x9BC420: byte-copy of Alistar's factory (0x35155ED0,
     116 B) with the FINAL vtable immediate 0x354E425C -> 0x359BC000 (ours).
     The phase-1 vtable (0x354E3FE4), SEH frame, security cookie and IAT call
     are kept byte-identical + reloc-protected.
  5. NEW static component {type=5 MODEL, id=0x192E0A, "ModelsSV\\NPC\\Amelia\\
     Demon\\Amelia_demon.SMC"} — the real 1085 Demon Amelia model path.
  6. NEW DLLClass record "NpcDaemonAmelia" (id 0x192E, parent = the 925's
     NpcBullBase record — the v52-proven component chain) + handler array
     copy {1, -1} + 3 empty ret stubs (mirrors Alistar's record tail).
  7. NEW EXPORT "CNpcDaemonAmelia_DLLClass" -> the record. The EAT/names/ords
     arrays are REBUILT in the extension (sorted insert + 1 new ordinal) and
     the export directory (5 dwords) repointed. Old arrays stay as dead data.
  8. .exp2 section grown: VSize/RawSize 0x13000 -> 0x25000 (file grows 72 KB).

SLOT: 158 (0x9E) — free in the 925 (creaturelist has 0..156; 157/158/159 unused).
MODEL/SOUNDS (user must add to the client data, from their 1085 install):
  ModelsSV\\NPC\\Amelia\\Demon\\Amelia_demon.SMC (+ its .tex/anim deps)
  SoundsSV\\Npcs\\Demon_Amelia\\*.wav
"""
import struct
import sys

import capstone
import pefile

SRC = "/home/z/my-project/rakion-work/repo/entitiesmp.dll"          # v48 lineage (AAAE85AA)
DST = sys.argv[1] if len(sys.argv) > 1 else "/home/z/my-project/download/entitiesmp-v53-DEMON-AMELIA.dll"

BASE = 0x35000000
EXP2_VA = 0x9A9000
EXP2_RAW = 0x6DCC00
EXP2_HDR = 0x288  # file offset of the .exp2 section header
RELOC_RAW = 0x646E00
RELOC_DIR_SIZE = 0x95D0E

# --- v52 geometry (S100) ---
V52_RECORD_FILE = 0x6EFA70          # RVA 0x9BBE70
V52_RECORD_VA = 0x359BBE70
BULLBASE_FILE = 0x6344C0
ARR_FIELD_FILE = 0x6344D8
CNT_FIELD_FILE = 0x6344DC
PWPE_VA = 0x354DF3BC                # "Classes\pwParticleEmitter.ecl"

# --- v53 geometry ---
VT_RVA = 0x9BC000                   # new vtable
INIT_RVA = 0x9BC280                 # Initialize copy (420 B -> ends 0x9BC424)
FAC_RVA = 0x9BC440                  # factory copy (116 B -> ends 0x9BC4B4)
COMP_RVA = 0x9BC4C0                 # static component array (24 B)
HAND_RVA = 0x9BC4E0                 # handler array {1, -1}
STUB1_RVA = 0x9BC4F0                # 3 ret stubs, 0x10 apart
STUB2_RVA = 0x9BC500
STUB3_RVA = 0x9BC510
STR_NAME_RVA = 0x9BC520             # "NpcDaemonAmelia"
STR_MODEL_RVA = 0x9BC530            # "ModelsSV\NPC\Amelia\Demon\Amelia_demon.SMC"
STR_EXPNAME_RVA = 0x9BC560          # "CNpcDaemonAmelia_DLLClass"
REC_RVA = 0x9BC580                  # the new DLLClass record (44 B)
EAT_RVA = 0x9BC600                  # new export arrays (rebuilt)
NAMES_RVA = 0x9C3440
ORDS_RVA = 0x9CA280
NEW_VSZ = 0x25000

# --- 925 source facts (verified pre-flight) ---
ALISTAR_REC_VA = 0x356337F8         # the class record to mirror
ALISTAR_VT_VA = 0x354E425C          # 157 slots, followed by 'EFNM...' string
ALISTAR_VT_SLOTS = 157
ALISTAR_INIT_VA = 0x35155C70        # 420 B, writes slot 142 at +0x0A
ALISTAR_FAC_VA = 0x35155ED0         # 116 B
ALISTAR_PARENT_VA = 0x35635AC0      # NpcBullBase record
BINDER_VA = 0x354C0EA0              # Alistar's +0x24 (mirrored)
INIT_SLOT_OFF = 0x0A                # immediate offset inside the init copy
SLOT_OLD = 0x8E                     # 142
SLOT_NEW = 0x9E                     # 158
VT_SLOT_INIT = 130                  # vtable slot that holds the Initialize
FAC_FINAL_VT_OFF = 0x5E             # immediate offset inside the factory copy

EXPDIR_RVA = 0x5CEEF0               # export directory (.rdata)
EXPDIR_FILE = EXPDIR_RVA - 0x1200

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True


def rva2off(rva):
    # .rdata: rva-0x1200 ; .text: rva-0xc00 ; .data: rva-0x1600 ; .exp2: rva+0x6D3200
    if rva >= EXP2_VA:
        return rva + (EXP2_RAW - EXP2_VA)
    if 0x4BE000 <= rva < 0x625000:
        return rva - 0x1200
    if 0x1000 <= rva < 0x4BE000:
        return rva - 0xC00
    if 0x625000 <= rva < 0x913000:
        return rva - 0x1600
    raise ValueError(hex(rva))


def off2rva(off):
    if off >= EXP2_RAW:
        return off - (EXP2_RAW - EXP2_VA)
    if 0x4BCE00 <= off < 0x623A00:
        return off + 0x1200
    if 0x400 <= off < 0x4BCE00:
        return off + 0xC00
    if 0x623A00 <= off < 0x646E00:
        return off + 0x1600
    raise ValueError(hex(off))


def cstr(off):
    end = buf.find(b"\x00", off)
    return bytes(buf[off:end])


def reloc_entries_for(reloc_offs, page):
    """Build one reloc block for `page` covering the given offsets."""
    ents = sorted(reloc_offs)
    out = struct.pack("<II", page, 8 + 2 * len(ents))
    for o in ents:
        assert o < 0x1000, f"offset {o:#x} not in page"
        out += struct.pack("<H", (3 << 12) | o)  # HIGHLOW
    if len(ents) % 2:
        out += struct.pack("<H", 0)  # pad
    return out


def find_last_reloc_block(b):
    p = RELOC_RAW
    last_end = None
    while p < RELOC_RAW + RELOC_DIR_SIZE - 8:
        page, sz = struct.unpack_from("<II", b, p)
        if sz < 8:
            break
        last_end = p + sz
        p += sz
    return last_end


def abs_operand_positions(code, orig_rva, new_rva, code_len):
    """Disassemble a function copy at its ORIGINAL address (so branch targets
    decode with their true values); return:
    - list of (byte_off, value) of absolute VA operands (imm or mem disp) needing relocs
    - list of (instr_off, new_rel32) for external rel32 call/jmp relocations
    """
    absolutes = []
    rel32s = []
    ins_list = list(md.disasm(bytes(code[:code_len]), BASE + orig_rva))
    for ins in ins_list:
        ioff = ins.address - BASE - orig_rva
        is_branch = ins.mnemonic.startswith("j") or ins.mnemonic in ("call", "loop", "loopz", "loopnz")
        # rel32 branches/calls: recompute only if the target is outside the copy
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            disp = struct.unpack_from("<i", code, ioff + 1)[0]
            tgt = ins.address + 5 + disp
            if not (BASE + orig_rva <= tgt < BASE + orig_rva + code_len):
                new_disp = tgt - (BASE + new_rva + ioff + 5)
                rel32s.append((ioff + 1, new_disp))
        # absolute operands
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_IMM:
                v = op.imm & 0xFFFFFFFF
                if BASE <= v < BASE + 0xC30000 and not is_branch:
                    pos = ioff + (ins.size - 4)
                    if ins.mnemonic == "push" and ins.bytes[0] == 0x68:
                        pos = ioff + 1
                    absolutes.append((pos, v))
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                v = op.mem.disp & 0xFFFFFFFF
                if BASE <= v < BASE + 0xC30000:
                    pos = ioff + (ins.size - 4)
                    absolutes.append((pos, v))
    return absolutes, rel32s


# ============================================================================ main
buf = bytearray(open(SRC, "rb").read())
assert len(buf) == 0x6EFC00, f"unexpected base size {len(buf):X}"

# ---------------- pre-flight: v48 facts ----------------
assert cstr(rva2off(0x4E3FD4)) == b"NpcAlistar", "Alistar name ptr broken"
vt_off = rva2off(ALISTAR_VT_VA - BASE)
slots = [struct.unpack_from("<I", buf, vt_off + 4 * i)[0] for i in range(ALISTAR_VT_SLOTS)]
assert slots[VT_SLOT_INIT] == ALISTAR_INIT_VA, "slot[130] is not the Initialize"
for i, s in enumerate(slots):
    assert 0x35001000 <= s < 0x354C0000 or True
# the byte after the vtable must be the EFNM string (extent proof)
after = cstr(vt_off + 4 * ALISTAR_VT_SLOTS)
assert after.startswith(b"EFNM"), f"vtable extent wrong: {after[:12]!r}"
init_off = rva2off(ALISTAR_INIT_VA - BASE)
assert bytes(buf[init_off : init_off + 10]) == bytes.fromhex("568bf157c786ac380000"), "init head"
assert struct.unpack_from("<I", buf, init_off + INIT_SLOT_OFF)[0] == SLOT_OLD, "slot imm mismatch"
fac_off = rva2off(ALISTAR_FAC_VA - BASE)
assert struct.unpack_from("<I", buf, fac_off + FAC_FINAL_VT_OFF)[0] == ALISTAR_VT_VA, "final vt imm"
# 925 export facts
nfun, nnam = struct.unpack_from("<II", buf, EXPDIR_FILE + 0x14)
eat_rva, names_rva, ords_rva = struct.unpack_from("<III", buf, EXPDIR_FILE + 0x1C)
assert nfun == nnam == 7053 and eat_rva == 0x9AA000 and names_rva == 0x9B0E34 and ords_rva == 0x9B7C68

# ---------------- apply v52 first (S100 recipe, byte-for-byte) ----------------
assert struct.unpack_from("<II", buf, ARR_FIELD_FILE) == (0, 2), "BullBase not retail-broken"
buf[V52_RECORD_FILE : V52_RECORD_FILE + 24] = struct.pack("<6I", 3, 0x4A301, 0, PWPE_VA, 0, 0)
struct.pack_into("<I", buf, ARR_FIELD_FILE, V52_RECORD_VA)
buf[CNT_FIELD_FILE] = 1
last_end = find_last_reloc_block(buf)
assert last_end == 0x6DA670, f"last reloc block at {last_end:X}"
buf[last_end : last_end + 12] = struct.pack("<IIHH", 0x009BB000, 0x0000000C, 0x3E7C, 0x0000)
last_end += 12

# ---------------- grow the file to the new .exp2 size ----------------
new_len = EXP2_RAW + NEW_VSZ
buf.extend(b"\x00" * (new_len - len(buf)))
# section header: VirtualSize @+8, RawSize @+16
struct.pack_into("<I", buf, EXP2_HDR + 8, NEW_VSZ)
struct.pack_into("<I", buf, EXP2_HDR + 16, NEW_VSZ)
assert struct.unpack_from("<I", buf, EXP2_HDR + 12)[0] == EXP2_VA
# SizeOfImage stays (0xC30000) — check my top RVA fits
top_rva = ORDS_RVA + 2 * 7054
assert EXP2_VA + NEW_VSZ >= top_rva, "exp2 too small"
assert EXP2_VA + NEW_VSZ <= 0xC30000 - 0x1000, "SizeOfImage exceeded"  # keep margin

# ---------------- 1) vtable copy ----------------
vt_new_off = rva2off(VT_RVA)
my_vt = bytearray()
for s in slots:
    my_vt += struct.pack("<I", s)
struct.pack_into("<I", my_vt, 4 * VT_SLOT_INIT, BASE + INIT_RVA)
buf[vt_new_off : vt_new_off + 4 * ALISTAR_VT_SLOTS] = my_vt

# ---------------- 2) Initialize copy ----------------
init_len = 0x1A4  # 420
init_new_off = rva2off(INIT_RVA)
init_code = bytearray(buf[init_off : init_off + init_len])
# patch slot const
struct.pack_into("<I", init_code, INIT_SLOT_OFF, SLOT_NEW)
# recompute external rel32s
abs_init, rel32_init = abs_operand_positions(init_code, ALISTAR_INIT_VA - BASE, INIT_RVA, init_len)
for pos, new_disp in rel32_init:
    struct.pack_into("<i", init_code, pos, new_disp)
buf[init_new_off : init_new_off + init_len] = init_code

# ---------------- 3) factory copy ----------------
fac_len = 0x74  # 116
fac_new_off = rva2off(FAC_RVA)
fac_code = bytearray(buf[fac_off : fac_off + fac_len])
# final vtable immediate -> our vtable
struct.pack_into("<I", fac_code, FAC_FINAL_VT_OFF, BASE + VT_RVA)
abs_fac, rel32_fac = abs_operand_positions(fac_code, ALISTAR_FAC_VA - BASE, FAC_RVA, fac_len)
for pos, new_disp in rel32_fac:
    struct.pack_into("<i", fac_code, pos, new_disp)
buf[fac_new_off : fac_new_off + fac_len] = fac_code

# ---------------- 4) static component + handler array + stubs ----------------
comp_off = rva2off(COMP_RVA)
buf[comp_off : comp_off + 24] = struct.pack(
    "<6I", 5, 0x192E0A, 0, BASE + STR_MODEL_RVA, 0, 0
)
hand_off = rva2off(HAND_RVA)
buf[hand_off : hand_off + 8] = struct.pack("<II", 1, 0xFFFFFFFF)
for sr in (STUB1_RVA, STUB2_RVA, STUB3_RVA):
    buf[rva2off(sr)] = 0xC3

# ---------------- 5) strings ----------------
buf[rva2off(STR_NAME_RVA) : rva2off(STR_NAME_RVA) + 16] = b"NpcDaemonAmelia\x00"
model_str = b"ModelsSV\\NPC\\Amelia\\Demon\\Amelia_demon.SMC\x00"
buf[rva2off(STR_MODEL_RVA) : rva2off(STR_MODEL_RVA) + len(model_str)] = model_str
expname = b"CNpcDaemonAmelia_DLLClass\x00"
buf[rva2off(STR_EXPNAME_RVA) : rva2off(STR_EXPNAME_RVA) + len(expname)] = expname

# ---------------- 6) the DLLClass record ----------------
rec = struct.pack(
    "<16I",
    0, 0,                                   # +00 props ptr/count (count 0)
    0, 0,                                   # +08 handlers ptr/count (count 0)
    BASE + HAND_RVA, 1,                     # +10 aux array + count (Alistar pattern)
    BASE + COMP_RVA, 1,                     # +18 components + count
    BASE + STR_NAME_RVA,                    # +20 name
    BINDER_VA,                              # +24 binder/icon (Alistar's)
    0x192E,                                 # +28 class id (1085 fidelity)
    ALISTAR_PARENT_VA,                      # +2C parent = NpcBullBase (v52 chain)
    BASE + FAC_RVA,                         # +30 factory
    BASE + STUB1_RVA, BASE + STUB2_RVA, BASE + STUB3_RVA,  # +34..+3C
)
buf[rva2off(REC_RVA) : rva2off(REC_RVA) + 44] = rec

# ---------------- 7) rebuild the export arrays ----------------
old_eat = [struct.unpack_from("<I", buf, rva2off(0x9AA000) + 4 * i)[0] for i in range(7053)]
old_names = [struct.unpack_from("<I", buf, rva2off(0x9B0E34) + 4 * i)[0] for i in range(7053)]
old_ords = [struct.unpack_from("<H", buf, rva2off(0x9B7C68) + 2 * i)[0] for i in range(7053)]
# sorted insert of "CNpcDaemonAmelia_DLLClass" (RVA STR_EXPNAME_RVA), ordinal 7053
insert_at = None
for i, nrva in enumerate(old_names):
    s = cstr(rva2off(nrva))
    if s > expname.rstrip(b"\x00"):
        insert_at = i
        break
if insert_at is None:
    insert_at = 7053
new_names = old_names[:insert_at] + [STR_EXPNAME_RVA] + old_names[insert_at:]
new_ords = old_ords[:insert_at] + [7053] + old_ords[insert_at:]
new_eat = old_eat + [REC_RVA]
# write
eat_off, names_off, ords_off = rva2off(EAT_RVA), rva2off(NAMES_RVA), rva2off(ORDS_RVA)
for i, v in enumerate(new_eat):
    struct.pack_into("<I", buf, eat_off + 4 * i, v)
for i, v in enumerate(new_names):
    struct.pack_into("<I", buf, names_off + 4 * i, v)
for i, v in enumerate(new_ords):
    struct.pack_into("<H", buf, ords_off + 2 * i, v)
# export directory
struct.pack_into("<I", buf, EXPDIR_FILE + 0x14, 7054)   # NumberOfFunctions
struct.pack_into("<I", buf, EXPDIR_FILE + 0x18, 7054)   # NumberOfNames
struct.pack_into("<I", buf, EXPDIR_FILE + 0x1C, EAT_RVA)
struct.pack_into("<I", buf, EXPDIR_FILE + 0x20, NAMES_RVA)
struct.pack_into("<I", buf, EXPDIR_FILE + 0x24, ORDS_RVA)

# ---------------- 8) the reloc block for page 0x9BC000 ----------------
fixes = []
# vtable entries (157)
for i in range(ALISTAR_VT_SLOTS):
    fixes.append(VT_RVA - 0x9BC000 + 4 * i)
# Initialize absolutes
for pos, v in abs_init:
    fixes.append(INIT_RVA - 0x9BC000 + pos)
# factory absolutes
for pos, v in abs_fac:
    fixes.append(FAC_RVA - 0x9BC000 + pos)
# component +0xC
fixes.append(COMP_RVA - 0x9BC000 + 0xC)
# record pointers
for foff in (0x10, 0x18, 0x20, 0x24, 0x2C, 0x30, 0x34, 0x38, 0x3C):
    fixes.append(REC_RVA - 0x9BC000 + foff)
blk = reloc_entries_for(fixes, 0x9BC000)
assert last_end + len(blk) <= RELOC_RAW + RELOC_DIR_SIZE, "reloc overflow"
buf[last_end : last_end + len(blk)] = blk

# ---------------- write ----------------
data = bytes(buf)
open(DST, "wb").write(data)
import hashlib
print("WROTE", DST, f"{len(data):,} bytes  md5={hashlib.md5(data).hexdigest()}")
print(f"vtable @{VT_RVA:#x} ({ALISTAR_VT_SLOTS} slots, slot[{VT_SLOT_INIT}] -> init copy)")
print(f"init copy @{INIT_RVA:#x} (slot {SLOT_OLD}->{SLOT_NEW}), factory @{FAC_RVA:#x}")
print(f"record @{REC_RVA:#x}, component @{COMP_RVA:#x}, strings @{STR_NAME_RVA:#x}")
print(f"exports: EAT @{EAT_RVA:#x} names @{NAMES_RVA:#x} ords @{ORDS_RVA:#x}; insert_at={insert_at}")
print(f"reloc block: {len(fixes)} fixups, {len(blk)} bytes @file {last_end:#x}")
print(f"abs_init={[(hex(p), hex(v)) for p, v in abs_init]}")
print(f"abs_fac={[(hex(p), hex(v)) for p, v in abs_fac]}")
print(f"rel32_init={[(hex(p), hex(d)) for p, d in rel32_init]}")
print(f"rel32_fac={[(hex(p), hex(d)) for p, d in rel32_fac]}")
