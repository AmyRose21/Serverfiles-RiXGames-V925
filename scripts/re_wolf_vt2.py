#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_wolf_vt2.py — S68 paso 2: vtables exactas de la familia wolf.
Método: vt[130] = SetDefaultProperties (export conocido por clase).
  - Escanear .rdata/.data buscando el VA de cada SetDefaultProperties
    en la posición slot 130 de una vtable -> vtable base de la clase.
  - Dump vt[68] (ReceiveDamage), vt[73] (Main), vt[104] (ShouldHit),
    vt[130], vt[156..160] (ataques) de cada vtable.
  - Localizar el ctor: 'mov [esi], imm32' (C7 06 imm) con imm = VA vtable.
"""
import pefile, struct

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()

# RVA->file offset
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

def u32(off):
    return struct.unpack("<I", data[off:off+4])[0]

CLASSES = {
    "CNpcBerserkerWolf":     0x17c2f0,  # ?SetDefaultProperties@CNpcBerserkerWolf@@
    "CNpcBerserkerWolfBase": 0x17c830,
    "CNpcGoldenWolf":         0x1c62d0,
    "CNpcWhiteWolf":          0x256830,
    "CNpcWolfBase":           0x2570e0,
}

sections = [(s.Name.decode(errors="replace").rstrip("\x00"), s.VirtualAddress,
             max(s.Misc_VirtualSize, s.SizeOfRawData)) for s in pe.sections]

print("=== Buscar vtables por SetDefaultProperties en slot 130 ===")
vtables = {}
for cls, sdp_rva in CLASSES.items():
    sdp_va = ib + sdp_rva
    needle = struct.pack("<I", sdp_va)
    hits = []
    for name, va, size in sections:
        if name not in (".rdata", ".data", ".text"):
            continue
        off0 = rva2off(va)
        blob = data[off0: off0 + size]
        pos = 0
        while True:
            i = blob.find(needle, pos)
            if i < 0:
                break
            rva_hit = va + i
            # candidato vtable: si el hit está en slot 130 -> vtable rva = hit-130*4
            hits.append(rva_hit)
            pos = i + 1
    if not hits:
        print(f"  {cls}: SetDefaultProperties NO referenciado — hereda de la base")
        continue
    for h in hits:
        vt_rva = h - 130 * 4
        # validar: vtable[-1] debe ser 0 (sin COL) o puntero a COL; vtable[0] != 0
        off = rva2off(vt_rva)
        if off is None:
            continue
        prec = u32(off - 4)
        first = u32(off)
        ok_prec = (prec == 0) or (0x35000000 <= prec < 0x36000000)
        ok_first = 0x35000000 <= first < 0x36000000
        print(f"  {cls}: ref @RVA 0x{h:06x} -> vtable cand. RVA 0x{vt_rva:06x} (VA 0x{ib+vt_rva:08x})  prec=0x{prec:08x} first=0x{first:08x} {'OK' if ok_first else 'INVALID'}")
        if ok_first:
            vtables[cls] = vt_rva

print("\n=== Slots clave de cada vtable ===")
KNOWN = {68: "ReceiveDamage", 73: "Main?", 104: "ShouldHit?", 130: "SetDefaultProperties",
         156: "atk-h", 157: "atk-h", 158: "atk-h", 159: "atk-h", 160: "atk-h"}
for cls, vt_rva in sorted(vtables.items(), key=lambda kv: kv[1]):
    off = rva2off(vt_rva)
    print(f"----- {cls} vtable @RVA 0x{vt_rva:06x} (VA 0x{ib+vt_rva:08x}) -----")
    for slot in (0, 68, 73, 104, 130, 156, 157, 158, 159, 160):
        v = u32(off + slot * 4)
        print(f"  vt[{slot:3d}] {KNOWN.get(slot,''):22s} 0x{v:08x} (RVA 0x{v-ib:06x})")

print("\n=== ¿Quién instala cada vtable? 'mov [esi], imm32' (C7 06 imm) ===")
for cls, vt_rva in vtables.items():
    vt_va = ib + vt_rva
    needle = b"\xc7\x06" + struct.pack("<I", vt_va)
    pos = 0
    while True:
        i = data.find(needle, pos)
        if i < 0:
            break
        # RVA del site
        rva_site = None
        for name, va, size in sections:
            off0 = rva2off(va)
            if off0 <= i < off0 + size:
                rva_site = va + (i - off0)
                break
        print(f"  {cls}: mov [esi],0x{vt_va:08x} @file 0x{i:06x} RVA 0x{(rva_site or 0):06x}")
        pos = i + 1
