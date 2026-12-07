#!/usr/bin/env python3
"""S89b — Locate CRakionChatBox / CRakionWorldNet in rix.exe via RTTI.

Steps:
  1. Find RTTI type descriptor strings (.?AVCRakionChatBox@@ etc.) in .rdata.
  2. Type descriptor = string - 8 (vftable ptr + spare). Find CompleteObject
     Locator (COL) referencing it: COL layout [sig0][off0][cd0][pTypeDesc].
     COL addr = vftable[-1].
  3. Scan .rdata for COL pointer -> the following slots = vtable.
  4. Report vtable VA + first 40 slots (as VAs into .text) per class.
  5. Also find xrefs (E8/call or mov) to each vtable in .text (constructors
     install `mov [reg], vtable`).
"""
import pefile, struct, re

PE = "/home/z/my-project/repo/work/s89/rix.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase

secs = []
for s in pe.sections:
    name = s.Name.decode().rstrip('\x00')
    secs.append((name, s.VirtualAddress, s.Misc_VirtualSize,
                 s.PointerToRawData, s.SizeOfRawData))
data = open(PE, 'rb').read()

def va2off(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return pr + (rva - r)
    return None

def off2va(off):
    for n, r, vs, pr, sz in secs:
        if pr <= off < pr + sz:
            return base + r + (off - pr)
    return None

def sec_of(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return n
    return None

TARGETS = [b".?AVCRakionChatBox@@", b".?AVCRakionWorldNet@@",
           b".?AVCRakionMsgInputBox@@", b".?AVCRakionListCtrl@@",
           b".?AViBuddyChatBox@@", b".?AViBuddyFrame@@"]

print("=== RTTI type descriptor strings ===")
found = {}
for t in TARGETS:
    for m in re.finditer(re.escape(t), data):
        off = m.start()
        va = off2va(off)
        if va and sec_of(va) in ('.rdata', '.data'):
            td_va = va - 8  # type descriptor object starts 8 before name
            found[t.decode()] = td_va
            print("%-28s name@0x%08X  TypeDescriptor=0x%08X (%s)"
                  % (t.decode(), va, td_va, sec_of(va)))

# Build .rdata image for COL scan
rdata = None
for n, r, vs, pr, sz in secs:
    if n == '.rdata':
        rdata = (r, vs, pr, sz)
        rdata_bytes = data[pr:pr + sz]
        rdata_va0 = base + r
        break

print("\n=== CompleteObjectLocator -> vtable ===")
for name, td_va in found.items():
    td_rva = td_va - base
    # COL: [u32 sig=0][u32 off][u32 cd][u32 pTypeDescriptor(RVA)]  (MSVC x86)
    pat = struct.pack('<IIII', 0, 0, 0, td_rva)
    col_hits = []
    start = 0
    while True:
        i = rdata_bytes.find(pat, start)
        if i < 0:
            break
        col_hits.append(rdata_va0 + i)
        start = i + 4
    if not col_hits:
        print("%-28s no COL found" % name)
        continue
    for col_va in col_hits:
        # vtable = COL pointer is at vtable[-1]; scan for pointers to COL
        col_off = col_va - rdata_va0
        pat2 = struct.pack('<I', col_va)
        start = 0
        while True:
            i = rdata_bytes.find(pat2, start)
            if i < 0:
                break
            # i is the slot with COL ptr; vtable starts at i+4
            vtable_va = rdata_va0 + i + 4
            # read up to 60 slots while they point into .text
            slots = []
            j = i + 4
            while len(slots) < 60:
                if j + 4 > len(rdata_bytes):
                    break
                v = struct.unpack('<I', rdata_bytes[j:j + 4])[0]
                if v == 0 or sec_of(v) != '.text':
                    break
                slots.append(v)
                j += 4
            print("%-26s COL=0x%08X vtable=0x%08X slots=%d"
                  % (name, col_va, vtable_va, len(slots)))
            for k, sv in enumerate(slots):
                print("    [%2d] 0x%08X" % (k, sv))
            start = i + 4
