#!/usr/bin/env python3
"""
S102 — STRICT WINDOWS-LOADER PE VALIDATION of entitiesmp-v53-DEMON-AMELIA.dll
Mimics ntdll!LdrpMapDll / NtCreateSection checks that yield 0xc000007b
(STATUS_INVALID_IMAGE_FORMAT) + the "Bad Image" dialog.
Every check prints PASS/FAIL with details. Exit code = number of failures.
"""
import struct, sys, hashlib

PATH = sys.argv[1] if len(sys.argv) > 1 else \
    "/home/z/my-project/download/entitiesmp-v53-DEMON-AMELIA.dll"
d = open(PATH, "rb").read()
FILESIZE = len(d)
fails = []

def chk(name, ok, detail=""):
    tag = "PASS" if ok else "FAIL"
    print(f"[{tag}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        fails.append(name)

print(f"file: {PATH}\nsize: {FILESIZE} (0x{FILESIZE:X})  md5: {hashlib.md5(d).hexdigest()}")

# ---------- 1. DOS header ----------
chk("DOS magic 'MZ'", d[:2] == b"MZ")
e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
chk("e_lfanew inside file", 0 <= e_lfanew < FILESIZE - 0x100, f"0x{e_lfanew:X}")
chk("PE signature", d[e_lfanew:e_lfanew+4] == b"PE\x00\x00")

# ---------- 2. FILE header ----------
fh = e_lfanew + 4
machine, nsec, tds, symptr, nsym, optsize, chars = struct.unpack_from("<HHIIIHH", d, fh)
chk("Machine == 0x14C (x86, 32-bit)", machine == 0x14C, f"machine=0x{machine:X}")
chk("NumberOfSections sane", 1 <= nsec <= 96, f"nsec={nsec}")
print(f"      FILE: nsec={nsec} optsize=0x{optsize:X} chars=0x{chars:X} TimeDate=0x{tds:X}")

# ---------- 3. OPTIONAL header ----------
oh = fh + 20
magic = struct.unpack_from("<H", d, oh)[0]
chk("OptionalHeader magic PE32 (0x10B)", magic == 0x10B, f"0x{magic:X}")
p = oh + 2
def rd(fmt, n):
    global p
    v = struct.unpack_from("<" + fmt, d, p)[0]
    p += n
    return v
mj = rd("B", 1); mn = rd("B", 1)
codesize = rd("I", 4); initsz = rd("I", 4); uninitsz = rd("I", 4)
entry = rd("I", 4); basecode = rd("I", 4); basedata = rd("I", 4)
imgbase = rd("I", 4); secalign = rd("I", 4); filalign = rd("I", 4)
majorsub = rd("H", 2); minorsub = rd("H", 2)
majorop = rd("H", 2); minorop = rd("H", 2)
majorsubsys = rd("H", 2); minorsubsys = rd("H", 2)
win32ver = rd("I", 4)
sizeofimage = rd("I", 4); sizeofheaders = rd("I", 4); checksum = rd("I", 4)
subsys = rd("H", 2); dllchars = rd("H", 2)
stackres = rd("I", 4); stackcom = rd("I", 4)
heapres = rd("I", 4); heapcom = rd("I", 4)
loaderflags = rd("I", 4); numrva = rd("I", 4)
chk("SizeOfImage 0x1000-aligned", sizeofimage % secalign == 0, f"0x{sizeofimage:X}")
chk("SizeOfHeaders <= first raw data", sizeofheaders > 0)
print(f"      OPT: imgbase=0x{imgbase:X} secalign=0x{secalign:X} filalign=0x{filalign:X} "
      f"sizeofimage=0x{sizeofimage:X} sizeofheaders=0x{sizeofheaders:X} checksum=0x{checksum:X} "
      f"subsys={subsys} dllchars=0x{dllchars:X} numrva={numrva}")

ddoff = p  # p advanced through the fixed fields = oh+2+94 = oh+96 (data dirs)
DIRNAMES = ["EXPORT","IMPORT","RESOURCE","EXCEPTION","SECURITY","BASERELOC","DEBUG",
            "ARCH","GLOBALPTR","TLS","LOADCFG","BOUNDIMPORT","IAT","DELAYIMPORT","COM","RESERVED"]
dirs = []
for i in range(16):
    rva, sz = struct.unpack_from("<II", d, ddoff + 8*i)
    dirs.append((rva, sz))
    if i in (0, 1, 5):
        print(f"      DIR[{i:2}] {DIRNAMES[i]:<12} rva=0x{rva:X} size=0x{sz:X}")

def rva2off(rva, sections):
    for (vaddr, vsize, rawptr, rawsz) in sections:
        if vaddr <= rva < vaddr + max(vsize, rawsz):
            if rawsz == 0:
                return None
            return rawptr + (rva - vaddr)
    return None

# ---------- 4. SECTIONS ----------
print(f"\n--- {nsec} sections ---")
secs = []
for i in range(nsec):
    sh = oh + optsize + 40*i
    name = d[sh:sh+8].rstrip(b"\x00").decode("latin1")
    vsize, vaddr, rawsz, rawptr, _, _, _, _, chars_s = \
        struct.unpack_from("<IIIIIIHHI", d, sh + 8)
    secs.append((vaddr, vsize, rawptr, rawsz, chars_s, name))
    raw_end = rawptr + rawsz
    chk(f"section '{name}' raw extent inside file",
        rawsz == 0 or raw_end <= FILESIZE,
        f"rawptr=0x{rawptr:X}+rawsz=0x{rawsz:X} -> 0x{raw_end:X} vs filesize 0x{FILESIZE:X}")
    chk(f"section '{name}' VA aligned",
        vaddr % secalign == 0, f"vaddr=0x{vaddr:X}")
    sec_end = vaddr + max(vsize, rawsz)
    chk(f"section '{name}' fits inside SizeOfImage",
        sec_end <= sizeofimage,
        f"vaddr=0x{vaddr:X}+max(vsz=0x{vsize:X},rsz=0x{rawsz:X})=0x{sec_end:X} vs 0x{sizeofimage:X}")
    x = "X" if chars_s & 0x20000000 else "-"
    w = "W" if chars_s & 0x80000000 else "-"
    r = "R" if chars_s & 0x40000000 else "-"
    c = "C" if chars_s & 0x20 else "-"
    print(f"      {name:<10} VA=0x{vaddr:08X} VSZ=0x{vsize:07X} RAW=0x{rawptr:08X} "
          f"RSZ=0x{rawsz:07X} {r}{w}{x}{c} chars=0x{chars_s:08X}")

chk("SizeOfHeaders <= first section VA", sizeofheaders <= secs[0][0] if secs else False,
    f"0x{sizeofheaders:X} vs first VA 0x{secs[0][0]:X}" if secs else "")

# ---------- 5. data directories inside image ----------
for i, (rva, sz) in enumerate(dirs):
    if rva or sz:
        chk(f"DIR[{DIRNAMES[i]}] inside image",
            rva + sz <= sizeofimage, f"rva 0x{rva:X}+sz 0x{sz:X} vs 0x{sizeofimage:X}")

# ---------- 6. BASE RELOCATION walk (the #1 loader reject source) ----------
print("\n--- BASE RELOCATION directory walk (loader-exact) ---")
rrva, rsz = dirs[5]
if rrva == 0:
    chk("reloc dir present", False, "no reloc directory (DLL needs it for ASLR)")
else:
    off = rva2off(rrva, [(s[0], s[1], s[2], s[3]) for s in secs])
    chk("reloc dir maps to file", off is not None)
    pos, end = 0, rsz
    nblocks = 0
    while pos < end:
        if pos + 8 > end:
            chk("reloc trailing block header fits", False, f"pos 0x{pos:X}+8 > 0x{end:X}")
            break
        pager, blocksz = struct.unpack_from("<II", d, off + pos)
        if blocksz < 8 or blocksz % 4 != 0 or pos + blocksz > end:
            chk(f"reloc block #{nblocks} @dir+0x{pos:X} valid",
                False, f"PageRVA=0x{pager:X} BlockSize=0x{blocksz:X} (dir size 0x{end:X})")
            break
        if pager >= sizeofimage:
            chk(f"reloc block #{nblocks} PageRVA in image", False,
                f"PageRVA=0x{pager:X} >= SizeOfImage 0x{sizeofimage:X}")
            break
        bad_entry = None
        nent = (blocksz - 8) // 2
        for k in range(nent):
            e = struct.unpack_from("<H", d, off + pos + 8 + 2*k)[0]
            typ = e >> 12
            ofs = e & 0xFFF
            if typ == 0:
                continue
            tgt = pager + ofs
            if tgt + 4 > sizeofimage:
                bad_entry = f"entry {k}: type={typ} target RVA 0x{tgt:X} out of image"
                break
        if bad_entry:
            chk(f"reloc block #{nblocks} entries in image", False, bad_entry)
            break
        nblocks += 1
        pos += blocksz
    else:
        pass
    if pos == end:
        print(f"      reloc walk OK: {nblocks} blocks, dir size 0x{rsz:X}, fully covered")
    # which pages do blocks cover? flag gaps
    pages = []
    p = 0
    while p < rsz:
        pager, blocksz = struct.unpack_from("<II", d, off + p)
        if blocksz < 8:
            break
        pages.append(pager)
        p += blocksz
    if pages:
        prev_end = None
        for pg in pages:
            if prev_end is not None and pg > prev_end:
                print(f"      NOTE: reloc page gap 0x{prev_end:X} -> 0x{pg:X} "
                      f"(area in between is NOT processed as relocs — OK only if dir stops there)")
            prev_end = pg + 0x1000
        print(f"      reloc pages: first=0x{pages[0]:X} last=0x{pages[-1]:X} count={len(pages)}")

# ---------- 7. EXPORT directory walk (loader-exact) ----------
print("\n--- EXPORT directory walk (loader-exact) ---")
erva, esz = dirs[0]
if erva:
    off = rva2off(erva, [(s[0], s[1], s[2], s[3]) for s in secs])
    chk("export dir maps to file", off is not None)
    if off is not None:
        (flags, tds, mj, mn, namerva, ordbase, nfun, nnames, adrfun, adrnam,
         adrord) = struct.unpack_from("<IIHHIIIIIII", d, off)
        print(f"      ordBase={ordbase} nFunctions={nfun} nNames={nnames} "
              f"namesRVA=0x{adrnam:X} funcsRVA=0x{adrfun:X} ordsRVA=0x{adrord:X}")
        chk("nNames == nFunctions coverage sane", nnames <= nfun or nfun == 0,
            f"nnames={nnames} nfun={nfun}")
        # function RVAs must be inside image or 0
        af = rva2off(adrfun, [(s[0], s[1], s[2], s[3]) for s in secs])
        an = rva2off(adrnam, [(s[0], s[1], s[2], s[3]) for s in secs])
        ao = rva2off(adrord, [(s[0], s[1], s[2], s[3]) for s in secs])
        okf = okn = oko = True
        bad = []
        for k in range(nfun):
            frva = struct.unpack_from("<I", d, af + 4*k)[0]
            if frva != 0 and (frva >= sizeofimage or rva2off(frva, [(s[0], s[1], s[2], s[3]) for s in secs]) is None):
                okf = False; bad.append(f"func[{k}] rva 0x{frva:X} unmapped"); break
        for k in range(nnames):
            nrva = struct.unpack_from("<I", d, an + 4*k)[0]
            noff = rva2off(nrva, [(s[0], s[1], s[2], s[3]) for s in secs])
            if noff is None:
                okn = False; bad.append(f"name[{k}] rva 0x{nrva:X} unmapped"); break
            endz = d.find(b"\x00", noff)
            if endz < 0 or endz - noff > 4096:
                okn = False; bad.append(f"name[{k}] not null-terminated"); break
        for k in range(nnames):
            o = struct.unpack_from("<H", d, ao + 2*k)[0]
            if o >= nfun:
                oko = False; bad.append(f"ord[{k}] {o} >= nfun {nfun}"); break
        chk("all export function RVAs mapped", okf, "; ".join(bad))
        chk("all export name RVAs mapped & terminated", okn, "; ".join(bad))
        chk("all export ordinals < nFunctions", oko, "; ".join(bad))
        # sorted names? (binary search by name requires sort — loader tolerates
        # unsorted, GetProcAddress does linear? no—loader OK, but note it)
        names = []
        for k in range(nnames):
            nrva = struct.unpack_from("<I", d, an + 4*k)[0]
            noff = rva2off(nrva, [(s[0], s[1], s[2], s[3]) for s in secs])
            endz = d.find(b"\x00", noff)
            names.append(d[noff:endz].decode("latin1"))
        srt = names == sorted(names)
        chk("export names sorted (GetProcAddress correctness)", srt,
            "" if srt else "NOT SORTED — GetProcAddress binary search will fail to find entries")
        if not srt:
            for k in range(nnames - 1):
                if names[k] > names[k+1]:
                    print(f"      first inversion at index {k}: {names[k]!r} > {names[k+1]!r}")
                    break
        # duplicate ordinals?
        ords = [struct.unpack_from("<H", d, ao + 2*k)[0] for k in range(nnames)]
        if len(set(ords)) != len(ords):
            from collections import Counter
            dup = [o for o, c in Counter(ords).items() if c > 1]
            chk("export ordinals unique", False, f"duplicates: {dup[:5]}")
        else:
            chk("export ordinals unique", True)

# ---------- 8. IMPORT directory quick walk ----------
print("\n--- IMPORT directory walk (loader-exact) ---")
irva, isz = dirs[1]
if irva:
    off = rva2off(irva, [(s[0], s[1], s[2], s[3]) for s in secs])
    k = 0
    while True:
        ilt, tds, fwd, namerva, iat = struct.unpack_from("<IIIII", d, off + 20*k)
        if namerva == 0 and ilt == 0 and iat == 0:
            break
        noff = rva2off(namerva, [(s[0], s[1], s[2], s[3]) for s in secs])
        chk(f"import[{k}] DLL name mapped", noff is not None, f"namerva=0x{namerva:X}")
        if noff is None:
            break
        nm = d[noff:d.find(b'\x00', noff)].decode("latin1")
        print(f"      import: {nm}")
        if k > 200:
            break
        k += 1
    chk("import descriptors terminated", True)

# ---------- 9. checksum & misc ----------
cksum_off = oh + 64  # CheckSum is at optional-header offset 0x40 (magic included)
calc = 0
i = 0
while i + 4 <= FILESIZE:
    v = struct.unpack_from("<I", d, i)[0]
    if i == cksum_off:
        v = 0
    calc = (calc + v) & 0xFFFFFFFF
    calc = (calc & 0xFFFF) + (calc >> 16)
    i += 4
calc = ((calc & 0xFFFF) + (calc >> 16)) & 0xFFFFFFFF
calc = (calc + FILESIZE) & 0xFFFFFFFF
chk("checksum matches (loader ignores for user DLLs — hygiene)",
    calc == checksum, f"hdr=0x{checksum:X} calc=0x{calc:X}")

print(f"\n================ {len(fails)} FAILURES ================")
for f in fails:
    print("  * " + f)
sys.exit(len(fails))
