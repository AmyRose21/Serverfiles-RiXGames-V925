#!/usr/bin/env python3
"""Batch-disassemble groups of exported functions of entitiesmp.dll.
Usage: batch_dis.py <dll> <out.txt> <substr1> [<substr2> ...]
Dumps every export whose full mangled name contains any substring, each
disassembled (bounded by next export RVA, cap 3000 bytes), with headers.
"""
import sys, pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

CAP = 3000

def main():
    dll, out = sys.argv[1], sys.argv[2]
    subs = sys.argv[3:]
    pe = pefile.PE(dll, fast_load=False)
    # IAT: rva -> (dll, name)
    iat = {}
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        dlln = entry.dll.decode()
        for imp in entry.imports:
            if imp.address and imp.name:
                iat[imp.address] = f"{dlln}!{imp.name.decode(errors='replace')}"
    syms = []
    for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            syms.append((e.address, e.name.decode(errors="replace")))
    syms.sort()
    exp = dict(syms)
    # section bytes
    sec = {}
    for s in pe.sections:
        sec[s.VirtualAddress] = (s.VirtualAddress,
                                  max(s.Misc_VirtualSize, s.SizeOfRawData),
                                  s.get_data())
    def get_bytes(rva, n):
        for base, size, data in sec.values():
            if base <= rva < base + size:
                return data[(rva - base): (rva - base) + n]
        return None
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    lines = []
    for i, (rva, name) in enumerate(syms):
        if not any(su in name for su in subs):
            continue
        nxt = syms[i + 1][0] if i + 1 < len(syms) else rva + CAP
        bound = min(nxt - rva, CAP)
        if bound <= 0:
            continue
        code = get_bytes(rva, bound)
        if code is None:
            continue
        lines.append("")
        lines.append("=" * 78)
        lines.append(f"; {name}   @ RVA {rva:08X}  ({bound} B)")
        lines.append("=" * 78)
        for ins in md.disasm(code, rva):
            l = f"{ins.address:08X}  {ins.mnemonic:<8s} {ins.op_str}"
            if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
                try:
                    t = int(ins.op_str, 16)
                    if t in exp:
                        l += f"   ; {exp[t]}"
                except ValueError:
                    pass
            # indirect call through IAT: "dword ptr [0x354be074]"
            if ins.mnemonic == "call" and "dword ptr [" in ins.op_str:
                try:
                    t = int(ins.op_str.split("[")[1].rstrip("]"), 16)
                    if t in iat:
                        l += f"   ; {iat[t]}"
                except (ValueError, IndexError):
                    pass
            lines.append(l)
            if ins.mnemonic == "ret":
                off = ins.address - rva + ins.size
                nxtb = code[off: off + 4]
                if nxtb[:1] in (b"\xcc", b"\x90", b"\x00") or nxtb[:3] == b"\x55\x8b\xec":
                    break
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"dumped -> {out} ({len(lines)} lines)")

if __name__ == "__main__":
    main()
