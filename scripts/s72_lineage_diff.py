#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s72_lineage_diff.py — S72: mapa empirico de seguridad por seccion.

Diff retail -> v37 -> v38 -> v40 del entitiesmp.dll, region por region,
mapeado a secciones PE. Esto responde: que clases de cambio estan PROBADAS
en juego (v37/v38 verificados) y cuales son agua nueva (v40).
"""
import struct, subprocess, hashlib
import pefile

R = "/home/z/my-project/rakion/repo"
retail = subprocess.run(["git", "-C", R, "show", "cac239b4:entitiesmp.dll"],
                        capture_output=True).stdout
assert retail and len(retail) > 1000000, "no pude leer retail del git"
d_retail = retail
d_v37 = open("/home/z/my-project/rakion/work/s72/entitiesmp_v37.dll", "rb").read() if False else None
open("/home/z/my-project/rakion/work/s72/entitiesmp_retail.dll", "wb").write(d_retail)
print(f"retail: {len(d_retail)} bytes  MD5 {hashlib.md5(d_retail).hexdigest()}")
print("MD5s:")
print("  retail", hashlib.md5(d_retail).hexdigest()[:8])

# v37 desde git be15a53e
d_v37 = subprocess.run(["git", "-C", R, "show", "be15a53e:entitiesmp.dll"],
                       capture_output=True).stdout
print("  v37   ", hashlib.md5(d_v37).hexdigest()[:8])
d_v38 = open("/home/z/my-project/rakion/work/s72/entitiesmp_v38.dll", "rb").read()
print("  v38   ", hashlib.md5(d_v38).hexdigest()[:8])
d_v40 = open("/home/z/my-project/rakion/repo/entitiesmp.dll", "rb").read()
print("  v40   ", hashlib.md5(d_v40).hexdigest()[:8])
open("/home/z/my-project/rakion/work/s72/entitiesmp_v37.dll", "wb").write(d_v37)

pe = pefile.PE(data=d_retail, fast_load=True)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b"\0").decode(errors="replace"), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections]

def off2sec(off):
    for name, vaddr, vsz, rptr, rsz in secs:
        if rptr <= off < rptr + rsz:
            return name, BASE + vaddr + (off - rptr)
    if off < secs[0][3]:
        return "PE-HEADER", None
    return "?", None

def diff_regions(a, b, label):
    assert len(a) == len(b), f"tamaño distinto {len(a)} vs {len(b)}"
    regs = []
    i, n = 0, len(a)
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            regs.append((i, j))
            i = j
        else:
            i += 1
    # fusionar regiones separadas por <8 bytes y clasificar
    merged = []
    for r in regs:
        if merged and r[0] - merged[-1][1] <= 8:
            merged[-1] = (merged[-1][0], r[1])
        else:
            merged.append(list(r) if False else (r[0], r[1]))
    print(f"\n=== {label}: {len(merged)} regiones ===")
    bysec = {}
    for a0, b0 in merged:
        s, va = off2sec((a0 + b0) // 2)
        bysec.setdefault(s, []).append((a0, b0, va))
        va_s = f" (VA ~0x{va:08X})" if va else ""
        print(f"  0x{a0:08X}..0x{b0:08X} ({b0-a0:3d}B) {s}{va_s}")
    for s, rs in bysec.items():
        print(f"  >> {s}: {len(rs)} regiones, {sum(b-a for a,b,_ in rs)} bytes")

diff_regions(d_retail, d_v37, "RETAIL -> v37 (angel imparable; VERIFICADO in-game)")
diff_regions(d_v37, d_v38, "v37 -> v38 (imparable berserker; VERIFICADO in-game)")
diff_regions(d_v38, d_v40, "v38 -> v40 (anim ataque; CRASH in-game)")
