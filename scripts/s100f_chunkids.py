#!/usr/bin/env python3
"""S100f: For every ExpectID_t call site, extract the expected CChunkID
constant (passed by const-ref = lea/push of a static 5-byte struct) and the
referenced strings -> identify each loader's file format."""
import pefile, capstone

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

SITES = [
    (0x2B610, 0x2B657), (0x2BD30, 0x2BD7C), (0x32080, 0x3210A),
    (0x40B00, 0x40BB4), (0x40B00, 0x40C13), (0x412B0, 0x412F6),
    (0x412B0, 0x41380), (0x413F0, 0x41435), (0x414B0, 0x41561),
    (0x414B0, 0x415D4), (0x41CA0, 0x41CE6), (0x41CA0, 0x41E00),
    (0x41E80, 0x41EC6), (0x41E80, 0x41F2B), (0x41E80, 0x41F65),
    (0x41E80, 0x4200F), (0x41E80, 0x42114), (0x421A0, 0x421E3),
    (0x421A0, 0x42266), (0x422F0, 0x42336), (0x42920, 0x42963),
    (0x42920, 0x429E7), (0x42920, 0x42A88), (0x42920, 0x42B27),
    (0x42B90, 0x42BEA), (0x42B90, 0x42C3B), (0x42B90, 0x42D55),
]

def chunkid_at(va):
    """read the 5-byte CChunkID at a VA in the image"""
    off = va - ib
    if off < 0 or off + 5 > len(data): return None
    return data[off:off+5]

def disasm_window(fn_start, call_rva, back=0x60):
    insns = list(md.disasm(data[call_rva-back:call_rva+8], call_rva-back))
    return insns

def rva_of(op):
    if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_EIP:
        return None
    return None

for fn, call in SITES:
    insns = disasm_window(fn, call)
    # find the push that carries the CChunkID address (imm or lea reg,[addr] then push)
    const_va = None
    lines = []
    for i in insns[-14:]:
        lines.append(f"{i.mnemonic} {i.op_str}")
        if i.mnemonic == "push" and i.operands and i.operands[0].type == capstone.x86.X86_OP_IMM:
            v = i.operands[0].imm
            if ib <= v < ib + 0x40F000:
                const_va = v
    cid = chunkid_at(const_va) if const_va else None
    cid_s = (cid[:4].decode("ascii", "replace") + ("/" + hex(cid[4]) if cid[4] else "")) if cid else "?"
    print(f"fn 0x{ib+fn:08X} call+0x{call-fn:03X}: id@0x{const_va and hex(const_va)} = {cid_s!r}")
    for l in lines[-6:]:
        print(f"    {l}")
    print()
