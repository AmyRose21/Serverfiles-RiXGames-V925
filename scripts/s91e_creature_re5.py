#!/usr/bin/env python3
"""S91e — FASE 5 creature RE, pass 5 (rix.exe + engine.dll).

1. E8 callers of fn1 0x4127D0, fn2 0x412B10, dispatcher 0x412EE0.
2. engine.dll SendToOtherClientReliable body (transport mode).
3. The local summon key path (from the callers found).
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


def disasm_range(va_start, va_end, title="", annotate=True, path=None,
                 pe_=None, base_=None, secs_=None, data_=None):
    if path == "rix":
        off = rva2off(secs, va_start - BASE)
        end = rva2off(secs, va_end - BASE)
        code = data[off:end]
        iat_ = iat
    else:
        off = rva2off(secs2, va_start - BASE2)
        end = rva2off(secs2, va_end - BASE2)
        code = data2[off:end]
        iat_ = {}
    print(f"\n  ---- {title} 0x{va_start:08X}..0x{va_end:08X} ----")
    for insn in md.disasm(code, va_start):
        note = ""
        m = re.match(r"^dword ptr \[(0x[0-9a-f]+)\]$", insn.op_str)
        if m and annotate and insn.mnemonic in ("call", "jmp"):
            s = int(m.group(1), 16)
            if s in iat_:
                note = f"   ; {iat_[s]}"
        print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}{note}")


def find_e8_callers(target_va):
    out = []
    for m in re.finditer(rb"\xE8", tdata):
        i = m.start()
        if i + 5 <= len(tdata):
            rel = struct.unpack("<i", tdata[i + 1:i + 5])[0]
            tgt = BASE + TEXT_RVA + i + 5 + rel
            if tgt == target_va:
                out.append(BASE + TEXT_RVA + i)
    return out


print("=== 1. E8 callers ===")
for name, fn in [("fn1(event creature) 0x4127D0", 0x4127D0),
                 ("fn2(player creature) 0x412B10", 0x412B10),
                 ("dispatcher 0x412EE0", 0x412EE0)]:
    cs = find_e8_callers(fn)
    print(f"  {name}: " + (", ".join(f"0x{v:08X}" for v in cs) if cs else "NONE"))

# also indirect: who references fn1/fn2 as data (handler table)?
print("\n=== 1b. imm32 data refs to fn1/fn2/dispatcher ===")
for name, fn in [("fn1", 0x4127D0), ("fn2", 0x412B10), ("disp", 0x412EE0)]:
    pat = struct.pack("<I", fn)
    start = 0
    while True:
        i = tdata.find(pat, start)
        if i < 0:
            break
        print(f"  {name} referenced at code VA 0x{BASE + TEXT_RVA + i:08X}")
        start = i + 1
    # .rdata/.data refs
    for sname, raw, rsz, rva0, vsz in secs:
        if sname in (".rdata", ".data"):
            blob = data[raw:raw + rsz]
            start = 0
            while True:
                i = blob.find(pat, start)
                if i < 0:
                    break
                print(f"  {name} referenced at {sname} VA "
                      f"0x{BASE + rva0 + i:08X}")
                start = i + 1

print("\n=== 2. engine.dll SendToOtherClientReliable ===")
pe2, BASE2, secs2, data2 = load(f"{R}/engine.dll")
found = False
for exp in pe2.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name and b"SendToOtherClientReliable" in exp.name:
        found = True
        print(f"  export {exp.name.decode()} VA 0x{BASE2 + exp.address:08X}")
        off = rva2off(secs2, exp.address)
        code = data2[off:off + 0x180]
        for insn in md.disasm(code, BASE2 + exp.address):
            print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}")
            if insn.mnemonic == "ret":
                break
if not found:
    print("  NOT FOUND in exports")

print("\nDONE")
