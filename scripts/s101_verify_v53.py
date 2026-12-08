#!/usr/bin/env python3
"""S101 — VERIFY entitiesmp-v53-DEMON-AMELIA.dll
Battery:
  A) static: PE parse, export resolution, sorted names, old exports intact,
     vtable byte-identity vs Alistar's (except slot 130), record fields,
     component record, strings, reloc block syntax.
  B) emulation: mini-loader (applies the FULL .reloc table incl. the new
     blocks) at 2 ASLR bases; unicorn runs MY FACTORY (with the new/IAT/ctor
     stubbed) and asserts the object gets MY vtable; then runs MY INITIALIZE
     (externals stubbed) and asserts the creature SLOT = 158 at [obj+0x38ac].
  C) engine-walker emulation (Engine.dll REAL code, like S100): the
     component walker finds my model component (5, 0x192E0A) through my
     record; unknown id returns clean NULL through the same path.
"""
import struct
import sys

import capstone
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_EBP, UC_X86_REG_ECX,
                               UC_X86_REG_EIP, UC_X86_REG_ESI, UC_X86_REG_ESP,
                               UC_X86_REG_FS_BASE)

DLL = sys.argv[1] if len(sys.argv) > 1 else "/home/z/my-project/rakion-work/entitiesmp-v53-test.dll"
ENGINE = "/home/z/my-project/rakion-work/repo/engine.dll"
BASE = 0x35000000
EXP2_VA = 0x9A9000
EXP2_RAW = 0x6DCC00

VT_RVA, INIT_RVA, FAC_RVA = 0x9BC000, 0x9BC280, 0x9BC440
COMP_RVA, REC_RVA = 0x9BC4C0, 0x9BC580
STR_NAME_RVA, STR_MODEL_RVA, STR_EXPNAME_RVA = 0x9BC520, 0x9BC530, 0x9BC560
EAT_RVA, NAMES_RVA, ORDS_RVA = 0x9BC600, 0x9C3440, 0x9CA280

raw = bytearray(open(DLL, "rb").read())
orig = bytearray(open("/home/z/my-project/rakion-work/repo/entitiesmp.dll", "rb").read())
ok = fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  [OK]   {name}")
    else:
        fail += 1
        print(f"  [FAIL] {name}  {detail}")


def rva2off(rva):
    if rva >= EXP2_VA:
        return rva - 0x2CC400
    if 0x4BE000 <= rva < 0x625000:
        return rva - 0x1200
    if 0x1000 <= rva < 0x4BE000:
        return rva - 0xC00
    if 0x625000 <= rva < 0x913000:
        return rva - 0x1600
    raise ValueError(hex(rva))


print("=== A) STATIC CHECKS ===")
pe = pefile.PE(DLL, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
# A1: export resolves
by_name = {e.name.decode(): e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
check("export CNpcDaemonAmelia_DLLClass exists", "CNpcDaemonAmelia_DLLClass" in by_name)
check("export RVA == REC_RVA", by_name.get("CNpcDaemonAmelia_DLLClass") == REC_RVA, hex(by_name.get("CNpcDaemonAmelia_DLLClass", 0)))
check("old export count 7054", len(by_name) == 7054, len(by_name))
check("CNpcAlistar_DLLClass still resolves", by_name.get("CNpcAlistar_DLLClass") == 0x6337F8)
check("CNpcBullBase_DLLClass still resolves", by_name.get("CNpcBullBase_DLLClass") == 0x635AC0)
# A2: names sorted
names = []
pe2 = pefile.PE(DLL, fast_load=True)
d = pe2.OPTIONAL_HEADER.DATA_DIRECTORY[0]
do = rva2off(d.VirtualAddress)
nfun, nnam = struct.unpack_from("<II", raw, do + 0x14)
eat_rva, names_rva, ords_rva = struct.unpack_from("<III", raw, do + 0x1C)
check("dir fields", (nfun, nnam, eat_rva, names_rva, ords_rva) == (7054, 7054, EAT_RVA, NAMES_RVA, ORDS_RVA))
prev = b""
sorted_ok = True
for i in range(nnam):
    nrva = struct.unpack_from("<I", raw, rva2off(names_rva) + 4 * i)[0]
    s = bytes(raw[rva2off(nrva) : raw.find(b"\x00", rva2off(nrva))])
    if s < prev:
        sorted_ok = False
        break
    prev = s
check("names array sorted", sorted_ok)
# A3: my name at the right index, ordinal maps to EAT[7053]
idx = None
for i in range(nnam):
    nrva = struct.unpack_from("<I", raw, rva2off(names_rva) + 4 * i)[0]
    if nrva == STR_EXPNAME_RVA:
        idx = i
        break
check("my name present in names array", idx is not None)
if idx is not None:
    ordv = struct.unpack_from("<H", raw, rva2off(ords_rva) + 2 * idx)[0]
    eatv = struct.unpack_from("<I", raw, rva2off(EAT_RVA) + 4 * ordv)[0]
    check("ordinal->EAT->REC", (ordv, eatv) == (7053, REC_RVA), f"ord={ordv} eat={eatv:#x}")
# A4: vtable identity vs Alistar (only slot 130 differs)
vt_off, aoff = rva2off(VT_RVA), rva2off(0x4E425C)
diffs = [i for i in range(157) if raw[vt_off + 4 * i] != orig[aoff + 4 * i] or raw[vt_off + 4 * i + 1] != orig[aoff + 4 * i + 1] or raw[vt_off + 4 * i + 2] != orig[aoff + 4 * i + 2] or raw[vt_off + 4 * i + 3] != orig[aoff + 4 * i + 3]]
check("vtable == Alistar except slot 130", diffs == [130], diffs)
check("vtable slot130 -> INIT_RVA", struct.unpack_from("<I", raw, vt_off + 4 * 130)[0] == BASE + INIT_RVA)
# A5: init copy identity except the slot imm + the recomputed rel32 calls
io, ao = rva2off(INIT_RVA), rva2off(0x155C70)
d2 = [i for i in range(0x1A4) if raw[io + i] != orig[ao + i]]
expected_d2 = set(range(0x0A, 0x0E))  # slot imm
# rel32 positions (instruction offset + 1, 4 bytes)
REL32_INIT = [0x2E, 0x57, 0x5E, 0x65, 0x74, 0x85, 0x94, 0xA5, 0xB4, 0xC5, 0xD4, 0xF1,
              0x100, 0x111, 0x120, 0x131, 0x140, 0x151, 0x160, 0x171, 0x180, 0x191]
for r32 in REL32_INIT:
    expected_d2 |= set(range(r32, r32 + 4))
check("init copy diffs only at intended sites", set(d2) <= expected_d2, sorted(set(d2) - expected_d2))
check("slot imm == 158 (0x9E)", struct.unpack_from("<I", raw, io + 0x0A)[0] == 158)
# every recomputed rel32 resolves to the ORIGINAL target
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
rel_ok = True
for ins in md.disasm(bytes(raw[ao:ao + 0x1A4]), BASE + 0x155C70):
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        old_tgt = ins.address + 5 + struct.unpack_from("<i", orig, (ins.address - BASE) - 0xC00 + 1)[0]
        new_off = io + (ins.address - BASE - 0x155C70) + 1
        new_disp = struct.unpack_from("<i", raw, new_off)[0]
        new_tgt = BASE + INIT_RVA + (ins.address - BASE - 0x155C70) + 5 + new_disp
        if old_tgt != new_tgt:
            rel_ok = False
            print("    call target mismatch", hex(old_tgt), hex(new_tgt))
check("all init calls resolve to original targets", rel_ok)
# A6: factory copy identity except the final vtable imm
fo, fao = rva2off(FAC_RVA), rva2off(0x155ED0)
d3 = [i for i in range(0x74) if raw[fo + i] != orig[fao + i]]
expected_d3 = set(range(0x5E, 0x62)) | set(range(0x2A, 0x2E)) | set(range(0x42, 0x46))
check("factory copy diffs only at intended sites", set(d3) <= expected_d3, sorted(set(d3) - expected_d3))
check("final vt imm -> VT_RVA", struct.unpack_from("<I", raw, fo + 0x5E)[0] == BASE + VT_RVA)
# A7: record
r = struct.unpack_from("<16I", raw, rva2off(REC_RVA))
check("record props/handl = 0", r[0] == 0 and r[1] == 0 and r[2] == 0 and r[3] == 0)
check("record aux array", r[4] == BASE + 0x9BC4E0 and r[5] == 1)
check("record comps", r[6] == BASE + COMP_RVA and r[7] == 1)
check("record name", bytes(raw[rva2off(r[8] - BASE) : rva2off(r[8] - BASE) + 16]) == b"NpcDaemonAmelia\x00")
check("record binder", r[9] == 0x354C0EA0)
check("record class id 0x192E", r[10] == 0x192E)
check("record parent = NpcBullBase", r[11] == 0x35635AC0)
check("record factory -> FAC_RVA", r[12] == BASE + FAC_RVA)
# A8: component
c = struct.unpack_from("<6I", raw, rva2off(COMP_RVA))
check("component type 5 (model)", c[0] == 5)
check("component id 0x192E0A", c[1] == 0x192E0A)
check("component file ptr", c[3] == BASE + STR_MODEL_RVA)
ms = bytes(raw[rva2off(STR_MODEL_RVA) : rva2off(STR_MODEL_RVA) + 44])
check("component file string", ms.startswith(b"ModelsSV\\NPC\\Amelia\\Demon\\Amelia_demon.SMC\x00"), ms[:46])
# A9: v52 intact
check("v52 BullBase comps ptr", struct.unpack_from("<I", raw, 0x6344D8)[0] == 0x359BBE70)
check("v52 BullBase count 1", raw[0x6344DC] == 1)
check("v52 record", struct.unpack_from("<6I", raw, 0x6EFA70) == (3, 0x4A301, 0, 0x354DF3BC, 0, 0))
# A10: section header
check(".exp2 VSize/RawSize 0x25000", struct.unpack_from("<I", raw, 0x288 + 8)[0] == 0x25000 and struct.unpack_from("<I", raw, 0x288 + 16)[0] == 0x25000)
# A11: reloc blocks parse + page sorted
p = 0x646E00
blocks = []
while p < 0x646E00 + 0x95D0E - 8:
    page, sz = struct.unpack_from("<II", raw, p)
    if sz < 8:
        break
    blocks.append((page, sz, p))
    p += sz
pages = [b[0] for b in blocks]
check("reloc blocks page-sorted", pages == sorted(pages))
check("last blocks are 9BB000/9BC000", pages[-2:] == [0x9BB000, 0x9BC000], [hex(x) for x in pages[-3:]])
check("reloc stream within dir size", p <= 0x646E00 + 0x95D0E)

print("=== B) EMULATION (mini-loader + unicorn, 2 bases) ===")


def load_image(uc, base_addr, delta):
    # map header + sections (file offsets), then apply ALL reloc blocks
    regions = [
        (0x0, 0x1000, 0x0),              # headers
        (0x1000, 0x4BD000, 0x400),       # .text (raw 0x400; ends at .rdata)
        (0x4BE000, 0x167000, 0x4BCE00),  # .rdata
        (0x625000, 0x23400, 0x623A00),   # .data raw
        (EXP2_VA, 0x25000, EXP2_RAW),    # .exp2
    ]
    img = bytearray(raw)
    # apply relocs
    for page, sz, off in blocks:
        n = (sz - 8) // 2
        for k in range(n):
            e = struct.unpack_from("<H", img, off + 8 + 2 * k)[0]
            typ = e >> 12
            o = e & 0xFFF
            if typ == 0:
                continue
            rva = page + o
            fo = rva2off(rva)
            if typ == 3:  # HIGHLOW
                v = struct.unpack_from("<I", img, fo)[0]
                struct.pack_into("<I", img, fo, v + delta)
            # types 0/11/etc: the Windows loader skips them; so do we
    for va, vsz, ro in regions:
        uc.mem_map(base_addr + va, (vsz + 0xFFF) & ~0xFFF)
        uc.mem_write(base_addr + va, bytes(img[ro : ro + vsz]))
    return img


def make_uc(base_addr, delta):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    img = load_image(uc, base_addr, delta)
    # stack
    uc.mem_map(0x00200000, 0x00100000)
    uc.reg_write(UC_X86_REG_ESP, 0x00280000)
    # fs: TIB
    uc.mem_map(0x00100000, 0x1000)
    uc.reg_write(UC_X86_REG_FS_BASE, 0x00100000)
    # stub zone for IAT targets
    uc.mem_map(0x00300000, 0x2000)
    stub_ret = 0x00300000
    uc.mem_write(stub_ret, b"\xc3")
    # fake NpcData rows (controlled reads for the accessors)
    uc.mem_map(0x00320000, 0x10000)
    uc.mem_write(0x00320000, b"\xAA" * 0x100)
    # IAT slots used by my copies -> stubs
    for slot in (0x354BE438, 0x354BE6D8):
        uc.mem_write(base_addr + (slot - BASE), struct.pack("<I", stub_ret))
    # [0x354be634] stub: return 0 (skips the guarded block deterministically)
    zero_stub = 0x00300010
    uc.mem_write(zero_stub, bytes.fromhex("31c0c3"))
    uc.mem_write(base_addr + (0x354BE634 - BASE), struct.pack("<I", zero_stub))
    # operator new stub: returns a pre-allocated object buffer
    obj = 0x00310000
    uc.mem_map(obj, 0x10000)
    new_stub = 0x00301000
    uc.mem_write(new_stub, b"\xb8" + struct.pack("<I", obj) + b"\xc3")
    uc.mem_write(base_addr + (0x354BF294 - BASE), struct.pack("<I", new_stub))
    # neutralize the common ctor + NpcData accessors with controlled stubs
    for fn in (0x351777A0, 0x3515E920, 0x3516EF90, 0x35188A90):
        uc.mem_write(base_addr + (fn - BASE), b"\xc3")
    # 0x3515e940: return series index 0
    uc.mem_write(base_addr + (0x3515E940 - BASE), bytes.fromhex("31c0c3"))
    # 0x3515e950: return the fake NpcData row base
    uc.mem_write(base_addr + (0x3515E950 - BASE), b"\xb8" + struct.pack("<I", 0x00320000) + b"\xc3")
    # 0x3515e980: return 0
    uc.mem_write(base_addr + (0x3515E980 - BASE), bytes.fromhex("31c0c3"))
    # TEST-ONLY: neutralize the two fs:[0] accesses in the factory copy
    # (unicorn x86-32 cannot host a real TIB; the SEH frame bytes themselves
    # are byte-identical to the retail-verified original — out of test scope)
    fac = base_addr + FAC_RVA
    uc.mem_write(fac + 0x0A, bytes.fromhex("b8000010") + b"\x00\x90")        # mov eax, 0x00100000; nop
    uc.mem_write(fac + 0x1E, b"\x90" * 6)                                # nop the SEH frame write
    uc.mem_write(fac + 0x67, b"\x90" * 7)                                # nop the SEH unlink (7 B)
    return uc, obj


for delta in (0, 0x01200000):
    base_addr = BASE + delta
    uc, obj = make_uc(base_addr, delta)
    # --- run MY FACTORY ---
    uc.emu_start(base_addr + FAC_RVA, 0, timeout=5_000_000)
    vt_runtime = struct.unpack_from("<I", uc.mem_read(obj, 4), 0)[0]
    expect_vt = base_addr + VT_RVA
    check(f"[delta {delta:#x}] factory installs MY vtable", vt_runtime == expect_vt, f"{vt_runtime:#x} != {expect_vt:#x}")
    # vtable slot 130 relocated
    vt_slots = struct.unpack_from("<I", uc.mem_read(base_addr + VT_RVA + 4 * 130, 4), 0)[0]
    check(f"[delta {delta:#x}] vtable[130] -> my init (relocated)", vt_slots == base_addr + INIT_RVA)
    # --- run MY INITIALIZE (this = obj) ---
    uc.reg_write(UC_X86_REG_ECX, obj)
    uc.emu_start(base_addr + INIT_RVA, 0, timeout=5_000_000)
    slot_val = struct.unpack_from("<I", uc.mem_read(obj + 0x38AC, 4), 0)[0]
    check(f"[delta {delta:#x}] Initialize writes SLOT 158", slot_val == 158, slot_val)

print("=== C) ENGINE WALKER (Engine.dll real code) ===")
eng = bytearray(open(ENGINE, "rb").read())
WALK = 0x145950  # ?ComponentForTypeAndID@CEntity (ret 8; args type,id; ecx=class)
FOUND = 0x14598B
eng_base = 0x36000000
IMG_REGIONS = [(0, 0x1000, 0), (0x1000, 0x4BD000, 0x400), (0x4BE000, 0x167000, 0x4BCE00),
               (0x625000, 0x23400, 0x623A00), (EXP2_VA, 0x25000, EXP2_RAW)]


def make_img(delta):
    img = bytearray(raw)
    for page, sz, off in blocks:
        n = (sz - 8) // 2
        for k in range(n):
            e = struct.unpack_from("<H", img, off + 8 + 2 * k)[0]
            if e >> 12 == 3:
                rva = page + (e & 0xFFF)
                fo = rva2off(rva)
                if fo is not None and fo + 4 <= len(img):
                    v = struct.unpack_from("<I", img, fo)[0]
                    struct.pack_into("<I", img, fo, v + delta)
    return img


def build_c(delta):
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    # engine: text + rdata
    uc.mem_map(eng_base + delta, 0x800000)
    uc.mem_write(eng_base + delta, b"\x00" * 0x800000)
    uc.mem_write(eng_base + delta + 0x1000, bytes(eng[0x400 : 0x400 + 0x4BCA00]))
    uc.mem_write(eng_base + delta + 0x4BE000, bytes(eng[0x4BCE00 : 0x4BCE00 + 0x166C00]))
    # entities: whole image (sections on top)
    uc.mem_map(BASE + delta, 0xC30000)
    img = make_img(delta)
    for va, vsz, ro in IMG_REGIONS:
        uc.mem_write(BASE + delta + va, bytes(img[ro : ro + vsz]))
    # stack + sentinel
    uc.mem_map(0x00200000, 0x100000)
    uc.mem_map(0x00300000, 0x1000)
    uc.mem_write(0x00300000, b"\xc3")
    uc.reg_write(UC_X86_REG_ESP, 0x00280000)
    return uc


for delta in (0, 0x01200000):
    # found test: ecx = my record, args (5, 0x192E0A)
    uc = build_c(delta)
    uc.reg_write(UC_X86_REG_ECX, BASE + delta + REC_RVA)
    uc.mem_write(0x00280000, struct.pack("<III", 0x00300000, 5, 0x192E0A))
    uc.emu_start(eng_base + delta + WALK, eng_base + delta + FOUND, timeout=5_000_000)
    eip = uc.reg_read(UC_X86_REG_EIP)
    check(f"[delta {delta:#x}] walker FOUND my model component", eip == eng_base + delta + FOUND, hex(eip))
    # unknown id -> clean NULL through the parent chain
    uc2 = build_c(delta)
    uc2.reg_write(UC_X86_REG_ECX, BASE + delta + REC_RVA)
    uc2.mem_write(0x00280000, struct.pack("<III", 0x00300000, 5, 0x99999))
    uc2.emu_start(eng_base + delta + WALK, 0x00300000, timeout=5_000_000, count=20000)
    eax = uc2.reg_read(UC_X86_REG_EAX)
    check(f"[delta {delta:#x}] unknown id -> NULL", eax == 0, hex(eax))

print()
print(f"RESULT: {ok} OK, {fail} FAIL")
sys.exit(1 if fail else 0)
