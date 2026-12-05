#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66 v37 UNICORN BATTERY — the anti-stagger native pattern, verified.

Cases (each on 2 ASLR bases):
  boss_072 : boss instance (fake vtable copy, slot68 = REAL clone-vtable slot68
             loaded from the relocated image = Diablo RD) + DamageInfo kind 0x72
             -> MUST: never enter any of the 5 pain functions nor the angel RD;
             HP [this+0x270] must drop by exactly DI[2]; secondary [0x278] by
             DI[4]; kick (0x16f380) reached; return to the fake retaddr with
             `ret 8` convention (ESP == entry-esp-8 after ret popped 2 args).
  boss_070 : same with kind 0x70 (AcidPoison) — same expectations.
  boss_083 : same with kind 0x83 (Stun) — same expectations.
  npc_072  : positive control — fake NPC whose slot68 = REAL angel RD (retail
             bytes now that v37 restored them) -> MUST reach the stagger
             0x175690 with [esp] == 0x176c15+delta (retail call return addr),
             i.e. the retail convention with a real CALL; also the boss stubs
             (0x9a9a60..) must NEVER execute.
  npc_081  : positive control kind 0x81 -> reaches Weakening 0x1680c0 with
             [esp] == 0x176cea+delta.

Method (per S63/S64 lessons): load REAL sections by RVA, apply REAL HIGHLOW
relocs like the loader, mock ONLY IAT imports + engine globals; real code runs
from function entry to the final `ret 8` (callee-return is exercised).
"""
import struct, sys
from unicorn import *
from unicorn.x86_const import *
import pefile

DLL = '/home/z/my-project/rakion/work/s66/entitiesmp_v37.dll'
d = open(DLL, 'rb').read()
pe = pefile.PE(data=d)

PAIN = {0x175690:'stagger', 0x167f80:'Tried', 0x168220:'AcidPoison',
        0x1680c0:'Weakening', 0x175410:'Stun'}
ANGEL_RD = 0x176b10
STUB_LO, STUB_HI = 0x9a9a60, 0x9a9af0
VT68_RVA = 0x9a9110
KICK = 0x16f380

SCRATCH  = 0x50000000
TEB      = 0x7ff00000
SEHFR    = 0x7ff01000

def build(base):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    # --- map + load sections by RVA ---
    for s in pe.sections:
        va = s.VirtualAddress; vs = s.Misc_VirtualSize
        maplen = (vs + 0xFFF) // 0x1000 * 0x1000
        mu.mem_map(base+va, maplen)
        mu.mem_write(base+va, d[s.PointerToRawData:s.PointerToRawData+s.SizeOfRawData])
    # --- apply HIGHLOW relocs like the loader ---
    delta = base - pe.OPTIONAL_HEADER.ImageBase
    rdir = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
    ro = None
    for s in pe.sections:
        if s.VirtualAddress <= rdir.VirtualAddress < s.VirtualAddress+s.Misc_VirtualSize:
            ro = s.PointerToRawData + (rdir.VirtualAddress - s.VirtualAddress)
    blob = d[ro:ro+rdir.Size]
    p = 0
    while p < len(blob):
        pg, sz = struct.unpack('<II', blob[p:p+8])
        if pg == 0 and sz == 0: break
        n = (sz-8)//2
        for i in range(n):
            if p+8+2*i+2 > len(blob): break
            e = struct.unpack('<H', blob[p+8+2*i:p+8+2*i+2])[0]
            if (e >> 12) == 3:
                a = base + pg + (e & 0xFFF)
                v = struct.unpack('<I', mu.mem_read(a, 4))[0]
                mu.mem_write(a, struct.pack('<I', v + delta))
        p += sz
    # --- TEB + SEH frame (S59 lesson: no FS_BASE in 32-bit; fs:[X] == [X] with
    #     base 0 -> map page 0 and put the SEH chain head at address 0) ---
    mu.mem_map(0, 0x1000)
    mu.mem_map(TEB, 0x2000)
    mu.mem_write(0, struct.pack('<I', SEHFR))
    mu.mem_write(SEHFR, struct.pack('<II', 0xFFFFFFFF, SCRATCH+0x100))  # next,handler(canary ret)
    # --- scratch ---
    mu.mem_map(SCRATCH, 0x800000)   # 8MB: the Xenesis 4.4MB table lives here
    S = lambda off: SCRATCH+off
    # canary stubs
    def stub(off, code):
        mu.mem_write(S(off), code)
        return S(off)
    RET0   = stub(0x100, b'\x31\xc0\xc3')                    # xor eax,eax; ret
    RET1   = stub(0x110, b'\xb8\x01\x00\x00\x00\xc3')        # mov eax,1; ret
    RET4   = stub(0x120, b'\xc2\x04\x00')                     # ret 4
    RET8   = stub(0x130, b'\xc2\x08\x00')                     # ret 8
    RETC4  = stub(0x140, b'\x89\xc8\xc2\x04\x00')             # mov eax,ecx; ret 4
    FLD1R  = stub(0x150, b'\xd9\xe8\xc3')                     # fld1; ret
    FSQRTR = stub(0x160, b'\xd9\xfa\xc3')                     # fsqrt; ret
    # bump-allocator heap (used by operator new / MEM_ReAlloc mocks)
    HEAP_PTR = S(0x5f000)
    HEAP = S(0x60000)
    mu.mem_write(HEAP_PTR, struct.pack('<I', HEAP))
    # --- IAT mocks ---
    IAT_MOCKS = {
        0x354be2a0: RET8,        # CEntity::SendEvent(event&, int)
        0x354be074: RET4,        # CTString::CTString(char*)
        0x354be248: RET0,        # ~CTString
        0x354be05c: RET0,        # ~CEntityEvent
        0x354be058: RET0,        # AddReference
        0x354be054: RET0,        # RemReference
        0x354be6a0: RET0,        # IsDerivedFromClass (cdecl, caller cleans)
        0x354be388: RET0,        # IsDerivedFromClass(entity, CDLLEntityClass*) cdecl
        0x354be07c: RET0,        # IsOfClass(entity, char*) cdecl
        0x354be634: RET1,        # IsLocalEntity -> 1
        0x354be630: stub(0x190, b'\xb8\x01\x00\x00\x00\xc2\x04\x00'),  # IsFlagOn -> 1, ret 4
        0x354bea44: RET0,        # CNetMessage()
        0x354bea3c: RET0,        # ~CNetMessage
        0x354be6d4: RETC4,       # CNetMessage::operator<<
        0x354beb2c: stub(0x170, b'\xc2\x10\x00'),   # SendPacket_Reliable (4 args)
        0x354be8f8: RET0,        # FieldInfo::GetMySlotNumber
        0x354be5b0: stub(0x180, b'\x8b\x44\x24\x04\x89\x30\xc2\x04\x00'),  # GetEntityClassInfo
        0x354be4bc: stub(0x300, b'\x31\xc0\x31\xf6\xc2\x04\x00'),  # GetINDEX -> 0, esi=0 (blood off)
        0x354bf2b8: FSQRTR,      # _CIsqrt
        0x354be078: RETC4,       # CEntity::GetPlacement -> this
        0x354be308: RET4,        # CTString::CTString(const CTString&)
        0x354be380: stub(0x1a0, b'\xc2\x0c\x00'),  # GetBoneRelPosition (3 args)
        # event/id/string ctor & helper family (thiscall 1 arg unless noted)
        0x354be23c: RET4,        # CEntityEvent::CEntityEvent(long)
        0x354be238: RET4,        # CEntityEvent::operator=(const&)
        0x354be234: RET4,        # CEntityID::operator=(const&)
        0x354be4a0: RET0,        # CEntityID::CEntityID()
        0x354be22c: RET4,        # CEntityID copy ctor
        0x354be230: RET4,        # CEntityEvent copy ctor
        0x354be254: RET0,        # CTString::CTString()
        0x354be294: RET0,        # EVoid::EVoid()
        0x354be26c: RET0,        # EInternal::EInternal()
        0x354be274: RET0,        # EBegin::EBegin()
        0x354be28c: RET0,        # EReturn::EReturn()
        0x354be498: RET0,        # ClearToDefault(Vector&) cdecl
        0x354be3c0: RET0,        # ClearToDefault(u32&) cdecl
        0x354be24c: RET0,        # CTString::PrintF cdecl variadic
        0x354be1f0: RET4,        # CMovableEntity::ReduceAP(float)
        0x354be240: RET1,        # CNetworkLibrary::IsServer -> 1
        0x354be394: RET0,        # ClearToDefault(long&) cdecl
        0x354be4cc: RET0,        # ClearToDefault(CEntityPointer&) cdecl
        # whole ClearToDefault family (all cdecl void refs)
        0x354be3b8: RET0,        # ClearToDefault(float&)
        0x354be3bc: RET0,        # ClearToDefault(CTString&)
        0x354be3c4: RET0,        # ClearToDefault(int&)
        0x354be49c: RET0,        # ClearToDefault(CEntityID&)
        0x354be61c: RET0,        # ClearToDefault(u8&)
        0x354be6bc: RET0,        # ClearToDefault(CPlacement3D&)
        0x354beb30: RET0,        # ClearToDefault(u16&)
        0x354be378: RET0,       # CPlacement3D::CPlacement3D() 0-arg thiscall
        0x354be06c: stub(0x1b0, b'\x31\xc8\xc2\x10\x00'),  # CreateEntity(4 args) -> NULL
        0x354be068: RET8,       # CEntity::Initialize(event&, int) 2 args
        # CSoundObject family (the RD plays the hit sound via PlaySoundWeapon)
        0x354be334: RET4,       # CSoundObject::Stop(int)
        0x354be264: stub(0x1c0, b'\xc2\x14\x00'),  # Set3DParameters(5 args)
        0x354be27c: stub(0x1d0, b'\xc2\x10\x00'),  # PlaySoundA(obj&, long, long, int) 4 args
        0x354be300: RET0,       # ~CSoundObject
        0x354be304: RET4,       # CSoundObject copy ctor
        0x354be310: RET4,       # CSoundObject::operator=
        0x354be338: RET4,       # CSoundObject::SetOwner(CEntity*)
        0x354be36c: RET0,       # CSoundObject::CSoundObject()
        0x354be524: stub(0x1e0, b'\xc2\x0c\x00'),  # PlaySoundA(obj&, CTFileName&, long) 3 args
        0x354be7ac: RET0,       # IsPlaying -> 0
        0x354bea1c: RET4,       # SetPitch(float, int)
        0x354bea20: RET4,       # SetVolume(float, int)
        0x354beb08: RET0,       # Pause
        0x354beb0c: RET0,       # IsPaused -> 0
        0x354beb10: RET0,       # Resume
        0x354be4c8: RET4,       # CTFileName::CTFileName(char*)
        0x354be224: RET0,       # ~CTFileName
        0x354be21c: RET8,       # CTFileName(char*, int) 2 args
        0x354be438: RET0,       # CTFileName::CTFileName()
        0x354be4fc: RET4,       # CTFileName copy ctor
        0x354be58c: RET4,       # CTFileName(const CTString&)
        # xHoppingMemory get/set: marker stubs (python hooks implement them
        # with TRUE state - see below; the Xenesis key-rotation makes pure
        # XOR emulation impossible and is irrelevant to the assertions).
        0x354be584: stub(0x1f0, b'\xc2\x04\x00'),   # get: ret 4 (hook overrides)
        0x354be700: stub(0x200, b'\xc2\x08\x00'),   # set: ret 8 (hook overrides)
        0x354be580: RET4,       # xHoppingMemory::unregist(xIndexer&)
        0x354be934: RET4,       # xHoppingMemory::regist(xIndexer&)
        0x354beb20: RET8,       # xHoppingMemory::regist(xIndexer&, u32)
        0x354be928: RET0,       # xHoppingMemory::xHoppingMemory() 0-arg thiscall
    }
    # Xenesis LifePriority globals + memory family (static init on the path)
    prio_arr = S(0x40000)
    prio_objs = S(0x41000)
    for i in range(4):
        mu.mem_write(prio_arr+i*4, struct.pack('<I', prio_objs+i*0x100))
        mu.mem_write(prio_objs+i*0x100, b'\x00'*0x100)
    mu.mem_write(base + (0x354be920-0x35000000), struct.pack('<I', prio_arr))
    mu.mem_write(base + (0x354be924-0x35000000), struct.pack('<I', 4))
    LP_MOCKS = {
        0x354be910: RET4,   # xLifePriority::xLifePriority(int)
        0x354be914: RET0,   # ~xLifePriority
        0x354be918: RET0,   # DeletePriorityFunction cdecl
        0x354be91c: stub(0x2e0,             # MEM_ReAlloc(ptr,u32) cdecl -> bump alloc of arg2
            b'\xa1' + struct.pack('<I', HEAP_PTR) +   # mov eax, [HEAP_PTR]
            b'\x8b\x54\x24\x08' +                     # mov edx, [esp+8]  ; size
            b'\x01\x15' + struct.pack('<I', HEAP_PTR) + # add [HEAP_PTR], edx
            b'\xc3'),                                  # ret (cdecl)
        0x354be92c: RET0,   # xHoppingMemory::onIdle
        0x354be930: RET0,   # ~xHoppingMemory
    }
    for slot, target in LP_MOCKS.items():
        mu.mem_write(base + (slot - 0x35000000), struct.pack('<I', target))
    # --- CRT-family mocks with REAL semantics (bump allocator + memset) ---
    opnew = S(0x210)
    mu.mem_write(opnew,
        b'\xa1' + struct.pack('<I', HEAP_PTR) +   # mov eax, [HEAP_PTR]
        b'\x8b\x54\x24\x04' +                     # mov edx, [esp+4]  ; size
        b'\x01\x15' + struct.pack('<I', HEAP_PTR) + # add [HEAP_PTR], edx
        b'\xc3')                                  # ret (cdecl, caller cleans)
    opdel = S(0x260)
    mu.mem_write(opdel, b'\xc3')                  # operator delete: ret (cdecl)
    memset_ = S(0x270)
    mu.mem_write(memset_,
        b'\x8b\x7c\x24\x04' +      # mov edi, [esp+4]   ; dst
        b'\x8b\x44\x24\x08' +      # mov eax, [esp+8]   ; val
        b'\x8b\x4c\x24\x0c' +      # mov ecx, [esp+12]  ; n
        b'\xf3\xaa' +              # rep stosb
        b'\x8b\x44\x24\x04' +      # mov eax, [esp+4]   ; return dst
        b'\xc3')                   # ret (cdecl)
    # real memmove via rep movsb (n=0 safe, fast in unicorn TCG)
    memmove_ = S(0x2b0)
    mu.mem_write(memmove_,
        b'\x8b\x7c\x24\x04' +      # mov edi, [esp+4]  ; dst
        b'\x8b\x74\x24\x08' +      # mov esi, [esp+8]  ; src
        b'\x8b\x4c\x24\x0c' +      # mov ecx, [esp+12] ; n
        b'\xf3\xa4' +              # rep movsb
        b'\x8b\x44\x24\x04' +      # mov eax, [esp+4]
        b'\xc3')                   # ret (cdecl)
    CRT_MOCKS = {
        0x354bf294: opnew,       # operator new(u32) cdecl — bump alloc
        0x354bf2a4: opdel,       # operator delete(void*) cdecl
        0x354bf280: memset_,     # memset cdecl
        0x354bf288: memmove_,    # memmove cdecl
        0x354bf2cc: RET0,        # MessageBoxA -> 0
        0x354bf2d4: RET0,        # timeGetTime
    }
    for slot, target in CRT_MOCKS.items():
        mu.mem_write(base + (slot - 0x35000000), struct.pack('<I', target))
    for slot, target in IAT_MOCKS.items():
        mu.mem_write(base + (slot - 0x35000000), struct.pack('<I', target))
    # --- engine globals ---
    # _pShell (data slot 0x354be4c0) -> scratch object
    shell_obj = S(0x1000)
    mu.mem_write(base + (0x354be4c0-0x35000000), struct.pack('<I', shell_obj))
    # the world/net singleton at .data 0x356b0964 -> object with vtable (slot 0x7b0 = ret 8)
    shell_vt = S(0x2000)
    for i in range(0x300):
        mu.mem_write(shell_vt+i*4, struct.pack('<I', RET0))
    mu.mem_write(shell_vt+0x7b0, struct.pack('<I', RET8))
    world_obj = S(0x3000)
    mu.mem_write(world_obj, struct.pack('<I', shell_vt))
    mu.mem_write(base + (0x356b0964-0x35000000), struct.pack('<I', world_obj))
    # _pTimer -> object -> [obj] = inner; [inner+0xc] = current tick float
    timer_obj = S(0x3100)
    timer_inner = S(0x3200)
    mu.mem_write(timer_obj, struct.pack('<I', timer_inner))
    mu.mem_write(timer_inner+0xc, struct.pack('<f', 1000.0))
    mu.mem_write(base + (0x354be280-0x35000000), struct.pack('<I', timer_obj))
    # --- fake vtables (copies; slot68 = REAL value from relocated image) ---
    def make_vt(off, slot68_value):
        vt = S(off)
        for i in range(200):
            mu.mem_write(vt+i*4, struct.pack('<I', RET0))
        # known slots with args / float returns
        mu.mem_write(vt+26*4,  struct.pack('<I', RET4))    # (this, &local)
        mu.mem_write(vt+87*4, struct.pack('<I', FLD1R))   # returns float
        mu.mem_write(vt+120*4, struct.pack('<I', RET8))   # blood (this, edi, +0x64)
        mu.mem_write(vt+152*4, struct.pack('<I', RET8))   # MdlHitEffect 4 args
        mu.mem_write(vt+68*4, struct.pack('<I', slot68_value))
        return vt
    real_slot68 = struct.unpack('<I', mu.mem_read(base+VT68_RVA, 4))[0]
    boss_vt = make_vt(0x4000, real_slot68)
    npc_vt  = make_vt(0x5000, base + ANGEL_RD)
    # --- fake entities ---
    ent_boss = S(0x10000)
    mu.mem_write(ent_boss, b'\x00'*0x4000)
    mu.mem_write(ent_boss+0, struct.pack('<I', boss_vt))
    mu.mem_write(ent_boss+0x7ec, b'\x00'*4)   # no-damage window B raw==0
    ent_att = S(0x14000)
    mu.mem_write(ent_att, b'\x00'*0x4000)
    mu.mem_write(ent_att+0, struct.pack('<I', boss_vt))       # any vtable
    mu.mem_write(ent_att+4, struct.pack('<f', 10.0))
    mu.mem_write(ent_att+8, struct.pack('<f', 0.0))
    mu.mem_write(ent_att+12, struct.pack('<f', 0.0))
    # --- intercept deep CRT/exception-based helpers with canned returns ---
    # 0x15f7c0 (bone/anim lookup) and 0x1693b0/0x15e850 (notify-entity spawn +
    # hit sound: the deepest Xenesis-anti-cheat static-init chains) are
    # ORTHOGONAL to the anti-stagger question (they run identically in every
    # family RD); they are intercepted so the battery can focus the FULL
    # execution budget on the dispatch/tail decisions that v37 changes.
    # 0x15d5c0 = damage-history vector helper (common skeleton call; its
    # std::vector growth hits CRT exception machinery that cannot run).
    INTERCEPTS = {
        0x15f7c0: 0,     # bone/anim lookup (CRT exception machinery)
        0x1693b0: 0,     # notify-entity spawn (Xenesis static init)
        0x15e850: 0,     # PlaySoundWeapon (sound chain)
        0x15d5c0: 0, 0x15d560: 0, 0x15d5a0: 0,   # property walker / key rotators
        0xb08c0: 0x5A5A5A5A,                      # Xenesis PRNG (static init)
        0x15d660: 0, 0x15d500: 0, 0x2a2b0: 0,    # property-arith block helpers
        0x15dd50: 0, 0x15dbc0: 0,                # EDamage ctor helpers
        0x344530: 0,                               # physics apply (deep engine)
    }
    def _hook(uc, address, size, ud):
        rva = address - base
        if rva in INTERCEPTS:
            esp = uc.reg_read(UC_X86_REG_ESP)
            ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
            uc.reg_write(UC_X86_REG_EAX, INTERCEPTS[rva])
            uc.reg_write(UC_X86_REG_ESP, esp + 4)
            uc.reg_write(UC_X86_REG_EIP, ret)
    for fn in INTERCEPTS:
        mu.hook_add(UC_HOOK_CODE, _hook, begin=base+fn, end=base+fn+1)
    # --- python-state implementation of the hopping-memory get/set ---
    # property values live in python (immune to the Xenesis key rotation);
    # every get/set is recorded for the judge's arithmetic assertions.
    get_stub, set_stub = S(0x1f0), S(0x200)
    pstate = {}    # fieldaddr -> u32 value bits
    reads  = []    # (field, value)
    writes = []    # (field, value)
    def gs_hook(uc, address, size, ud):
        esp = uc.reg_read(UC_X86_REG_ESP)
        ret = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        if address == get_stub:
            # thiscall ret 4: consume retaddr + 1 arg
            p = struct.unpack('<I', uc.mem_read(esp+4, 4))[0]
            v = pstate.get(p, 0)
            reads.append((p, v))
            uc.reg_write(UC_X86_REG_EAX, v)
            uc.reg_write(UC_X86_REG_ESP, esp+8)
        else:
            # thiscall ret 8: consume retaddr + 2 args
            p = struct.unpack('<I', uc.mem_read(esp+4, 4))[0]
            v = struct.unpack('<I', uc.mem_read(esp+8, 4))[0]
            pstate[p] = v
            writes.append((p, v))
            uc.reg_write(UC_X86_REG_ESP, esp+12)
        uc.reg_write(UC_X86_REG_EIP, ret)
    mu.hook_add(UC_HOOK_CODE, gs_hook, begin=get_stub, end=get_stub+1)
    mu.hook_add(UC_HOOK_CODE, gs_hook, begin=set_stub, end=set_stub+1)
    # initialize the property state (true values)
    def prop(addr, value_bits):
        pstate[addr] = value_bits
        pstate[addr+4] = 0x13579BDF
    prop(ent_boss+0x270, struct.unpack('<I', struct.pack('<f', 1000.0))[0])
    prop(ent_boss+0x278, 0)
    prop(ent_boss+0x83c, 0)
    prop(ent_boss+0x3920, 0)
    prop(ent_boss+0x3948, 0)
    return mu, base, real_slot68, (boss_vt, npc_vt, ent_boss, ent_att, RET0, reads, writes, pstate)

def run_case(case, base):
    mu, base, real_slot68, env = build(base)
    boss_vt, npc_vt, ent_boss, ent_att, RET0, reads, writes, pstate = env
    if case.startswith('boss'):
        slot68 = real_slot68
        ent = ent_boss
        exp = 'no-pain'
    else:
        slot68 = base + ANGEL_RD
        ent = ent_boss
        mu.mem_write(ent_boss+0, struct.pack('<I', npc_vt))
        exp = 'pain'
    kind = int(case[-3:], 16)
    di = SCRATCH + 0x20000
    mu.mem_write(di, b'\x00'*0x80)
    mu.mem_write(di+2, struct.pack('<H', 100))          # HP damage
    mu.mem_write(di+4, struct.pack('<H', 50))           # secondary
    mu.mem_write(di+0x50, struct.pack('<I', kind))
    for o in (0xc, 0x10, 0x14):
        mu.mem_write(di+o, struct.pack('<f', 1.0))
    # stack (zeroed so mocked callees that "return" floats via out-params read 0.0)
    # NOTE: placed ABOVE the bump heap (the Xenesis 4.4MB alloc) to avoid smashes
    STACK = SCRATCH + 0x700000
    mu.mem_write(STACK, b'\x00'*0x2000)
    RETADDR = SCRATCH + 0x780000
    mu.mem_write(RETADDR, b'\xf4\xc3')  # hlt;ret marker (should never run)
    def bits2f(b): return struct.unpack('<f', struct.pack('<I', b))[0]
    hp0 = bits2f(pstate.get(ent+0x270, 0))
    sec0 = bits2f(pstate.get(ent+0x278, 0))
    # push order: retaddr, ATTACKER, DI  (thiscall: ecx=this, 2 stack args;
    # retail: arg1=[ebp+8]=attacker, arg2=[ebp+0xc]=DamageInfo*)
    sp = STACK + 0x1000 - 12
    mu.mem_write(sp+0, struct.pack('<I', RETADDR))
    mu.mem_write(sp+4, struct.pack('<I', ent_att))
    mu.mem_write(sp+8, struct.pack('<I', di))
    mu.reg_write(UC_X86_REG_ECX, ent)
    mu.reg_write(UC_X86_REG_ESP, sp)
    hits = []
    stop = {}
    def hook_code(uc, address, size, ud):
        a = address - base
        if a in PAIN: hits.append(('pain', a))
        if STUB_LO <= a < STUB_HI: hits.append(('stub', a))
        if a == ANGEL_RD: hits.append(('angel_rd', a))
        if a == KICK: hits.append(('kick', a))
    mu.hook_add(UC_HOOK_CODE, hook_code)
    logs = {}
    try:
        if exp == 'no-pain':
            mu.emu_start(slot68, RETADDR, timeout=30*1000000, count=0)
            # returned to RETADDR
            logs['returned'] = True
            sp_final = mu.reg_read(UC_X86_REG_ESP)
        else:
            # stop when entering the pain function for this kind
            mu.emu_start(slot68, base + {0x72:0x175690, 0x81:0x1680c0}[kind],
                         timeout=30*1000000)
            logs['stopped_at_pain'] = True
            esp = mu.reg_read(UC_X86_REG_ESP)
            # the retail-convention check: the retaddr at the pain entry must
            # be the CALL's return address (the retail hook-site + 5)
            sp_final = struct.unpack('<I', mu.mem_read(esp, 4))[0]
    except UcError as e:
        return {'error': f'{e} at pc={hex(mu.reg_read(UC_X86_REG_EIP))}', 'hits': hits}
    hp1 = bits2f(pstate.get(ent+0x270, 0))
    sec1 = bits2f(pstate.get(ent+0x278, 0))
    return {
        'case': case, 'base': hex(base), 'hits': hits,
        'hp': (hp0, hp1, hp0-hp1), 'sec': (sec0, sec1, sec0-sec1),
        'sp_final': sp_final, 'sp_expected_ret': sp+12 if exp=='no-pain' else None,
        'logs': logs, 'reads': list(reads), 'writes': list(writes), 'ent': ent,
    }

def main():
    cases = ['boss_072', 'boss_070', 'boss_083', 'npc_072', 'npc_081']
    n_pass = n_fail = 0
    for base in (0x35000000, 0x37000000):
        for case in cases:
            r = run_case(case, base)
            ok, why = judge(case, r)
            print(f"[{'PASS' if ok else 'FAIL'}] {case} @base {hex(base)} :: {why}")
            n_pass += ok; n_fail += (not ok)
    print(f"\n{n_pass}/{n_pass+n_fail} PASS")
    sys.exit(1 if n_fail else 0)

def judge(case, r):
    if 'error' in r: return False, f"ERROR {r['error']} hits={r['hits']}"
    pains = [h for h in r['hits'] if h[0]=='pain']
    stubs = [h for h in r['hits'] if h[0]=='stub']
    angel = [h for h in r['hits'] if h[0]=='angel_rd']
    kicks = [h for h in r['hits'] if h[0]=='kick']
    hp0, hp1, dh = r['hp']
    ds = r['sec'][2]
    if case.startswith('boss'):
        if pains: return False, f"entered pain fn! {pains}"
        if angel: return False, "entered the ANGEL RD (vtable swap ineffective!)"
        if stubs: return False, "executed dead v36 stub!"
        ent = r['ent']
        f900 = struct.unpack('<I', struct.pack('<f', 900.0))[0]
        fm50 = struct.unpack('<I', struct.pack('<f', -50.0))[0]
        wr = r['writes']
        if (ent+0x270, f900) not in wr: return False, f"HP setter never saw 900.0: {[(hex(p),hex(v)) for p,v in wr]}"
        if (ent+0x278, fm50) not in wr: return False, f"secondary setter never saw -50.0: {[(hex(p),hex(v)) for p,v in wr]}"
        if not kicks: return False, "kick not reached"
        if not r['logs'].get('returned'): return False, "did not return to retaddr"
        if r['sp_final'] != r['sp_expected_ret']:
            return False, f"stack unbalanced: final {hex(r['sp_final'])} vs {hex(r['sp_expected_ret'])}"
        return True, "no pain fn / angel RD never entered / HP set 900 (-100) / sec set -50 / kick reached / ret 8 clean"
    else:
        kind = int(case[-3:], 16)
        exp_pain = {0x72: 0x175690, 0x81: 0x1680c0}[kind]
        if not r['logs'].get('stopped_at_pain'):
            return False, "stagger NOT reached (positive control failed)"
        if pains: return False, f"unexpected extra pain hits: {pains}"
        if stubs: return False, "executed dead v36 stub!"
        base = int(r['base'], 16)
        exp_ret = base + {0x72: 0x176c15, 0x81: 0x176cea}[kind]
        if r['sp_final'] != exp_ret:
            return False, f"stack at pain entry {hex(r['sp_final'])} != retail retaddr {hex(exp_ret)}"
        return True, f"reached {PAIN[exp_pain]} via retail CALL with the retail stack (retaddr {hex(exp_ret)})"

main()
