#!/usr/bin/env python3
"""S106 part 4: disassemble the open-method crypto derivation chain so we can
emulate it in unicorn:
  0x361c8210 (2,2,0,ctx)      cipher descriptor init
  0x361c5630 (key,0x10,ctx)   key schedule
  0x361ca360 (obj,0x110)      272-byte stream object init (thiscall)
  0x361c90c0 (ctx,str,0xf0,..) keystring expansion
  0x361c9370 (ctx,obj,..)     final key derivation
  0x361f8bc0                  validation
  0x361fcb10                  per-block cipher ctx creation (read path)
  0x3621c98c                  helper used before 0x361fcb10
  0x3621c0c4                  allocator (check purity)
"""
import capstone
import pefile

ENG = "/home/z/my-project/uploads-1085/game1085/Bin/engine.dll"
OUT = "/home/z/my-project/rakion-work/s106_cipher"
pe = pefile.PE(ENG)
BASE = pe.OPTIONAL_HEADER.ImageBase
DATA = pe.__data__
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(rva))


def disasm(rva, name, maxn=500):
    off = rva2off(rva)
    code = DATA[off:off + 0x3000]
    out = [f"==== {name} @ rva {rva:#x} (VA {BASE + rva:#x}) ===="]
    n = 0
    for ins in md.disasm(code, BASE + rva):
        out.append(f"{ins.address:08x}  {ins.bytes.hex():<22} {ins.mnemonic} {ins.op_str}")
        n += 1
        if ins.mnemonic == "int3" and n > 8:
            out.append(f"-- end after {n} --")
            break
        if n >= maxn:
            out.append("-- maxn --")
            break
    return "\n".join(out)


parts = [
    disasm(0x1C8210, "cipher_init_0x361C8210"),
    disasm(0x1C5630, "key_sched_0x361C5630"),
    disasm(0x1CA360, "obj_init_0x361CA360_thiscall"),
    disasm(0x1C90C0, "keystring_expand_0x361C90C0"),
    disasm(0x1C9370, "derive_0x361C9370"),
    disasm(0x1F8BC0, "validate_0x361F8BC0"),
    disasm(0x1FCB10, "blockctx_0x361FCB10"),
    disasm(0x21C98C, "helper_0x3621C98C"),
    disasm(0x21C0C4, "alloc_0x3621C0C4"),
]
with open(f"{OUT}/derivation_chain.txt", "w") as f:
    f.write("\n\n".join(parts))
print("written", len(parts), "sections")
