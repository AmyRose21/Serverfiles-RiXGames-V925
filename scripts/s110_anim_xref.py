#!/usr/bin/env python3
"""
S110 — Which ported functions reference each anim-name string?
Determines whether the 'missing' anim names (Range_Shoot, Bow_Run, ...) are
referenced by AMELIA's own handlers (her 53 base-record aux entries + her
event-1 Initialize + attr) or only by the shared 1085 NpcBase handlers
(155 aux entries) that she may never route to.
Method: locate each string VA in the ported data, then scan the ported code
for push/mov imm32 references to it, map the referencing address to its
containing function, and classify the function as AMELIA / SHARED / UNKNOWN.
"""
import pefile, re, struct, bisect, json

DLL = "/home/z/my-project/repo_rix/entitiesmp.dll"
BASE = 0x35000000
pe = pefile.PE(DLL, fast_load=True)
data = open(DLL, 'rb').read()

def off_of(rva):
    return pe.get_offset_from_rva(rva)

def read_cstr_at_rva(rva):
    o = off_of(rva)
    end = data.find(b'\0', o)
    return data[o:end].decode('latin1')

# ---- the ported records' aux fn lists (from portmap + record parse) ----
pm = json.load(open('/home/z/my-project/repo_rix/portmap-v58.json'))
aux_rvas = {'amelia': 0xA5C040, 'base': 0xA5C050, 'npcbase': 0xA5C3A0, 'attr': 0xA5CD50}
family_fns = {}  # fn_rva -> label
for label, rva in aux_rvas.items():
    o = off_of(rva)
    n = struct.unpack_from('<I', data, o + 20 - 16)[0]  # not used; we read below
# better: read the record fields
recs = {'amelia': 0xA5D7C0, 'base': 0xA5D810, 'npcbase': 0xA5D860, 'attr': 0xA5D8B0}
aux_ptrs = {}
for label, rr in recs.items():
    o = off_of(rr)
    aux_ptr, naux = struct.unpack_from('<II', data, o + 16)
    aux_ptrs[label] = (aux_ptr - BASE, naux)
    ao = off_of(aux_ptr - BASE)
    for i in range(naux):
        ev, src, fn, bnd = struct.unpack_from('<IIII', data, ao + i * 16)
        if fn:
            family_fns.setdefault(fn - BASE, []).append(f'{label}:aux[{i}](ev=0x{ev:X})')

# ---- locate anim-name strings in the ported data region ----
port_off = 0x701c00            # file offset of RVA 0x9CE000
port_end = len(data)
targets = ['Attack_01', 'Bow_MoveLeft', 'Bow_Run', 'Bow_Walk', 'CollisionDie',
           'Die', 'Idle01', 'Idle02', 'Range_Shoot', 'Range_Shoot_R',
           'Recall', 'Struck_Left', 'Struck_Right', 'Walk',
           'Blood_spirit', 'Dance_of_Scythe', 'Breath_life_of_curse', 'Amelia_demon']

string_vas = {}
for t in targets:
    needle = t.encode() + b'\0'
    idx = port_off
    while True:
        i = data.find(needle, idx, port_end)
        if i < 0:
            break
        # convert file offset -> RVA -> VA
        rva = pe.get_rva_from_offset(i)
        if rva:
            string_vas.setdefault(t, []).append(BASE + rva)
        idx = i + 1

# ---- function boundaries from portmap fn_blocks (ported function extents) ----
fn_bounds = []  # (start_rva, end_rva)
for srcva, blocks in pm['fn_blocks'].items():
    for b in blocks:
        s, e = int(b[0], 16), int(b[1], 16)
        if s >= 0x9CE000:
            fn_bounds.append((s, e))
fn_bounds.sort()
starts = [s for s, e in fn_bounds]

def fn_of(rva):
    i = bisect.bisect_right(starts, rva) - 1
    if i >= 0 and fn_bounds[i][0] <= rva < fn_bounds[i][1]:
        return fn_bounds[i][0]
    return None

# ---- scan ported code for imm32 references to each string VA ----
code_start = port_off
code = data[port_off:]
print(f"{'string':<24} {'referenced-by':<58}")
print('-' * 84)
for t, vas in string_vas.items():
    ref_sites = []
    for va in vas:
        pat = struct.pack('<I', va)
        idx = 0
        while True:
            i = code.find(pat, idx)
            if i < 0:
                break
            site_rva = 0x9CE000 + i
            # back up 1 byte to include opcode of push/mov imm32
            fnrva = fn_of(site_rva)
            who = family_fns.get(fnrva, [None])[0] if fnrva is not None else None
            # classify: family fn or 'shared/other ported'
            if who:
                tag = f'AMELIA-FAMILY {who} @{site_rva:X}'
            else:
                tag = f'other-ported-fn @{site_rva:X} (fn 0x{fnrva:X})' if fnrva else f'no-fn @{site_rva:X}'
            ref_sites.append(tag)
            idx = i + 1
    status = ref_sites if ref_sites else ['(no code references found!)']
    print(f'{t:<24} {status[0]:<58}')
    for s in status[1:6]:
        print(f'{"":<24} {s}')
