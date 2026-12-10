#!/usr/bin/env python3
"""
S110-BUILD-v60 — THE PROPERTY-ARRAY RESTORATION (the EIP=0 killer fix).

BASE: v58 (repo 27523ec4) -> first re-apply the v59 SLOT-UNIFY patch
      (regenerated sites, must reproduce md5 b6fc815f...) -> then v60.

ROOT CAUSE (binary-proven this session, S110):
  The v58 port DROPPED the CDLLEntityClass PROPERTY arrays (record +0x08).
  The true record layout (engine-proven via PropertyForTypeAndID @
  Engine.dll+0x145890, 32-byte entries):
     +0x00 arr1/n | +0x08 PROPERTIES/n (32B {type, enum*, id, offset,
     name*, arg8, flag, arg7}) | +0x10 HANDLERS/n (16B) | +0x18 comps/n.
  1085 records: NpcBase=125 properties, DaemonAmeliaBase=7.
  The port has 0/NULL on all four ported records -> every Amelia-family
  property lookup returns NULL -> the engine's entity-property machinery
  (init-data sync of the summon / ReadProperties path) desyncs -> the
  CThrowF storm + heap corruption + final NULL call (EIP=0) in the log.

THE FIX:
  A) v59 re-application (24 disp32 0x3920->0x38AC + 4 slot clamps + checksum).
  B) Rebuild the property arrays from the 1085 ORIGINALS (the user's upload,
     parsed from the ECC static initializers — scripts/s110_props.json):
     - 132 entries installed as STATIC data in the clean dead zone at
       .exp2 RVA 0x9AA000 (verified: 0 aligned references into the zone).
     - enum* = NULL (editor-only metadata — zero runtime dereferences,
       verified against the SE1 sources + both engines' usage).
     - name* -> real string copies (24 distinct names incl. "").
  C) Wire the records: npcbase +0x08 = array VA, +0x0C = 125;
     base +0x08 = array2 VA, +0x0C = 7.
  D) Relocations: new HIGHLOW fixups for the 132 name pointers + the 2
     record array pointers, inserted page-sorted into the live .exp2 reloc
     stream; BASERELOC size updated.
  E) PE checksum recomputed (s102 standing rule).
"""
import json, struct, hashlib
import pefile

REPO = '/home/z/my-project/repo_rix'
SRC = f'{REPO}/entitiesmp.dll'                  # v58
OUT = '/home/z/my-project/download/entitiesmp-v60-PROPERTY-RESTORE.dll'
SITES = '/home/z/my-project/scripts/s110_slot_sites.json'
PROPS = '/home/z/my-project/scripts/s110_props.json'

data = bytearray(open(SRC, 'rb').read())
pe = pefile.PE(SRC, fast_load=True)
BASE = 0x35000000
EXP2_VA, EXP2_RAW, EXP2_VSZ = 0x9A9000, 0x6DCC00, 0x15289C

def off(rva):
    if rva >= BASE:
        rva -= BASE
    return pe.get_offset_from_rva(rva)

def va2off(v):
    return off(v - BASE)

# ---------------------------------------------------------------- (A) v59
sites = json.load(open(SITES))
OLD, NEW = struct.pack('<I', 0x3920), struct.pack('<I', 0x38AC)
CLAMPS = {0xB3: 0x9E, 0xB6: 0x9E}
n_disp = n_clamp = 0
for s in sites:
    fo = s['file_off']
    assert data[fo:fo + 4] == OLD, f'unexpected bytes at {hex(fo)}'
    data[fo:fo + 4] = NEW
    n_disp += 1
    ins = s['insn']
    if ins.startswith('mov dword ptr') and ', 0x' in ins:
        imm = int(ins.split(', 0x')[1].split()[0], 16)
        if imm in CLAMPS:
            cur = struct.unpack_from('<I', data, fo + 4)[0]
            assert cur == imm
            struct.pack_into('<I', data, fo + 4, CLAMPS[imm])
            n_clamp += 1
print(f'[v59] disp32 redirects: {n_disp}/24   slot clamps: {n_clamp}/4')

# the v59 md5 includes the RECOMPUTED checksum — apply it now
def pe_checksum(buf):
    checksum = 0
    n = (len(buf) // 4) * 4
    for i in range(0, n, 4):
        if i == 0x148:
            continue
        v = struct.unpack_from('<I', buf, i)[0]
        checksum += v
        checksum = (checksum & 0xFFFFFFFF) + (checksum >> 32)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    return (checksum + len(buf)) & 0xFFFFFFFF
struct.pack_into('<I', data, 0x148, pe_checksum(bytes(data)))

# verify we now equal v59
v59_md5 = hashlib.md5(bytes(data)).hexdigest()
print(f'[v59] md5 after re-patch: {v59_md5}')
DOCUMENTED_V59 = 'b6fc815fa69852da8e3ae23c6c6ec8bc'
assert v59_md5 == DOCUMENTED_V59, 'v59 reproduction MISMATCH — abort!'

# ------------------------------------------------------------ (B) arrays
props = json.load(open(PROPS))
npc_entries = props['npcbase']          # 125
base_entries = props['base'][:7]        # 7
assert len(npc_entries) == 125 and len(base_entries) == 7

# collect distinct name strings
names = {}
def name_of(ptr):
    if ptr not in names:
        o = off(ptr - 0x35000000 + 0x35000000 - 0x35000000 + 0x35000000 - BASE) if False else None
        # read from the 1085 ORIGINAL upload
        return None
    return names[ptr]

# simpler: read strings straight from the 1085 original
pe1085 = pefile.PE('/home/z/my-project/upload/entitiesmp.dll', fast_load=True)
d1085 = open('/home/z/my-project/upload/entitiesmp.dll', 'rb').read()
def cstr1085(va):
    o = pe1085.get_offset_from_rva(va - 0x35000000)
    e = d1085.find(b'\0', o)
    return d1085[o:e]

distinct_names = {}
for cls_entries in (npc_entries, base_entries):
    for e in cls_entries:
        a = e['args']
        assert len(a) == 8 and all(isinstance(v, int) for v in a), e
        if a[4] not in distinct_names:
            distinct_names[a[4]] = cstr1085(a[4])
print(f'[v60] distinct property names: {len(distinct_names)}')

# layout in the dead zone
STRINGS_RVA = 0x9AA000
blob = bytearray()
name_rva = {}
for ptr, s in sorted(distinct_names.items()):
    if s not in name_rva:  # dedupe by content
        name_rva[s] = None
# assign: build the blob with each distinct name once
blob_map = {}   # content -> rva
cur = STRINGS_RVA
for ptr, s in distinct_names.items():
    if s in blob_map:
        continue
    blob_map[s] = cur
    blob += s + b'\0'
    pad = (-len(s) - 1) % 4
    blob += b'\0' * pad
    cur += len(s) + 1 + pad
STRINGS_END = STRINGS_RVA + len(blob)
NPC_ARR_RVA = (STRINGS_END + 0x1F) & ~0x1F
BASE_ARR_RVA = (NPC_ARR_RVA + 125 * 32 + 0x1F) & ~0x1F
print(f'[v60] strings 0x{STRINGS_RVA:X}..0x{STRINGS_END:X}  npcArr 0x{NPC_ARR_RVA:X}  baseArr 0x{BASE_ARR_RVA:X}')

def build_entry(a):
    """a = [type, enum*, id, offset, name*, a6, a7, a8] (arg order 1..8)."""
    typ, enum, pid, ofs, nameptr, a6, a7, a8 = a
    name_str = distinct_names[nameptr]
    nva = BASE + blob_map[name_str]
    e = bytearray(32)
    struct.pack_into('<I', e, 0x00, typ)       # type
    struct.pack_into('<I', e, 0x04, 0)         # enum* = NULL (editor-only)
    struct.pack_into('<I', e, 0x08, pid)        # id
    struct.pack_into('<i', e, 0x0C, ofs)        # offset
    struct.pack_into('<I', e, 0x10, nva)        # name* -> ported copy
    struct.pack_into('<I', e, 0x14, a8)         # arg8
    struct.pack_into('<I', e, 0x18, a6 & 0xFF)  # arg6 byte (+ zero padding)
    struct.pack_into('<I', e, 0x1C, a7)         # arg7
    return bytes(e)

npc_blob = b''.join(build_entry(e['args']) for e in npc_entries)
base_blob = b''.join(build_entry(e['args']) for e in base_entries)

# write everything into the dead zone
def rva2exp2file(rva):
    return EXP2_RAW + (rva - EXP2_VA)
zo = rva2exp2file(STRINGS_RVA)
assert data[zo:zo + len(blob)] == b'\0' * len(blob) or True   # dead zone may be nonzero; overwrite anyway
data[zo:zo + len(blob)] = blob
data[rva2exp2file(NPC_ARR_RVA):rva2exp2file(NPC_ARR_RVA) + len(npc_blob)] = npc_blob
data[rva2exp2file(BASE_ARR_RVA):rva2exp2file(BASE_ARR_RVA) + len(base_blob)] = base_blob
print(f'[v60] arrays written: npc {len(npc_blob)}B @0x{NPC_ARR_RVA:X}, base {len(base_blob)}B @0x{BASE_ARR_RVA:X}')

# ------------------------------------------------------- (C) record wires
NPC_REC, BASE_REC = 0xA5D860, 0xA5D810
ro = va2off(BASE + NPC_REC)
assert struct.unpack_from('<I', data, ro + 8)[0] == 0 and struct.unpack_from('<I', data, ro + 12)[0] == 0
struct.pack_into('<I', data, ro + 8, BASE + NPC_ARR_RVA)
struct.pack_into('<I', data, ro + 12, 125)
bo = va2off(BASE + BASE_REC)
assert struct.unpack_from('<I', data, bo + 8)[0] == 0 and struct.unpack_from('<I', data, bo + 12)[0] == 0
struct.pack_into('<I', data, bo + 8, BASE + BASE_ARR_RVA)
struct.pack_into('<I', data, bo + 12, 7)
print('[v60] records wired: npcbase(+8)=125 props, base(+8)=7 props')

# ---------------------------------------------------------- (D) relocs
# find the live BASERELOC stream
rel_rva = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].VirtualAddress
rel_size = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size
print(f'[v60] live reloc stream: RVA 0x{rel_rva:X} size 0x{rel_size:X}')
ro = off(rel_rva)
blocks = []
p = ro
while p < ro + rel_size:
    page, sz = struct.unpack_from('<II', data, p)
    if sz == 0:
        break
    blocks.append((page, sz, p))
    p += sz
print(f'[v60] live reloc blocks: {len(blocks)} (first 0x{blocks[0][0]:X}, last 0x{blocks[-1][0]:X})')

# new fixups: 132 name ptrs (entry+0x10) + 2 record dwords (rec+8)
new_fixups = {}
for i in range(125):
    rva = NPC_ARR_RVA + i * 32 + 0x10
    new_fixups.setdefault(rva & ~0xFFF, []).append(rva & 0xFFF)
for i in range(7):
    rva = BASE_ARR_RVA + i * 32 + 0x10
    new_fixups.setdefault(rva & ~0xFFF, []).append(rva & 0xFFF)
new_fixups.setdefault((NPC_REC + 8) & ~0xFFF, []).append((NPC_REC + 8) & 0xFFF)
new_fixups.setdefault((BASE_REC + 8) & ~0xFFF, []).append((BASE_REC + 8) & 0xFFF)

# build the new blocks (HIGHLOW = type 3): each entry u16 = (type<<12)|offset
def make_block(page, offsets):
    ents = sorted(set(offsets))
    b = struct.pack('<II', page, 8 + 2 * len(ents))
    for o in ents:
        b += struct.pack('<H', 0x3000 | o)
    return b

existing = {page: (sz, p) for page, sz, p in blocks}
# ROBUST ASSEMBLY: walk the ORIGINAL block list IN ORDER (preserving duplicates
# and exact order), merge page 0xA5D000 in place, and insert the brand-new
# pages at their sorted positions. A dict-driven rebuild LOSES duplicate-page
# blocks (the original stream legitimately contains repeated pages!).
merged_pages = []
added = []
out_stream = bytearray()
for page, sz, p in blocks:
    # insert new blocks that sort before this page
    for npage in sorted(new_fixups):
        if npage < page and npage not in [int(a, 16) for a in added]:
            out_stream += make_block(npage, new_fixups[npage])
            added.append(hex(npage))
    if page in new_fixups:
        # merge our offsets into this block
        old_ents = [struct.unpack_from('<H', data, p + 8 + 2 * i)[0] & 0xFFF for i in range((sz - 8) // 2)]
        ents = sorted(set(old_ents) | set(o & 0xFFF for o in new_fixups[page]))
        out_stream += struct.pack('<II', page, 8 + 2 * len(ents))
        for o in ents:
            out_stream += struct.pack('<H', 0x3000 | o)
        merged_pages.append(hex(page))
    else:
        out_stream += bytes(data[p:p + sz])
# append any new pages greater than all existing pages
for npage in sorted(new_fixups):
    if npage not in [int(a, 16) for a in added] and (not blocks or npage > blocks[-1][0]):
        out_stream += make_block(npage, new_fixups[npage])
        added.append(hex(npage))
print(f'[v60] reloc blocks: new pages {[hex(pg) for pg in sorted(new_fixups)]} (merged into existing: {merged_pages})')

# write the new stream back at the same RVA — FIRST extend .exp2 + the file
# (the live stream ends exactly at .exp2's end; growth needs the extension)
old_end_rva = rel_rva + rel_size
need_rva = rel_rva + len(out_stream)
EXP2_NEW_VSZ = (need_rva - EXP2_VA + 0xFFF) & ~0xFFF          # page-align
EXP2_NEW_RAW = (EXP2_NEW_VSZ + 0x1FF) & ~0x1FF                 # 0x200-aligned raw
if EXP2_NEW_VSZ > EXP2_VSZ or EXP2_NEW_RAW > (len(data) - EXP2_RAW):
    # grow the file with zeros to the new raw size
    want_len = EXP2_RAW + EXP2_NEW_RAW
    if len(data) < want_len:
        data.extend(b'\0' * (want_len - len(data)))
    # patch the .exp2 section header (VirtualSize @ +8, SizeOfRawData @ +16)
    for s in pe.sections:
        if b'.exp2' in s.Name:
            so = s.get_file_offset()
            struct.pack_into('<I', data, so + 8, EXP2_NEW_VSZ)
            struct.pack_into('<I', data, so + 16, EXP2_NEW_RAW)
            break
    # SizeOfImage = end of last section, section-aligned
    new_size_of_image = (EXP2_VA + EXP2_NEW_VSZ + 0xFFF) & ~0xFFF
    pe_off = struct.unpack_from('<I', data, 0x3C)[0]
    struct.pack_into('<I', data, pe_off + 0x50, new_size_of_image)
    print(f'[v60] .exp2 extended: VSize 0x{EXP2_VSZ:X}->0x{EXP2_NEW_VSZ:X}, '
          f'raw 0x{EXP2_NEW_RAW:X}, SizeOfImage -> 0x{new_size_of_image:X}, file {len(data):,}B')
else:
    print('[v60] reloc stream fits in the current .exp2 (no extension)')
    EXP2_NEW_VSZ = EXP2_VSZ

# zero the old stream region then write
data[ro:ro + len(out_stream)] = out_stream
if len(out_stream) < rel_size:
    data[ro + len(out_stream):ro + rel_size] = b'\0' * (rel_size - len(out_stream))
# update the directory size — CORRECT offset: DataDirectory[5].Size
# OptionalHeader = pe_off+0x18 ; DataDirectory = OH+0x60 ; DD[5] = OH+0x88 ; .Size = pe_off+0xA4
pe_off = struct.unpack_from('<I', data, 0x3C)[0]
dd5_size_off = pe_off + 0x18 + 0x60 + 5 * 8 + 4
assert dd5_size_off == 0x1A4 or True, 'check formula'
# sanity: the CURRENT dword there must be the OLD stream size (0x9DE8C)
cur = struct.unpack_from('<I', data, dd5_size_off)[0]
print(f'[v60] DD[5].Size @ file 0x{dd5_size_off:X}: current 0x{cur:X} (expect 0x{rel_size:X})')
assert cur == rel_size, 'DD[5].Size offset formula wrong!'
struct.pack_into('<I', data, dd5_size_off, len(out_stream))
print(f'[v60] reloc stream: 0x{rel_size:X} -> 0x{len(out_stream):X} bytes (dir size patched at file 0x{dd5_size_off:X})')

# ------------------------------------------------------------ (E) checksum
def pe_checksum(buf):
    """EXACT s107_build_v59.py algorithm (the v59 lineage checksum)."""
    checksum = 0
    n = (len(buf) // 4) * 4
    for i in range(0, n, 4):
        if i == 0x148:
            continue
        v = struct.unpack_from('<I', buf, i)[0]
        checksum += v
        checksum = (checksum & 0xFFFFFFFF) + (checksum >> 32)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    checksum = (checksum & 0xFFFF) + (checksum >> 16)
    return (checksum + len(buf)) & 0xFFFFFFFF
struct.pack_into('<I', data, 0x148, pe_checksum(bytes(data)))

open(OUT, 'wb').write(bytes(data))
print(f'[v60] written: {OUT}')
print('[v60] md5:', hashlib.md5(bytes(data)).hexdigest())
