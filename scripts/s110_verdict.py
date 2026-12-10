#!/usr/bin/env python3
"""
S110 — THE VERDICT SCRIPT for the 2026-12-09 Demon-Amelia crash log.

Answers, against the USER'S ACTUAL binaries (repo entitiesmp.dll md5
27523ec4... = the exact module loaded in the crashing client, proven by
SizeOfImage match on all 4 modules):

  Q1. Does the user's EntitiesMP.dll still carry the v58 slot-field
      dislocation ([reg+0x3920] sites in the ported closure) or was the
      v59 fix ([reg+0x38AC]) installed when the log was captured?
  Q2. Which native functions contain the log's faulting offsets, and what
      do those instructions actually do (are they demand-paging reads, or
      garbage-pointer dereferences from the dislocated slot field)?
  Q3. Same mapping for Engine.dll's hot sites (context confirmation).
"""
import pefile, capstone, json, struct, sys, re

REPO = "/home/z/my-project/repo"
EMP = f"{REPO}/entitiesmp.dll"
ENG = f"{REPO}/engine.dll"
PM  = f"{REPO}/portmap-v58.json"

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def load(path):
    pe = pefile.PE(path)
    data = open(path, "rb").read()
    return pe, data, pe.OPTIONAL_HEADER.ImageBase

def rva_to_off(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def build_export_map(pe):
    """RVA -> mangled name (nearest-export resolution base)."""
    m = {}
    try:
        for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if exp.address and exp.name:
                m.setdefault(exp.address, exp.name.decode("latin1"))
    except Exception:
        pass
    return m

def nearest_fn(expmap, rva):
    best = None
    for addr, name in expmap.items():
        if addr <= rva and (best is None or addr > best[0]):
            best = (addr, name)
    return best

def disasm_at(pe, data, base, rva, back=48, fwd=10):
    """Disassemble a window ending just after rva: backtrack `back` bytes
    (prologue-safe heuristic: try several start offsets, keep the decode
    that reaches rva)."""
    off = rva_to_off(pe, rva)
    if off is None:
        return []
    best = None
    for back_n in range(back, 8, -1):
        start = rva - back_n
        soff = rva_to_off(pe, start)
        if soff is None:
            continue
        code = data[soff:off + fwd * 8]
        ins_list = list(md.disasm(code, base + start))
        # keep the decode whose last instruction covers rva exactly
        idx = None
        for i, ins in enumerate(ins_list):
            if ins.address <= base + rva < ins.address + ins.size:
                idx = i
                break
        if idx is not None:
            best = ins_list[:idx + 1]
            break
    return best or []

# =========================================================================
print("=" * 78)
print("Q1 — v58 (bug) or v59 (fix)?  scan the ported closure for the slot field")
print("=" * 78)
pe, data, base = load(EMP)
pm = json.load(open(PM))
fn_new = {int(k, 16): int(v, 16) for k, v in pm["fn_new"].items()}
fn_ends = {int(k, 16): int(v, 16) for k, v in pm["fn_ends"].items()}

FIELD_1085, FIELD_925 = 0x3920, 0x38AC
hits_3920, hits_38ac = [], []
scanned = 0
for src_va, new_rva in sorted(fn_new.items(), key=lambda kv: kv[1]):
    end_va = fn_ends.get(src_va)
    if end_va is None or end_va <= src_va:
        continue
    length = end_va - src_va
    soff, eoff = rva_to_off(pe, new_rva), rva_to_off(pe, new_rva + length)
    if soff is None or eoff is None or soff >= eoff:
        continue
    scanned += 1
    code = data[soff:eoff]
    for ins in md.disasm(code, base + new_rva):
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base not in (capstone.x86.X86_REG_INVALID, 0) \
               and op.mem.index == 0:
                if (op.mem.disp & 0xFFFFFFFF) == FIELD_1085:
                    hits_3920.append((ins.address - base, f"{ins.mnemonic} {ins.op_str}"))
                elif (op.mem.disp & 0xFFFFFFFF) == FIELD_925:
                    hits_38ac.append((ins.address - base, f"{ins.mnemonic} {ins.op_str}"))
print(f"ported functions scanned: {scanned}")
print(f"[reg+0x3920] sites (v58 DEFECT present): {len(hits_3920)}")
for rva, s in hits_3920[:30]:
    print(f"   RVA 0x{rva:06X}  {s}")
print(f"[reg+0x38AC] sites (v59 fix present) : {len(hits_38ac)}")
for rva, s in hits_38ac[:30]:
    print(f"   RVA 0x{rva:06X}  {s}")

# =========================================================================
print()
print("=" * 78)
print("Q2 — the log's EntitiesMP fault sites, resolved in the user's DLL")
print("=" * 78)
emp_exp = build_export_map(pe)
LOG_EMP = [0x6B9B9, 0x34570C, 0x3ACA79, 0x3ACFB2, 0x3ADCEA, 0x3B501A, 0x3EB94F]
for rva in LOG_EMP:
    fn = nearest_fn(emp_exp, rva)
    print(f"\n--- EntitiesMP.dll+0x{rva:X}  (AV in the log)")
    if fn:
        delta = rva - fn[0]
        try:
            name = pefile.get_import_name  # not used; just pretty-print mangled
        except Exception:
            pass
        print(f"    nearest export: RVA 0x{fn[0]:X} + {delta}  {fn[1]}")
    ins_list = disasm_at(pe, data, base, rva, back=64, fwd=6)
    for ins in ins_list[-12:]:
        mark = " <<< FAULT" if ins.address <= base + rva < ins.address + ins.size else ""
        print(f"    {ins.address - base:#08x}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}{mark}")

# =========================================================================
print()
print("=" * 78)
print("Q3 — Engine.dll hot sites from the log")
print("=" * 78)
pe2, data2, base2 = load(ENG)
eng_exp = build_export_map(pe2)
LOG_ENG = [0x4CA13, 0x4CAC7, 0x4C903, 0x4C972, 0x4C5E3,
           0x168143, 0x168151, 0x168157, 0x167FF8, 0x167F1D, 0x168236, 0x168072,
           0x3000F, 0xF1160, 0x13E1ED, 0x14D666, 0x14DDEC, 0x14E3C0, 0x156CB8]
for rva in LOG_ENG:
    fn = nearest_fn(eng_exp, rva)
    if fn:
        print(f"Engine.dll+0x{rva:X} -> {fn[1]}  (+{rva - fn[0]})")
    else:
        print(f"Engine.dll+0x{rva:X} -> (no export below)")
