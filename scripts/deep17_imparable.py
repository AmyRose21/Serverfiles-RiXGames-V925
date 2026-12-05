#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deep17_imparable.py — v34 RE fase 4f: IDENTIDAD del boss AngelKnight1Exp.
1) Export AngelKnight1Exp_DLLClass -> RVA del puntero al registro.
2) Registro: [vtable*, components*, count, base class*...] — localizar vtable.
3) El nombre de clase que IsOfClass ve: entity+0x78 -> CEntityClass; su +0x20
   -> algo con el nombre a +0x20. Verificar contra la string 'AngelKnight1Exp'.
4) Vtable del boss: slots alrededor de 68 (ReceiveDamage) — confirmar que el
   clon comparte slot[68]=0x35176b10 con las demás clases AngelKnight.
5) Designar el gate v34 por PUNTERO de vtable (robusto, sin strings).
"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/rix-server/entitiesmp.dll"
data = open(DLL, "rb").read()
pe = pefile.PE(DLL, data=data)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = []
for s in pe.sections:
    secs.append((s.Name.decode(errors='replace').rstrip('\0'),
                 s.VirtualAddress, s.Misc_VirtualSize,
                 s.PointerToRawData, s.SizeOfRawData))

def rva2off(rva):
    for n, r0, vs, raw, rs in secs:
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    return None
def cstr(rva, maxlen=64):
    o = rva2off(rva)
    if o is None: return None
    end = data.find(b"\0", o, o+maxlen)
    return None if end < 0 else data[o:end].decode('latin-1','replace')

md = Cs(CS_ARCH_X86, CS_MODE_32)

d = pe.DIRECTORY_ENTRY_EXPORT
n_names = d.struct.NumberOfNames
names_rva = d.struct.AddressOfNames
funcs_rva = d.struct.AddressOfFunctions
ords_rva = d.struct.AddressOfNameOrdinals
o = rva2off(funcs_rva); no = rva2off(names_rva); oo = rva2off(ords_rva)

def export_rva(want):
    for i in range(n_names):
        name_ptr = struct.unpack("<I", data[no+4*i:no+4*i+4])[0]
        off = rva2off(name_ptr)
        end = data.find(b"\0", off, off+128)
        nm = data[off:end].decode('latin-1','replace')
        if nm == want:
            ordinal = struct.unpack("<H", data[oo+2*i:oo+2*i+2])[0]
            return struct.unpack("<I", data[o+4*ordinal:o+4*ordinal+4])[0]
    return None

# ---- 1) export AngelKnight1Exp_DLLClass ----
exp_rva = export_rva("AngelKnight1Exp_DLLClass")
print(f"export AngelKnight1Exp_DLLClass -> RVA {exp_rva:#x}")
# el contenido del export es la dirección del registro (variable exportada)
ro = rva2off(exp_rva)
reg_va = struct.unpack("<I", data[ro:ro+4])[0]
reg_rva = reg_va - BASE
print(f"registro ECC del boss: VA {reg_va:#x} RVA {reg_rva:#x}")

# ---- 2) dump del registro ----
print("\n===== REGISTRO ECC AngelKnight1Exp =====")
rr = rva2off(reg_rva)
for i in range(10):
    v = struct.unpack("<I", data[rr+4*i:rr+4*i+4])[0]
    s = cstr(v - BASE) if (BASE <= v < BASE + 0x1000000) else None
    print(f"  +{4*i:#04x}: {v:#010x} ({s!r})")

# vtable del registro = +0x00 (según skill clonar: {+0x00 vtable})
vt_va = struct.unpack("<I", data[rr:rr+4])[0]
vt_rva = vt_va - BASE
print(f"\n===== VTABLE del boss @ RVA {vt_rva:#x} (slots 60-80) =====")
vo = rva2off(vt_rva)
for slot in range(60, 82):
    val = struct.unpack("<I", data[vo+slot*4:vo+slot*4+4])[0]
    mark = "  <<< ReceiveDamage override (0x35176b10)" if val == 0x35176b10 else ""
    print(f"  slot[{slot:3d}] = {val:#010x}{mark}")

# ---- 3) comparar con vtables de AngelKnight1 / AngelKnight2 / MusketeerKing ----
print("\n===== vtables de referencia (export _DLLClass de cada clase) =====")
for cls in ("AngelKnight1_DLLClass", "AngelKnight2_DLLClass", "AngelKnightBase_DLLClass"):
    e = export_rva(cls)
    if e is None:
        print(f"  {cls}: no encontrado"); continue
    eo = rva2off(e)
    va = struct.unpack("<I", data[eo:eo+4])[0]
    crva = va - BASE
    co = rva2off(crva)
    vt = struct.unpack("<I", data[co:co+4])[0]
    voo = rva2off(vt - BASE)
    s68 = struct.unpack("<I", data[voo+68*4:voo+68*4+4])[0]
    print(f"  {cls}: registro RVA {crva:#x}, vtable VA {vt:#x}, slot[68] = {s68:#010x}")

# ---- 4) ¿la string 'AngelKnight1Exp' existe en .rdata/.data/.exp2? ----
print("\n===== STRING 'AngelKnight1Exp' =====")
probe = b"AngelKnight1Exp"
start = 0
while True:
    i = data.find(probe, start)
    if i < 0: break
    start = i + 1
    for n, r0, vs, raw, rs in secs:
        if raw <= i < raw + rs and n in ('.rdata', '.data', '.exp2'):
            s = data[i:i+48].split(b'\0')[0].decode('latin-1','replace')
            print(f"  RVA {r0 + (i - raw):#x}: {s!r}")
            break
print("\n[deep17] fin")
