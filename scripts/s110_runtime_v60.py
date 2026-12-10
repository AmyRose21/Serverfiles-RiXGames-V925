#!/usr/bin/env python3
"""
S110-RUNTIME-v60 — unicorn execution of the REAL 925 engine walker
(CDLLEntityClass::PropertyForTypeAndID @ Engine.dll+0x145890) against the
v60-patched entitiesmp records, at TWO ASLR bases (delta 0 and 0x120000),
relocs applied, per the proven s107 recipe (LEARNING.md #5).

Probes:
  P1 npcbase record, (type=7, id=0x44D01)  -> entry, offset 0x364
  P2 npcbase record, (type=5, id=0x44D04)  -> entry, offset 0x37C
  P3 base    record, (type=3, id=0x192D01) -> entry, offset 0x3AC8
  P4 amelia  record, (type=7, id=0x44D01)  -> found VIA PARENT CHAIN (walk
     amelia -> base -> npcbase), offset 0x364
  P5 npcbase record, (type=7, id=0x00FFFF) -> NULL (clean miss, second pass
     finds no masked match either)
"""
import struct
import pefile
from unicorn import *
from unicorn.x86_const import *

V60 = '/home/z/my-project/download/entitiesmp-v60-PROPERTY-RESTORE.dll'
ENG = '/home/z/my-project/repo_rix/engine.dll'
E_BASE = 0x36000000          # engine preferred base (no relocs needed)
E_WALKER_RVA = 0x145890

def load_image(uc, path, base):
    pe = pefile.PE(path, fast_load=True)
    data = open(path, 'rb').read()
    # image size aligned
    size = (pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) & ~0xFFF
    uc.mem_map(base, size, UC_PROT_ALL)
    for s in pe.sections:
        if s.SizeOfRawData:
            uc.mem_write(base + s.VirtualAddress, data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData])
    return pe

def apply_relocs(uc, pe, base, newbase):
    delta = newbase - base
    if delta == 0:
        return
    data = open(V60, 'rb').read()
    rel_rva = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].VirtualAddress
    rel_size = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5].Size
    if not rel_rva or not rel_size:
        return
    off = pe.get_offset_from_rva(rel_rva)
    p = off
    end = off + rel_size
    raw = data
    while p < end:
        page, sz = struct.unpack_from('<II', raw, p)
        if sz == 0:
            break
        for i in range((sz - 8) // 2):
            e = struct.unpack_from('<H', raw, p + 8 + 2 * i)[0]
            if (e >> 12) == 3:
                o = e & 0xFFF
                va = newbase + page + o
                v = struct.unpack('<I', uc.mem_read(va, 4))[0]
                uc.mem_write(va, struct.pack('<I', (v + delta) & 0xFFFFFFFF))
        p += sz

fails = []
def check(name, cond, extra=''):
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}" + (f' — {extra}' if extra else ''))
    if not cond:
        fails.append(name)

for NEWBASE in (0x35000000, 0x35120000):
    print(f'== ASLR base 0x{NEWBASE:08X} ==')
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    pe = load_image(uc, V60, NEWBASE)
    # relocations for the delta
    apply_relocs(uc, pe, 0x35000000, NEWBASE)
    # map the engine at ITS preferred base (walker only touches its own code+stack)
    load_image(uc, ENG, E_BASE)
    stack = 0x00300000
    uc.mem_map(stack, 0x10000)
    RET_SENTINEL = 0x00090000
    uc.mem_map(RET_SENTINEL & ~0xFFF, 0x1000)

    def call_walker(rec_va, typ, pid):
        esp = stack + 0x8000
        uc.mem_write(esp, struct.pack('<I', RET_SENTINEL))
        uc.mem_write(esp + 4, struct.pack('<I', typ))
        uc.mem_write(esp + 8, struct.pack('<I', pid))
        uc.reg_write(UC_X86_REG_ESP, esp)
        uc.reg_write(UC_X86_REG_EBP, stack + 0x8100)
        uc.reg_write(UC_X86_REG_ECX, rec_va)
        uc.emu_start(E_BASE + E_WALKER_RVA, RET_SENTINEL, timeout=5_000_000)
        return uc.reg_read(UC_X86_REG_EAX)

    base = NEWBASE
    def entry_fields(ret):
        raw = uc.mem_read(ret, 32)
        return struct.unpack('<8I', bytes(raw))

    # P1
    r = call_walker(base + 0xA5D860, 7, 0x44D01)
    ok = r != 0
    f = entry_fields(r) if ok else (0,)*8
    check('P1 (7,0x44D01) hit', ok and f[2] == 0x44D01 and f[3] == 0x364 and f[0] == 7,
          f'ret=0x{r:X} id=0x{f[2]:X} off=0x{f[3]:X}')
    # P2
    r = call_walker(base + 0xA5D860, 5, 0x44D04)
    f = entry_fields(r) if r else (0,)*8
    check('P2 (5,0x44D04) hit', r != 0 and f[3] == 0x37C, f'off=0x{f[3]:X}')
    # P3
    r = call_walker(base + 0xA5D810, 3, 0x192D01)
    f = entry_fields(r) if r else (0,)*8
    check('P3 (3,0x192D01) hit', r != 0 and f[3] == 0x3AC8, f'off=0x{f[3]:X}')
    # P4 parent-chain lookup from the amelia leaf
    r = call_walker(base + 0xA5D7C0, 7, 0x44D01)
    f = entry_fields(r) if r else (0,)*8
    check('P4 leaf->parent chain hit', r != 0 and f[3] == 0x364, f'ret=0x{r:X} off=0x{f[3]:X}')
    # P5 clean miss
    r = call_walker(base + 0xA5D860, 7, 0x00FFFF)
    check('P5 miss -> NULL', r == 0, f'ret=0x{r:X}')
    # name pointer relocated: read the string through the mapped image
    if r == 0:
        r2 = call_walker(base + 0xA5D860, 7, 0x44D01)
        f2 = entry_fields(r2)
        s = uc.mem_read(f2[4], 16).split(b'\0')[0]
        check('name pointer readable via reloc', f2[4] >= base + 0x9AA000 and f2[4] < base + 0x9AA200,
              f'name@0x{f2[4]:08X}')

print()
print('=' * 60)
print(f'RUNTIME RESULT: {len(fails)} failures' + (f': {fails}' if fails else ' — ALL PASS'))
print('=' * 60)
