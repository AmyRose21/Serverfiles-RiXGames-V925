#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v43_build.py — S74: GRAND PALADIN ANGEL — SYNC DEL TIMER DE ESTADO (FIX PAUSA).

PROBLEMA REPORTADO (usuario, en juego con v42):
  "cuando el angel termina su ataque/combo queda congelado ~medio segundo en
  el ultimo frame de la animacion antes de reaccionar."

DIAGNOSTICO S74 (verificado en el binario):
  * Handler Attack_01 (evento 0x045F0008, fn 0x35158540) y Attack_02
    (evento 0x045F000B, fn 0x35158670): ChangeAnimation (cave x1.35 SOLO
    visual) + SetTimerAfter(GetAnimLength(anim)).
  * GetAnimLength (Engine: CAnimObject/CModelInstance) devuelve la duracion
    RETAIL de la anim; SetTimerAfter (CRationalEntity) arma el timer que
    avanza la FSM al expirar (ETimer -> estado 9 -> decision -> siguiente).
  * Con la anim visual corriendo x1.35 el modelo termina en dur/1.35 pero la
    FSM espera 'dur' completo => congelado dur x (1 - 1/1.35) = dur x 0.259
    (~0.5s para una anim de ~2s). EXACTAMENTE lo que el usuario ve.
  * NO es el Recovery Time (s15 = 3.0 flat, retail, intacto: es la espera del
    ciclo de agresion, otra FSM). NO es falta de Attack Speed (s8 = 1.111 /
    s12 = 1.667->0.556 retail: solo escalan el delay del siguiente GOLPE).

FIX (esta build):
  * CAVE_TIMER (37 bytes, position-independent) en la cola extendida de .exp2 (VA 0x359BB800,
    file 0x6EF400): si [ecx+0x38ac]==0x9C (SOLO el boss) divide el argumento
    (duracion) por el MISMO MULT del CAVE_ANGEL (@0x359BB668 = file 0x6EF268
    = UNICO punto de tuneo) y luego jmp [IAT SetTimerAfter]. Cualquier otra
    criatura de la familia: retail exacto.
  * Los 2 sites de SetTimerAfter de ATAQUE se redirigen al cave:
      0x35158623 (Attack_01) y 0x35158AEA (Attack_02)  [FF 15 78 E2 4B 35]
      -> E8 rel32 + NOP.
  * Los SetTimerAfter de OTROS estados (spawn 0x35157371, Rise_Front
    0x35157684, ciclo/recovery 0x35157502) NO se tocan (sus anims no estan
    aceleradas; tocarlas crearia el bug INVERSO).
  * Header .exp2: VirtualSize/SizeOfRawData 0x12800 -> 0x12A00.

Produce: v43 (entrega) + v43_ctrl10 (MULT=1.0: arquitectura identica,
todo retail). Base: v42 (MD5 9ecc346c7bb4f3cba1f739d3a2b3a3f6).
"""
import struct, hashlib
import pefile

R = "/home/z/my-project/rakion"
SRC = f"{R}/work/s73/entitiesmp_v42.dll"          # base = v42 ENTREGA (x1.35)
BASE_MD5 = "9ecc346c7bb4f3cba1f739d3a2b3a3f6"

EXTEND = 0x200                       # bloque nuevo al final del raw
EXP2_HDR_OFF = 0x288                 # header .exp2 en archivo (idem v42)
H_VIRTSIZE_OFF = EXP2_HDR_OFF + 8    # 0x290
H_RAWSIZE_OFF = EXP2_HDR_OFF + 16    # 0x298
OLD_VSZ = OLD_RSZ = 0x12800          # geometria v42
NEW_VSZ = NEW_RSZ = 0x12A00          # geometria v43

CAVE_VA = 0x359BB800                 # = 0x359A9000 + 0x12A00
CAVE_FILE = 0x6EF400                 # = EOF v42 (0x6EF200 + 0x200)
MULT_VA = 0x359BB668                 # constante MULT dentro de CAVE_ANGEL (file 0x6EF268)
IAT_SETTIMERAFTER = 0x354BE278       # Engine!CRationalEntity::SetTimerAfter
THUNK_SETTIMERAFTER = 0x353FD4FA     # jmp [0x354be278] en .text (import thunk, REL32 alcanzable)
GATE_SLOT = 0x9C                     # 156 = Grand Paladin Angel

SITES = [
    (0x35158623, "Attack_01 (evento 0x045F0008, fn 0x35158540)"),
    (0x35158AEA, "Attack_02 (evento 0x045F000B, fn 0x35158670)"),
]

def build_cave_timer():
    """CAVE_TIMER — entrada como SetTimerAfter: ecx=this(npc), [esp]=ret,
    [esp+4]=arg(float dur). Boss (gate 0x9C): arg /= MULT (la MISMA constante
    del CAVE_ANGEL, leida via truco EIP-relativo => un solo punto de tuneo).
    Tail-jmp rel32 al import thunk de .text (jmp [IAT SetTimerAfter]).
    37 bytes, 100% position-independent: CERO direcciones absolutas, cero
    relocs (regla del proyecto: .exp2 NO esta cubierto por .reloc)."""
    a = 0  # offsets internos
    b = bytearray()
    b += bytes([0x81, 0xB9, 0xAC, 0x38, 0x00, 0x00])          # 0x00 cmp [ecx+0x38ac], imm32
    b += struct.pack("<I", GATE_SLOT)
    b += bytes([0x75, 0x14])                                 # 0x0A jne .tail (salta 20)
    b += bytes([0xE8, 0x00, 0x00, 0x00, 0x00])               # 0x0C call $+5 (push EIP sig.)
    b += bytes([0x58])                                      # 0x11 pop eax (eax = VA 0x0C+5=CAVE+0x11)
    b += bytes([0xD9, 0x44, 0x24, 0x04])                     # 0x12 fld  dword [esp+4]
    disp = MULT_VA - (CAVE_VA + 0x11)                        # eax = CAVE_VA+0x11
    b += bytes([0xD8, 0xB0]) + struct.pack("<i", disp)       # 0x16 fdiv dword [eax+disp]  (/MULT)
    b += bytes([0xD9, 0x5C, 0x24, 0x04])                     # 0x1C fstp dword [esp+4]
    # .tail (0x20):
    rel = THUNK_SETTIMERAFTER - (CAVE_VA + 0x20 + 5)
    b += bytes([0xE9]) + struct.pack("<i", rel)              # 0x20 jmp rel32 thunk (-> jmp [IAT])
    assert len(b) == 0x25, len(b)
    return bytes(b)

def build(mult_override, dst, tag):
    base = open(SRC, "rb").read()
    assert hashlib.md5(base).hexdigest() == BASE_MD5, "base != v42"
    assert len(base) == 0x6EF400, f"EOF v42 inesperado: {len(base):X}"
    # la constante MULT del CAVE_ANGEL debe estar donde dice el LEEME v42
    assert struct.unpack_from("<I", base, 0x6EF268)[0] == 0x3FACCCCD, \
        "MULT x1.35 (0x3FACCCCD) no esta en file 0x6EF268"

    pe = pefile.PE(data=base, fast_load=True)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x35000000
    assert pe.OPTIONAL_HEADER.SizeOfImage >= 0x359BC000 - 0x35000000

    def va2off(va):
        rva = va - 0x35000000
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                return s.PointerToRawData + (rva - s.VirtualAddress)
        raise ValueError(hex(va))

    data = bytearray(base) + b"\x00" * EXTEND

    # 1) header .exp2
    assert struct.unpack_from("<I", data, H_VIRTSIZE_OFF)[0] == OLD_VSZ
    assert struct.unpack_from("<I", data, H_RAWSIZE_OFF)[0] == OLD_RSZ
    struct.pack_into("<I", data, H_VIRTSIZE_OFF, NEW_VSZ)
    struct.pack_into("<I", data, H_RAWSIZE_OFF, NEW_RSZ)

    # 2) CAVE_TIMER en el bloque nuevo
    cave = build_cave_timer()
    assert len(cave) == 37, len(cave)
    assert all(b == 0 for b in data[CAVE_FILE:CAVE_FILE + len(cave)]), "la cola no estaba vacia"
    assert CAVE_FILE + len(cave) <= len(data)
    data[CAVE_FILE:CAVE_FILE + len(cave)] = cave
    print(f"[{tag}] CAVE_TIMER @VA 0x{CAVE_VA:08X} (file 0x{CAVE_FILE:X}) = {len(cave)} bytes")
    print(f"      {cave.hex()}")

    # 3) retarget de los 2 sites SetTimerAfter
    for site_va, desc in SITES:
        off = va2off(site_va)
        cur = bytes(data[off:off + 6])
        assert cur == bytes([0xFF, 0x15]) + struct.pack("<I", IAT_SETTIMERAFTER), \
            f"site 0x{site_va:08X} no es call [{IAT_SETTIMERAFTER:#X}]: {cur.hex()}"
        rel = CAVE_VA - (site_va + 5)
        data[off:off + 6] = bytes([0xE8]) + struct.pack("<i", rel) + b"\x90"
        print(f"[{tag}] site 0x{site_va:08X} ({desc}): call [IAT] -> call 0x{CAVE_VA:08X} + nop")

    # 4) CTRL: MULT del CAVE_ANGEL a 1.0 (anim Y timer retail)
    if mult_override is not None:
        struct.pack_into("<I", data, 0x6EF268,
                         struct.unpack("<I", struct.pack("<f", mult_override))[0])
        print(f"[{tag}] MULT CAVE_ANGEL @0x6EF268 := {mult_override}")

    open(dst, "wb").write(bytes(data))
    md5 = hashlib.md5(bytes(data)).hexdigest()
    print(f"[{tag} OK] {dst}  MD5 {md5}\n")
    return bytes(data)

def audit(data, tag):
    """El diff v42 -> v43 debe ser EXACTAMENTE: 2 sites (6B c/u) + 2 dwords
    header + cola nueva (0x200, con el cave de 32B). NADA mas."""
    base = open(SRC, "rb").read()
    assert len(data) == len(base) + EXTEND
    assert data[:0x290] == base[:0x290]                     # header intacto salvo los 2 dwords
    diffs = [i for i in range(len(base)) if data[i] != base[i]]
    # regiones permitidas
    from v43_common import SITE_FOFFS, HDR1, HDR2, TAIL
    allowed = False
    # regiones permitidas (MULT 0x6EF268 solo cambia en el ctrl)
    regions = [(s, s + 6) for s in SITE_FOFFS] + [(HDR1, HDR1 + 4), (HDR2, HDR2 + 4),
               (TAIL, len(data)), (0x6EF268, 0x6EF26C)]
    bad = []
    for i in diffs:
        if not any(a <= i < b for a, b in regions):
            bad.append(i)
    assert not bad, f"{tag}: diff fuera de region: {[hex(x) for x in bad[:20]]}"
    # regresiones: caves del lobo + CAVE_ANGEL (salvo MULT en ctrl) + pool/stubs v37
    assert data[0x6EF000:0x6EF200] == base[0x6EF000:0x6EF200], f"{tag}: caves del lobo tocados"
    assert data[0x6EF200:0x6EF268] == base[0x6EF200:0x6EF268], f"{tag}: CAVE_ANGEL tocado (pre-MULT)"
    assert data[0x6EF26C:0x6EF400] == base[0x6EF26C:0x6EF400], f"{tag}: CAVE_ANGEL tocado (post-MULT)"
    assert data[0x6DD660:0x6DDFF0] == base[0x6DD660:0x6DDFF0], f"{tag}: pool/stubs .exp2 tocados"
    print(f"[AUDIT {tag}] diff v42 == 2 sites + 2 dwords header + cola nueva; "
          f"lobo/angel/v37 INTACTOS. OK")

if __name__ == "__main__":
    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    # file offsets de los sites (para el audit): .text VA 0x35100000 -> file 0x150000? no:
    # calculamos con pefile una vez
    import pefile
    pe = pefile.PE(data=open(SRC, "rb").read(), fast_load=True)
    def va2off(va):
        rva = va - 0x35000000
        for s in pe.sections:
            if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
                return s.PointerToRawData + (rva - s.VirtualAddress)
        raise ValueError(hex(va))
    site_offs = [va2off(s) for s, _ in SITES]
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "v43_common.py"), "w") as f:
        f.write(f"SITE_FOFFS = {[hex(o) for o in site_offs]}\n"
                f"SITE_FOFFS = {site_offs}\n"
                f"HDR1 = {H_VIRTSIZE_OFF}\nHDR2 = {H_RAWSIZE_OFF}\nTAIL = {CAVE_FILE}\n")
    v43 = build(None, f"{R}/work/s74/entitiesmp_v43.dll", "v43")
    audit(v43, "v43")
    ctrl = build(1.00, f"{R}/work/s74/entitiesmp_v43_ctrl10.dll", "ctrl")
    audit(ctrl, "ctrl10")
    print("[LISTO] v43 (timer sync x1.35) + ctrl (MULT=1.0)")
