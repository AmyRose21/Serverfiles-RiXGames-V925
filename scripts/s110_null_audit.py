#!/usr/bin/env python3
"""
S110 — v58/v59 Amelia port NULL-pointer audit (the EIP=0 killer hunt).
The user's log (12-10 01:59) ends with AV at EIP=0x00000000 = a call through a
NULL function pointer. S105 proved this exact death for the ALIAS build when a
DLLClass aux entry {event, source, fn, binder} had fn=NULL (engine
HandlerForStateAndEvent -> calls NULL). This script audits the v58 real-class
port's data for NULL fn/binder/handler/vtable slots:
  - the 4 DLLClass records (amelia/base/npcbase/attr) per portmap-v58.json
  - their aux arrays + handler arrays
  - the 4 adapter vtables (156 925-slots + 23 tail)
Works on repo-root entitiesmp.dll (v58, 27523ec4...); the v59 patch (24 disp32
in the closure + slot imms + checksum) does NOT touch these tables, so the
audit is valid for both v58 and v59.
"""
import pefile, struct

DLL = "/home/z/my-project/repo_rix/entitiesmp.dll"
BASE = 0x35000000
pe = pefile.PE(DLL, fast_load=True)
data = open(DLL, 'rb').read()

def rva2off(rva):
    if rva >= BASE:  # tolerate full VAs
        rva -= BASE
    return pe.get_offset_from_rva(rva)


def va(v):
    return v - BASE if v >= BASE else v

def u32(off):
    return struct.unpack_from('<I', data, off)[0]

def u16(off):
    return struct.unpack_from('<H', data, off)[0]

def cstr(rva):
    off = rva2off(rva)
    end = data.find(b'\0', off)
    return data[off:end].decode('latin1')

PORT = {
    'amelia':  {'rec': 0xA5D7C0, 'aux': 0xA5C040, 'comps': 0xA5D000, 'ad': 0xA5BA00},
    'base':    {'rec': 0xA5D810, 'aux': 0xA5C050, 'comps': 0xA5D060, 'ad': 0xA5B6E0},
    'npcbase': {'rec': 0xA5D860, 'aux': 0xA5C3A0, 'comps': 0xA5D160, 'ad': 0xA5B400},
    'attr':    {'rec': 0xA5D8B0, 'aux': 0xA5CD50, 'comps': 0xA5D750, 'ad': 0xA5BD20},
}

print("=" * 78)
print("DLLClass records audit (v58 port, base 0x35000000)")
print("=" * 78)
problems = 0
for name, p in PORT.items():
    off = rva2off(p['rec'])
    props, nprops = u32(off), u32(off + 4)
    handl, nhandl = u32(off + 8), u32(off + 12)
    aux, naux = u32(off + 16), u32(off + 20)
    comps, ncomps = u32(off + 24), u32(off + 28)
    namerva, binder = u32(off + 32), u32(off + 36)
    cid = u16(off + 40)
    parent, factory = u32(off + 44), u32(off + 48)
    cls = cstr(namerva)
    print(f"\n[{name}] record RVA 0x{p['rec']:X}  class='{cls}'  cid=0x{cid:X}")
    print(f"  props:   {nprops:4} @ RVA 0x{va(props):X}" if props else "  props:   0")
    print(f"  handl:   {nhandl:4} @ RVA 0x{va(handl):X}" if handl else "  handl:   0")
    print(f"  aux:     {naux:4} @ RVA 0x{va(aux):X}" if aux else "  aux:     0")
    print(f"  comps:   {ncomps:4} @ RVA 0x{va(comps):X}" if comps else "  comps:   0")
    print(f"  parent:  0x{parent:08X}   factory: 0x{factory:08X}")

    # aux entries {event, source, fn, binder} x16
    if naux and aux:
        aoff = rva2off(aux)
        nulls = 0
        for i in range(naux):
            ev, src, fn, bnd = struct.unpack_from('<IIII', data, aoff + i * 16)
            if fn == 0 or bnd == 0 or fn == 0xFFFFFFFF:
                nulls += 1
                problems += 1
                print(f"    !! aux[{i}] ev=0x{ev:X} src=0x{src:X} fn=0x{fn:08X} binder=0x{bnd:08X}  <-- BAD")
        print(f"  aux NULL/bad entries: {nulls}/{naux}")

    # handlers: dump as {event, fn} pairs (8 bytes) and flag nulls
    if nhandl and handl:
        hoff = rva2off(handl)
        nulls = 0
        for i in range(nhandl):
            a, b = struct.unpack_from('<II', data, hoff + i * 8)
            if b == 0 or b == 0xFFFFFFFF:
                nulls += 1
                problems += 1
                print(f"    !! handl[{i}] a=0x{a:X} b=0x{b:08X}  <-- BAD")
        print(f"  handl NULL/bad entries: {nulls}/{nhandl}")

print()
print("=" * 78)
print("Adapter vtables audit (156 925-slots + 23 appended)")
print("=" * 78)
for name, p in PORT.items():
    off = rva2off(p['ad'])
    slots = []
    i = 0
    while True:
        v = u32(off + i * 4)
        if v == 0:
            break
        # stop when the value stops looking like a code pointer (image range)
        if not (BASE <= v < BASE + 0xAFC000):
            break
        slots.append(v)
        i += 1
        if i > 400:
            break
    nulls = sum(1 for s in slots if s == 0)
    zero_in_range = 0
    for j in range(1, len(slots)):
        if slots[j] == 0:
            zero_in_range += 1
    print(f"[{name}] adapter @0x{p['ad']:X}: {len(slots)} slots, first=0x{slots[0]:08X}, "
          f"last=0x{slots[-1]:08X}, NULL slots inside: {zero_in_range}")
    if zero_in_range:
        problems += zero_in_range

print()
print("=" * 78)
print(f"TOTAL PROBLEMS FOUND: {problems}")
print("=" * 78)
