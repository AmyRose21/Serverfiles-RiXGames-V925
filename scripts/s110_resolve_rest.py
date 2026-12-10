#!/usr/bin/env python3
"""S110 part 2 — finish resolving every fault site in the 12-09 field log,
including the IAT slots referenced by the EntitiesMP stream-read pattern,
the remaining Engine.dll sites, rix.exe+0x195EEE, and the true function
starts for the two 'far-from-export' EntitiesMP sites."""
import pefile, capstone, struct

REPO = "/home/z/my-project/repo"
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def load(path):
    pe = pefile.PE(path)
    return pe, open(path, "rb").read(), pe.OPTIONAL_HEADER.ImageBase

def rva_to_off(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def build_export_map(pe):
    m = {}
    for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if exp.address and exp.name:
            m.setdefault(exp.address, exp.name.decode("latin1"))
    return m

def nearest_fn(expmap, rva):
    best = None
    for addr, name in expmap.items():
        if addr <= rva and (best is None or addr > best[0]):
            best = (addr, name)
    return best

# ---------------- 1. Engine.dll remaining sites ----------------
pe2, d2, b2 = load(f"{REPO}/engine.dll")
eng_exp = build_export_map(pe2)
print("== Engine.dll remaining log sites ==")
for rva in [0x167F1D, 0x167F3E, 0x167FF8, 0x168049, 0x168059, 0x168072, 0x168236,
            0x3000F, 0xF1160, 0x13E1ED, 0x14D666, 0x14DDEC, 0x14E3C0, 0x156CB8]:
    fn = nearest_fn(eng_exp, rva)
    print(f"  Engine.dll+0x{rva:X} -> {fn[1] if fn else '???'}  (+{rva - fn[0] if fn else 0})")

# ---------------- 2. EntitiesMP IAT slots used in the fault pattern ----------------
pe, d, b = load(f"{REPO}/entitiesmp.dll")
print("\n== EntitiesMP.dll IAT slots referenced near the fault sites ==")
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            name = imp.name.decode() if imp.name else f"ord#{imp.ordinal}"
            iat[imp.address - b] = f"{dll}!{name}"
for slot in [0x4BE224, 0x4BE4C8, 0x4BE7F0, 0x4BE7F4, 0x4BEB98]:
    print(f"  [0x{b + slot:X}] -> {iat.get(slot, '???')}")

# ---------------- 3. true function starts for the far sites ----------------
print("\n== true function starts (CC-padding scan-back) ==")
for rva in [0x3ADCEA, 0x3EB94F, 0x3ACA79, 0x3ACFB2, 0x3B501A]:
    off = rva_to_off(pe, rva)
    scan = d[max(0, off - 0x4000):off]
    # look for the last 'CC CC' int3 padding followed by a function prologue
    start = None
    for i in range(len(scan) - 1, 1, -1):
        if scan[i] == 0xCC and scan[i - 1] == 0xCC:
            # function starts right after the padding run
            j = i + 1
            while j < len(scan) and scan[j] == 0xCC:
                j += 1
            pro = scan[j:j + 3]
            if pro[:2] in (b"\x55\x8b", b"\x55\x89") or pro[:1] == b"\x55" or pro[:2] == b"\x8b\xff":
                start = off - (len(scan) - j)
                break
    if start:
        fn_rva = start - 0  # rva
        # find first export at/after? no — nearest below for context
        emp_exp = build_export_map(pe)
        fn = nearest_fn(emp_exp, rva)
        print(f"  +0x{rva:X}: true start ~ RVA 0x{fn_rva:X} (nearest export below: {fn[1]} +{rva - fn[0]})")
    else:
        print(f"  +0x{rva:X}: start not found by padding scan")

# ---------------- 4. rix.exe site ----------------
pe3, d3, b3 = load(f"{REPO}/rix.exe")
# rix.exe has no exports; just disasm around it
print("\n== rix.exe+0x195EEE context ==")
off = rva_to_off(pe3, 0x195EEE)
code = d3[off - 40:off + 16]
for ins in md.disasm(code, b3 + 0x195EEE - 40):
    mark = " <<< FAULT" if ins.address <= b3 + 0x195EEE < ins.address + ins.size else ""
    print(f"  {ins.address - b3:#08x}  {ins.bytes.hex():<18} {ins.mnemonic} {ins.op_str}{mark}")
