#!/usr/bin/env python3
"""S101 v2: correct Amelia-family census from 1085 EntitiesMP.dll.
- DLLClass records (via the 10 _DLLClass exports): comps/count/name/icon/class_id/parent
- component arrays (VA - ImageBase)
- vtables via MSVC RTTI (type descriptor .?AVCNpcXxx@@ -> COL -> vtable)
- vtable slot dump (method pointers)
"""
import struct

import pefile

PATH = "/home/z/my-project/rakion-work/game1085/Bin/entitiesmp.dll"
pe = pefile.PE(PATH, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
base = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
IMG_SIZE = len(data)

def u32(rva):
    return struct.unpack_from("<I", data, rva)[0]

def cstr(rva):
    if not rva or rva >= IMG_SIZE:
        return None
    end = data.find(b"\x00", rva)
    return data[rva:end].decode("latin-1", "replace")

classes = [
    "CNpcAmelia", "CNpcAmeliaAttribute", "CNpcAmeliaBase",
    "CNpcDaemonAmelia", "CNpcDaemonAmeliaAttribute", "CNpcDaemonAmeliaBase",
    "CNpcFallenAmeliaBase", "CNpcFallenAmeliaBoss",
    "CNpcFallenAmeliaNormal", "CNpcFallenAmeliaNormalAttribute",
]

# ---- 1) DLLClass objects from exports
dllclass_rva = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        n = e.name.decode("latin-1")
        for c in classes:
            if n == f"{c}_DLLClass":
                dllclass_rva[c] = e.address

print("=== DLLClass records")
records = {}
for c, rva in sorted(dllclass_rva.items(), key=lambda x: x[1]):
    comps = u32(rva + 0x18)
    cnt = u32(rva + 0x1C)
    name = u32(rva + 0x20)
    icon = u32(rva + 0x24)
    cid = u32(rva + 0x28)
    parent = u32(rva + 0x2C)
    records[c] = dict(rva=rva, comps=comps, cnt=cnt, name=name, icon=icon, cid=cid, parent=parent)
    print(f"{c:38s} rva=0x{rva:06x} name={cstr(name)!r:25s} cid=0x{cid:04x} parent=0x{parent:08x} comps=0x{comps:08x} n={cnt}")

# parent resolution
print()
print("=== parents")
for c, r in records.items():
    p = r["parent"]
    if p and p < IMG_SIZE:
        # parent points to another DLLClass record; read its name
        pn = u32(p + 0x20)
        print(f"{c:38s} parent -> {cstr(pn)!r}")

# ---- 2) components
print()
print("=== components")
for c, r in records.items():
    for i in range(r["cnt"]):
        e = r["comps"] - base + i * 24
        if e < 0 or e + 24 > IMG_SIZE:
            print(f"{c} comp[{i}]: <out of image>")
            continue
        etype = u32(e)
        eid = u32(e + 4)
        arg3 = u32(e + 8)
        fptr = u32(e + 0xC)
        f = cstr(fptr - base) if fptr else None
        print(f"{c:38s} comp[{i}] type={etype} id=0x{eid:06x} file={f!r}")

# ---- 3) vtables via RTTI
print()
print("=== vtables (RTTI)")
for c in classes:
    td = f".?AV{c}@@"
    pos = data.find(td.encode() + b"\x00")
    if pos < 0:
        print(f"{c:38s} no RTTI type descriptor")
        continue
    td_va = base + pos - 8  # type descriptor starts 8 bytes before the name
    td_bytes = struct.pack("<I", td_va)
    # find COL: references td_va (COL+0xC = type descriptor ptr)
    col = 0
    p = 0
    while True:
        p = data.find(td_bytes, p)
        if p < 0:
            break
        if p % 4 == 0:
            col = p - 0xC
        p += 4
    if not col:
        print(f"{c:38s} no COL")
        continue
    col_va = base + col
    # find vtable: dword[col_va] at vtable-4
    vt = data.find(struct.pack("<I", col_va))
    while vt >= 0:
        if data.find(struct.pack("<I", col_va), vt + 4) == vt:
            pass
        break
    # enumerate ALL vtables (there may be multiple base-class sub-vtables)
    vts = []
    p = 0
    needle = struct.pack("<I", col_va)
    while True:
        p = data.find(needle, p)
        if p < 0:
            break
        vts.append(p + 4)
        p += 4
    print(f"{c:38s} td@rva=0x{pos-8:06x} COL@0x{col:06x} vtables={[hex(v) for v in vts]}")
    # dump primary vtable slots
    if vts:
        vt = vts[0]
        slots = []
        for i in range(80):
            fp = u32(vt + 4 * i)
            if fp == 0:
                break
            if base <= fp < base + IMG_SIZE:
                slots.append((i, fp - base))
            else:
                slots.append((i, None))
        interesting = [(i, r) for i, r in slots if r is not None]
        print(f"    primary vtable @0x{vt:06x}: {len(slots)} slots, {len(interesting)} code ptrs")
