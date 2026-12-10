#!/usr/bin/env python3
"""
S110 — Resolve the crashing offsets from the user's RixErrorPop.log (12-10 01:59 session)
against the repo-root client binaries (entitiesmp.dll v58 27523ec4, engine.dll, rix.exe).

The log's [first-chance] lines give Module+RVA fault sites. We:
  1. map each RVA to its PE section
  2. find the containing exported function (EntitiesMP exports ~7053 functions,
     Engine exports its API too) => the exact function NAME
  3. disassemble around the fault site (capstone) to see what the instruction does
Golden rules 10/11: all findings go into the dictionaries afterwards.
"""
import bisect
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = "/home/z/my-project/repo_rix"

# ---- fault sites from the log (12-10 01:59 session), with occurrence counts ----
ENT = {0x6B9B9: 1, 0x34570C: 1, 0x3ACA79: 1, 0x3ACFB2: 1, 0x3ADCEA: 1,
       0x3B501A: 5, 0x3EB94F: 3}
ENG = {0x4C5E3: 3, 0x4C903: 3, 0x4C972: 5, 0x4CA13: 39, 0x4CAC7: 4,
       0x3000F: 3, 0x149280: 1, 0x14D68A: 1, 0x14E415: 1, 0x14E473: 1,
       0x167F1D: 1, 0x167F3E: 1, 0x167FF8: 4, 0x168049: 4, 0x16804D: 3,
       0x168053: 3, 0x168059: 4, 0x168072: 4, 0x168143: 7, 0x16814B: 5,
       0x168151: 7, 0x168157: 6, 0x168236: 3}
RIX = {0x195EEE: 1}


def load(path):
    pe = pefile.PE(path, fast_load=True)
    pe.parse_data_directories(
        directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    exps = []  # (rva, name)
    if hasattr(pe, 'DIRECTORY_ENTRY_EXPORT'):
        for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if e.address and e.name:
                exps.append((e.address, e.name.decode('utf-8', 'replace')))
    exps.sort()
    return pe, [r for r, _ in exps], exps


def section_of(pe, rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.Name.decode().rstrip('\0')
    return '?'


def func_of(exps, keys, rva):
    """Containing/nearest exported function for an RVA."""
    i = bisect.bisect_right(keys, rva) - 1
    if i < 0:
        return None
    start, name = exps[i]
    return start, name, rva - start


def disasm(path, pe, rva, back=48, fwd=48):
    """Disassemble a window around rva; returns text lines."""
    off = pe.get_offset_from_rva(rva)
    with open(path, 'rb') as f:
        f.seek(max(0, off - back))
        blob = f.read(back + fwd)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.skipdata = True
    out = []
    for ins in md.disasm(blob, rva - back):
        mark = ' <<<< FAULT' if ins.address <= rva < ins.address + ins.size else ''
        out.append(f"  {ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{mark}")
    return '\n'.join(out)


def report(binname, sites):
    path = f"{REPO}/{binname}"
    pe, keys, exps = load(path)
    globals()['PATH'] = path
    print(f"\n{'='*100}\n{binname}  ({len(exps)} exports)\n{'='*100}")
    for rva, cnt in sorted(sites.items()):
        sec = section_of(pe, rva)
        fi = func_of(exps, keys, rva)
        if fi:
            start, name, delta = fi
            print(f"\n+{rva:06X} (VA {0x35000000+rva:08X} if base 0x35000000) x{cnt}  section={sec}")
            print(f"   -> EXPORTED FUNCTION: {name}   (fn RVA {start:06X}, fault +{delta} bytes into it)")
        else:
            print(f"\n+{rva:06X} x{cnt}  section={sec}   (no export below this RVA)")
        print(disasm(path, pe, rva))


report("entitiesmp.dll", ENT)
report("engine.dll", ENG)
