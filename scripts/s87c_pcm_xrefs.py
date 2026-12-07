#!/usr/bin/env python3
"""S87c — PrintChatMessage xrefs inside engine.dll + rix.exe engine imports.

Goals:
  1. find every call site of ?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z
     (VA 0x36122B50) -> the RECEIVE/display path and its argument semantics;
  2. dump rix.exe's imports from Engine.dll looking for chat/session symbols
     (candidate IAT capture points for the CSessionState instance);
  3. dump the server echo frame format constants (PacketWriter WriteCString).
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ENG = "/home/z/my-project/repo/engine.dll"
RIX = "/home/z/my-project/repo/rix.exe"

pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(ENG, "rb").read()

exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode(errors="replace")
name_by_rva = {r: n for n, r in ((n, r) for r, n in exports.items())}

text = None
for s in pe.sections:
    if s.Name.rstrip(b"\0") == b".text":
        text = s
        break
TEXT_RVA = text.VirtualAddress
TEXT_OFF = text.PointerToRawData
TEXT_SZ = text.SizeOfRawData
print(f"engine .text RVA=0x{TEXT_RVA:X} size=0x{TEXT_SZ:X}")

PCM_VA = base + 0x122B50
print(f"PrintChatMessage VA = 0x{PCM_VA:08X}")

# ---- 1. scan .text for E8/E9 rel32 calls to PrintChatMessage ------------
md = Cs(CS_ARCH_X86, CS_MODE_32)
hits = []
buf = data[TEXT_OFF:TEXT_OFF + TEXT_SZ]
for i in range(len(buf) - 5):
    if buf[i] in (0xE8, 0xE9):
        rel = int.from_bytes(buf[i + 1:i + 5], "little", signed=True)
        tgt = base + TEXT_RVA + i + 5 + rel
        if tgt == PCM_VA:
            hits.append((TEXT_RVA + i, buf[i]))
print(f"\ncall/jmp sites -> PrintChatMessage: {len(hits)}")
for rva, op in hits:
    print(f"  0x{base + rva:08X} {'call' if op == 0xE8 else 'jmp'}")

# disassemble context around each call site (60 ins before/after start)
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


for rva, _ in hits:
    off = rva2off(rva)
    print(f"\n=== context @ 0x{base + rva:08X} ===")
    start_va = base + rva - 80
    start_off = off - 80
    code = data[start_off:off + 130]
    n = 0
    for ins in md.disasm(code, start_va):
        mark = " <<<<" if ins.address == base + rva else ""
        # resolve called targets to export names
        tgt = ""
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            t = int(ins.op_str, 16)
            r = t - base if t >= base else None
            if r in name_by_rva:
                tgt = f"   ; {name_by_rva[r]}"
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{tgt}{mark}")
        n += 1
        if n > 55:
            break

# ---- 2. rix.exe imports from Engine.dll ----------------------------------
pe2 = pefile.PE(RIX)
print("\n=== rix.exe imports (Engine.dll) — chat/session candidates ===")
for entry in pe2.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode().lower()
    if dll != "engine.dll":
        continue
    print(f"-- {dll}: {len(entry.imports)} imports; interesting ones:")
    for imp in entry.imports:
        if imp.name is None:
            continue
        n = imp.name.decode(errors="replace")
        if any(k in n for k in ("Chat", "SessionState", "Print", "NetworkLibrary",
                                "_pNetwork", "FieldInfo")):
            # iat va = thunk address
            print(f"  IAT 0x{imp.address:08X}  {n}")
