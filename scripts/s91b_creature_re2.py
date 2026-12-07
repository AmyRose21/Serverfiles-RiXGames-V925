#!/usr/bin/env python3
"""S91b — FASE 5 creature RE, pass 2 (rix.exe).

1. Full import table: IAT slot -> DLL!name (to decode the call sites).
2. Disassemble the whole function(s) containing the CreateEventCreature
   call sites 0x412A16 / 0x412D7F (find the function start first).
3. Disassemble the ReportUseInvalidCreature function (around 0x423BBE)
   + find its callers (the summon validation entry).
"""
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
RIX = f"{R}/rix.exe"

pe = pefile.PE(RIX)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = []
for s in pe.sections:
    name = s.Name.decode().rstrip("\x00")
    secs.append((name, s.PointerToRawData, s.SizeOfRawData,
                 s.VirtualAddress, s.Misc_VirtualSize))
data = open(RIX, "rb").read()


def rva2off(rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None


# ------------------------------------------------ 1. import table by slot
print("=== 1. rix.exe imports (IAT slot -> name) ===")
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    thunk = entry.struct.FirstThunk  # IAT VA
    for i, imp in enumerate(entry.imports):
        slot = BASE + thunk + 4 * i
        nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
        iat[slot] = f"{dll}!{nm}"

interesting = [0x5FE4E8, 0x5FE4EC, 0x5FE57C, 0x5FE570, 0x5FE99C,
               0x5FE9A0, 0x5FE9A4, 0x5FE094, 0x5FE5A0]
for s in interesting:
    print(f"  slot 0x{s:08X}: {iat.get(s, '???')}")
print(f"  total imports mapped: {len(iat)}")

# quick reverse lookup for names we'll see in disasm
rev = {}
for slot, nm in iat.items():
    rev[nm] = slot

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False
TEXT = None
for name, raw, rsz, rva, vsz in secs:
    if name == ".text":
        TEXT = (raw, rsz, rva)
TEXT_RAW, TEXT_RSZ, TEXT_RVA = TEXT
tdata = data[TEXT_RAW:TEXT_RAW + TEXT_RSZ]


def disasm_range(va_start, va_end, annotate_iat=True, title=""):
    print(f"\n  ---- {title} 0x{va_start:08X}..0x{va_end:08X} ----")
    off = rva2off(va_start - BASE)
    end = rva2off(va_end - BASE)
    code = data[off:end]
    for insn in md.disasm(code, va_start):
        note = ""
        m = re.match(r"^dword ptr \[(0x[0-9a-f]+)\]$", insn.op_str)
        if m and annotate_iat and insn.mnemonic in ("call", "jmp"):
            s = int(m.group(1), 16)
            if s in iat:
                note = f"   ; {iat[s]}"
        print(f"    0x{insn.address:08X}  {insn.mnemonic:<8} {insn.op_str}{note}")


# ---------------------------------------- 2. find function start of 0x412A16
# scan backwards for a standard prologue 55 8B EC (push ebp; mov ebp,esp)
def find_func_start(va, maxback=0x800):
    off = rva2off(va - BASE)
    for back in range(0, maxback):
        o = off - back
        if o < 1:
            break
        if data[o] == 0x55 and data[o + 1] == 0x8B and data[o + 2] == 0xEC:
            # candidate; check preceded by ret/int3/nop padding
            prev = data[o - 1]
            if prev in (0xC3, 0xCC, 0x90) or data[o - 2:o] in (b"\xc2",):
                return BASE + TEXT_RVA + (o - TEXT_RAW)
    return None


f1 = find_func_start(0x412A16)
f2 = find_func_start(0x412D7F)
print(f"\n=== 2. function starts ===\n  0x412A16 -> func @0x{f1:08X}"
      if f1 else "  no start for 0x412A16")
print(f"  0x412D7F -> func @0x{f2:08X}" if f2 else "  no start for 0x412D7F")
fval = find_func_start(0x423BBE)
print(f"  0x423BBE (report) -> func @0x{fval:08X}" if fval else "  no start")

# ------------------------------------------ 3. disasm the containing funcs
if f1:
    disasm_range(f1, f1 + 0x120, True, "SUMMON fn head")
if f1 and f2 and f2 != f1:
    print("  (two separate functions)")
    disasm_range(f2, f2 + 0x100, True, "SUMMON fn2 head")
else:
    # same function: dump the interesting branch zones
    disasm_range(0x412960, 0x412A70, True, "CEC site 1 context")
    disasm_range(0x412D00, 0x412DD0, True, "CEC site 2 context")
    disasm_range(0x412A70, 0x412960 + 0x460, True, "post-CEC 1 tail")

if fval:
    disasm_range(fval, fval + 0x200, True, "REPORT/VALIDATION fn")

# ---------------------------- 4. xrefs: who calls the validation function
print("\n=== 4. callers of the validation function ===")
if fval:
    # direct E8 rel32 calls
    rel_call_pat = []
    for m in re.finditer(rb"\xE8", tdata):
        i = m.start()
        if i + 5 <= len(tdata):
            rel = struct.unpack("<i", tdata[i + 1:i + 5])[0]
            tgt = BASE + TEXT_RVA + i + 5 + rel
            if tgt == fval:
                rel_call_pat.append(BASE + TEXT_RVA + i)
    print(f"  E8 callers of 0x{fval:08X}: "
          + ", ".join(f"0x{v:08X}" for v in rel_call_pat) or "none")
    for v in rel_call_pat:
        disasm_range(v - 0x60, v + 0x18, True, f"caller of validation @0x{v:08X}")

print("\nDONE")
