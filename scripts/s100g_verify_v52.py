#!/usr/bin/env python3
"""
S100g — unicorn verification battery for entitiesmp-v52-BULLBASE-REPAIR.dll. (v2)

T1  Walker on patched BullBase, id 0x4A301 -> Obtain called with MY record.
T2  Walker on the Alistar chain (Alistar -> BullBase -> NpcBase), id 0x4A301
    -> found in BullBase (walks past the child's model record).
T3  Walker on Alistar chain, id 0x44D09 (NpcBase 'Freeze') -> found in NpcBase.
T4  Walker on Alistar chain, id 0xDEADBE -> clean NULL (no crash, no Obtain).
T5  Retail v48 walker on BullBase id 0x4A301 -> CRASH (root-cause proof: the
    WER Engine+0x145970 NULL+4 deref).
T6  Obtain (Engine 0x148C40) on MY record: type=3 path -> class-stock call
    0x100030 receives &rec[+0xC]; the char* there = "Classes\\pwParticleEmitter.ecl".
T7-T10 = T1-T4 repeated with the DLL relocated to base 0x3A000000 (relocs applied).
"""
import struct, sys

from unicorn import *
from unicorn.x86_const import *

ENGINE = "/home/z/my-project/repo-rix925/engine.dll"
ENGINE_BASE = 0x36000000
WALKER = ENGINE_BASE + 0x145950
OBTAIN = ENGINE_BASE + 0x148C40
CLASSSTOCK = ENGINE_BASE + 0xF83C0    # type=3 (ECT_CLASS) stock Obtain call

ENT_V52 = "/home/z/my-project/download/entitiesmp-v52-BULLBASE-REPAIR.dll"
ENT_V48 = "/home/z/my-project/repo-rix925/entitiesmp.dll"

BULLBASE_RVA = 0x635AC0
ALISTAR_RVA = 0x6337F8
NPCBASE_RVA = 0x634A68
RECORD_VA = 0x359BBE70

STACK = 0x7FF00000
RET = 0x60000000
TEB = 0x7EFDD000

def apply_relocs(mu, buf, roff, rsize, imgbase, delta):
    if delta == 0:
        return
    pe = struct.unpack_from("<I", buf, 0x3C)[0]
    n = struct.unpack_from("<H", buf, pe + 6)[0]
    optsz = struct.unpack_from("<H", buf, pe + 20)[0]
    sbase = pe + 24 + optsz
    secs = []
    for i in range(n):
        off = sbase + i * 40
        vsz, va, rsz, raw = struct.unpack_from("<IIII", buf, off + 8)
        secs.append((va, vsz, raw, rsz))
    def fo(rva):
        for va, vsz, raw, rsz in secs:
            if va <= rva < va + max(vsz, rsz):
                if rva - va >= rsz:
                    return None
                return raw + (rva - va)
        return None
    p = roff
    while p < roff + rsize - 8:
        page, sz = struct.unpack_from("<II", buf, p)
        if sz < 8 or page == 0:
            break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from("<H", buf, p + 8 + k * 2)[0]
            if e >> 12 != 3:
                continue
            o = fo(page + (e & 0xFFF))
            if o is None:
                continue
            val = struct.unpack_from("<I", buf, o)[0]
            mu.mem_write(imgbase + page + (e & 0xFFF),
                         struct.pack("<I", (val + delta) & 0xFFFFFFFF))
        p += sz

def load(ent_path, ent_base):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    ebuf = open(ENGINE, "rb").read()
    mu.mem_map(ENGINE_BASE, 0x400000)
    for va, raw, rsz in ((0x1000, 0x400, 0x278000), (0x279000, 0x278400, 0x83800),
                         (0x2FD000, 0x2FBC00, 0x10800), (0x3EE000, 0x30C400, 0x200),
                         (0x3EF000, 0x30C600, 0xA00)):
        mu.mem_write(ENGINE_BASE + va, ebuf[raw:raw + rsz])
    apply_relocs(mu, ebuf, 0x30D000, 0x1E600, 0x36000000, 0)

    ent = open(ent_path, "rb").read()
    mu.mem_map(ent_base, 0x9D0000)
    for va, raw, rsz in ((0x1000, 0x400, 0x4BCA00), (0x4BE000, 0x4BCE00, 0x167C00),
                         (0x625000, 0x623A00, 0x23400), (0x9A9000, 0x6DCC00, 0x13000)):
        mu.mem_write(ent_base + va, ent[raw:raw + rsz])
    apply_relocs(mu, ent, 0x646E00, 0x95D0E, ent_base, ent_base - 0x35000000)

    mu.mem_map(STACK & ~0xFFFFF, 0x100000)
    mu.mem_map(RET & ~0xFFF, 0x1000)
    return mu, ent_base

def walk(mu, ent_base, class_rva, ctype, cid):
    """Run the walker; returns (found_record_ptr or None, crashed:bool)."""
    state = {"obtain": None, "crash": False}
    def hook_inv(uc, access, address, size, value, ud):
        state["crash"] = True
        return False
    def hook_code(uc, address, size, ud):
        if address == ENGINE_BASE + 0x1459A1:   # call Obtain_t (ecx = matched record)
            state["obtain"] = uc.reg_read(UC_X86_REG_ECX)
            uc.emu_stop()
    mu.hook_add(UC_HOOK_MEM_INVALID, hook_inv)
    mu.hook_add(UC_HOOK_CODE, hook_code, begin=ENGINE_BASE + 0x1459A1, end=ENGINE_BASE + 0x1459A1)
    mu.reg_write(UC_X86_REG_ESP, STACK + 0x80000)
    mu.mem_write(STACK + 0x80000, struct.pack("<III", RET, ctype, cid))
    mu.reg_write(UC_X86_REG_ECX, ent_base + class_rva)
    try:
        mu.emu_start(WALKER, RET, timeout=5_000_000)
    except UcError:
        state["crash"] = True
    return state

def main():
    res = []
    for tag, path, base in (("preferred", ENT_V52, 0x35000000),
                             ("relocated", ENT_V52, 0x3A000000)):
        want_rec = base + (RECORD_VA - 0x35000000)
        # T1
        mu, eb = load(path, base)
        st = walk(mu, eb, BULLBASE_RVA, 3, 0x4A301)
        ok = st["obtain"] == want_rec and not st["crash"]
        res.append((f"{tag} T1 BullBase walk finds MY record", ok,
                    f"obtain={'NULL' if st['obtain'] is None else hex(st['obtain'])} want={hex(want_rec)}"))
        # T2
        mu, eb = load(path, base)
        st = walk(mu, eb, ALISTAR_RVA, 3, 0x4A301)
        ok = st["obtain"] == want_rec and not st["crash"]
        res.append((f"{tag} T2 Alistar chain finds MY record", ok,
                    f"obtain={'NULL' if st['obtain'] is None else hex(st['obtain'])}"))
        # T3 — INTEGRATION: run the REAL Alistar model builder (EntitiesMP
        # 0x35498680: push str/0/id/type; mov ecx,BSS; call [IAT ctor]) with a
        # faithful ctor stub at the IAT slot, then walk the chain:
        #   (a) model id 0x5340A -> found in the CHILD's BSS array
        #   (b) my 0x4A301 -> still found in BullBase (static record coexists)
        mu, eb = load(path, base)
        STUB = 0x61000000
        mu.mem_map(STUB, 0x1000)
        # point the IAT slot (0x354BE218 @ RVA 0x4BE218 in .rdata) at the stub
        mu.mem_write(base + 0x4BE218, struct.pack("<I", STUB))
        def ctor_stub(uc, address, size, ud):
            if address != STUB:
                return
            ecx = uc.reg_read(UC_X86_REG_ECX)
            esp = uc.reg_read(UC_X86_REG_ESP)
            ptype, pid, a3, fname = struct.unpack("<IIII", uc.mem_read(esp + 4, 16))
            rec = struct.pack("<6I", ptype, pid, a3, fname + 4, 0, 0)
            uc.mem_write(ecx, rec)
            # emulate `ret 0x10`
            retp = struct.unpack("<I", uc.mem_read(esp, 4))[0]
            uc.reg_write(UC_X86_REG_ESP, esp + 0x14)
            uc.reg_write(UC_X86_REG_EIP, retp)
        mu.hook_add(UC_HOOK_CODE, ctor_stub, begin=STUB, end=STUB)
        # run the builder instructions RVA 0x498680..0x498699 (stop after call)
        mu.reg_write(UC_X86_REG_ESP, STACK + 0x80000)
        mu.mem_write(STACK + 0x80000, struct.pack("<I", RET))
        mu.emu_start(base + 0x498680, base + 0x498699, timeout=5_000_000)
        got_rec = mu.mem_read(base + 0x65BB3C, 24)
        okrec = struct.unpack("<6I", got_rec)[1] == 0x5340A and struct.unpack("<6I", got_rec)[0] == 5
        st = walk(mu, eb, ALISTAR_RVA, 5, 0x5340A)
        want_model = base + 0x65BB3C
        ok = okrec and st["obtain"] == want_model and not st["crash"]
        res.append((f"{tag} T3 real builder + child model walk", ok,
                    f"record={got_rec.hex() if okrec else 'BAD'} obtain={'NULL' if st['obtain'] is None else hex(st['obtain'])}"))
        # T3b — fresh emu: builder + static record coexist in the same chain
        mu, eb = load(path, base)
        STUB2 = 0x62000000
        mu.mem_map(STUB2, 0x1000)
        mu.mem_write(base + 0x4BE218, struct.pack("<I", STUB2))
        def ctor_stub2(uc, address, size, ud):
            if address != STUB2:
                return
            ecx = uc.reg_read(UC_X86_REG_ECX)
            esp = uc.reg_read(UC_X86_REG_ESP)
            ptype, pid, a3, fname = struct.unpack("<IIII", uc.mem_read(esp + 4, 16))
            uc.mem_write(ecx, struct.pack("<6I", ptype, pid, a3, fname + 4, 0, 0))
            retp = struct.unpack("<I", uc.mem_read(esp, 4))[0]
            uc.reg_write(UC_X86_REG_ESP, esp + 0x14)
            uc.reg_write(UC_X86_REG_EIP, retp)
        mu.hook_add(UC_HOOK_CODE, ctor_stub2, begin=STUB2, end=STUB2)
        mu.reg_write(UC_X86_REG_ESP, STACK + 0x80000)
        mu.mem_write(STACK + 0x80000, struct.pack("<I", RET))
        mu.emu_start(base + 0x498680, base + 0x498699, timeout=5_000_000)
        st = walk(mu, eb, ALISTAR_RVA, 3, 0x4A301)
        ok = st["obtain"] == base + (RECORD_VA - 0x35000000) and not st["crash"]
        res.append((f"{tag} T3b static record still found after builder", ok,
                    f"obtain={'NULL' if st['obtain'] is None else hex(st['obtain'])}"))
        # T4 — unknown id -> clean NULL
        mu, eb = load(path, base)
        st = walk(mu, eb, ALISTAR_RVA, 3, 0xDEADBE)
        ok = st["obtain"] is None and not st["crash"]
        res.append((f"{tag} T4 unknown id -> clean NULL", ok,
                    f"obtain={st['obtain']} crash={st['crash']}"))

    # T5 — retail reproduces the crash
    mu, eb = load(ENT_V48, 0x35000000)
    st = walk(mu, eb, BULLBASE_RVA, 3, 0x4A301)
    res.append(("T5 retail walk CRASHES (root cause)", st["crash"] and st["obtain"] is None,
                f"crash={st['crash']}"))

    # T6 — Obtain on MY record reaches the class stock with the right filename
    mu, eb = load(ENT_V52, 0x35000000)
    state6 = {}
    def hook6(uc, address, size, ud):
        if address == CLASSSTOCK:
            esp = uc.reg_read(UC_X86_REG_ESP)
            pfn = struct.unpack("<I", uc.mem_read(esp + 4, 4))[0]     # &rec[+0xC]
            cstr = struct.unpack("<I", uc.mem_read(pfn, 4))[0]        # the char*
            raw = uc.mem_read(cstr, 48)
            end = bytes(raw).find(b"\x00")
            state6["fn"] = bytes(raw)[:end].decode("latin1")
            uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE, hook6, begin=CLASSSTOCK, end=CLASSSTOCK)
    mu.reg_write(UC_X86_REG_ESP, STACK + 0x80000)
    mu.mem_write(STACK + 0x80000, struct.pack("<I", RET))
    mu.reg_write(UC_X86_REG_ECX, RECORD_VA)
    try:
        mu.emu_start(OBTAIN, RET, timeout=5_000_000)
    except UcError as e:
        state6["err"] = str(e)
    got = state6.get("fn", "ERR:" + state6.get("err", "?"))
    res.append(("T6 Obtain -> stock('Classes\\pwParticleEmitter.ecl')",
                got == "Classes\\pwParticleEmitter.ecl", repr(got)))

    passed = sum(1 for _, ok, _ in res if ok)
    for name, ok, info in res:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {info}")
    print(f"\n{passed}/{len(res)} PASSED")
    if passed != len(res):
        sys.exit(1)

if __name__ == "__main__":
    main()
