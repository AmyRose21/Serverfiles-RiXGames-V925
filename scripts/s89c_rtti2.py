#!/usr/bin/env python3
"""S89c — Robust RTTI vtable locator (whole-file scan) for rix.exe classes.

Searches the ENTIRE file for any 4-byte little-endian occurrence of the
type descriptor RVA (COL's pTypeDescriptor field), then treats the aligned
12-bytes-before as a candidate COL and scans the whole file for pointers to
that COL (vtable[-1] slot). Prints vtable + slots.
"""
import pefile, struct, re

PE = "/home/z/my-project/repo/work/s89/rix.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections]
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

# type descriptor VAs from s89b
TD = {
    'CRakionChatBox':      0x006704D4,
    'CRakionWorldNet':     0x0066F1E8,
    'CRakionMsgInputBox':  0x0067051C,
    'CRakionListCtrl':     0x0066F734,
}

def scan_ptr(value_va, label):
    """Find file offsets where a 4-byte pointer == value_va, in data secs."""
    out = []
    pat = struct.pack('<I', value_va)
    start = 0
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        va = off2va(i)
        if va:
            out.append((i, va))
        start = i + 1
    return out

print("=== vtable discovery (whole file) ===")
for name, td_va in TD.items():
    td_rva = td_va - base
    # 1) all occurrences of td_rva as u32 (candidate COL pTypeDescriptor)
    pat = struct.pack('<I', td_rva)
    cols = []
    start = 0
    while True:
        i = data.find(pat, start)
        if i < 0:
            break
        va = off2va(i)
        if va and sec_of(va) in ('.rdata', '.data'):
            cols.append((i, va))
        start = i + 1
    print("\n%s: td_rva 0x%08X occurrences: %s" %
          (name, td_rva, ["0x%08X" % v for _, v in cols][:8]))
    for off, col_va in cols:
        # candidate COL is at col_va-12 if the 3 preceding u32s are small
        col_cand = col_va - 12
        ok = True
        try:
            pre = struct.unpack('<III', data[off - 12:off])
            if not all(0 <= p < 0x10000 for p in pre):
                ok = False
        except Exception:
            ok = False
        if not ok:
            continue
        # 2) find pointers to col_cand => vtable[-1]
        hits = scan_ptr(col_cand, name)
        for hoff, hva in hits:
            if sec_of(hva) not in ('.rdata', '.data'):
                continue
            vt_va = hva + 4
            if sec_of(vt_va) not in ('.rdata', '.data'):
                continue
            # read slots while pointing to .text
            slots = []
            o = hoff + 4
            while len(slots) < 64 and o + 4 <= len(data):
                v = struct.unpack('<I', data[o:o + 4])[0]
                if v == 0 or sec_of(v) != '.text':
                    break
                slots.append(v)
                o += 4
            if len(slots) >= 3:
                print("  COL=0x%08X vtable=0x%08X (%s) slots=%d" %
                      (col_cand, vt_va, sec_of(vt_va), len(slots)))
                for k, sv in enumerate(slots):
                    print("      [%2d] 0x%08X" % (k, sv))
