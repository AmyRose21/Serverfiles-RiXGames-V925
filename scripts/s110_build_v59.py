#!/usr/bin/env python3
"""
S110-BUILD — Rebuild v59 (SLOT-UNIFY) on the user's ACTUAL entitiesmp.dll
(repo = md5 27523ec4... = the module that was running in the crashing client,
proven: 24 [reg+0x3920] sites, 0 [reg+0x38AC]).

Lineage test: the output MUST be md5 b6fc815fa69852da8e3ae23c6c6ec8bc
(the v59 recorded in TABLA-MD5-versiones.txt, originally built by S107 on
this same base). Matching = the delivered fix is byte-exact for the user's
binary and re-deliverable as-is.
"""
import hashlib, json, struct, sys
import pefile, capstone

REPO = "/home/z/my-project/repo"
SRC = f"{REPO}/entitiesmp.dll"
OUT = "/home/z/my-project/download/entitiesmp-v59-SLOT-UNIFY.dll"
SITES_OUT = "/home/z/my-project/repo/scripts/s110_slot_sites.json"

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

pe = pefile.PE(SRC)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(SRC, "rb").read()
pm = json.load(open(f"{REPO}/portmap-v58.json"))
fn_new = {int(k, 16): int(v, 16) for k, v in pm["fn_new"].items()}
fn_ends = {int(k, 16): int(v, 16) for k, v in pm["fn_ends"].items()}

def rva_to_off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

# ---- regenerate the site list (same algorithm as S107's s107k script) ----
sites = []
for src_va, new_rva in sorted(fn_new.items(), key=lambda kv: kv[1]):
    end_va = fn_ends.get(src_va)
    if end_va is None or end_va <= src_va:
        continue
    length = end_va - src_va
    soff, eoff = rva_to_off(new_rva), rva_to_off(new_rva + length)
    if soff is None or eoff is None or soff >= eoff:
        continue
    code = data[soff:eoff]
    for ins in md.disasm(code, base + new_rva):
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base not in (capstone.x86.X86_REG_INVALID, 0):
                if (op.mem.disp & 0xFFFFFFFF) == 0x3920:
                    disp_off = soff + (ins.address - (base + new_rva)) + ins.bytes.index(struct.pack("<I", 0x3920))
                    sites.append({
                        "src1085_rva": hex(src_va),
                        "new_rva": hex(new_rva),
                        "va": hex(ins.address),
                        "file_off": disp_off,
                        "insn": f"{ins.mnemonic} {ins.op_str}",
                        "bytes": ins.bytes.hex(),
                        "index_reg": op.mem.index != 0,
                    })
print(f"regenerated sites: {len(sites)} (S107 recorded 24)")
assert len(sites) == 24, "site count mismatch vs S107!"
json.dump(sites, open(SITES_OUT, "w"), indent=1)

# ---- apply the v59 patch ----
OLD = struct.pack("<I", 0x3920)
NEW = struct.pack("<I", 0x38AC)
CLAMP = {0xB3: 0x9E, 0xB6: 0x9E}
buf = bytearray(data)
n_disp = n_clamp = 0
for s in sites:
    off = s["file_off"]
    assert buf[off:off + 4] == OLD, f"unexpected bytes at {hex(off)}: {buf[off:off+4].hex()}"
    buf[off:off + 4] = NEW
    n_disp += 1
    if s["insn"].startswith("mov dword ptr") and ", 0x" in s["insn"]:
        imm = int(s["insn"].split(", 0x")[1], 16)
        if imm in CLAMP:
            imm_off = off + 4
            cur = struct.unpack_from("<I", buf, imm_off)[0]
            assert cur == imm, f"imm mismatch at {hex(imm_off)}: {cur:#x} vs {imm:#x}"
            struct.pack_into("<I", buf, imm_off, CLAMP[imm])
            n_clamp += 1
print(f"disp32 redirects: {n_disp}   slot-value clamps: {n_clamp}")

def pe_checksum(b):
    c = 0
    for i in range(0, (len(b) // 4) * 4, 4):
        if i == 0x148:
            continue
        c += struct.unpack_from("<I", b, i)[0]
        c = (c & 0xFFFFFFFF) + (c >> 32)
    for _ in range(3):
        c = (c & 0xFFFF) + (c >> 16)
    return (c + len(b)) & 0xFFFFFFFF

struct.pack_into("<I", buf, 0x148, pe_checksum(bytes(buf)))
open(OUT, "wb").write(bytes(buf))
md5 = hashlib.md5(bytes(buf)).hexdigest()
print(f"\nwrote {OUT}")
print(f"md5      : {md5}")
print(f"expected : b6fc815fa69852da8e3ae23c6c6ec8bc")
print(f"LINEAGE  : {'EXACT MATCH — v59 reproduced byte-for-byte' if md5 == 'b6fc815fa69852da8e3ae23c6c6ec8bc' else 'MISMATCH — INVESTIGATE'}")
sys.exit(0 if md5 == "b6fc815fa69852da8e3ae23c6c6ec8bc" else 1)
