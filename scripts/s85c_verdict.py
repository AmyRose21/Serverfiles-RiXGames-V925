#!/usr/bin/env python3
"""S85c — dissect 0x43F2B0 verdict: hash fn 0x43C780, transform 0x43E4B0,
pair ctor 0x43ACB0, accumulator 0x441D20, and the final AL of 0x43F2B0.
Also: which table entries does 0x43F2B0 reference (esp. Bin\\Buddy2.dll)?"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
BASE = 0x400000
data = open(f"{R}/rix.exe", "rb").read()
pe = pefile.PE(f"{R}/rix.exe")
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else f"ORD{imp.ordinal}"
        iat[imp.address] = f"{dll}!{nm}"

def rva_str(rva):
    end = data.find(b"\x00", rva)
    if end < 0: end = rva + 64
    return data[rva:end].decode(errors="replace")

# known table strings -> labels
tbl_labels = {}
for off, lbl in [(0x201334,"HASH amp11lib"), (0x201358,"PATH Bin\\amp11lib.dll"),
                 (0x201368,"HASH Buddy2?"), (0x20138C,"PATH Buddy2?")]:
    tbl_labels[BASE+off] = f"{lbl} ({rva_str(off)!r})"

def dis(off, length, title, mark=(), annotate_tbl=False):
    print(f"\n=== {title} ===")
    pos = 0
    lines = []
    while pos < length:
        got = 0
        for insn in md.disasm(data[off + pos: off + length], BASE + off + pos):
            ann = ""
            if insn.mnemonic in ("call", "jmp") and "dword ptr [0x" in insn.op_str:
                try:
                    va = int(insn.op_str.split("[")[1].rstrip("]"), 16)
                    if va in iat:
                        ann = f"   ; {iat[va]}"
                except Exception:
                    pass
            if insn.mnemonic == "push" and insn.op_str.startswith("0x"):
                try:
                    v = int(insn.op_str, 16)
                    if v in tbl_labels and annotate_tbl:
                        ann = f"   ; {tbl_labels[v]}"
                    elif 0x601000 <= v < 0x601760:
                        s = rva_str(v - BASE)
                        if s and len(s) >= 4 and all(32 <= ord(c) < 127 for c in s[:44]):
                            ann = f'   ; "{s[:44]}"'
                except Exception:
                    pass
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            lines.append(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0:
            pos += 1
        else:
            pos += got
    return lines

# 1) full 0x43F2B0 — find ret and the verdict
lines = dis(0x3F2B0, 0x1100, "fn 0x43F2B0 FULL (second check)", annotate_tbl=True)
# print only lines with table refs, calls, ret, or test/jcc near the end
print("--- filtered: pushes of table strings / calls / ret / test al ---")
for ln in lines:
    low = ln.lower()
    if ("ret" in low and "ret" in ln.split()[2:3][0] if len(ln.split())>2 else False):
        pass
    keep = False
    if '"; ' in ln or "<<<" in ln:
        keep = True
    if ln.strip().split()[2] in ("ret","retn") if len(ln.strip().split())>2 else False:
        keep = True
    if " test " in ln or " cmp " in ln or " set" in low or " movzx" in low:
        if "al" in ln or "eax" in ln or "[ebp" in ln:
            keep = True
    if keep:
        print(ln)

# 2) the hash function 0x43C780
dis(0x3C780, 0x1D0, "fn 0x43C780 (per-file hash compute)")

# 3) the expected transform 0x43E4B0
dis(0x3E4B0, 0x100, "fn 0x43E4B0 (expected transform)")
