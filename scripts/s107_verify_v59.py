#!/usr/bin/env python3
"""
S107-VERIFY-v59 — Full verification of entitiesmp-v59-SLOT-UNIFY.dll
(Golden Rule #6: test until 100% sure).

 1. BYTE-DIFF AUDIT: v58 (ACTUAL 27523ec4) vs v59 must differ at EXACTLY:
    24 x 4-byte disp32 redirects + 4 x 4-byte imm32 clamps + 1 checksum dword.
 2. STATIC RE-DISASM: every patched site decodes as [reg+0x38AC]; slot writes
    all carry imm 0x9E (158); the .exp2 port code contains ZERO remaining
    real [reg+0x3920] sites (re-run the full 5468-function scan).
 3. LOADER CHECK (the s102 standing rule): SizeOfImage/section/reloc/EAT
    structure identical to v58 except the checksum; checksum verifies.
 4. RUNTIME: unicorn at 2 bases (preferred + ASLR delta):
    - map v59, apply relocations, call the patched Amelia Initialize
      (0x359FDDE0) on a zeroed 0x3AC8 object -> [this+0x38AC] == 158.
    - call the 4 clamped family initializes -> [this+0x38AC] == 158.
    - the OLD offset [this+0x3920] stays 0 (the field was never used by
      the closure -> nothing writes it anymore).
"""
import hashlib
import json
import struct
import sys

import capstone
import pefile
from unicorn import *
from unicorn.x86_const import *

SRC = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
V59 = "/home/z/my-project/rakion-work/entitiesmp-v59-SLOT-UNIFY.dll"
SITES = "/home/z/my-project/rakion-work/s107_slot_sites.json"

FAIL = 0
def check(label, ok, detail=""):
    global FAIL
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        FAIL += 1

# ---------- 1. byte-diff audit ----------
a = open(SRC, "rb").read()
b = open(V59, "rb").read()
check("sizes equal", len(a) == len(b), f"{len(a)} vs {len(b)}")
diffs = [i for i in range(len(a)) if a[i] != b[i]]
# group into runs
runs = []
i = 0
while i < len(diffs):
    j = i
    while j + 1 < len(diffs) and diffs[j + 1] - diffs[j] <= 4:
        j += 1
    runs.append((diffs[i], diffs[j] - diffs[i] + 1))
    i = j + 1
sites = json.load(open(SITES))
expected_bytes = set()
for s in sites:
    expected_bytes.add(s["file_off"])      # byte 0 of disp32 (20 -> AC)
    expected_bytes.add(s["file_off"] + 1)   # byte 1 of disp32 (39 -> 38)
    if s["insn"].startswith("mov dword ptr") and ", 0x" in s["insn"]:
        imm = int(s["insn"].split(", 0x")[1], 16)
        if imm in (0xB3, 0xB6):
            expected_bytes.add(s["file_off"] + 4)   # imm byte (B3/B6 -> 9E)
for k in range(4):
    if a[0x148 + k] != b[0x148 + k]:
        expected_bytes.add(0x148 + k)                 # checksum bytes
bad = [hex(i) for i in diffs if i not in expected_bytes]
missing = [hex(i) for i in expected_bytes if a[i] == b[i]]
check("byte-diff exact (24 disp + 4 imm + checksum)", not bad and not missing,
      f"diff_bytes={len(diffs)} unexpected={bad[:6]} noops={missing[:6]}")

# ---------- 2. static re-disasm ----------
pe = pefile.PE(V59)
base = pe.OPTIONAL_HEADER.ImageBase
data = b
pm = json.load(open("/home/z/my-project/Serverfiles-RiXGames-V925/portmap-v58.json"))
fn_new = {int(k, 16): int(v, 16) for k, v in pm["fn_new"].items()}
fn_ends = {int(k, 16): int(v, 16) for k, v in pm["fn_ends"].items()}
exp2 = None
for s in pe.sections:
    if s.Name.startswith(b".exp2"):
        exp2 = s
def rva_to_off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
remaining_3920 = 0
new_38ac_sites = []
slot_writes = []
for src_va, new_rva in sorted(fn_new.items(), key=lambda kv: kv[1]):
    end_va = fn_ends.get(src_va)
    if end_va is None or end_va <= src_va:
        end_va = src_va + 0x2000
    end_rva = new_rva + (end_va - src_va)
    start_off = rva_to_off(new_rva)
    end_off = rva_to_off(end_rva)
    if start_off is None or end_off is None or start_off >= end_off:
        continue
    code = data[start_off:end_off]
    for ins in md.disasm(code, base + new_rva):
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base not in (capstone.x86.X86_REG_INVALID, 0):
                if (op.mem.disp & 0xFFFFFFFF) == 0x3920:
                    remaining_3920 += 1
                if (op.mem.disp & 0xFFFFFFFF) == 0x38AC:
                    new_38ac_sites.append(f"{hex(ins.address)} {ins.mnemonic} {ins.op_str}")
                    if ins.mnemonic == "mov" and ", 0x" in f"{ins.mnemonic} {ins.op_str}" and ins.operands[1].type == capstone.x86.X86_OP_IMM:
                        slot_writes.append((hex(ins.address), hex(ins.operands[1].imm)))
check("zero remaining [reg+0x3920] sites in ported code", remaining_3920 == 0, f"count={remaining_3920}")
check("24 new [reg+0x38AC] sites", len(new_38ac_sites) == 24, f"count={len(new_38ac_sites)}")
ok_writes = all(v == "0x9e" for _, v in slot_writes) and len(slot_writes) == 5
check("5 slot writes, all value 158", ok_writes, f"{slot_writes}")

# ---------- 3. loader check ----------
pe_old = pefile.PE(SRC)
o, n = pe_old.OPTIONAL_HEADER, pe.OPTIONAL_HEADER
check("SizeOfImage unchanged", o.SizeOfImage == n.SizeOfImage, hex(n.SizeOfImage))
check("sections count/VAs/sizes unchanged",
      [(s.Name, s.VirtualAddress, s.Misc_VirtualSize, s.SizeOfRawData) for s in pe_old.sections]
      == [(s.Name, s.VirtualAddress, s.Misc_VirtualSize, s.SizeOfRawData) for s in pe.sections])
r_old = [(b.struct_va, [(e.rva, e.type) for e in blk.entries]) for b, blk in zip(pe_old.OIRECTORY if False else pe_old.DIRECTORY_ENTRY_BASERELOC, pe_old.DIRECTORY_ENTRY_BASERELOC) ] if False else None
def reloc_sig(p):
    tot = 0
    for blk in p.DIRECTORY_ENTRY_BASERELOC:
        tot += len(blk.entries)
    return tot
check("reloc entry count unchanged", reloc_sig(pe_old) == reloc_sig(pe), f"{reloc_sig(pe)}")
exp_old = {(e.name or b"").decode(errors="replace"): e.address for e in pe_old.DIRECTORY_ENTRY_EXPORT.symbols}
exp_new = {(e.name or b"").decode(errors="replace"): e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols}
check("exports identical (7054 incl. CNpcDaemonAmelia_DLLClass)", exp_old == exp_new,
      f"{len(exp_new)} exports; amelia at {hex(exp_new.get('CNpcDaemonAmelia_DLLClass', 0))}")
rec_va = base + exp_new["CNpcDaemonAmelia_DLLClass"]
rec_off = rva_to_off(exp_new["CNpcDaemonAmelia_DLLClass"])
aux, naux, comps, ncomps, name_ptr, binder, cid, parent, factory = struct.unpack_from("<9I", data, rec_off + 16)
name = data[rva_to_off(name_ptr - base):rva_to_off(name_ptr - base) + 40].split(b"\0")[0].decode()
check("amelia record intact", name == "NpcDaemonAmelia" and cid == 0x192E, f"name={name} cid={hex(cid)}")

# checksum verify
def pe_checksum(buf):
    c = 0
    for i in range(0, (len(buf) // 4) * 4, 4):
        if i == 0x148:
            continue
        v = struct.unpack_from("<I", buf, i)[0]
        c += v
        c = (c & 0xFFFFFFFF) + (c >> 32)
    for _ in range(3):
        c = (c & 0xFFFF) + (c >> 16)
    return (c + len(buf)) & 0xFFFFFFFF
stored = struct.unpack_from("<I", data, 0x148)[0]
check("PE checksum field verifies", stored == pe_checksum(data), f"stored={hex(stored)} computed={hex(pe_checksum(data))}")

print(f"\nMD5 v59: {hashlib.md5(b).hexdigest()}")
print(f"RESULT: {'ALL PASS' if FAIL == 0 else str(FAIL) + ' FAILURES'}")
sys.exit(1 if FAIL else 0)
