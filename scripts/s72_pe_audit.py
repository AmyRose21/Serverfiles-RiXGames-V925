#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s72_pe_audit.py — S72: AUDITORIA PE DEL CRASH v40 (vista loader, no vista archivo).

Preguntas que esta bateria responde (las que la v40_static_verify NO respondia):
  Q1  En que seccion caen los caves (VA 0x359A9B00/0x359A9B90)? Que seccion es
      .exp2? VirtualSize cubre el hueco? SizeOfRawData cubre el hueco?
  Q2  La seccion de los caves es EJECUTABLE (0x20000000)? Legible?
  Q3  RELOCS: parseo MANUAL de .reloc (el check 6 de v40 fallo: pefile PageRVA)
      — hay relocs apuntando DENTRO de los caves o de los 4 sites?
  Q4  ASLR: DllCharacteristics DYNAMIC_BASE (0x40)? NX_COMPAT (0x100)?
  Q5  Checksum PE: campo vs real — y QUE pasa en v38 (que corria bien)?
  Q6  VISTA LOADER: mapear la imagen como el SO (raw copiado hasta SizeOfRawData,
      resto hasta VirtualSize = CEROS) y verificar que hay EN MEMORIA en los
      caves y en los 4 sites. Disassemblar los caves DESDE LA VISTA MAPEADA.
  Q7  Diff completo v40 vs v38 (independiente del script original).
  Q8  Scan de caves candidatos en .text (para v41): runs >= 0x90 de CC/00
      dentro de .text (cubierto por VirtSize+RawSize), sin relocs dentro.
"""
import struct, sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

V40 = "/home/z/my-project/rakion/repo/entitiesmp.dll"
V38 = "/home/z/my-project/rakion/work/s72/entitiesmp_v38.dll"
OUT = "/home/z/my-project/rakion/work/s72/pe_audit.txt"

CAVE_A_VA, CAVE_A_LEN = 0x359A9B00, 129
CAVE_D_VA, CAVE_D_LEN = 0x359A9B90, 80
SITES = [0x3517D62C, 0x3517DFDC, 0x3517FDD7, 0x3517FEF5]

lines = []
def P(s=""):
    print(s)
    lines.append(s)

md = Cs(CS_ARCH_X86, CS_MODE_32)

d40 = open(V40, "rb").read()
d38 = open(V38, "rb").read()
pe = pefile.PE(V40, fast_load=True)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC']])

BASE = pe.OPTIONAL_HEADER.ImageBase
P(f"=== S72 PE AUDIT: entitiesmp.dll v40 ===")
P(f"ImageBase (preferida) = 0x{BASE:08X}   SizeOfImage = 0x{pe.OPTIONAL_HEADER.SizeOfImage:X}")
P(f"Tamaño archivo = 0x{len(d40):X} ({len(d40)})")

# ---------------- Q4: DllCharacteristics ----------------
dllch = pe.OPTIONAL_HEADER.DllCharacteristics
P(f"\n--- Q4 DllCharacteristics = 0x{dllch:04X} ---")
P(f"  DYNAMIC_BASE (ASLR)     : {'SI' if dllch & 0x0040 else 'NO'}")
P(f"  NX_COMPAT (DEP)         : {'SI' if dllch & 0x0100 else 'NO'}")

# ---------------- Q1/Q2: tabla de secciones ----------------
P(f"\n--- Q1/Q2 tabla de secciones ---")
secs = []
for s in pe.sections:
    name = s.Name.rstrip(b"\0").decode(errors="replace")
    secs.append((name, s.VirtualAddress, s.Misc_VirtualSize,
                 s.PointerToRawData, s.SizeOfRawData, s.Characteristics))
    c = s.Characteristics
    perms = ("R" if c & 0x40000000 else "-") + ("W" if c & 0x80000000 else "-") + ("X" if c & 0x20000000 else "-")
    flags = []
    if c & 0x00000020: flags.append("CODE")
    if c & 0x00000040: flags.append("INIT")
    if c & 0x00000080: flags.append("UNINIT(BSS)")
    P(f"  {name:10s} VA=0x{BASE+s.VirtualAddress:08X} VirtSize=0x{s.Misc_VirtualSize:08X} "
      f"RawPtr=0x{s.PointerToRawData:08X} RawSize=0x{s.SizeOfRawData:08X} {perms} {','.join(flags)}")

def va2off(va):
    rva = va - BASE
    for name, vaddr, vsz, rptr, rsz, ch in secs:
        if vaddr <= rva < vaddr + max(vsz, rsz):
            return rptr + (rva - vaddr), name, vaddr, vsz, rptr, rsz, ch
    raise ValueError(hex(va))

def sec_of_rva(rva):
    for name, vaddr, vsz, rptr, rsz, ch in secs:
        if vaddr <= rva < vaddr + max(vsz, rsz):
            return name, vaddr, vsz, rptr, rsz, ch
    return None

# ---------------- Q3: relocs MANUAL ----------------
P(f"\n--- Q3 relocs (parseo MANUAL de .reloc) ---")
reloc_dir = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
reloc_targets = []   # (rva, type)
if reloc_dir.VirtualAddress and reloc_dir.Size:
    rva0, size0 = reloc_dir.VirtualAddress, reloc_dir.Size
    nm, vaddr, vsz, rptr, rsz, ch = sec_of_rva(rva0)
    off0 = rptr + (rva0 - vaddr)
    p = off0
    end = off0 + size0
    while p + 8 <= end:
        page_rva, block_size = struct.unpack_from("<II", d40, p)
        if block_size < 8 or p + block_size > end:
            P(f"  [!] bloque reloc invalido @file 0x{p:X}: BlockSize=0x{block_size:X}")
            break
        for i in range((block_size - 8) // 2):
            e, = struct.unpack_from("<H", d40, p + 8 + i * 2)
            etype, eoff = e >> 12, e & 0xFFF
            if etype == 0:
                continue
            reloc_targets.append((page_rva + eoff, etype))
        p += block_size
    P(f"  entradas .reloc: {len(reloc_targets)} (tipos: "
      f"{sorted(set(t for _, t in reloc_targets))})")
else:
    P("  [!] SIN directorio .reloc — el DLL requiere base fija 0x%08X" % BASE)

def reloc_hits(rva_lo, rva_hi):
    return [(r, t) for (r, t) in reloc_targets if rva_lo <= r < rva_hi]

for label, va, ln in [("CAVE_A", CAVE_A_VA, CAVE_A_LEN), ("CAVE_D", CAVE_D_VA, CAVE_D_LEN)]:
    hits = reloc_hits(va - BASE, va - BASE + ln)
    P(f"  {label} [0x{va:08X}..0x{va+ln:08X}): "
      f"{'LIMPIO (0 relocs)' if not hits else f'!!! {len(hits)} RELOCS: ' + str([(hex(h[0]+BASE), h[1]) for h in hits])}")
site_hits_total = 0
for sv in SITES:
    hits = reloc_hits(sv - BASE, sv - BASE + 5)
    site_hits_total += len(hits)
P(f"  4 sites parchados: {'LIMPIO' if site_hits_total == 0 else f'!!! {site_hits_total} relocs'}")

# ---------------- Q1/Q2 aplicado a los caves y sites ----------------
P(f"\n--- Q1/Q2 destino exacto de caves y sites ---")
for label, va, ln in [("CAVE_A", CAVE_A_VA, CAVE_A_LEN), ("CAVE_D", CAVE_D_VA, CAVE_D_LEN)]:
    try:
        off, name, vaddr, vsz, rptr, rsz, ch = va2off(va)
    except ValueError:
        P(f"  {label}: FUERA DE TODA SECCION — INMAPEABLE")
        continue
    rva = va - BASE
    rel = rva - vaddr
    mapped_ok = rel < vsz               # dentro del tamaño VIRTUAL (lo que el loader compromete)
    raw_ok = rel < rsz                  # el archivo trae bytes hasta aca
    exec_ok = bool(ch & 0x20000000)
    read_ok = bool(ch & 0x40000000)
    P(f"  {label} VA 0x{va:08X} -> seccion {name}: off_arch=0x{off:X}")
    P(f"      rel_en_sec=0x{rel:X}  VirtSize=0x{vsz:X} ({'CUBIERTO' if mapped_ok else '!!! FUERA DE VIRTSIZE (no se mapea)'})"
      f"  RawSize=0x{rsz:X} ({'CUBIERTO' if raw_ok else '!!! FUERA DE RAWSIZE (loader pone CEROS)'})")
    P(f"      perms R={'S' if read_ok else 'NO'} X={'S' if exec_ok else '!!! NO EJECUTABLE (DEP lo mata)'}")
for i, sv in enumerate(SITES):
    off, name, vaddr, vsz, rptr, rsz, ch = va2off(sv)
    P(f"  site{i+1} 0x{sv:08X} -> {name} off=0x{off:X} X={'S' if ch & 0x20000000 else 'NO'} "
      f"VirtSize={'ok' if (sv-BASE-vaddr) < vsz else 'FUERA'}")

# ---------------- Q5: checksum ----------------
def pe_checksum(data):
    pe_t = pefile.PE(data=data, fast_load=True)
    lf = pe_t.DOS_HEADER.e_lfanew
    foff = lf + 4 + 20 + 64
    stored, = struct.unpack_from("<I", data, foff)
    d = bytearray(data)
    d[foff:foff + 4] = b"\0\0\0\0"
    if len(d) % 2:
        d.append(0)
    s = 0
    for i in range(0, len(d), 2):
        s += d[i] | (d[i + 1] << 8)
        s = (s & 0xFFFF) + (s >> 16)
    s = (s & 0xFFFF) + (s >> 16)
    return stored, (s + len(data)) & 0xFFFFFFFF

P(f"\n--- Q5 checksum PE ---")
for tag, data in [("v38 (corria bien)", d38), ("v40 (crash)", d40)]:
    st, calc = pe_checksum(data)
    P(f"  {tag}: campo=0x{st:08X} calculado=0x{calc:08X} {'OK' if st == calc else 'MISMATCH'}")

# ---------------- Q6: VISTA LOADER ----------------
P(f"\n--- Q6 VISTA LOADER (imagen mapeada como el SO) ---")
mem = bytearray(pe.OPTIONAL_HEADER.SizeOfImage)
hdr = pe.OPTIONAL_HEADER.SizeOfHeaders
mem[0:hdr] = d40[0:hdr]
for name, vaddr, vsz, rptr, rsz, ch in secs:
    n = min(rsz, vsz)
    if n > 0:
        mem[vaddr:vaddr + n] = d40[rptr:rptr + n]
    # beyond vsz hasta el final de la pagina/alineacion: NO copiamos (indeterminado
    # segun loader) — un byte en esa zona NO esta garantizado.

def mem_at(va, n):
    rva = va - BASE
    return bytes(mem[rva:rva + n])

P(f"  caves tal como quedarian EN MEMORIA al cargar:")
for label, va, ln in [("CAVE_A", CAVE_A_VA, CAVE_A_LEN), ("CAVE_D", CAVE_D_VA, CAVE_D_LEN)]:
    m = mem_at(va, ln)
    nz = sum(1 for b in m if b)
    P(f"    {label}: {nz}/{ln} bytes no-cero en memoria "
      f"{'(OK: los clones estan)' if nz == ln else f'!!! SOLO {nz}/{ln} — PARTE/TODO SE PIERDE AL MAPEAR'}")
    if nz:
        dis = md.disasm(m, va)
        ins = list(dis)
        P(f"      primeras 5: " + " | ".join(f"{i.mnemonic} {i.op_str}" for i in ins[:5]))
P(f"  sites en memoria: ")
for sv in SITES:
    m = mem_at(sv, 5)
    tgt = struct.unpack("<i", m[1:5])[0] + sv + 5
    P(f"    0x{sv:08X}: {m.hex()} -> E8 call 0x{tgt:08X}")

# ---------------- Q7: diff completo v40 vs v38 ----------------
P(f"\n--- Q7 diff completo v40 vs v38 ---")
assert len(d40) == len(d38), f"tamaño distinto! v40={len(d40)} v38={len(d38)}"
diffs = []
i = 0
n = len(d40)
while i < n:
    if d40[i] != d38[i]:
        j = i
        while j < n and d40[j] != d38[j]:
            j += 1
        diffs.append((i, j))
        i = j
    else:
        i += 1
P(f"  regiones distintas: {len(diffs)}")
for a, b in diffs:
    va = None
    try:
        off, name, vaddr, vsz, rptr, rsz, ch = va2off(BASE + a - 0) if False else (None,)*7
    except Exception:
        pass
    # mapear off->VA (inverso)
    va_guess = None
    for name, vaddr, vsz, rptr, rsz, ch in secs:
        if rptr <= a < rptr + max(vsz, rsz):
            va_guess = BASE + vaddr + (a - rptr)
            sname = name
            break
    P(f"    archivo 0x{a:08X}..0x{b:08X} ({b-a} bytes)  VA~0x{va_guess:08X} sec={sname if va_guess else '?'}")

# ---------------- Q8: caves candidatos en .text para v41 ----------------
P(f"\n--- Q8 caves candidatos en .text (>=0x90 CC/00, dentro VirtSize+RawSize, sin relocs) ---")
best = []
for name, vaddr, vsz, rptr, rsz, ch in secs:
    if not (ch & 0x20000000 and ch & 0x40000000):
        continue   # solo secciones ejecutables+leibles
    limit = min(vsz, rsz)
    blob = d40[rptr:rptr + limit]
    i = 0
    L = len(blob)
    while i < L:
        b = blob[i]
        if b in (0x00, 0xCC):
            j = i
            while j < L and blob[j] == b:
                j += 1
            runlen = j - i
            if runlen >= 0x90:
                va0 = BASE + vaddr + i
                if not reloc_hits(i + vaddr, j + vaddr):
                    best.append((runlen, va0, name, b))
            i = j
        else:
            i += 1
best.sort(reverse=True)
P(f"  candidatos: {len(best)}")
for runlen, va0, name, b in best[:15]:
    P(f"    {name}: VA 0x{va0:08X} run {'CC' if b == 0xCC else '00'} x 0x{runlen:X} ({runlen}) bytes")

P(f"\n=== FIN AUDIT S72 ===")
open(OUT, "w").write("\n".join(lines) + "\n")
print(f"\n[guardado] {OUT}")
