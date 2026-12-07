#!/usr/bin/env python3
"""S91g — FASE 5 creature RE, pass 7 (entitiesmp.dll local summon).

Disassemble the function containing the CreateEventCreature call at
0x3513036F - the LOCAL player summon: args, gates (cell/CP/limit),
message build + broadcast. Identify the function via export table.
"""
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

pe = pefile.PE(f"{R}/entitiesmp.dll")
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = []
for s in pe.sections:
    name = s.Name.decode().rstrip("\x00")
    secs.append((name, s.PointerToRawData, s.SizeOfRawData,
                 s.VirtualAddress, s.Misc_VirtualSize))
data = open(f"{R}/entitiesmp.dll", "rb").read()


def rva2off(rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None


iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    thunk = entry.struct.FirstThunk
    for i, imp in enumerate(entry.imports):
        slot = BASE + thunk + 4 * i
        nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
        iat[slot] = f"{dll}!{nm}"

# exports: rva -> name
exports = {}
for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exports[exp.address] = exp.name.decode()

SITE = 0x3513036F
RVA = SITE - BASE


def find_func_start(rva, maxback=0x1000):
    for back in range(0, maxback):
        o = rva - back
        if o < 2:
            break
        if data[o] == 0x55 and data[o + 1] == 0x8B and data[o + 2] == 0xEC:
            prev = data[o - 1]
            if prev in (0xC3, 0xCC, 0x90):
                return o
        # esp-frame prologue: push regs / sub esp directly after int3 padding
        if data[o - 1] == 0xCC and data[o] != 0xCC:
            return o
    return None


fstart = find_func_start(RVA)
print(f"site RVA 0x{RVA:X} -> function start RVA 0x{fstart:X} "
      f"(VA 0x{BASE + fstart:08X})" if fstart else "no start found")

# what export is nearest BELOW the function start?
cands = [(rva, nm) for rva, nm in exports.items() if rva <= fstart + 8]
if cands:
    cands.sort()
    r, nm = cands[-1]
    print(f"nearest export at/below start: RVA 0x{r:X} {nm}")
    print(f"  -> start == export: {fstart == r}")

fend = None
# find function end: next int3 padding after site
o = RVA
while o < len(data) - 16:
    if data[o] == 0xCC and data[o + 1] == 0xCC and data[o + 2] == 0xCC:
        fend = o
        break
    o += 1
print(f"function end (int3 pad) RVA 0x{fend:X} (VA 0x{BASE + fend:08X}), "
      f"size 0x{fend - fstart:X}" if fend else "no end")


def disasm_range(rva_a, rva_b, title=""):
    print(f"\n  ---- {title} RVA 0x{rva_a:X}..0x{rva_b:X} ----")
    off = rva2off(rva_a)
    end = rva2off(rva_b)
    code = data[off:end]
    for insn in md.disasm(code, BASE + rva_a):
        note = ""
        m = re.match(r"^dword ptr \[(0x[0-9a-f]+)\]$", insn.op_str)
        if m and insn.mnemonic in ("call", "jmp"):
            s = int(m.group(1), 16)
            if s in iat:
                note = f"   ; {iat[s]}"
        # annotate direct calls to known exports
        m2 = re.match(r"^0x([0-9a-f]+)$", insn.op_str)
        if m2 and insn.mnemonic == "call":
            t = int(m2.group(1), 16) - BASE
            if t in exports:
                note = f"   ; EXP {exports[t]}"
        print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}{note}")


# full function in chunks
if fstart and fend:
    CH = 0x200
    r = fstart
    n = 0
    while r < fend and n < 40:
        disasm_range(r, min(r + CH, fend), f"chunk {n}")
        r += CH
        n += 1

print("\nDONE")
