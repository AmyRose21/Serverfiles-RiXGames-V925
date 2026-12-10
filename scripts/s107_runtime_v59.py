#!/usr/bin/env python3
"""
S107-RUNTIME-v59 — Unicorn runtime verification of the patched slot writes.

Map entitiesmp-v59 at the preferred base AND at an ASLR-shifted base (relocs
applied), build a mini-IAT (every import resolves to a harmless stub returning
0), call the patched family Initialize functions on a zeroed 0x3AC8 object and
verify:
   [this+0x38AC] == 158   (the unified slot field, native 925 offset)
   [this+0x3920] == 0     (the old 1085 offset: untouched)
Tested functions (the 5 slot writers):
   0x359FDDE0 (Amelia Initialize), 0x359FCE54, 0x359FD234, 0x359FD654,
   0x359FD9C4 (the clamped family initializes) — each with its function entry
   (the sites are at +4 inside those small functions; entry = site_va-4).
"""
import struct
import sys

import pefile
from unicorn import *
from unicorn.x86_const import *

V59 = "/home/z/my-project/rakion-work/entitiesmp-v59-SLOT-UNIFY.dll"
PREFERRED = 0x35000000

FAIL = 0
def check(label, ok, detail=""):
    global FAIL
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f" — {detail}" if detail else ""))
    if not ok:
        FAIL += 1

def load_at(loadbase):
    pe = pefile.PE(V59)
    delta = loadbase - pe.OPTIONAL_HEADER.ImageBase   # BEFORE mmap mutates ImageBase
    img = pe.get_memory_mapped_image(ImageBase=loadbase)
    size = ((pe.OPTIONAL_HEADER.SizeOfImage + 0xFFF) // 0x1000) * 0x1000
    uc = Uc(UC_ARCH_X86, UC_MODE_32)
    uc.mem_map(loadbase, size + 0x10000)
    uc.mem_write(loadbase, img)
    # apply relocs for the delta (delta computed before the mmap mutation)
    if delta:
        for blk in pe.DIRECTORY_ENTRY_BASERELOC:
            for ent in blk.entries:
                if ent.type == 0:
                    continue
                # pefile: ent.rva is the FULL target RVA (page + offset)
                addr = loadbase + ent.rva
                if ent.type == 3:  # HIGHLOW
                    v = struct.unpack("<I", uc.mem_read(addr, 4))[0]
                    uc.mem_write(addr, struct.pack("<I", v + delta))
    # mini-IAT: every import slot -> a stub that returns 0
    SCRATCH = 0x08000000
    uc.mem_map(SCRATCH, 0x10000)
    STUB = SCRATCH + 0x8000
    uc.mem_write(STUB, bytes.fromhex("31c0c3"))  # xor eax,eax; ret
    n_slots = 0
    pe_clean = pefile.PE(V59)  # untouched instance: import addresses at PREFERRED base
    for entry in pe_clean.DIRECTORY_ENTRY_IMPORT:
        for imp in entry.imports:
            if imp.address:
                # imp.address is a VA at the PREFERRED base; shift by delta
                slot = imp.address + delta
                uc.mem_write(slot, struct.pack("<I", STUB))
                n_slots += 1
    # STACK
    STACK = 0x00200000
    uc.mem_map(STACK, 0x100000)
    return uc, pe, STUB, STACK, n_slots, delta

def run_init(uc, func_va, STACK, STUB, obj_size=0x3AC8):
    OBJ = 0x09000000
    try:
        uc.mem_read(OBJ, 4)
    except UcError:
        uc.mem_map(OBJ, 0x10000)
    uc.mem_write(OBJ, b"\x00" * obj_size)
    TUN = STUB + 0x100
    uc.mem_write(TUN, bytes.fromhex("c3"))  # ret
    state = {"fault": None}

    def on_invalid(uc_, access, address, size, value, ud):
        state["fault"] = (access, address, uc_.reg_read(UC_X86_REG_EIP))
        uc_.emu_stop()
        return False

    h = uc.hook_add(UC_HOOK_MEM_INVALID, on_invalid)
    sp = STACK + 0x100000 - 0x1000
    uc.mem_write(sp, struct.pack("<I", TUN))
    uc.reg_write(UC_X86_REG_ESP, sp)
    uc.reg_write(UC_X86_REG_EBP, STACK + 0x100000)
    uc.reg_write(UC_X86_REG_ECX, OBJ)
    try:
        uc.emu_start(func_va, TUN, count=5_000_000)
    except UcError:
        pass  # the invalid hook stops us; the slot write happens at +4 before any fault
    uc.hook_del(h)
    slot_new = struct.unpack("<I", uc.mem_read(OBJ + 0x38AC, 4))[0]
    slot_old = struct.unpack("<I", uc.mem_read(OBJ + 0x3920, 4))[0]
    return slot_new, slot_old, state["fault"]

FUNCS = [
    ("Amelia Initialize 0x359FDDE0", 0x359FDDE0),
    ("family init A (was 0xB3)", 0x359FCE50),
    ("family init B (was 0xB6)", 0x359FD230),
    ("family init C (was 0xB3)", 0x359FD650),
    ("family init D (was 0xB6)", 0x359FD9C0),
]

for loadbase in (PREFERRED, PREFERRED + 0x120000):
    print(f"\n=== load base {hex(loadbase)} ===")
    uc, pe, stub, stack, nslots, delta = load_at(loadbase)
    check(f"IAT stubbed ({nslots} slots)", nslots > 1200, str(nslots))
    for label, va in FUNCS:
        fva = va + delta
        try:
            s_new, s_old, fault = run_init(uc, fva, stack, stub)
            check(f"{label}: [this+0x38AC]={s_new} [old 0x3920]={s_old}",
                  s_new == 158 and s_old == 0,
                  f"new={s_new} old={s_old} fault={'addr='+hex(fault[1])+' eip='+hex(fault[2])+' access='+str(fault[0]) if fault else 'none'}")
        except UcError as ex:
            check(f"{label}: emu error", False, str(ex))
        # reset for next
        OBJ = 0x09000000
        uc.mem_write(OBJ, b"\x00" * 0x3AC8)

print(f"\nRESULT: {'ALL PASS' if FAIL == 0 else str(FAIL) + ' FAILURES'}")
sys.exit(1 if FAIL else 0)
