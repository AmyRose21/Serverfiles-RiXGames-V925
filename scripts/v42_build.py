#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v42_build.py — S73: GRAND PALADIN ANGEL — animacion de ATAQUE x1.35 (BOSS ONLY).

Pedido del usuario (S73): "apliquemos esa misma tematica al angel el aumento de
velocidad de ataque. colocale 1.35 osea la velocidad de animacion o haste al
paladin." — la misma tecnica v41 (clon de ChangeAnimation variante A con
speed=[0x814]*MULT), ahora para el GRAN PALADIN ANGEL, gateada SOLO al boss.

INVESTIGACION S73 (todo verificado en v41):
  * El boss = NpcAngelKnight1Exp (slot 156, ecl 1216), clon de CNpcAngelKnight1
    (vtable .exp2 0x359a9000 = copia de retail 0x354e4784; solo slots 68/73/130
    difieren). Su FSM familiar = tabla A @0x356339C8 (eventos 0x045F000X,
    base AngelKnight 1119): Attack_01 = evento 0x045F0009 -> fn 0x35158540
    -> site 0x351585A7; Attack_02 = evento 0x045F000C -> fn 0x35158670 ->
    site 0x351586F4. Ambos: ChangeAnimation variante A (animID por
    GetAnimID('Attack_0X'), flags 8).
  * Esos 2 sites SON COMPARTIDOS con los retail AngelKnight1 (8103, slot 103)
    y BlackAngelKnight (8115, slot 115) => se necesita GATE de identidad.
  * GATE (PROBADO en juego por v32+): [npc+0x38ac] = slot de criatura, escrito
    por el Initialize de CADA criatura (censo completo S73: 163 instrucciones;
    retail AngelKnight1 escribe 0x67=103 en 0x35156284, el clon del boss
    escribe 0x9C=156 en 0x359a9274; el clone Main y el fn sword-rain del boss
    ya gatean con ==0x9C). cmp [esi+0x38ac], 0x9C es una constante inmediata
    => position-independent, SIN relocs.
  * Arquitectura (PROBADA en juego por v41): caves en la COLA EXTENDIDA de
    .exp2 (v41: VA 0x359bb400/0x359bb490, header 0x12400->0x12600). v42
    extiende UN bloque mas: 0x12600 -> 0x12800, cave angel @ VA 0x359BB600
    (file 0x6EF200).

CAMBIOS AL PE (todo lo demas BYTE-IDENTICO a v41):
  1) .exp2 VirtualSize  0x12600 -> 0x12800   (header file 0x290)
  2) .exp2 SizeOfRawData 0x12600 -> 0x12800 (header file 0x298)
  3) archivo: +0x200 zeros al final -> CAVE_ANGEL ahi (clon variante A con
     gate: no-boss => velocidad RETAIL exacta; boss => [0x814]*MULT)
  4) 2 sites E8 retarget: 0x351585A7 (Attack_01) + 0x351586F4 (Attack_02)
     -> CAVE_ANGEL
  5) caves del lobo (0x359bb400/0x359bb490), stubs v37, pool de nodos:
     INTACTOS byte a byte.

Produce: v42 (x1.35, entrega) + v42_ctrl10 (x1.0, control diagnostico).
"""
import struct, hashlib
import pefile

R = "/home/z/my-project/rakion"
SRC = f"{R}/work/s72/entitiesmp_v41.dll"
BASE_V41_MD5 = "19d20ecf860eb0d827c22f3c6e7fb51d"
IMM_005 = struct.pack("<I", 0x3D4CCCCD)  # 0.05f (raw REAL en 0x354c145c)
GATE_SLOT = 0x9C                          # 156 = slot del Grand Paladin Angel

EXTEND = 0x200                       # bloque nuevo al final del raw
EXP2_HDR_OFF = 0x288                 # header de la seccion .exp2 en el archivo
H_VIRTSIZE_OFF = EXP2_HDR_OFF + 8
H_RAWSIZE_OFF = EXP2_HDR_OFF + 16
OLD_VSZ = OLD_RSZ = 0x12600          # geometria v41
NEW_VSZ = NEW_RSZ = 0x12800          # geometria v42

# ---------------- mini ensamblador (identico al auditado v41) ----------------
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

def build_cave_angel(mult_imm):
    """Clon de la variante A (0x3516ac00) con GATE de boss en el calculo de
    velocidad: [0x38ac]==0x9C (boss) -> speed=[0x814]*MULT; si no -> speed
    RETAIL [0x814]. Identico al CAVE_A v41 (in-game verified) + el gate."""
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
    a.raw("D9 86 14 08 00 00")                        # fld  [esi+0x814]
    a.raw(f"81 BE AC 38 00 00 {GATE_SLOT:02X} 00 00 00".replace(" ", ""))  # cmp [esi+0x38ac], 0x9C
    a.jcc("75", "retail_store")                       # no-boss -> retail
    a.raw("68"); a.items.append(mult_imm)             # push MULT
    a.raw("D8 0C 24")                                 # fmul [esp]
    a.raw("83 C4 04")                                  # add  esp, 4
    a.label("retail_store")
    a.raw("D9 1C 24")                                 # fstp [esp]
    a.raw("D9 E8")                                    # fld1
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

# ---------------- geometria: nuevo bloque de la cola extendida ----------------
CAVE_VA = 0x359BB600                   # = 0x359A9000 + 0x12800 (fin raw v41)
CAVE_FILE = 0x6EF200                  # = 0x6DCC00 + 0x12800 (EOF v41)
GETTER = 0x35029AF0
VARIANT_A = 0x3516AC00

SITES = [
    (0x351585A7, "Attack_01 (evento 0x045F0009, fn 0x35158540)"),
    (0x351586F4, "Attack_02 (evento 0x045F000C, fn 0x35158670)"),
]

def build(mult, dst):
    mult_imm = struct.pack("<I", struct.unpack("<I", struct.pack("<f", mult))[0])
    base = open(SRC, "rb").read()
    assert hashlib.md5(base).hexdigest() == BASE_V41_MD5, "base != v41"
    pe = pefile.PE(data=base, fast_load=True)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x35000000
    assert pe.OPTIONAL_HEADER.SizeOfImage >= 0x359BC000 - 0x35000000, "SizeOfImage no cubre la cola"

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

    # 2) cave del angel en el bloque nuevo
    a = build_cave_angel(mult_imm)
    bytes_cave, _ = a.assemble(CAVE_VA, {"getter": GETTER})
    off_c = CAVE_FILE
    assert off_c + len(bytes_cave) <= len(data), "cave fuera del archivo"
    assert all(b == 0 for b in data[off_c:off_c + len(bytes_cave)]), "la cola no estaba vacia"
    data[off_c:off_c + len(bytes_cave)] = bytes_cave
    print(f"[+] CAVE_ANGEL @VA 0x{CAVE_VA:08X} (file 0x{off_c:X}) = {len(bytes_cave)} bytes")
    print(f"    fin 0x{CAVE_VA + len(bytes_cave):08X} (file 0x{off_c + len(bytes_cave):X}) <= EOF 0x{len(data):X}")
    # offset de la constante MULT dentro del cave (para el LEEME: tunear por hex)
    mult_file_off = None
    mi = bytes_cave.find(mult_imm)
    if mi >= 0:
        mult_file_off = off_c + mi
    print(f"    constante MULT={mult} (0x{mult_imm.hex()}) en file 0x{mult_file_off:X}")

    # 3) retarget de los 2 sites
    for site_va, tag in SITES:
        off = va2off(site_va)
        cur = bytes(data[off:off + 5])
        assert cur[0] == 0xE8, f"site 0x{site_va:08x} sin E8"
        tgt = site_va + 5 + struct.unpack("<i", cur[1:5])[0]
        assert tgt == VARIANT_A, f"site 0x{site_va:08x} -> 0x{tgt:08x} != variante A"
        data[off:off + 5] = b"\xE8" + struct.pack("<i", CAVE_VA - (site_va + 5))
        print(f"[+] site 0x{site_va:08X} ({tag}): 0x{VARIANT_A:08X} -> 0x{CAVE_VA:08X}")

    open(dst, "wb").write(bytes(data))
    md5 = hashlib.md5(bytes(data)).hexdigest()
    print(f"[OK] {dst}\n     MULT={mult} MD5 {md5}\n")
    return bytes(data), mult_file_off

def audit(data, tag):
    """verificaciones propias del builder (la bateria completa va aparte)."""
    base = open(SRC, "rb").read()
    assert len(data) == len(base) + EXTEND
    # caves del LOBO (v41) intactos
    assert data[0x6EF000:0x6EF200] == base[0x6EF000:0x6EF200], f"{tag}: caves del lobo tocados!"
    # pool de nodos + stubs v37 intactos
    assert data[0x6DD660:0x6DDFF0] == base[0x6DD660:0x6DDFF0], f"{tag}: pool/stubs .exp2 tocados"
    # header extendido
    assert struct.unpack_from("<I", data, H_VIRTSIZE_OFF)[0] == NEW_VSZ
    assert struct.unpack_from("<I", data, H_RAWSIZE_OFF)[0] == NEW_RSZ
    # diff vs v41: solo sites + 2 dwords header + cola nueva
    regs = [i for i in range(len(base)) if data[i] != base[i]]
    merged = []
    for i in regs:
        if merged and i - merged[-1][1] <= 8:
            merged[-1] = (merged[-1][0], i + 1)
        else:
            merged.append((i, i + 1))
    site_windows = [(0x1579A7, 0x1579AC), (0x157AF4, 0x157AF9)]   # file offs de los 2 sites
    hdr_windows = [(H_VIRTSIZE_OFF, H_RAWSIZE_OFF + 4)]
    ok = True
    for a0, b0 in merged:
        inside = any(wa <= a0 and b0 <= wb for wa, wb in site_windows + hdr_windows)
        if not inside:
            ok = False
            print(f"  [!!] {tag} diff inesperado: 0x{a0:X}..0x{b0:X}")
    assert ok, f"{tag}: diff fuera de lo esperado"
    print(f"[AUDIT {tag}] diff v41 == 2 sites + 2 dwords header + cola nueva. "
          f"Caves lobo/pool/stubs INTACTOS. OK")

if __name__ == "__main__":
    import sys
    v42, m42 = build(1.35, f"{R}/work/s73/entitiesmp_v42.dll")
    audit(v42, "v42")
    ctrl, mctrl = build(1.00, f"{R}/work/s73/entitiesmp_v42_ctrl10.dll")
    audit(ctrl, "ctrl10")
    print(f"[TUNE] v42 MULT @file 0x{m42:X} | ctrl MULT @file 0x{mctrl:X}")
    print("[LISTO] v42 (angel x1.35) + ctrl (x1.0)")
