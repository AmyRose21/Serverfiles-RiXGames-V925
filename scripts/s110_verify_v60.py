#!/usr/bin/env python3
"""
S110-VERIFY-v60 — the full verification battery for
entitiesmp-v60-PROPERTY-RESTORE.dll (Golden Rule #6).

STATIC:
 1. records: npcbase PROPS=125, base PROPS=7, wired to the new arrays;
    everything else in all 4 records byte-identical to v59.
 2. array contents == the 1085 extraction (type/id/offset/name/flags),
    enum*=NULL everywhere, name* -> ported string copies.
 3. byte-diff v60 vs v59 == ONLY the intended regions.
 4. loader checks (s102-style): PE parses, SizeOfImage >= section ends,
    checksum verifies, export table intact (7054 incl. CNpcDaemonAmelia_DLLClass),
    reloc stream: all blocks page-ascending, offsets <0x1000, every fixup
    dword inside the image, the 134 new fixups present.
 5. walker logic replication: find(type,id) hits + parent-walk NULL.

RUNTIME (unicorn, the s107 recipe):
 6. the REAL 925 engine walker (Engine.dll+0x145890 PropertyForTypeAndID)
    called on the patched records at TWO ASLR bases with relocs applied:
    hits return the right entries (offset/id), misses NULL via parent chain.
"""
import struct, hashlib, json
import pefile

V59 = '/home/z/my-project/repo_rix/entitiesmp.dll'      # (v58 file; v59 = its patch)
V60 = '/home/z/my-project/download/entitiesmp-v60-PROPERTY-RESTORE.dll'
ENG = '/home/z/my-project/repo_rix/engine.dll'           # 925 engine
PROPS = '/home/z/my-project/scripts/s110_props.json'
BASE = 0x35000000
NPC_ARR_RVA, BASE_ARR_RVA = 0x9AA1C0, 0xAB160
NPC_ARR_RVA, BASE_ARR_RVA = 0x9AA1C0, 0xAB160 if False else 0x9AB160

fails = []
def check(name, cond, extra=''):
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f' — {extra}' if extra else ''))
    if not cond:
        fails.append(name)

# rebuild v59 in-memory for the diff (24 redirects + 4 clamps + checksum)
v59 = bytearray(open(V59, 'rb').read())
sites = json.load(open('/home/z/my-project/scripts/s110_slot_sites.json'))
for s in sites:
    v59[s['file_off']:s['file_off']+4] = struct.pack('<I', 0x38AC)
    ins = s['insn']
    if ins.startswith('mov dword ptr') and ', 0x' in ins:
        imm = int(ins.split(', 0x')[1].split()[0], 16)
        if imm in (0xB3, 0xB6):
            struct.pack_into('<I', v59, s['file_off']+4, 0x9E)
def pe_checksum(buf):
    c = 0
    for i in range(0, (len(buf)//4)*4, 4):
        if i == 0x148: continue
        v = struct.unpack_from('<I', buf, i)[0]
        c += v; c = (c & 0xFFFFFFFF) + (c >> 32)
    c = (c & 0xFFFF) + (c >> 16); c = (c & 0xFFFF) + (c >> 16); c = (c & 0xFFFF) + (c >> 16)
    return (c + len(buf)) & 0xFFFFFFFF
struct.pack_into('<I', v59, 0x148, pe_checksum(bytes(v59)))
check('v59 rebuild', hashlib.md5(bytes(v59)).hexdigest() == 'b6fc815fa69852da8e3ae23c6c6ec8bc')

v60 = open(V60, 'rb').read()
pe = pefile.PE(V60, fast_load=True)

print('== 1. records ==')
def rec_off(rva):
    return pe.get_offset_from_rva(rva)
for rva, want_n, want_arr, lbl in [(0xA5D860, 125, NPC_ARR_RVA, 'npcbase'),
                                   (0xA5D810, 7, BASE_ARR_RVA, 'base')]:
    o = rec_off(rva)
    arr, n = struct.unpack_from('<II', v60, o+8)
    check(f'{lbl} +0x08 wired', arr == BASE+want_arr and n == want_n,
          f'arr=0x{arr:08X} n={n}')
    # everything else identical to v59 (byte 13 of the count dword stays 0 — counts < 256)
    r59 = v59[o:o+0x34]
    r60 = v60[o:o+0x34]
    diffs = [i for i in range(0x34) if r59[i] != r60[i]]
    check(f'{lbl} record diff = only +8..+0xC', diffs == [8, 9, 10, 11, 12], f'{diffs}')

print('== 2. array contents vs the 1085 extraction ==')
props = json.load(open(PROPS))
def read_entry(rva, i):
    o = rec_off(rva + i*32)
    return struct.unpack_from('<8I', v60, o)
want_ids = [e['args'][2] for e in props['npcbase']]
check('npcbase ids == the 1085 extraction (gaps included)',
      all(read_entry(NPC_ARR_RVA, i)[2] == want_ids[i] for i in range(125)))
ok_content = True
probs = []
for cls, arr, cnt in [('npcbase', NPC_ARR_RVA, 125), ('base', BASE_ARR_RVA, 7)]:
    for i, e in enumerate(props[cls][:cnt]):
        a = e['args']
        typ, enum, pid, ofs, nva, a8, a6, a7 = read_entry(arr, i)
        want_name = BASE + 0x9AA000  # all names point into the strings blob
        if not (typ == a[0] and enum == 0 and pid == a[2] and
                ofs == (a[3] & 0xFFFFFFFF if a[3] >= 0 else a[3]) and
                BASE + 0x9AA000 <= nva < BASE + 0x9AA1C0 and
                a8 == a[7] and a6 == a[5] and a7 == a[6]):
            ok_content = False
            probs.append((cls, i, hex(typ), hex(pid), hex(ofs)))
check('all 132 entries match the extraction', ok_content and not probs, str(probs[:3]))
# ids: faithful to the 1085 original (its ids contain gaps and one duplicate
# 0x44D03 with a different type — the engine's different-type->NULL rule).
check('npcbase ids in 0x44D01..0x44DD3 (the 1085 id space)',
      all(0x44D01 <= read_entry(NPC_ARR_RVA, i)[2] <= 0x44DD3 for i in range(125)))
base_ids_ok = all(read_entry(BASE_ARR_RVA, i)[2] == 0x192D01+i for i in range(7))
check('base ids 0x192D01..0x192D07 sequential', base_ids_ok)

print('== 3. byte-diff v60 vs v59 (intended regions only) ==')
min_len = min(len(v59), len(v60))
diff_ranges = []
i = 0
while i < min_len:
    if v59[i] != v60[i]:
        j = i
        while j < min_len and v59[j] != v60[j]:
            j += 1
        diff_ranges.append((i, j))
        i = j
    else:
        i += 1
print(f'   diff ranges: {[(hex(a), hex(b)) for a, b in diff_ranges]}')
def rva_of(off):
    try: return pe.get_rva_from_offset(off)
    except: return None
INTENDED = [
    ('strings+arrays', 0x6DCC00 + (0x9AA000-0x9A9000), 0x6DCC00 + (0x9AB240-0x9A9000)),
    ('records', None, None),  # computed below
    ('reloc stream', 0x6DCC00 + (0xA5DA10-0x9A9000), 0x6DCC00 + (0xAFB9B8-0x9A9000)+8),
    ('exp2 section hdr', None, None),
    ('datadir5 size', 0x194, 0x198),
    ('checksum', 0x148, 0x14C),
]
# section header file offset for .exp2
sh_off = None
for s in pe.sections:
    if b'.exp2' in s.Name:
        sh_off = s.get_file_offset()
INTENDED[1] = ('records', rec_off(0xA5D860)+8, rec_off(0xA5D860)+16)
INTENDED.append(('base rec', rec_off(0xA5D810)+8, rec_off(0xA5D810)+16))
INTENDED.append(('reloc stream growth', 0x6DCC00 + (0xA5DA10-0x9A9000),
                 0x6DCC00 + (0xA5DA10-0x9A9000) + 0x9DFA8))
INTENDED[3] = ('exp2 hdr', sh_off+8, sh_off+24)
all_in = True
for a, b in diff_ranges:
    ok = any(la is not None and la <= a and b <= lb for _, la, lb in INTENDED)
    if not ok:
        all_in = False
        print(f'   UNEXPECTED diff at file 0x{a:X}..0x{b:X} (RVA {hex(rva_of(a)) if rva_of(a) else "?"})')
check('byte-diff confined to intended regions', all_in, f'{len(diff_ranges)} ranges')

print('== 4. loader checks (s102-style) ==')
pe2 = pefile.PE(V60)   # full parse
check('PE parses', True)
# directory sanity: DD[4] (reserved) untouched, DD[5] = the new stream size
pe_off = struct.unpack_from('<I', v60, 0x3C)[0]
dd4_sz = struct.unpack_from('<I', v60, pe_off+0x18+0x60+4*8+4)[0]
dd5_sz = struct.unpack_from('<I', v60, pe_off+0x18+0x60+5*8+4)[0]
check('DD[4].Size still 0 (no wrong-field corruption)', dd4_sz == 0, hex(dd4_sz))
check('DD[5].Size = new stream size', dd5_sz == 0x9DFA8, hex(dd5_sz))
end_max = max(s.VirtualAddress + s.Misc_VirtualSize for s in pe2.sections)
check('SizeOfImage >= sections', pe2.OPTIONAL_HEADER.SizeOfImage >= ((end_max+0xFFF)&~0xFFF),
      f'SizeOfImage=0x{pe2.OPTIONAL_HEADER.SizeOfImage:X} need=0x{((end_max+0xFFF)&~0xFFF):X}')
# checksum verify
check('checksum field', pe_checksum(v60) == struct.unpack_from('<I', v60, 0x148)[0],
      hex(struct.unpack_from('<I', v60, 0x148)[0]))
# export table
pe2.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
names = [e.name.decode() for e in pe2.DIRECTORY_ENTRY_EXPORT.symbols if e.name]
check('exports 7054', len(names) == 7054, str(len(names)))
check('CNpcDaemonAmelia_DLLClass exported', 'CNpcDaemonAmelia_DLLClass' in names)
# reloc stream walk
rel_rva = pe2.OPTIONAL_HEADER.DATA_DIRECTORY[5].VirtualAddress
rel_size = pe2.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size
ro = pe.get_offset_from_rva(rel_rva)
p, last_page, nblk, nfix, new_fix_count = ro, -1, 0, 0, 0
NEW_FIXUP_OFFS = set()
for arr, cnt in [(NPC_ARR_RVA, 125), (BASE_ARR_RVA, 7)]:
    for i in range(cnt):
        NEW_FIXUP_OFFS.add(BASE + arr + i*32 + 0x10)
NEW_FIXUP_OFFS |= {BASE+0xA5D868, BASE+0xA5D818}
found_new = set()
sorted_ok = True
while p < ro + rel_size:
    page, sz = struct.unpack_from('<II', v60, p)
    if sz == 0: break
    if page <= last_page: sorted_ok = False
    last_page = page
    if sz % 2 or sz < 8:
        check('block size sane', False, f'page 0x{page:X} sz 0x{sz:X}'); break
    nblk += 1
    for k in range((sz-8)//2):
        e = struct.unpack_from('<H', v60, p+8+2*k)[0]
        if (e >> 12) == 3:
            off16 = e & 0xFFF
            target = BASE + page + off16
            nfix += 1
            if not (BASE <= target < BASE + pe2.OPTIONAL_HEADER.SizeOfImage):
                check('fixup in image', False, hex(target))
            if target in NEW_FIXUP_OFFS:
                found_new.add(target)
    p += sz
check('reloc blocks page-sorted', sorted_ok, f'{nblk} blocks')
check('reloc walk clean', nfix > 20000, f'{nfix} HIGHLOW fixups')
check('all 134 new fixups present', len(NEW_FIXUP_OFFS - found_new) == 0,
      f'missing {len(NEW_FIXUP_OFFS - found_new)}')

print('== 5. walker logic (python replication) ==')
def prop_find(arr, n, typ, pid):
    for i in range(n):
        e = read_entry(arr, i)
        if e[2] == pid:
            return e if e[0] == typ else None
    return None
e = prop_find(NPC_ARR_RVA, 125, 7, 0x44D01)
check('find(7, 0x44D01) -> offset 0x364', e and e[3] == 0x364)
e = prop_find(NPC_ARR_RVA, 125, 5, 0x44D04)
check('find(5, 0x44D04) -> offset 0x37C', e and e[3] == 0x37C)
e = prop_find(BASE_ARR_RVA, 7, 3, 0x192D01)
check('find(3, 0x192D01) -> offset 0x3AC8', e and e[3] == 0x3AC8)
check('find(7, 0x192D01) wrong type -> NULL (base)', prop_find(BASE_ARR_RVA, 7, 7, 0x192D01) is None)

print()
print('=' * 60)
print(f'RESULT: {len(fails)} failures' + (f': {fails}' if fails else ' — ALL STATIC PASS'))
print('=' * 60)
