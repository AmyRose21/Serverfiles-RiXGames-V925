#!/usr/bin/env python3
"""S85g — compare all 4 call sites of 0x43F2B0 and find where AL is set
inside it; also dump raw bytes to verify alignment."""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
BASE = 0x400000
data = open(f"{R}/rix.exe", "rb").read()
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

iat = {}
pe = pefile.PE(f"{R}/rix.exe")
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else f"ORD{imp.ordinal}"
        iat[imp.address] = f"{dll}!{nm}"

def dis(off, length, title, mark=()):
    print(f"\n=== {title} ===")
    pos = 0
    while pos < length:
        got = 0
        for insn in md.disasm(data[off+pos:off+length], BASE+off+pos):
            ann = ""
            if insn.mnemonic in ("call", "jmp") and "dword ptr [0x" in insn.op_str:
                try:
                    va = int(insn.op_str.split("[")[1].rstrip("]"), 16)
                    if va in iat: ann = f"   ; {iat[va]}"
                except Exception: pass
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0: pos += 1
        else: pos += got

# all four call sites of 0x43F2B0 with generous context
dis(0x27510, 0x60, "call site 2: 0x42753C", mark=(0x42753C,))
dis(0x2A220, 0x60, "call site 3: 0x42A24C", mark=(0x42A24C,))
dis(0x2A830, 0x60, "call site 4: 0x42A857", mark=(0x42A857,))
dis(0x26A80, 0x40, "call site 1: 0x426A9D (raw re-verify)", mark=(0x426A9D,))

# search INSIDE 0x43F2B0..0x43EA08 for instructions that set AL / EAX before
# any ret-like epilogue; specifically look for 'mov al', 'set', 'xor eax,eax',
# 'mov eax' near jumps to the epilogue 0x43EA04/0x43E9DA area.
print("\n=== AL/EAX-setting instructions in 0x43F2B0..0x43EA08 ===")
pos = 0x3F2B0
while pos < 0x3EA08:
    got = 0
    for insn in md.disasm(data[pos:pos+0x60], BASE+pos):
        if insn.mnemonic in ("mov", "movzx", "sete", "setne", "setg", "setl", "xor") and (
                insn.op_str.startswith("al,") or insn.op_str.startswith("eax,") or
                insn.op_str in ("al, al", "eax, eax")):
            print(f"  0x{insn.address:08X}  {insn.mnemonic} {insn.op_str}")
        got += insn.size
    if got == 0: pos += 1
    else: pos += got

# jmps targeting the epilogue region 0x43E9DA..0x43EA08
print("\n=== jmp/call INTO epilogue region 0x43E9DA..0x43EA08 ===")
text = data[0x1000:0x1FD600]
for i in range(len(text)-6):
    op = text[i]
    if op in (0xE8, 0xE9):
        rel = struct.unpack("<i", text[i+1:i+5])[0]
        tgt = BASE + 0x1000 + i + 5 + rel
        if 0x43E9D0 <= tgt <= 0x43EA08:
            print(f"  {'call' if op==0xE8 else 'jmp '} at 0x{BASE+0x1000+i:08X} -> 0x{tgt:08X}")
    # also short jumps EB xx / 7x xx
    if op == 0xEB:
        rel = struct.unpack("<b", text[i+1:i+2])[0]
        tgt = BASE + 0x1000 + i + 2 + rel
        if 0x43E9D0 <= tgt <= 0x43EA08:
            print(f"  jmps at 0x{BASE+0x1000+i:08X} -> 0x{tgt:08X}")
