#!/usr/bin/env python3
"""S91d — FASE 5 creature RE, pass 4 (rix.exe + engine + server).

1. fn2 tail (the relay build after ResetPlayerCell).
2. ALL 'push 0x309' sites in rix.exe -> every originator of the creature
   event (the local summon key path + handlers).
3. engine.dll: disasm SendToOtherClientReliable to see the transport
   (server relay? P2P UDP per slot?).
4. server decomp: who handles op 777 (0x309) / creature events.
"""
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False


def load(path):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    secs = []
    for s in pe.sections:
        name = s.Name.decode().rstrip("\x00")
        secs.append((name, s.PointerToRawData, s.SizeOfRawData,
                     s.VirtualAddress, s.Misc_VirtualSize))
    return pe, base, secs, open(path, "rb").read()


def rva2off(secs, rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None


def iat_map(pe, base):
    iat = {}
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        dll = entry.dll.decode()
        thunk = entry.struct.FirstThunk
        for i, imp in enumerate(entry.imports):
            slot = base + thunk + 4 * i
            nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
            iat[slot] = f"{dll}!{nm}"
    return iat


pe, BASE, secs, data = load(f"{R}/rix.exe")
iat = iat_map(pe, BASE)
tsec = [s for s in secs if s[0] == ".text"][0]
TEXT_RAW, TEXT_RSZ, TEXT_RVA = tsec[1], tsec[2], tsec[3]
tdata = data[TEXT_RAW:TEXT_RAW + TEXT_RSZ]


def disasm_range(va_start, va_end, title="", annotate=True):
    print(f"\n  ---- {title} 0x{va_start:08X}..0x{va_end:08X} ----")
    off = rva2off(secs, va_start - BASE)
    end = rva2off(secs, va_end - BASE)
    code = data[off:end]
    for insn in md.disasm(code, va_start):
        note = ""
        m = re.match(r"^dword ptr \[(0x[0-9a-f]+)\]$", insn.op_str)
        if m and annotate and insn.mnemonic in ("call", "jmp"):
            s = int(m.group(1), 16)
            if s in iat:
                note = f"   ; {iat[s]}"
        print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}{note}")


print("=== 1. fn2 tail 0x412C7F..0x412F60 ===")
disasm_range(0x412C7F, 0x412F60, "fn2 relay tail")

print("\n=== 2. all push 0x309 sites in rix.exe ===")
pat = b"\x68\x09\x03\x00\x00"
site = 0
sites309 = []
while True:
    i = tdata.find(pat, site)
    if i < 0:
        break
    sites309.append(BASE + TEXT_RVA + i)
    site = i + 1
print(f"  {len(sites309)} sites: " + ", ".join(f"0x{v:08X}" for v in sites309))
for v in sites309:
    disasm_range(v - 0x48, v + 0x28, f"push 0x309 ctx @0x{v:08X}")

print("\n=== 3. engine.dll SendToOtherClientReliable ===")
pe2, BASE2, secs2, data2 = load(f"{R}/engine.dll")
# find export
for exp in pe2.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name and b"SendToOtherClientReliable" in exp.name:
        print(f"  export {exp.name.decode()} RVA 0x{exp.address:X} "
              f"VA 0x{BASE2 + exp.address:08X}")
        va = BASE2 + exp.address
        dis = None
        # disasm with engine iat? engine imports msvcrt etc. keep plain
        off = rva2off(secs2, exp.address)
        code = data2[off:off + 0x140]
        print("  ---- body ----")
        for insn in md.disasm(code, va):
            print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}")
            if insn.mnemonic == "ret":
                break

print("\nDONE")
