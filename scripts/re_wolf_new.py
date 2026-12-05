#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_wolf_new.py — S68 paso 4: entender el New del BerserkerWolf (ficha +0x30 =
0x3517c560) y su ReceiveDamage stub (0x3517cd20, 49 instrs). Comparar con el
New del Diablo (0x3519B770) cuyo patron 'mov [esi], imm' es conocido.
"""
import pefile, struct
from capstone import *

DLL = "/home/z/my-project/rakion/repo/entitiesmp.dll"
pe = pefile.PE(DLL, fast_load=False)
ib = pe.OPTIONAL_HEADER.ImageBase
data = open(DLL, "rb").read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)

def dump(va, n_bytes, label, out=None):
    off = rva2off(va - ib)
    lines = [f"===== {label} @ VA 0x{va:08x} (RVA 0x{va-ib:06x}) ====="]
    for ins in md.disasm(data[off:off+n_bytes], va):
        lines.append(f"  0x{ins.address:08x}  {ins.bytes.hex():20s} {ins.mnemonic} {ins.op_str}")
    txt = "\n".join(lines)
    print(txt)
    if out:
        open(out, "a").write(txt + "\n\n")
    return txt

OUT = "/home/z/my-project/rakion/work/s68/berserker_new_rd.txt"
open(OUT, "w").write("")

# 1) New del BerserkerWolf (ficha +0x30)
dump(0x3517c560, 0x120, "ficha+0x30 = ¿New CNpcBerserkerWolf? (0x3517c560)", OUT)
# 2) New del Diablo (patron conocido: mov [esi], imm vtable)
dump(0x3519B770, 0x100, "New CNpcDiablo (0x3519b770, patron conocido)", OUT)
# 3) RD berserker COMPLETO
dump(0x3517cd20, 0xd0, "CNpcBerserkerWolf::ReceiveDamage COMPLETO (0x3517cd20)", OUT)
# 4) thunks vecinos de la ficha (0x3517c280..0x3517c2e0)
dump(0x3517c280, 0x70, "ficha+0x34.. thunks (0x3517c280..)", OUT)
# 5) los 2 thunks de la vtable: vt[156..160] apuntan a 0x353fd2de..  (ver que son)
dump(0x353fd2de, 0x20, "thunk 0x353fd2de (vt[156..] del berserker)", OUT)

print(f"\n[volcado completo en {OUT}]")

# 6) buscar el C7 0X imm en .text: cualquier 'mov r/m32, imm32' que apunte a la
#    pagina de la vtable (0x354e6900..0x354e6fff) — el imm podria ser el de OTRA vtable
print("\n=== todos los imm 0xC7 0X en .text que apuntan a 0x354e69xx-0x354e6exx ===")
for i in range(len(data) - 8):
    if data[i] == 0xc7 and 0 <= (data[i+1] & 0x38) >> 3 <= 7 and data[i+1] & 0xC0 == 0:  # c7 /0 con mod=00 (reg=mem)
        # modrm mod=00, r/m != 100/101
        rm = data[i+1] & 7
        if rm in (4, 5):
            continue
        imm = struct.unpack("<I", data[i+2:i+6])[0]
        if 0x354e6900 <= imm <= 0x354e6f00:
            # localizar RVA
            for s in pe.sections:
                if s.PointerToRawData <= i < s.PointerToRawData + s.SizeOfRawData:
                    rva = s.VirtualAddress + (i - s.PointerToRawData)
                    print(f"  file 0x{i:06x} RVA 0x{rva:06x}: mov [reg], 0x{imm:08x} (modrm 0x{data[i+1]:02x})")
