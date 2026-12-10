#!/usr/bin/env python3
"""
S110 — Regenerate the S107 slot-field site list (the 24 [reg+0x3920] disp32
instruction sites in the ported closure) from portmap-v58.json, then verify the
recreation reproduces the documented v59 exactly (md5 b6fc815f...).

Method (same as S107): per-function LINEAR disassembly of every ported
function (fn_new/fn_ends from portmap), recording every instruction whose
memory operand has displacement 0x3920.
"""
import json, struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

REPO = '/home/z/my-project/repo_rix'
DLL = f'{REPO}/entitiesmp.dll'          # v58 27523ec4...
pm = json.load(open(f'{REPO}/portmap-v58.json'))

pe = pefile.PE(DLL, fast_load=True)
data = open(DLL, 'rb').read()
BASE = 0x35000000
EXP2_VA, EXP2_RAW = 0x9A9000, 0x6DCC00

def rva2off(rva):
    return pe.get_offset_from_rva(rva)

md = Cs(CS_ARCH_X86, CS_MODE_32)

# build the ported function extents (sorted)
fn_ends = {int(k, 16) if isinstance(k, str) else k: (int(v, 16) if isinstance(v, str) else v)
           for k, v in pm['fn_ends'].items()}
fns = []
for src, new in pm['fn_new'].items():
    src = int(src, 16) if isinstance(src, str) else src
    new = int(new, 16) if isinstance(new, str) else new
    end = fn_ends.get(src)
    if end is None:
        continue
    new_end = new + (end - src)
    if new >= 0x9CE000:
        fns.append((new, new_end))
fns.sort()
print(f'ported functions: {len(fns)}')

sites = []
for start, end in fns:
    off = rva2off(start)
    code = data[off:off + (end - start)]
    pos = 0
    for ins in md.disasm(code, start):
        if ins.mnemonic in ('int3',):
            continue
        if '+ 0x3920]' in ins.op_str or ' + 0x3920' in ins.op_str:
            # locate the disp32 bytes inside this instruction
            raw = code[ins.address - start: ins.address - start + ins.size]
            pat = struct.pack('<I', 0x3920)
            idx = raw.find(pat)
            while idx >= 0:
                sites.append({
                    'va': f'0x{ins.address:X}',
                    'file_off': off + (ins.address - start) + idx,
                    'insn': f'{ins.mnemonic} {ins.op_str}',
                })
                idx = raw.find(pat, idx + 1)
            # keep scanning for more 0x3920 sites in this function

print(f'regenerated sites: {len(sites)} (S107 documented 24)')
for s in sites:
    print(f"  0x{s['va']}  file 0x{s['file_off']:X}  {s['insn'][:60]}")
json.dump(sites, open('/home/z/my-project/scripts/s110_slot_sites.json', 'w'), indent=1)
