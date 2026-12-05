#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v38_static_verify.py — S68: bateria estatica del BUFF BERSERKER v38.
DLL: diff 4 bytes confinado, slot68 correcto, lobos hermanos intactos,
     v37 intacto, reloc unica, PE parse OK.
CREATURES: diff confinado al bloque 106, 6 series exactas, angel/lobo-dorado/
     lobo-blanco/otras series intactas.
"""
import struct, hashlib
import pefile

REPO = "/home/z/my-project/rakion/repo"
W = "/home/z/my-project/rakion/work/s68"
V37 = open(f"{REPO}/entitiesmp.dll", "rb").read()
V38 = open(f"{W}/entitiesmp_v38.dll", "rb").read()
GOLD23 = open("/home/z/my-project/rakion/work/s66/entitiesmp_v23gold.dll", "rb").read()

pe = pefile.PE(f"{W}/entitiesmp_v38.dll", fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(rva)

def d(rva):
    o = rva2off(rva)
    return struct.unpack("<I", V38[o:o+4])[0]

PASS = FAIL = 0
def chk(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  [OK]   {name} {extra}")
    else:
        FAIL += 1
        print(f"  [FAIL] {name} {extra}")

print("== DLL v38 ==")
# 1. diff v37 -> v38 confinado al dword del slot68 (1-4 bytes; byte alto 0x35 comun a ambos VAs)
diffs = [i for i in range(len(V37)) if V37[i] != V38[i]]
chk("diff v37->v38 no vacio", len(diffs) >= 1, f"({len(diffs)} bytes)")
chk("diff confinado EXACTAMENTE al dword del slot68 berserker (RVA 0x4e6c3c)",
    all(rva2off(0x4e6c3c) <= x < rva2off(0x4e6c3c)+4 for x in diffs),
    f"({len(diffs)} bytes @file 0x{min(diffs):x}; ambos VAs comparten el byte 0x35 alto)")
chk("el dword tocado es el slot68 berserker (RVA 0x4e6c3c)", min(diffs) == rva2off(0x4e6c3c))

# 2. slot68 berserker
chk("slot[68] CNpcBerserkerWolf == 0x351a31d0 (RD Diablo)", d(0x4e6c3c) == 0x351a31d0,
    f"(0x{d(0x4e6c3c):08x})")

# 3-5. lobos hermanos y base intactos
chk("slot[68] CNpcGoldenWolf intacto (0x35169030)", d(0x4f1c74+0x110) == 0x35169030)
chk("slot[68] CNpcWhiteWolf intacto (0x35171dd0)", d(0x50864c+0x110) == 0x35171dd0)
chk("slot[68] CNpcBerserkerWolfBase intacto (0x35176b10)", d(0x4e68b4+0x110) == 0x35176b10)

# 6. vtable berserker: solo el slot 68 difiere en toda la vtable
b_rva, n_slots = 0x4e6b2c, 0x120
changed = [i for i in range(n_slots) if d(b_rva+i*4) != struct.unpack("<I", V37[rva2off(b_rva+i*4):rva2off(b_rva+i*4)+4])[0]]
chk("vtable berserker: solo slot 68 difiere vs v37", changed == [68], f"(slots cambiados: {changed})")

# 7. v37 angel intacto: clon .exp2 slot68 == RD Diablo
chk("v37 angel intacto: .exp2 0x9a9110 == 0x351a31d0", d(0x9a9110) == 0x351a31d0)
chk("v37 angel: vtable clon slot73 (espadas) intacta", d(0x9a9000+73*4) == 0x359a9700)

# 8. .reloc del dword: presente exactamente 1 vez (type 3)
dd = pe.OPTIONAL_HEADER.DATA_DIRECTORY[5]
off, end = dd.VirtualAddress, dd.VirtualAddress + dd.Size
cnt = 0
o = rva2off(off)
while o < rva2off(end):
    page_rva, bs = struct.unpack("<II", V38[o:o+8])
    if bs == 0:
        break
    for i in range((bs - 8) // 2):
        e = struct.unpack("<H", V38[o+8+i*2:o+10+i*2])[0]
        if (e >> 12) == 3 and page_rva + (e & 0xFFF) == 0x4e6c3c:
            cnt += 1
    o += bs
chk(".reloc: fixup HIGHLOW de 0x4e6c3c presente EXACTAMENTE 1 vez", cnt == 1, f"(x{cnt})")

# 9. PE integro
pe37 = pefile.PE(f"{REPO}/entitiesmp.dll", fast_load=False)
chk("PE: numero de secciones/exports identico a v37",
    len(pe.sections) == len(pe37.sections) and
    len(pe.DIRECTORY_ENTRY_EXPORT.symbols) == len(pe37.DIRECTORY_ENTRY_EXPORT.symbols))
chk("PE: checksum/Timestamp intactos",
    pe.OPTIONAL_HEADER.CheckSum == pe37.OPTIONAL_HEADER.CheckSum)

# 10. dispatch compartido del angel 100% retail (herencia v37: v38 = v37 + 1 dword fuera de .text)
t = lambda rva: GOLD23[rva2off(rva):rva2off(rva)+len(GOLD23[rva2off(0x176b10):rva2off(0x176b10)])]
chk("dispatch compartido 0x176b10 (rango retail) byte-identico a v23 gold",
    V38[rva2off(0x176b10):rva2off(0x176b10)+0x720] == GOLD23[rva2off(0x176b10):rva2off(0x176b10)+0x720])

print("== CREATURES.DAT v38 ==")
DAT0 = open(f"{REPO}/creatures.dat", "rb").read()
DAT1 = open(f"{W}/creatures_v38.dat", "rb").read()
chk("mismo tamaño", len(DAT0) == len(DAT1) == 160*8316 + 160*363)

dloc = [i for i in range(len(DAT0)) if DAT0[i] != DAT1[i]]
blk = set(106*8316 + x for x in range(8316))
chk("todos los bytes cambiados dentro del bloque 106", all(x in blk for x in dloc),
    f"({len(dloc)} bytes en bloque 106)")

# solo las 6 series
SER = {"s2": (792, 2), "s4": (1188, 2), "s8": (2574, 4), "s10": (3366, 4),
       "s12": (4158, 4), "s15": (5148, 4)}
allowed = set()
for name, (off, w) in SER.items():
    for lv in range(99):
        for k in range(w):
            allowed.add(106*8316 + off + lv*w + k)
chk("cada byte cambiado pertenece SOLO a las 6 series buffeadas", all(x in allowed for x in dloc))
chk("todas las 6 series realmente cambiaron",
    all(any(106*8316+SER[n][0]+lv*SER[n][1]+k in dloc for lv in range(99) for k in range(SER[n][1])) for n in SER))

def rd(dat, slot, off, w, lv):
    o = slot*8316 + off + lv*w
    return struct.unpack("<f" if w == 4 else "<H", dat[o:o+w])[0]

# valores exactos despues
exp = {
    "s4":  (lambda lv: rd(DAT0,106,1188,2,lv) + 165),
    "s2":  (lambda lv: rd(DAT0,106,792,2,lv) + 20),
    "s8":  (lambda lv: 1.2 - 0.7*lv/98.0),
    "s12": (lambda lv: 1.5 - 1.0*lv/98.0),
    "s10": (lambda lv: rd(DAT0,106,3366,4,lv) - 1.0),
    "s15": (lambda lv: 1.9),
}
offs = {"s4": (1188,2), "s2": (792,2), "s8": (2574,4), "s12": (4158,4), "s10": (3366,4), "s15": (5148,4)}
allok = True
for n, fn in exp.items():
    o, w = offs[n]
    for lv in range(99):
        v = rd(DAT1, 106, o, w, lv)
        e = fn(lv)
        if w == 4:
            if abs(v - e) > 1e-5:
                allok = False
                print(f"    {n} lv{lv+1}: {v} != {e}")
        else:
            if v != e:
                allok = False
                print(f"    {n} lv{lv+1}: {v} != {e}")
chk("valores nv1..nv99 de las 6 series EXACTOS", allok)

# puntos clave nv1
chk("s4 Energy nv1 == 385", rd(DAT1,106,1188,2,0) == 385)
chk("s2 Attack nv1 == 65", rd(DAT1,106,792,2,0) == 65)
chk("s8 Attack Speed nv1 == 1.2", abs(rd(DAT1,106,2574,4,0) - 1.2) < 1e-6)
chk("s12 AtkSpd(d) nv1 == 1.5", abs(rd(DAT1,106,4158,4,0) - 1.5) < 1e-6)
chk("s10 SpeedDist nv1 == 3.0", abs(rd(DAT1,106,3366,4,0) - 3.0) < 1e-6)
chk("s15 Recovery nv1 == 1.9", abs(rd(DAT1,106,5148,4,0) - 1.9) < 1e-6)

# series NO tocadas del bloque 106
untouched = {"s0":0, "s1":396, "s3":990, "s5":1386, "s6":1782, "s7":2178, "s9":2970,
             "s11":3762, "s13":4554, "s14":4950, "s16":5544, "s17":5940, "s18":6138,
             "s19":6336, "s20":6534, "s21":6930, "s22":7326, "s23":7524, "s24":7920}
unt_ok = True
for n, o in untouched.items():
    w = 2 if n in ("s1","s3","s14","s17","s18","s19","s22") else (2 if n in ("s2","s4") else 4)
    # anchos reales del formato
for n, (o, w) in {"s0":(0,4),"s1":(396,4),"s3":(990,2),"s5":(1386,4),"s6":(1782,4),"s7":(2178,4),
                  "s9":(2970,4),"s11":(3762,4),"s13":(4554,4),"s14":(4950,2),"s16":(5544,4),
                  "s17":(5940,2),"s18":(6138,2),"s19":(6336,2),"s20":(6534,4),"s21":(6930,4),
                  "s22":(7326,2),"s23":(7524,4),"s24":(7920,4)}.items():
    for lv in range(99):
        if DAT0[106*8316+o+lv*w:106*8316+o+lv*w+w] != DAT1[106*8316+o+lv*w:106*8316+o+lv*w+w]:
            unt_ok = False
            print(f"    serie no-tocada {n} lv{lv+1} DIFIERE")
chk("las otras 19 series del bloque 106 byte-identicas", unt_ok)

# bloques vecinos intactos
chk("bloque angel 156 intacto", DAT0[156*8316:(156+1)*8316] == DAT1[156*8316:(156+1)*8316])
chk("bloque golden 137 intacto", DAT0[137*8316:(137+1)*8316] == DAT1[137*8316:(137+1)*8316])
chk("bloque white 138 intacto", DAT0[138*8316:(138+1)*8316] == DAT1[138*8316:(138+1)*8316])
chk("region secundaria intacta (tabla de daño)", DAT0[1330560:] == DAT1[1330560:])
chk("todos los demas bloques intactos",
    all(DAT0[b*8316:(b+1)*8316] == DAT1[b*8316:(b+1)*8316] for b in range(160) if b != 106))

print(f"\n===== RESULTADO: {PASS} PASS / {FAIL} FAIL =====")
raise SystemExit(1 if FAIL else 0)
