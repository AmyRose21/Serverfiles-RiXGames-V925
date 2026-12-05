#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v40_build.py — S71: BERSERKER ANIMACION DE ATAQUE x1.5 (solo ataque).

Que hace (entitiesmp.dll v38 cd9fe450 -> v40):
  El lobo berserker tiene 4 sitios que reproducen las animaciones de ataque
  (Attack_01 / Attack_02), via 2 funciones compartidas de CNpcBase:
    ?ChangeAnimation@CNpcBase(J animID, K flags)   = 0x3516ac00  (variante A)
      - 0x3517d62c  Attack_01 (entrada de estado, evento 0x052c000b)
      - 0x3517dfdc  Attack_02 (entrada de estado, evento 0x052c0008)
    ?ChangeAnimation@CNpcBase(CTString, K, M)      = 0x35172190  (variante D)
      - 0x3517fdd7  Attack_01 (inicio de golpe: anim+sonido+timers, fn 0x3517fd80)
      - 0x3517fef5  Attack_02 (fn 0x3517fec0)
  Ambas leen el speed de [npc+0x814] (propiedad hopping xHoppingMemory@Xenesis;
  base 1.0 = normal; DIVISOR de duracion: 1.5 = 50% mas rapido; el slow lo baja).

  El parche: clona A y D en el relleno de .exp2 (hueco 0x512B de padding de
  alineacion en VA 0x359a9aee-0x359aa000) con UNA unica diferencia: el speed
  se multiplica x1.5 (constante 0x3FC00000). Los 4 call sites se redirigen al
  clone (5 bytes cada uno, mismo E8 rel32). El campo [0x814] NO se escribe
  nunca: el slow sigue funcionando y se combina (0.5 x 1.5 = 0.75).
  Los clones son 100% posicion-independientes (ASLR-safe, 0 relocs nuevas):
  constantes via push imm32 + fld [esp]; imports via thunks jmp [IAT] de .text
  (copy-ctor CTString 0x353fd5cc, dtor 0x354bd8b5); llamadas internas rel32.
  El frame SEH del clone D se omite (la cadena FS:[0] no se toca: seguro bajo
  excepciones; los fns contenedores de los sites tienen su propio handler).

  Que NO cambia: idle/walk/run/rise/die/struck/recall del lobo (1.0 retail),
  TODAS las otras criaturas (golden/white retail), el boss angel, jugadores,
  [0x814] como campo, creatures.dat (sigue v39), cadencia s8/s12/s15 (v39).
  Valor: 1.5 = tope del rango seguro S70 (1.3..1.5) — "ni a millon".
"""
import struct, hashlib, os
import pefile

REPO = "/home/z/my-project/rakion/repo"
OUT = "/home/z/my-project/rakion/work/s71"
os.makedirs(OUT, exist_ok=True)

SRC = f"{REPO}/entitiesmp.dll"
DST = f"{OUT}/entitiesmp_v40.dll"

BASE_V38_MD5 = "cd9fe450b68b78bade3293cc4e6c6844"
SPEED_MULT = 1.5                       # 0x3FC00000
IMM_15 = struct.pack("<I", 0x3FC00000)
IMM_005 = struct.pack("<I", 0x3D4CCCCD)  # 0.05f (raw REAL en 0x354c145c)

# ---------------- mini ensamblador (2 pasadas, etiquetas) ----------------
class Asm:
    """items: bytes | ('label', name) | ('rel32', label, opcode_hex) | ('rel8', label, opcode_hex)
    targets: dict con VA absolutas de etiquetas EXTERNAS (calls rel32)."""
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
        # pasada 1: direcciones de labels locales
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
        # pasada 2: emitir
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

# ---------------- CAVE A: clon de variante A (0x3516ac00) con speed x1.5 ----------------
def build_cave_a():
    a = Asm()
    a.raw("55 8B EC 56 8B F1")                     # push ebp; mov ebp,esp; push esi; mov esi,ecx
    a.raw("8D 8E 20 39 00 00")                     # lea ecx,[esi+0x3920]
    a.call_rel32("getter")                          # call 0x35029af0
    a.raw("85 C0")                                  # test eax,eax
    a.jcc("75", "retA")                             # jne retA
    a.raw("8D 8E 48 39 00 00")                     # lea ecx,[esi+0x3948]
    a.call_rel32("getter")                          # call 0x35029af0
    a.raw("85 C0")                                  # test eax,eax
    a.jcc("75", "retA")                             # jne retA
    a.raw("8B 45 08")                               # mov eax,[ebp+8] (animID)
    a.raw("83 F8 FF")                               # cmp eax,-1
    a.jcc("74", "retA")                             # je retA
    a.raw("8B 16")                                  # mov edx,[esi] (vtable)
    a.raw("68"); a.items.append(IMM_005)            # push 0.05f (0x3D4CCCCD)
    a.raw("D9 04 24")                               # fld dword [esp]
    a.raw("83 C4 04")                               # add esp,4
    a.raw("8B 52 2C")                               # mov edx,[edx+0x2c] (slot 11)
    a.raw("6A 29")                                  # push 0x29 (41)
    a.raw("83 EC 08")                               # sub esp,8
    a.raw("83 BE DC 07 00 00 02")                  # cmp dword [esi+0x7dc],2
    a.raw("D9 5C 24 04")                            # fstp dword [esp+4] (arg7=0.05)
    a.jcc("75", "spd814")                           # jne spd814
    a.raw("D9 E8")                                  # fld1
    a.raw("D9 14 24")                               # fst dword [esp] (arg6=1.0, retiene st0)
    a.jcc("EB", "pushargs")                         # jmp pushargs (salta el fld1)
    a.label("spd814")
    a.raw("D9 86 14 08 00 00")                     # fld dword [esi+0x814]
    a.raw("68"); a.items.append(IMM_15)             # push 1.5f
    a.raw("D8 0C 24")                               # fmul dword [esp]     <<< x1.5
    a.raw("83 C4 04")                               # add esp,4
    a.raw("D9 1C 24")                               # fstp dword [esp] (arg6=speed*1.5, pop)
    a.raw("D9 E8")                                  # fld1
    a.label("pushargs")
    a.raw("6A FF")                                  # push -1
    a.raw("6A 01")                                  # push 1
    a.raw("51")                                     # push ecx (slot arg3)
    a.raw("8B 4D 0C")                               # mov ecx,[ebp+0xc] (flags)
    a.raw("D9 1C 24")                               # fstp dword [esp] (arg3=1.0, pop)
    a.raw("51")                                     # push ecx (flags)
    a.raw("50")                                     # push eax (animID)
    a.raw("8B CE")                                  # mov ecx,esi
    a.raw("FF D2")                                  # call edx (AddAnimation vtable)
    a.label("retA")
    a.raw("5E 5D C2 08 00")                        # pop esi; pop ebp; ret 8
    return a

# ---------------- CAVE D: clon de variante D (0x35172190) con speed x1.5 ----------------
def build_cave_d():
    d = Asm()
    d.raw("55 8B EC 56 8B F1")                     # push ebp; mov ebp,esp; push esi; mov esi,ecx
    d.raw("D9 86 14 08 00 00")                     # fld dword [esi+0x814]
    d.raw("68"); d.items.append(IMM_15)             # push 1.5f
    d.raw("D8 0C 24")                               # fmul dword [esp]     <<< x1.5
    d.raw("83 C4 04")                               # add esp,4
    d.raw("8B 45 0C")                               # mov eax,[ebp+0xc] (K)
    d.raw("83 EC 0C")                               # sub esp,0xc
    d.raw("D9 5C 24 08")                            # fstp dword [esp+8] (C.arg5=speed*1.5)
    d.raw("8D 55 08")                               # lea edx,[ebp+8] (&arg1)
    d.raw("D9 45 10")                               # fld dword [ebp+0x10] (M)
    d.raw("D9 5C 24 04")                            # fstp dword [esp+4] (C.arg4=M)
    d.raw("D9 E8")                                  # fld1
    d.raw("D9 1C 24")                               # fstp dword [esp] (C.arg3=1.0)
    d.raw("50")                                     # push eax (K)
    d.raw("51")                                     # push ecx (slot C.arg1)
    d.raw("8B CC")                                  # mov ecx,esp
    d.raw("52")                                     # push edx (&arg1)
    d.call_rel32("ctor_thunk")                       # call thunk copy-ctor CTString
    d.raw("8B CE")                                  # mov ecx,esi
    d.call_rel32("fnC")                              # call 0x3516ab20 (variante C)
    d.raw("8D 4D 08")                               # lea ecx,[ebp+8]
    d.call_rel32("dtor_thunk")                       # call thunk dtor CTString
    d.raw("5E 8B E5 5D C2 0C 00")                  # pop esi; mov esp,ebp; pop ebp; ret 0xc
    return d

# ---------------- ubicaciones ----------------
CAVE_A_VA = 0x359A9B00      # dentro del hueco 0x359a9aee..0x359aa000 (padding .exp2)
GETTER   = 0x35029AF0       # sub_29af0 (getter hopping de los guards)
FN_C     = 0x3516AB20       # variante C
CTOR_TH  = 0x353FD5CC       # thunk jmp [0x354be308] ??0CTString@@QAE@ABV0@@Z
DTOR_TH  = 0x354BD8B5       # thunk jmp [0x354be248] ??1CTString@@QAE@XZ

SITES = [
    (0x3517D62C, 0x3516AC00, "A", "Attack_01 entrada estado (evento 0x052c000b)"),
    (0x3517DFDC, 0x3516AC00, "A", "Attack_02 entrada estado (evento 0x052c0008)"),
    (0x3517FDD7, 0x35172190, "D", "Attack_01 inicio golpe (fn 0x3517fd80: anim+sonido)"),
    (0x3517FEF5, 0x35172190, "D", "Attack_02 inicio golpe (fn 0x3517fec0)"),
]

pe = pefile.PE(SRC, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = bytearray(open(SRC, "rb").read())
assert hashlib.md5(data).hexdigest() == BASE_V38_MD5, "base DLL != v38"
print(f"[+] base = entitiesmp.dll v38 (MD5 {BASE_V38_MD5}) OK")

def va2off(va):
    rva = va - base
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

# verificar el hueco es cero (padding real)
hole_off = va2off(0x359A9B00)
assert all(b == 0 for b in data[hole_off:hole_off + 0x300]), "el hueco .exp2 no esta vacio!"
print(f"[+] hueco .exp2 VA 0x359A9B00 (raw 0x{hole_off:x}) verificado: 0x300 bytes de ceros")

# ensamblar
a = build_cave_a()
d = build_cave_d()
bytes_a, _ = a.assemble(CAVE_A_VA, {"getter": GETTER})
CAVE_D_VA = (CAVE_A_VA + len(bytes_a) + 0xF) & ~0xF
bytes_d, _ = d.assemble(CAVE_D_VA, {"ctor_thunk": CTOR_TH, "fnC": FN_C, "dtor_thunk": DTOR_TH})
assert CAVE_D_VA + len(bytes_d) <= 0x359AA000, "CAVE D se sale del hueco"
print(f"[+] CAVE_A @0x{CAVE_A_VA:08x} = {len(bytes_a)} bytes; CAVE_D @0x{CAVE_D_VA:08x} = {len(bytes_d)} bytes")
print(f"    tope del hueco 0x359AA000, margen {0x359AA000 - (CAVE_D_VA+len(bytes_d))} bytes")

# escribir caves
data[hole_off:hole_off+len(bytes_a)] = bytes_a
off_d = va2off(CAVE_D_VA)
assert all(b == 0 for b in data[off_d:off_d+len(bytes_d)]), "CAVE_D pisa contenido no vacio"
data[off_d:off_d+len(bytes_d)] = bytes_d

# parchear los 4 sitios
for site_va, orig, variant, desc in SITES:
    off = va2off(site_va)
    cur = bytes(data[off:off+5])
    assert cur[0] == 0xE8, f"site 0x{site_va:08x} no empieza con E8: {cur.hex()}"
    tgt = site_va + 5 + struct.unpack("<i", cur[1:5])[0]
    assert tgt == orig, f"site 0x{site_va:08x} apunta a 0x{tgt:08x}, esperaba 0x{orig:08x}"
    new_tgt = CAVE_A_VA if variant == "A" else CAVE_D_VA
    rel = struct.pack("<i", new_tgt - (site_va + 5))
    data[off:off+5] = b"\xE8" + rel
    print(f"[+] site 0x{site_va:08x} ({variant}, {desc}): 0x{orig:08x} -> CAVE_{variant} 0x{new_tgt:08x}")

open(DST, "wb").write(data)
md5 = hashlib.md5(data).hexdigest()
print(f"\n[OK] {DST}")
print(f"     MD5 {md5}")
print(f"     creatures.dat SIN CAMBIOS (sigue v39)")
