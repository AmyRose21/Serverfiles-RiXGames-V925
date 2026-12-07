#!/usr/bin/env python3
"""s96m: WHO builds the component node arrays in BSS?
1. Find .text xrefs to 0x3565BB3C (Alistar's array) and to the BullBase
   DLLClass object 0x35635AC0 -> the ctor/registration code.
2. Disassemble it: see the node construction pattern + what 2 components
   BullBase declares (or where its array-building code is missing/broken).
3. Also dump the nodes' runtime BUILDER if it's shared (e.g. an
   initialization function that walks classes and builds nodes).
"""
import capstone, struct, bisect

ENT = "/home/z/my-project/Serverfiles-RiXGames-V925/entitiesmp.dll"

def load(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    base = struct.unpack_from("<I", d, pe + 0x34)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    secs = []
    off = pe + 24 + optsz
    for i in range(nsec):
        s = d[off:off+40]
        name = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((name, base+va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def va2off(secs, va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

d, base, secs = load(ENT)

def find_refs(target):
    """all occurrences of the 4-byte VA in .text (with a plausible opcode
    context: push/mov/lea/imm)."""
    pat = struct.pack("<I", target)
    out = []
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        for name, sva, vsz, ro, rsz in secs:
            if ro <= i < ro + rsz and name == ".text":
                va = sva + (i - ro)
                out.append(va)
        i += 1
    return out

for label, tgt in (("Alistar array 0x3565BB3C", 0x3565BB3C),
                   ("BullBase DLLClass 0x35635AC0", 0x35635AC0),
                   ("Alistar DLLClass 0x356337F8", 0x356337F8)):
    refs = find_refs(tgt)
    print(f"{label}: {len(refs)} .text refs: " + " ".join(f"0x{r:08X}" for r in refs[:12]))
