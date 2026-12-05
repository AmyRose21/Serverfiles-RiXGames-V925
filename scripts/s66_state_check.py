#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S66 state check — verify the CURRENT repo entitiesmp.dll (v36) state:
  1. The 5 v36 anti-stagger hooks (CALL rel32) + stubs in .exp2 are present.
  2. The clone vtable @0x9a9000 layout (slot 68 = shared angel RD 0x176b10?).
  3. .reloc block size / entries (v36 = 382 per S64).
Prints a full report of the starting state for session S66."""
import struct, sys, pefile
from capstone import *

DLL = '/home/z/my-project/rakion/repo/entitiesmp.dll'
d = open(DLL, 'rb').read()
pe = pefile.PE(data=d)
print("MD5-prefix check: file size", len(d))

secs = {}
for s in pe.sections:
    name = s.Name.decode().rstrip('\x00')
    secs[name] = (s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
    print(f"  section {name:10s} RVA 0x{s.VirtualAddress:06x} VSize 0x{s.Misc_VirtualSize:06x} raw 0x{s.SizeOfRawData:06x}")

def rva2off(rva):
    for name,(va,vs,ro,rs) in secs.items():
        if va <= rva < va+vs:
            return ro + (rva-va)
    raise ValueError(hex(rva))

md = Cs(CS_ARCH_X86, CS_MODE_32)

# --- 1. the 5 v36 hook sites (from S64 v36_verify.py SITES) ---
SITES = [
    (0x176c10, 0x9a9a60, 0x175690, '0x72 stagger'),
    (0x176c54, 0x9a9a80, 0x167f80, '0x7f Tried'),
    (0x176ca4, 0x9a9a98, 0x168220, '0x70 AcidPoison'),
    (0x176ce5, 0x9a9ac0, 0x1680c0, '0x81 Weakening'),
    (0x176d2b, 0x9a9ae0, 0x175410, '0x83 Stun'),
]
IMG = 0x35000000
print("\n=== 1. v36 hooks present? ===")
ok = 0
for site, stub, target, tag in SITES:
    off = rva2off(site)
    b = d[off:off+5]
    ins = list(md.disasm(b, site))
    if b[0] == 0xE8 and len(ins) == 1 and ins[0].mnemonic == 'call':
        dst = site + 5 + struct.unpack('<i', b[1:5])[0]
        status = 'CALL 0x%x' % dst
        good = (dst == stub)
    else:
        # retail would be CALL target (E8 rel32) to the pain fn
        status = b.hex()
        good = False
    print(f"  site 0x{site:x} [{tag:16s}] -> {status} {'== stub 0x%x OK' % stub if good else 'NOT HOOKED/OTHER'}")
    ok += good
print(f"  => {ok}/5 hooks present")

# --- 2. clone vtable slot 68 ---
print("\n=== 2. clone vtable @0x9a9000 ===")
vt_off = rva2off(0x9a9000)
slot68 = struct.unpack('<I', d[vt_off+68*4:vt_off+68*4+4])[0]
print(f"  vtable file offset 0x{vt_off:x}, slot[68] = 0x{slot68:08x} (VA)  -> expect 0x35176b10 shared angel RD")
# also slot 68 of the Diablo family vtables for reference (from S65: red diablo vt 0x354ec654)
print("\n=== 3. stub bodies (first 16 bytes each) ===")
for site, stub, target, tag in SITES:
    off = rva2off(stub)
    body = d[off:off+16]
    ins_list = list(md.disasm(body, stub))
    txt = '; '.join(f"{i.mnemonic} {i.op_str}" for i in ins_list[:5])
    print(f"  stub 0x{stub:x} [{tag:16s}]: {body[:16].hex()}")
    print(f"      disasm: {txt}")

# --- 4. reloc block size ---
print("\n=== 4. .reloc block (page 0x9a9000) ===")
rva, vs, ro, rs = secs['.reloc']
p = ro; end = ro + rs
while p < end:
    pg, sz = struct.unpack('<II', d[p:p+8])
    if pg == 0 and sz == 0: break
    if pg == 0x9a9000:
        n = (sz-8)//2
        entries = []
        for i in range(n):
            e = struct.unpack('<H', d[p+8+2*i:p+8+2*i+2])[0]
            typ = e >> 12; off12 = e & 0xFFF
            if typ: entries.append((typ, off12))
        print(f"  block page 0x{pg:x} size {sz} ({n} slots, {len(entries)} real fixups)")
        for t, o in entries: print(f"    type {t} @0x9a9{o:03x}")
        break
    p += sz
