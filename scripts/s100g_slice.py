#!/usr/bin/env python3
"""S100g: backward slice - find the CChunkID constant source for each
ExpectID_t call. Pattern: mov eax,[const_dword] / mov cl,[const_byte] then
mov [ebp-X],eax / mov [ebp-X+4],cl then lea reg,[ebp-X]; push reg; call."""
import pefile, capstone

DLL = "/home/z/my-project/repo/engine.dll"
pe = pefile.PE(DLL, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

SITES = [
    (0x2B657, "fn0x2B610 (after CAnimData::DeleteAnimation)"),
    (0x2BD7C, "fn0x2BD30 (after CAnimObject::GetFramesInCurrentAnim)"),
    (0x3210A, "operator>>(CTStream&,CTFileName&)"),
    (0x40BB4, "fn0x40B00 a"), (0x40C13, "fn0x40B00 b"),
    (0x412F6, "fn0x412B0 a"), (0x41380, "fn0x412B0 b"),
    (0x41435, "fn0x413F0"),
    (0x41561, "fn0x414B0 a"), (0x415D4, "fn0x414B0 b"),
    (0x41CE6, "fn0x41CA0 a"), (0x41E00, "fn0x41CA0 b"),
    (0x41EC6, "fn0x41E80 a"), (0x41F2B, "fn0x41E80 b"), (0x41F65, "fn0x41E80 c"),
    (0x4200F, "fn0x41E80 d"), (0x42114, "fn0x41E80 e"),
    (0x421E3, "fn0x421A0 a"), (0x42266, "fn0x421A0 b"),
    (0x42336, "fn0x422F0"),
    (0x42963, "fn0x42920 a"), (0x429E7, "fn0x42920 b"), (0x42A88, "fn0x42920 c"),
    (0x42B27, "fn0x42920 d"),
    (0x42BEA, "fn0x42B90 a"), (0x42C3B, "fn0x42B90 b"), (0x42D55, "fn0x42B90 c"),
    (0x4CCA5, "CTStream::ReadFullChunk_t"),
    (0x4E378, "ReadDictionary a"), (0x4E3E0, "ReadDictionary b"),
    (0x4FEFB, "DictReadBegin a"), (0x4FFCC, "DictReadBegin b"),
]

for call, label in SITES:
    start = call - 0x50
    insns = list(md.disasm(data[start:call+5], start))
    const_pairs = []
    # collect imm memory loads
    for i in insns:
        if i.mnemonic == "mov" and len(i.operands) == 2:
            dst, src = i.operands
            if src.type == capstone.x86.X86_OP_MEM and src.mem.base == 0 and src.mem.index == 0:
                va = src.mem.disp & 0xFFFFFFFF
                if ib <= va < ib + 0x40F000:
                    off = va - ib
                    raw = data[off:off+5]
                    s = raw[:4].decode("ascii", "replace")
                    const_pairs.append((va, s, raw[4]))
    ids = " | ".join(f'"{s}"(+{b})' for va, s, b in const_pairs)
    print(f'{label}: call+0x{call:06X}  consts: {ids if ids else "(none in window)"}')
