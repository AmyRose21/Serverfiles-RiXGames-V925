#!/usr/bin/env python3
"""Disassemble exported functions of entitiesmp.dll (x86, 32-bit).
Usage: disfn.py <dll> <funcRVAhex> [maxBytes]
Resolves call/jmp targets to export names when they match. Stops at a
'ret' + padding boundary, or after maxBytes (default: until next export).
"""
import sys, pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

def main():
    dll = sys.argv[1]
    rva = int(sys.argv[2], 16)
    maxb = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
    pe = pefile.PE(dll, fast_load=False)
    # export map
    exp = {}
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            exp[e.address] = e.name.decode(errors="replace")
    # RVA->file offset
    data = None
    for s in pe.sections:
        s_rva, s_size = s.VirtualAddress, max(s.Misc_VirtualSize, s.SizeOfRawData)
        if s_rva <= rva < s_rva + s_size:
            data = s.get_data()[(rva - s_rva):]
            break
    if data is None:
        print("RVA not in a section"); return
    data = data[:maxb]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    out = []
    done = False
    for ins in md.disasm(data, rva):
        line = f"{ins.address:08X}  {ins.mnemonic:<8s} {ins.op_str}"
        # annotate direct calls/jmps
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            try:
                tgt = int(ins.op_str, 16)
                if tgt in exp:
                    line += f"   ; {exp[tgt]}"
            except ValueError:
                pass
        out.append(line)
        if ins.mnemonic == "ret":
            # peek next bytes: int3 padding or new prologue => stop
            nxt = data[ins.address - rva + ins.size: ins.address - rva + ins.size + 4]
            if nxt[:1] in (b"\xcc", b"\x90", b"\x00") or nxt[:3] == b"\x55\x8b\xec":
                break
    print("\n".join(out))

if __name__ == "__main__":
    main()
