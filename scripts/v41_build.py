#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v41_build.py — S72 (GEOMETRIA CORREGIDA — causa raiz del crash v40).

CAUSA RAIZ DEL CRASH v40: los caves se colocaron en 0x359A9B00..0x359A9BE0,
que es el POOL DE NODOS RUNTIME de .exp2 (documentado en CACHE §2.1 como
"runtime node zone starts 0x9a9b00"; PROBADO: .text referencia 0x359A9B00,
0x359A9B18 y 0x359A9B30 = slots de nodos stride 0x18). El juego escribe nodos
encima de los clones en runtime -> codigo corrupto -> crash "se pego y cerro".

FIX GEOMETRICO: los caves van a la COLA EXTENDIDA de .exp2 — VA 0x359BB400+,
dentro del SizeOfImage YA reservado (0x359BC000) pero mas alla de TODO el
contenido existente (verificado: 0 referencias a ese rango en todo el archivo;
0 relocs; .exp2 es la ultima seccion y su raw termina exactamente en EOF).

Cambios al PE:
  1) .exp2 VirtualSize  0x12400 -> 0x12600   (header file 0x290)
  2) .exp2 SizeOfRawData 0x12400 -> 0x12600  (header file 0x298)
  3) archivo: +0x200 bytes (zeros) al final -> caves ahi
  4) 4 sites E8 retarget a los nuevos VAs
  5) el pool de nodos 0x9A9B00-0x9AA000 y los stubs v37 0x9A9A61-0x9A9AEE:
     INTACTOS byte a byte.

Produce: v41 (x1.25, entrega) + v41_ctrl10 (x1.0, control diagnostico).
"""
import struct, hashlib
import pefile

R = "/home/z/my-project/rakion"
SRC = f"{R}/work/s72/entitiesmp_v38.dll"
BASE_V38_MD5 = "cd9fe450b68b78bade3293cc4e6c6844"
IMM_005 = struct.pack("<I", 0x3D4CCCCD)  # 0.05f (raw REAL en 0x354c145c)

EXTEND = 0x200                       # bloque de alineacion agregado al raw
EXP2_HDR_OFF = 0x288                 # header de la seccion .exp2 en el archivo
H_VIRTSIZE_OFF = EXP2_HDR_OFF + 8
H_RAWSIZE_OFF = EXP2_HDR_OFF + 16
OLD_VSZ = OLD_RSZ = 0x12400
NEW_VSZ = NEW_RSZ = 0x12600

# ---------------- mini ensamblador (identico al auditado) ----------------
class Asm:
    def __init__(self):
        self.items = []
    def raw(self, hexstr):
        self.items.append(bytes.fromhex(hexstr.replace(" ", "").replace("\n", "")))
    def label(self, name):
        self.items.append(("label", name))
    def call_rel32(self, name):
        self.items.append(("rel32", name, "E8"))
    def jcc(self, opcode_hex, name):
        self.items.append(("rel8", name, opcode_hex))
    def assemble(self, start_va, targets=None):
        targets = dict(targets or {})
        addr, labels = start_va, {}
        for it in self.items:
            if isinstance(it, tuple):
                if it[0] == "label":
                    labels[it[1]] = addr
                elif it[0] == "rel32":
                    addr += 5
                elif it[0] == "rel8":
                    addr += 2
            else:
                addr += len(it)
        out = bytearray()
        addr = start_va
        for it in self.items:
            if isinstance(it, tuple):
                if it[0] == "label":
                    continue
                tgt = labels.get(it[1], targets.get(it[1]))
                if tgt is None:
                    raise RuntimeError(f"label desconocida: {it[1]}")
                out += bytes.fromhex(it[2])
                if it[0] == "rel32":
                    out += struct.pack("<i", tgt - (addr + 5))
                    addr += 5
                else:
                    delta = tgt - (addr + 2)
                    if not (-128 <= delta <= 127):
                        raise RuntimeError(f"rel8 fuera de rango: {it[1]} delta {delta}")
                    out += struct.pack("<b", delta)
                    addr += 2
            else:
                out += it
                addr += len(it)
        return bytes(out), labels

def build_cave_a(mult_imm):
    a = Asm()
    a.raw("55 8B EC 56 8B F1")
    a.raw("8D 8E 20 39 00 00")
    a.call_rel32("getter")
    a.raw("85 C0")
    a.jcc("75", "retA")
    a.raw("8D 8E 48 39 00 00")
    a.call_rel32("getter")
    a.raw("85 C0")
    a.jcc("75", "retA")
    a.raw("8B 45 08")
    a.raw("83 F8 FF")
    a.jcc("74", "retA")
    a.raw("8B 16")
    a.raw("68"); a.items.append(IMM_005)
    a.raw("D9 04 24")
    a.raw("83 C4 04")
    a.raw("8B 52 2C")
    a.raw("6A 29")
    a.raw("83 EC 08")
    a.raw("83 BE DC 07 00 00 02")
    a.raw("D9 5C 24 04")
    a.jcc("75", "spd814")
    a.raw("D9 E8")
    a.raw("D9 14 24")
    a.jcc("EB", "pushargs")
    a.label("spd814")
    a.raw("D9 86 14 08 00 00")
    a.raw("68"); a.items.append(mult_imm)
    a.raw("D8 0C 24")
    a.raw("83 C4 04")
    a.raw("D9 1C 24")
    a.raw("D9 E8")
    a.label("pushargs")
    a.raw("6A FF")
    a.raw("6A 01")
    a.raw("51")
    a.raw("8B 4D 0C")
    a.raw("D9 1C 24")
    a.raw("51")
    a.raw("50")
    a.raw("8B CE")
    a.raw("FF D2")
    a.label("retA")
    a.raw("5E 5D C2 08 00")
    return a

def build_cave_d(mult_imm):
    d = Asm()
    d.raw("55 8B EC 56 8B F1")
    d.raw("D9 86 14 08 00 00")
    d.raw("68"); d.items.append(mult_imm)
    d.raw("D8 0C 24")
    d.raw("83 C4 04")
    d.raw("8B 45 0C")
    d.raw("83 EC 0C")
    d.raw("D9 5C 24 08")
    d.raw("8D 55 08")
    d.raw("D9 45 10")
    d.raw("D9 5C 24 04")
    d.raw("D9 E8")
    d.raw("D9 1C 24")
    d.raw("50")
    d.raw("51")
    d.raw("8B CC")
    d.raw("52")
    d.call_rel32("ctor_thunk")
    d.raw("8B CE")
    d.call_rel32("fnC")
    d.raw("8D 4D 08")
    d.call_rel32("dtor_thunk")
    d.raw("5E 8B E5 5D C2 0C 00")
    return d

# ---------------- geometria nueva: cola extendida de .exp2 ----------------
CAVE_A_VA = 0x359BB400                  # = 0x359A9000 + 0x12400 (fin Viejo VirtSize)
CAVE_A_FILE = 0x6EF000                  # = 0x6DCC00 + 0x12400 (antiguo EOF)
GETTER   = 0x35029AF0
FN_C     = 0x3516AB20
CTOR_TH  = 0x353FD5CC
DTOR_TH  = 0x354BD8B5

SITES = [
    (0x3517D62C, 0x3516AC00, "A"),
    (0x3517DFDC, 0x3516AC00, "A"),
    (0x3517FDD7, 0x35172190, "D"),
    (0x3517FEF5, 0x35172190, "D"),
]

def build(mult, dst):
    mult_imm = struct.pack("<I", struct.unpack("<I", struct.pack("<f", mult))[0])
    base = open(SRC, "rb").read()
    assert hashlib.md5(base).hexdigest() == BASE_V38_MD5, "base != v38"
    pe = pefile.PE(data=base, fast_load=True)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x35000000

    def va2off(va):
        rva = va - 0x35000000
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                return s.PointerToRawData + (rva - s.VirtualAddress)
        raise ValueError(hex(va))

    data = bytearray(base) + b"\x00" * EXTEND
    # 1) extender .exp2 en el header
    assert struct.unpack_from("<I", data, H_VIRTSIZE_OFF)[0] == OLD_VSZ
    assert struct.unpack_from("<I", data, H_RAWSIZE_OFF)[0] == OLD_RSZ
    struct.pack_into("<I", data, H_VIRTSIZE_OFF, NEW_VSZ)
    struct.pack_into("<I", data, H_RAWSIZE_OFF, NEW_RSZ)

    # 2) caves en la cola nueva
    a = build_cave_a(mult_imm)
    bytes_a, _ = a.assemble(CAVE_A_VA, {"getter": GETTER})
    CAVE_D_VA = (CAVE_A_VA + len(bytes_a) + 0xF) & ~0xF
    off_a = CAVE_A_FILE
    off_d = off_a + (CAVE_D_VA - CAVE_A_VA)
    d = build_cave_d(mult_imm)
    bytes_d, _ = d.assemble(CAVE_D_VA, {"ctor_thunk": CTOR_TH, "fnC": FN_C, "dtor_thunk": DTOR_TH})
    assert off_a + len(bytes_a) <= len(data) and off_d + len(bytes_d) <= len(data), "caves fuera del archivo"
    assert all(b == 0 for b in data[off_a:off_d + len(bytes_d)]), "la cola no estaba vacia"
    data[off_a:off_a + len(bytes_a)] = bytes_a
    data[off_d:off_d + len(bytes_d)] = bytes_d
    print(f"[+] CAVE_A @VA 0x{CAVE_A_VA:08X} (file 0x{off_a:X}) = {len(bytes_a)} bytes")
    print(f"[+] CAVE_D @VA 0x{CAVE_D_VA:08X} (file 0x{off_d:X}) = {len(bytes_d)} bytes")
    print(f"    fin 0x{CAVE_D_VA + len(bytes_d):08X} (file 0x{off_d + len(bytes_d):X}) <= EOF 0x{len(data):X}")

    # 3) sites -> nuevos caves
    for site_va, orig, variant in SITES:
        off = va2off(site_va)
        cur = bytes(data[off:off + 5])
        assert cur[0] == 0xE8, f"site 0x{site_va:08x} sin E8"
        tgt = site_va + 5 + struct.unpack("<i", cur[1:5])[0]
        assert tgt == orig, f"site 0x{site_va:08x} -> 0x{tgt:08x} != 0x{orig:08x}"
        new_tgt = CAVE_A_VA if variant == "A" else CAVE_D_VA
        data[off:off + 5] = b"\xE8" + struct.pack("<i", new_tgt - (site_va + 5))
        print(f"[+] site 0x{site_va:08X} ({variant}): 0x{orig:08X} -> 0x{new_tgt:08X}")

    open(dst, "wb").write(bytes(data))
    md5 = hashlib.md5(bytes(data)).hexdigest()
    print(f"[OK] {dst}\n     MULT={mult} MD5 {md5}\n")
    return bytes(data)

def audit(data, tag, mult):
    """verificaciones propias del builder (la bateria completa va aparte)."""
    base = open(SRC, "rb").read()
    assert len(data) == len(base) + EXTEND
    # pool de nodos INTACTO (byte a byte vs retail)
    assert data[0x6DD700:0x6DDFF0] == base[0x6DD700:0x6DDFF0], \
        f"{tag}: el pool de nodos 0x9A9B00+ fue modificado!"
    # stubs v37 intactos
    assert data[0x6DD660:0x6DD6F0] == base[0x6DD660:0x6DD6F0], f"{tag}: stubs v37 tocados"
    # header extendido
    assert struct.unpack_from("<I", data, H_VIRTSIZE_OFF)[0] == NEW_VSZ
    assert struct.unpack_from("<I", data, H_RAWSIZE_OFF)[0] == NEW_RSZ
    # diff vs base: sites + caves + header (2 dwords) + cola nueva
    regs = []
    n = len(base)
    for i in range(n):
        if data[i] != base[i]:
            regs.append(i)
    # agrupar
    merged = []
    for i in regs:
        if merged and i - merged[-1][1] <= 8:
            merged[-1] = (merged[-1][0], i + 1)
        else:
            merged.append((i, i + 1))
    site_windows = [(0x17CA2C, 0x17CA31), (0x17D3DC, 0x17D3E1), (0x17F1D7, 0x17F1DC), (0x17F2F5, 0x17F2FA)]
    hdr_windows = [(H_VIRTSIZE_OFF, H_RAWSIZE_OFF + 4)]   # bloque VirtualSize..RawSize (pueden fusionarse)
    # (VA-0x35001000+0x400 mapea site_va a su off: .text VA 0x35001000 raw 0x400)
    ok = True
    for a0, b0 in merged:
        inside = any(wa <= a0 and b0 <= wb for wa, wb in site_windows + hdr_windows)
        if not inside:
            ok = False
            print(f"  [!!] {tag} diff inesperado fuera de sites/header: 0x{a0:X}..0x{b0:X}")
    assert ok, f"{tag}: diff fuera de lo esperado"
    print(f"[AUDIT {tag}] diff v38 == 4 sites + 2 dwords de header + cola nueva. "
          f"Pool de nodos y stubs v37 INTACTOS. OK")

v41 = build(1.25, f"{R}/work/s72/entitiesmp_v41.dll")
audit(v41, "v41", 1.25)
ctrl = build(1.00, f"{R}/work/s72/entitiesmp_v41_ctrl10.dll")
audit(ctrl, "ctrl10", 1.00)
print("[LISTO] v41 (x1.25) + ctrl (x1.0) con geometria corregida")
