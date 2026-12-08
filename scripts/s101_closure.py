#!/usr/bin/env python3
"""S101: transitive closure of the DaemonAmelia-family code in the 1085 DLL.

Entry points: family vtable slots, handler fns, factories, SetDefaultProperties.
Rules:
  - a function that exists in the 925 BY EXPORT NAME -> RETARGET (not copied)
  - a function not exported (or family-specific) -> COPY + recurse into its calls
Also collects: import calls (IAT), absolute data refs (VA into .rdata/.data),
vtable immediates, and estimates the copy size.
"""
import struct

import capstone
import pefile

A = "/home/z/my-project/rakion-work/game1085/Bin/entitiesmp.dll"
B = "/home/z/my-project/rakion-work/repo/entitiesmp.dll"

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True


def load(path):
    pe = pefile.PE(path, fast_load=True)
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    base = pe.OPTIONAL_HEADER.ImageBase
    raw = open(path, "rb").read()
    secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Name.decode().rstrip("\x00")) for s in pe.sections]
    ex_by_rva = {}
    ex_by_name = {}
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            n = e.name.decode("latin-1")
            ex_by_rva[e.address] = n
            ex_by_name[n] = e.address
    return dict(pe=pe, base=base, raw=raw, secs=secs, by_rva=ex_by_rva, by_name=ex_by_name)


def rva2raw(secs, rva):
    for va, vsz, ro, rsz, name in secs:
        if va <= rva < va + vsz:
            off = ro + (rva - va)
            return (off, name) if off < ro + rsz else (None, name)
    return None, None


x = load(A)  # 1085
y = load(B)  # 925
base = x["base"]
TEXT_HI = base + 0x1000 + next(s for s in x["secs"] if s[0] == 0x1000)[3]

# family entry points
family_fns = set()
# factories
for f in (0x1E0F20, 0x1E1300, 0x1E3890):
    family_fns.add(f)
# SetDefaultProperties (the 3 Daemon ones)
for f in (0x1E0C10, 0x1E0FF0, 0x1E13D0):
    family_fns.add(f)
# vtable slots of the 3 Daemon classes
for vt in (0x5CCDEC, 0x5CD104, 0x5CCAF4):
    o, _ = rva2raw(x["secs"], vt)
    if o is None:
        continue
    for i in range(220):
        fp = struct.unpack_from("<I", x["raw"], o + 4 * i)[0]
        if fp == 0:
            break
        if base + 0x1000 <= fp < TEXT_HI:
            family_fns.add(fp - base)
# handler fns of DaemonAmeliaBase (26 entries, 16B stride: fn at +8)
o, _ = rva2raw(x["secs"], 0x754C70)
for i in range(53 // 2):
    fn = struct.unpack_from("<I", x["raw"], o + 16 * i + 8)[0]
    if base + 0x1000 <= fn < TEXT_HI:
        family_fns.add(fn - base)

print(f"entry points: {len(family_fns)}")

# classify: shared (exists in 925 by export name) vs unique
shared = {}
unique = set()
for f in family_fns:
    n = x["by_rva"].get(f)
    if n and n in y["by_name"]:
        shared[n] = (f, y["by_name"][n])
    else:
        unique.add(f)
print(f"shared with 925 (retarget): {len(shared)}   unique (copy): {len(unique)}")

# transitive closure of unique functions
def disasm_fn(rva, limit=0x10000):
    o, _ = rva2raw(x["secs"], rva)
    if o is None:
        return []
    code = x["raw"][o : o + limit]
    return list(md.disasm(code, base + rva))

def fn_end(ins_list, fn_rva):
    """End = first ret OR tail-jmp out of the fn OR int3 padding run."""
    if not ins_list:
        return None
    end = None
    for i, ins in enumerate(ins_list):
        if ins.mnemonic == "ret":
            end = ins.address + len(ins.bytes) - base
            break
        if ins.mnemonic == "jmp":
            if ins.op_str.startswith("0x"):
                tgt = int(ins.op_str, 16) - base
                if not (fn_rva <= tgt < fn_rva + 0x10000) or tgt < fn_rva:
                    end = ins.address + len(ins.bytes) - base
                    break
            else:
                # indirect jmp (import thunk ff 25) = terminal
                end = ins.address + len(ins.bytes) - base
                break
    if end is None:
        end = ins_list[-1].address + len(ins_list[-1].bytes) - base
    # include int3 padding
    e = end
    while True:
        o2, _ = rva2raw(x["secs"], e)
        if o2 is None or o2 >= len(x["raw"]) or x["raw"][o2] != 0xCC:
            break
        e += 1
    return e

calls = {}       # fn -> list of (target_rva, kind, detail)
data_refs = {}   # fn -> set of VA (rdata/data)
iat_refs = {}    # fn -> set of IAT slot VA (1085's)
vt_imms = {}     # fn -> set of vtable VA

to_visit = set(unique)
seen = set()
while to_visit:
    f = to_visit.pop()
    if f in seen:
        continue
    seen.add(f)
    ins_list = disasm_fn(f)
    # bound the function: stop at first ret + padding (approx)
    bounded = []
    for ins in ins_list:
        bounded.append(ins)
        if ins.mnemonic == "ret":
            break
    calls[f] = []
    data_refs[f] = set()
    iat_refs[f] = set()
    vt_imms[f] = set()
    for ins in bounded:
        # direct calls/jumps rel32
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            tgt = int(ins.op_str, 16)
            trva = tgt - base
            if 0x1000 <= trva < TEXT_HI - base:
                calls[f].append((trva, "call"))
                n = x["by_rva"].get(trva)
                if n and n in y["by_name"]:
                    shared.setdefault(n, (trva, y["by_name"][n]))
                elif trva not in seen:
                    to_visit.add(trva)
        # indirect call [mem] — IAT thunk style: call dword ptr [0x354xxxxx]
        if ins.mnemonic == "call" and ins.op_str.startswith("dword ptr [0x"):
            va = int(ins.op_str.split("[")[1].rstrip("]"), 16)
            iat_refs[f].add(va)
        # immediates that look like VAs
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_IMM:
                v = op.imm & 0xFFFFFFFF
                if v == (v & 0xFFFFFFFF) and base <= v < base + 0xC25000 and ins.mnemonic != "call":
                    # absolute reference (vtable imm / data ptr / string)
                    r = v - base
                    o2, secname = rva2raw(x["secs"], r)
                    if secname in (".rdata", ".data"):
                        data_refs[f].add(v)
                        vt_imms[f].add(v)
        # memory operand absolute: mov eax, dword ptr [0x35xxxxx]
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base == 0 and op.mem.index == 0:
                va = op.mem.disp & 0xFFFFFFFF
                if base <= va < base + 0xC25000:
                    data_refs[f].add(va)

unique_final = seen
print(f"\nclosure: {len(unique_final)} unique functions to copy")
print(f"shared functions referenced (retarget): {len(shared)}")

# size estimate
total = 0
ends = {}
for f in sorted(unique_final):
    ins_list = disasm_fn(f)
    if not ins_list:
        continue
    e = fn_end(ins_list, f)
    if e is None:
        continue
    ends[f] = e
    total += e - f
print(f"estimated code bytes: {total:,}")
big = sorted(((ends[f] - f, f) for f in ends), reverse=True)[:15]
print("largest functions:", [(hex(f), sz) for sz, f in big])

# import analysis: which IAT slots does the family use?
import capstone.x86  # noqa
all_iat = set()
for f, slots in iat_refs.items():
    all_iat |= slots
print(f"\nIAT slots referenced (1085 VAs): {len(all_iat)}")

# data refs census
all_data = set()
for f, refs in data_refs.items():
    all_data |= refs
rdata_refs = [v for v in all_data if rva2raw(x["secs"], v - base)[1] == ".rdata"]
data_sec_refs = [v for v in all_data if rva2raw(x["secs"], v - base)[1] == ".data"]
print(f"data refs: {len(all_data)} total, {len(rdata_refs)} .rdata, {len(data_sec_refs)} .data")
