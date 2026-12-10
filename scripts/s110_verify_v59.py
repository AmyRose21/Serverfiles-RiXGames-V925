#!/usr/bin/env python3
"""
S110-VERIFY — Full static + runtime verification of the rebuilt v59
(mirrors S107's s107_verify_v59.py + s107_runtime_v59.py, new paths).

STATIC:  byte-diff exact (24 disp + 4 imm + checksum), re-disasm of all
         5468 ported functions (zero [reg+0x3920], 24 [reg+0x38AC], 5 slot
         writes all 158), loader-structure equality, Amelia record intact,
         PE checksum verifies.
RUNTIME: unicorn, 2 load bases (preferred + ASLR delta), stubbed IAT:
         the 5 family Initialize functions write [this+0x38AC]=158 and the
         old [this+0x3920] stays 0.
"""
import hashlib, json, struct, sys
import capstone, pefile
from unicorn import *
from unicorn.x86_const import *

REPO = "/home/z/my-project/repo"
SRC = f"{REPO}/entitiesmp.dll"
V59 = "/home/z/my-project/download/entitiesmp-v59-SLOT-UNIFY.dll"
SITES = f"{REPO}/scripts/s110_slot_sites.json"

FAIL = 0
def check(label, ok, detail=""):
    global FAIL
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        FAIL += 1

# ---------------- 1. byte-diff audit ----------------
a = open(SRC, "rb").read()
b = open(V59, "rb").read()
check("sizes equal", len(a) == len(b), f"{len(a)} vs {len(b)}")
diffs = [i for i in range(len(a)) if a[i] != b[i]]
expected = set()
for s in json.load(open(SITES)):
    expected.add(s["file_off"]); expected.add(s["file_off"] + 1)
    if s["insn"].startswith("mov dword ptr") and ", 0x" in s["insn"]:
        if int(s["insn"].split(", 0x")[1], 16) in (0xB3, 0xB6):
            expected.add(s["file_off"] + 4)
for k in range(4):
    if a[0x148 + k] != b[0x148 + k]:
        expected.add(0x148 + k)
bad = [hex(i) for i in diffs if i not in expected]
missing = [hex(i) for i in expected if a[i] == b[i]]
check("byte-diff exact (24 disp + 4 imm + checksum only)",
      not bad and not missing, f"diff_bytes={len(diffs)} unexpected={bad[:6]} noop={missing[:6]}")

# ---------------- 2. static re-disasm of all ported functions ----------------
pe = pefile.PE(V59)
base = pe.OPTIONAL_HEADER.ImageBase
pm = json.load(open(f"{REPO}/portmap-v58.json"))
fn_new = {int(k, 16): int(v, 16) for k, v in pm["fn_new"].items()}
fn_ends = {int(k, 16): int(v, 16) for k, v in pm["fn_ends"].items()}
def rva_to_off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32); md.detail = True
remaining_3920 = 0; n_38ac = 0; writes = []
scanned = 0
for src_va, new_rva in sorted(fn_new.items(), key=lambda kv: kv[1]):
    end_va = fn_ends.get(src_va)
    if end_va is None or end_va <= src_va: continue
    end_rva = new_rva + (end_va - src_va)
    soff, eoff = rva_to_off(new_rva), rva_to_off(end_rva)
    if soff is None or eoff is None or soff >= eoff: continue
    scanned += 1
    for ins in md.disasm(b[soff:eoff], base + new_rva):
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base not in (capstone.x86.X86_REG_INVALID, 0):
                if (op.mem.disp & 0xFFFFFFFF) == 0x3920: remaining_3920 += 1
                if (op.mem.disp & 0xFFFFFFFF) == 0x38AC:
                    n_38ac += 1
                    if ins.mnemonic == "mov" and len(ins.operands) > 1 and ins.operands[1].type == capstone.x86.X86_OP_IMM:
                        writes.append(ins.operands[1].imm)
check("all ported functions re-disassembled", scanned == 5468, f"scanned={scanned}")
check("zero remaining [reg+0x3920] sites", remaining_3920 == 0, f"count={remaining_3920}")
check("24 [reg+0x38AC] sites now", n_38ac == 24, f"count={n_38ac}")
check("5 slot writes, all = 158", writes == [158] * 5, f"{writes}")

# ---------------- 3. loader / structure checks ----------------
pe_old = pefile.PE(SRC)
o, n = pe_old.OPTIONAL_HEADER, pe.OPTIONAL_HEADER
check("SizeOfImage unchanged (0xAFC000)", o.SizeOfImage == n.SizeOfImage, hex(n.SizeOfImage))
check("sections unchanged",
      [(s.Name, s.VirtualAddress, s.Misc_VirtualSize, s.SizeOfRawData) for s in pe_old.sections]
      == [(s.Name, s.VirtualAddress, s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections])
def reloc_count(p):
    return sum(len(blk.entries) for blk in p.DIRECTORY_ENTRY_BASERELOC)
check("reloc entries unchanged", reloc_count(pe_old) == reloc_count(pe), str(reloc_count(pe)))
e_old = {(e.name or b"").decode(errors="replace"): e.address for e in pe_old.DIRECTORY_ENTRY_EXPORT.symbols}
e_new = {(e.name or b"").decode(errors="replace"): e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols}
check("exports identical (7054)", e_old == e_new, f"{len(e_new)}; amelia export present={('CNpcDaemonAmelia_DLLClass' in e_new)}")
rec_off = rva_to_off(e_new["CNpcDaemonAmelia_DLLClass"])
aux, naux, comps, ncomps, name_ptr, binder, cid, parent, factory = struct.unpack_from("<9I", b, rec_off + 16)
name = b[rva_to_off(name_ptr - base):rva_to_off(name_ptr - base) + 40].split(b"\0")[0].decode()
check("Amelia class record intact", name == "NpcDaemonAmelia" and cid == 0x192E,
      f"name={name} cid={hex(cid)} parent={hex(parent)} factory={hex(factory)}")
def pe_checksum(bb):
    c = 0
    for i in range(0, (len(bb) // 4) * 4, 4):
        if i == 0x148: continue
        c += struct.unpack_from("<I", bb, i)[0]
        c = (c & 0xFFFFFFFF) + (c >> 32)
    for _ in range(3):
        c = (c & 0xFFFF) + (c >> 16)
    return (c + len(bb)) & 0xFFFFFFFF
stored = struct.unpack_from("<I", b, 0x148)[0]
check("PE checksum verifies", stored == pe_checksum(b), f"stored={hex(stored)}")
print(f"v59 md5: {hashlib.md5(b).hexdigest()}")

# ---------------- 4. unicorn runtime at 2 bases ----------------
PREFERRED = 0x35000000
def load_at(loadbase):
    pe = pefile.PE(V59)
    delta = loadbase - pe.OPTIONAL_HEADER.ImageBase
    img = pe.get_memory_mapped_image(ImageBase=loadbase)
    size = ((pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) // 0x1000) * 0x1000
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(loadbase, size + 0x10000)
    uc.mem_write(loadbase, img)
    if delta:
        for blk in pe.DIRECTORY_ENTRY_BASERELOC:
            for ent in blk.entries:
                if ent.type == 0: continue
                addr = loadbase + ent.rva
                if ent.type == 3:
                    v = struct.unpack("<I", uc.mem_read(addr, 4))[0]
                    uc.mem_write(addr, struct.pack("<I", v + delta))
    SCRATCH = 0x08000000
    uc.mem_map(SCRATCH, 0x10000)
    STUB = SCRATCH + 0x8000
    uc.mem_write(STUB, bytes.fromhex("31c0c3"))
    n = 0
    pe_clean = pefile.PE(V59)
    for entry in pe_clean.DIRECTORY_ENTRY_IMPORT:
        for imp in entry.imports:
            if imp.address:
                uc.mem_write(imp.address + delta, struct.pack("<I", STUB)); n += 1
    STACK = 0x00200000
    uc.mem_map(STACK, 0x100000)
    return uc, STUB, STACK, n, delta

def run_init(uc, func_va, STUB, STACK):
    OBJ = 0x09000000
    try: uc.mem_read(OBJ, 4)
    except UcError: uc.mem_map(OBJ, 0x10000)
    uc.mem_write(OBJ, b"\x00" * 0x3AC8)
    TUN = STUB + 0x100
    uc.mem_write(TUN, b"\xc3")
    st = {"fault": None}
    def on_inv(uc_, access, address, size, value, ud):
        st["fault"] = (access, address, uc_.reg_read(UC_X86_REG_EIP)); uc_.emu_stop(); return False
    h = uc.hook_add(UC_HOOK_MEM_INVALID, on_inv)
    sp = STACK + 0x100000 - 0x1000
    uc.mem_write(sp, struct.pack("<I", TUN))
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_EBP, STACK + 0x100000)
    uc.reg_write(UC_X86_REG_ECX, OBJ)
    try: uc.emu_start(func_va, TUN, count=5_000_000)
    except UcError: pass
    uc.hook_del(h)
    return (struct.unpack("<I", uc.mem_read(OBJ + 0x38AC, 4))[0],
            struct.unpack("<I", uc.mem_read(OBJ + 0x3920, 4))[0], st["fault"])

FUNCS = [("Amelia Initialize", 0x359FDDE0), ("family init A (was 0xB3)", 0x359FCE50),
         ("family init B (was 0xB6)", 0x359FD230), ("family init C (was 0xB3)", 0x359FD650),
         ("family init D (was 0xB6)", 0x359FD9C0)]
for loadbase in (PREFERRED, PREFERRED + 0x120000):
    print(f"--- unicorn load base {hex(loadbase)} ---")
    uc, stub, stack, nslots, delta = load_at(loadbase)
    check("IAT fully stubbed", nslots > 1200, str(nslots))
    for label, va in FUNCS:
        s_new, s_old, fault = run_init(uc, va + delta, stub, stack)
        check(f"{label}: [this+0x38AC]=158, old [0x3920]=0",
              s_new == 158 and s_old == 0,
              f"new={s_new} old={s_old}" + (f" (stop@{hex(fault[2])} addr={hex(fault[1])} — post-write, harmless)" if fault else ""))

print(f"\nRESULT: {'ALL PASS' if FAIL == 0 else str(FAIL) + ' FAILURES'}")
sys.exit(1 if FAIL else 0)
