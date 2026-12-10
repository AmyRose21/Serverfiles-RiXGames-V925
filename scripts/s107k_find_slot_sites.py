#!/usr/bin/env python3
"""
S107k — Locate the REAL [reg+0x3920] (creature-slot field, 1085 layout) sites
inside the ported .exp2 functions, by linear disassembly of every ported
function using portmap-v58.json (fn_new + fn_ends give true boundaries).

Output: the exact list of 4-byte displacement positions to patch 0x3920->0x38AC
plus the containing instruction, verified by decode.
"""
import pefile
import capstone
import json
import struct

DLL = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"
PM = "/home/z/my-project/Serverfiles-RiXGames-V925/portmap-v58.json"

pe = pefile.PE(DLL)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()
pm = json.load(open(PM))

exp2 = None
for s in pe.sections:
    if s.Name.startswith(b".exp2"):
        exp2 = s
TAIL_OFF = exp2.PointerToRawData
TAIL_RVA = exp2.VirtualAddress

fn_new = {int(k, 16) if isinstance(k, str) else int(k): int(v, 16) if isinstance(v, str) else int(v)
          for k, v in pm["fn_new"].items()}          # KEY = 1085 VA, VALUE = new plain RVA
fn_ends = {int(k, 16) if isinstance(k, str) else int(k): int(v, 16) if isinstance(v, str) else int(v)
           for k, v in pm["fn_ends"].items()}        # KEY = 1085 VA, VALUE = 1085 end VA
# lengths are preserved by the port: len = end_va - src_va; new_end = new_rva + len

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def rva_to_off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

sites = []      # list of dicts: new_rva, file_off, disp_off, insn text, old, new
errors = 0
total_fns = 0
for src_va, new_rva in sorted(fn_new.items(), key=lambda kv: kv[1]):
    end_va = fn_ends.get(src_va)
    if end_va is None or end_va <= src_va:
        end_va = src_va + 0x2000
    length = end_va - src_va
    end_rva = new_rva + length
    total_fns += 1
    start_off = rva_to_off(new_rva)
    end_off = rva_to_off(end_rva)
    if start_off is None or end_off is None or start_off >= end_off:
        continue
    code = data[start_off:end_off]
    try:
        for ins in md.disasm(code, base + new_rva):
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM:
                    if (op.mem.disp & 0xFFFFFFFF) == 0x3920 and op.mem.base != capstone.x86.X86_REG_INVALID and op.mem.base != 0:
                        disp_file_off = start_off + (ins.address - (base + new_rva)) + ins.bytes.index(struct.pack("<I", 0x3920))
                        sites.append({
                            "src1085_rva": hex(src_rva),
                            "new_rva": hex(new_rva),
                            "va": hex(ins.address),
                            "file_off": disp_file_off,
                            "insn": f"{ins.mnemonic} {ins.op_str}",
                            "bytes": ins.bytes.hex(),
                            "index_reg": op.mem.index != 0,
                        })
                        break
    except Exception as ex:
        errors += 1

print(f"functions scanned: {total_fns}  (decode errors: {errors})")
print(f"REAL [reg+0x3920] sites found: {len(sites)}")
for s in sites:
    flag = "  <<< INDEXED (skip?)" if s["index_reg"] else ""
    print(f"  {s['va']}  {s['insn']:50} [{s['bytes']}] src1085={s['src1085_rva']} file_off={hex(s['file_off'])}{flag}")

# sanity: also confirm 0 real [reg+0x38AC] sites (the target field is free)
sites2 = []
for src_va, new_rva in sorted(fn_new.items(), key=lambda kv: kv[1]):
    end_va = fn_ends.get(src_va)
    length = (end_va - src_va) if end_va and end_va > src_va else 0x2000
    end_rva = new_rva + length
    start_off = rva_to_off(new_rva)
    end_off = rva_to_off(end_rva)
    if start_off is None or end_off is None or start_off >= end_off:
        continue
    code = data[start_off:end_off]
    try:
        for ins in md.disasm(code, base + new_rva):
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and (op.mem.disp & 0xFFFFFFFF) == 0x38AC and op.mem.base not in (capstone.x86.X86_REG_INVALID, 0):
                    sites2.append(f"{hex(ins.address)}  {ins.mnemonic} {ins.op_str}")
                    break
    except Exception:
        pass
print(f"\nreal [reg+0x38AC] sites (must be 0): {len(sites2)}")
for s in sites2[:10]:
    print("  ", s)

json.dump(sites, open("/home/z/my-project/rakion-work/s107_slot_sites.json", "w"), indent=1)
print("\nsite list saved.")
