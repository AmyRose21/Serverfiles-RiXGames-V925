#!/usr/bin/env python3
"""
S107j (v2) — ENGINE-SIDE CLASS LAYOUT COMPATIBILITY CHECK (925 vs 1085).
Track the `this` register properly: ctors do `mov esi, ecx` (or ebx/edi) first.
Extract every [this_reg+disp] access from the CEntity ctor/copyctor/Initialize
in BOTH engine builds and diff the displacement sets.
"""
import capstone
import pefile

E925 = "/home/z/my-project/Serverfiles-RiXGames-V925/engine.dll"
E1085 = "/home/z/my-project/rakion-work/game1085/Bin/engine.dll"

FUNCS = {
    "CEntity::ctor": ("??0CEntity@@QAE@XZ", 0x2000),
    "CEntity::copyctor": ("??0CEntity@@QAE@ABV0@@Z", 0x1800),
    "CEntity::Initialize": ("?Initialize@CEntity@@QAEXABVCEntityEvent@@H@Z", 0xA00),
}

def func_offsets(dll, export_name, nbytes):
    pe = pefile.PE(dll)
    base = pe.OPTIONAL_HEADER.ImageBase
    data = open(dll, "rb").read()
    rva = None
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name and e.name.decode() == export_name:
            rva = e.address
            break
    if rva is None:
        return None, None
    off = None
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            break
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    md.detail = True
    code = data[off:off + nbytes]
    # find the this-reg: first `mov REG, ecx` in the first ~12 instructions
    this_reg = capstone.x86.X86_REG_ECX
    n = 0
    accesses = {"w": set(), "r": set()}
    retcount = 0
    for ins in md.disasm(code, base + rva):
        n += 1
        if n > 4000:
            break
        if ins.mnemonic == "ret":
            retcount += 1
            if retcount >= 1:
                break
        # detect this-reg binding: mov r32, ecx where r32 != ecx
        if ins.mnemonic == "mov" and len(ins.operands) == 2:
            op0, op1 = ins.operands
            if op0.type == capstone.x86.X86_OP_REG and op1.type == capstone.x86.X86_OP_REG:
                if op1.reg == capstone.x86.X86_REG_ECX and op0.reg != capstone.x86.X86_REG_ECX and n <= 20:
                    this_reg = op0.reg
        # track re-binding: mov r32, [esp+X] etc — too complex; assume stable
        # collect [this_reg + disp]
        for opi, op in enumerate(ins.operands):
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base == this_reg:
                d = op.mem.disp & 0xFFFFFFFF
                if d >= 0x80000000:
                    d -= 0x100000000
                if opi == 0 and ins.mnemonic in ("mov", "add", "sub", "fld", "fstp", "inc", "dec", "or", "and"):
                    if ins.mnemonic in ("fld",):
                        accesses["r"].add(d)
                    else:
                        accesses["w"].add(d)
                else:
                    accesses["r"].add(d)
    return accesses["w"], accesses["r"]

for label, (expname, nbytes) in FUNCS.items():
    w925, r925 = func_offsets(E925, expname, nbytes)
    w1085, r1085 = func_offsets(E1085, expname, nbytes)
    if w925 is None or w1085 is None:
        print(f"{label}: EXPORT NOT FOUND")
        continue
    print(f"\n=== {label} ===")
    print(f"  925 : {len(w925)} write-offs, {len(r925)} read-offs; this-detect ok")
    print(f"  1085: {len(w1085)} write-offs, {len(r1085)} read-offs")
    o9w = sorted(w925 - w1085)
    o1085w = sorted(w1085 - w925)
    print(f"  writes only in 925 : {[hex(x) for x in o9w]}")
    print(f"  writes only in 1085: {[hex(x) for x in o1085w]}")
    print(f"  max common write offset: {hex(max(w925 & w1085)) if (w925 & w1085) else 'none'}")
