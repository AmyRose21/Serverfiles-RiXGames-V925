#!/usr/bin/env python3
"""S100i: disassemble the team-branch regions in CNpcBase main handlers."""
import pefile, capstone

DLL = "/home/z/my-project/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def win(rva, back, fwd, label):
    print(f"\n===== {label} (0x{ib+rva:08X} +/-) =====")
    insns = list(md.disasm(data[rva-back:rva+fwd], rva-back))
    for i in insns:
        b = " ".join(f"{x:02X}" for x in i.bytes)
        tgt = ""
        if i.mnemonic in ("call", "jmp", "je", "jne", "jz", "jnz") :
            pass
        print(f"0x{i.address:08X}: {b:<20} {i.mnemonic} {i.op_str}")

# LocalEntityMain_01 team branch
win(0x174456, 0x50, 0xB0, "LocalEntityMain_01 @ IsRedTeam call")
# RemoteEntityMain_01 team branch
win(0x1751CF, 0x50, 0xB0, "RemoteEntityMain_01 @ IsRedTeam call")
