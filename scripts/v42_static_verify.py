#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v42_static_verify.py — S73: bateria estatica COMPLETA de v42 (angel x1.35) +
ctrl (x1.0) contra v41 (in-game verified). 15 checks por build.
"""
import struct, hashlib
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/rakion"
V41 = open(f"{R}/work/s72/entitiesmp_v41.dll", "rb").read()
V42 = open(f"{R}/work/s73/entitiesmp_v42.dll", "rb").read()
CTRL = open(f"{R}/work/s73/entitiesmp_v42_ctrl10.dll", "rb").read()
IMG = 0x35000000
md = Cs(CS_ARCH_X86, CS_MODE_32)

CAVE_VA = 0x359BB600
CAVE_FILE = 0x6EF200
SITES = [0x351585A7, 0x351586F4]
WOLF_A_FILE = 0x6EF000          # cave lobo A (v41)
GETTER = 0x35029AF0

f2i = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]

def va2off(data, va):
    pe = pefile.PE(data=data, fast_load=True)
    rva = va - IMG
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(hex(va))

def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    return 1 if ok else 0

def battery(data, tag, mult):
    print(f"\n=== STATIC {tag} (MD5 {hashlib.md5(data).hexdigest()}) ===")
    stats = [0, 0]   # [pass, total]
    pe = pefile.PE(data=data, fast_load=True)
    exp2 = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".exp2"][0]
    reloc = [s for s in pe.sections if s.Name.rstrip(b"\0") == b".reloc"][0]

    def check(name, ok, detail=""):
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
        stats[0] += 1 if ok else 0
        stats[1] += 1

    # 1. tamanos
    check("1. .exp2 VirtSize/RawSize 0x12800",
               exp2.Misc_VirtualSize == 0x12800 and exp2.SizeOfRawData == 0x12800,
               f"V={hex(exp2.Misc_VirtualSize)} R={hex(exp2.SizeOfRawData)}")
    check("2. archivo 0x6EF400 y raw == EOF",
               len(data) == 0x6EF400 and exp2.PointerToRawData + exp2.SizeOfRawData == len(data))
    check("3. SizeOfImage cubre el cave (0x359BB68D < end)",
               IMG + pe.OPTIONAL_HEADER.SizeOfImage >= CAVE_VA + 0x90,
               hex(IMG + pe.OPTIONAL_HEADER.SizeOfImage))

    # 4. cave decodifica lineal hasta ret 8 (C2 08 00 en +0x8A), sin int3 antes
    cave = data[CAVE_FILE:CAVE_FILE + 0x90]
    insns = list(md.disasm(cave, CAVE_VA))
    ret_idx = [i for i, x in enumerate(insns) if x.mnemonic == "ret"]
    ok4 = (len(ret_idx) == 1 and insns[ret_idx[0]].op_str == "8"
           and insns[ret_idx[0]].address - CAVE_VA == 0x8A
           and cave[0x8D:0x90] == b"\x00" * 3
           and all(x.mnemonic != "int3" for x in insns[:ret_idx[0]]))
    check("4. cave lineal: ret 8 unico en +0x8A (141 bytes), sin int3", ok4,
               f"rets={[(i, hex(x.address-CAVE_VA), x.op_str) for i, x in enumerate(insns) if x.mnemonic=='ret']}")

    # 6. gate: cmp [esi+0x38ac], 0x9C + jne que salta exactamente push+fmul+add (10B)
    gate = bytes.fromhex("81beac3800009c000000")
    gi = cave.find(gate)
    check("6. gate cmp [esi+0x38ac],0x9C presente", gi >= 0, f"@cave+0x{gi:X}")
    if gi >= 0:
        # tras el cmp (10B) viene el jne (2B) que debe saltar push(5)+fmul(3)+add(3)=11 bytes
        jne_at = gi + 10
        d = list(md.disasm(cave[jne_at:jne_at + 16], CAVE_VA + jne_at))
        tgt = int(d[0].op_str, 16)
        skip_from = CAVE_VA + jne_at + 2
        check("6b. jne salta push(MULT)+fmul+add (11 bytes)",
                   d[0].mnemonic == "jne" and tgt == skip_from + 11,
                   f"jne -> 0x{tgt:X} (esperado 0x{skip_from+11:X})")
        # lo saltado: push imm32 (MULT), fmul [esp] (D8 0C 24 = 3 bytes), add esp,4
        sk = list(md.disasm(cave[jne_at + 2:jne_at + 13], skip_from))
        check("6c. bloque saltado = push MULT; fmul [esp]; add esp,4",
                   sk[0].bytes == bytes.fromhex("68") + struct.pack("<I", f2i(mult))
                   and sk[1].bytes.hex() == "d80c24" and sk[2].bytes.hex() == "83c404"
                   and len(sk) == 3,
                   f"{[x.mnemonic + ' ' + x.op_str for x in sk]}")

    # 7. constante MULT correcta en el cave
    check("7. MULT=%s (0x%08X) en cave @file 0x6EF268" % (mult, f2i(mult)),
               struct.unpack_from("<I", data, CAVE_FILE + 0x68)[0] == f2i(mult))

    # 8. estructura == CAVE_A lobo v41 instruccion a instruccion:
    #    mismas instrucciones; los saltos pueden diferir SOLO en +0x0C
    #    (el gate inserta 12 bytes antes del retA/pushargs, ambos > +0x55)
    wolf_cave = V41[WOLF_A_FILE:WOLF_A_FILE + 0x90]
    wi = list(md.disasm(wolf_cave, 0x359BB400))
    wolf_map = {x.address - 0x359BB400: x for x in wi}
    ok8, details = True, []
    for x in insns:
        off = x.address - CAVE_VA
        if off >= 0x55:   # a partir del fld [0x814] (spd814) el resto es el gate
            break
        w = wolf_map.get(off)
        if w is None:
            ok8 = False; details.append(f"sin equivalente lobo en +0x{off:X}"); break
        if x.mnemonic.startswith("j"):
            tw, ta = int(w.op_str, 16) - 0x359BB400, int(x.op_str, 16) - CAVE_VA
            if not (ta == tw or (ta == tw + 0x0C and tw >= 0x55)):
                ok8 = False; details.append(f"salto +0x{off:X}: lobo 0x{tw:X} vs angel 0x{ta:X}")
        elif x.mnemonic == "call" and x.op_str.startswith("0x"):
            if int(x.op_str, 16) != int(w.op_str, 16):
                ok8 = False; details.append(f"call +0x{off:X}: lobo {w.op_str} vs angel {x.op_str}")
        else:
            if x.bytes != w.bytes:
                ok8 = False; details.append(f"bytes difieren en +0x{off:X}")
    check("8. estructura == CAVE_A lobo (instrucciones identicas; saltos +0xC max)", ok8, "; ".join(details))

    # 9. sin absolutos de imagen dentro del cave (ningun dword del cave = VA de la imagen)
    abs_hits = []
    for i in range(len(cave) - 3):
        v = struct.unpack_from("<I", cave, i)[0]
        if 0x35000000 <= v < 0x35A00000:
            abs_hits.append((i, hex(v)))
    check("9. cero direcciones absolutas de imagen en el cave", not abs_hits, str(abs_hits))

    # 10. reloc intacto byte a byte vs v41
    roff_v42 = [s for s in pefile.PE(data=data, fast_load=True).sections
                if s.Name.rstrip(b"\0") == b".reloc"][0]
    check("10. .reloc byte-identico a v41",
               data[roff_v42.PointerToRawData:roff_v42.PointerToRawData + roff_v42.SizeOfRawData]
               == V41[roff_v42.PointerToRawData:roff_v42.PointerToRawData + roff_v42.SizeOfRawData])

    # 11. relocs: ninguna entry apunta al rango nuevo (parse completo)
    rdata = data[roff_v42.PointerToRawData:roff_v42.PointerToRawData + roff_v42.SizeOfRawData]
    lo_rva, hi_rva = CAVE_VA - IMG, CAVE_VA - IMG + 0x200
    bad = 0
    pos = 0
    while pos + 8 <= len(rdata):
        page, sz = struct.unpack_from("<II", rdata, pos)
        if sz == 0:
            break
        if page == 0:
            break
        for k in range(8, sz, 2):
            e = struct.unpack_from("<H", rdata, pos + k)[0]
            if e and page + (e & 0xFFF) >= lo_rva and page + (e & 0xFFF) < hi_rva:
                bad += 1
        pos += sz
    check("11. cero relocs apuntando al bloque nuevo [0x9BB600,0x9BB800)", bad == 0, f"bad={bad}")

    # 12. caves lobo byte-identicos + sitios lobo siguen al cave lobo
    check("12. caves lobo (0x6EF000..0x6EF200) byte-identicos a v41",
               data[WOLF_A_FILE:WOLF_A_FILE + 0x200] == V41[WOLF_A_FILE:WOLF_A_FILE + 0x200])
    wolf_sites = {0x3517D62C: 0x359BB400, 0x3517DFDC: 0x359BB400,
                  0x3517FDD7: 0x359BB490, 0x3517FEF5: 0x359BB490}
    okw = True
    for sv, cv in wolf_sites.items():
        off = va2off(data, sv)
        b = data[off:off + 5]
        t = sv + 5 + struct.unpack("<i", b[1:5])[0]
        if b[0] != 0xE8 or t != cv:
            okw = False
    check("13. los 4 sites del lobo siguen apuntando a sus caves v41", okw)

    # 14. los 2 sites del angel apuntan al cave nuevo; todo lo demas de sus fns intacto
    for sv, cv in [(0x351585A7, CAVE_VA), (0x351586F4, CAVE_VA)]:
        off = va2off(data, sv)
        b = data[off:off + 5]
        t = sv + 5 + struct.unpack("<i", b[1:5])[0]
        check(f"14. site angel 0x{sv:08X} -> cave 0x{cv:08X}", b[0] == 0xE8 and t == cv,
                   f"-> 0x{t:08X}")

    # 15. fn de estado completa intacta excepto los 5 bytes del call (comparar zonas)
    for fn_lo, fn_hi, site in [(0x35158540, 0x35158670, 0x351585A7),
                               (0x35158670, 0x351587F0, 0x351586F4)]:
        o1, o2 = va2off(V41, fn_lo), va2off(data, fn_lo)
        ln = fn_hi - fn_lo
        a, b = V41[o1:o1 + ln], data[o2:o2 + ln]
        diffs = [i for i in range(ln) if a[i] != b[i]]
        so = va2off(V41, site) - o1
        ok = all(so <= i < so + 5 for i in diffs)
        check(f"15. fn 0x{fn_lo:08X}: diff == solo el call ({len(diffs)} bytes)", ok,
                   f"diffs={[hex(i) for i in diffs]}")

    # 16. sitios NO-ataque del angel intactos (idle/walk/run/rise/replay/wrapper)
    others = [0x35156EC1, 0x35157358, 0x3515766B, 0x351594A1, 0x351598C8,
              0x35159BDB, 0x3515B346, 0x3515C04A,     # archangel (tabla B) retail
              0x35156EFC, 0x35156F2C, 0x35156F5C, 0x35156F9C, 0x35156FCC,  # Walk/Idle wrappers
              0x351594DC, 0x3515950C, 0x3515953C, 0x3515957C, 0x351595AC]  # Run/Idle wrappers
    oko = True
    for sv in others:
        o1, o2 = va2off(V41, sv), va2off(data, sv)
        if V41[o1:o1 + 5] != data[o2:o2 + 5]:
            oko = False
    check("16. sitios anim NO-ataque del angel (idle/walk/run/rise/replay/archangel) intactos", oko)

    # 17. tabla A en .data intacta (los estados siguen registrados)
    ta_off = va2off(data, 0x356339C8)
    check("17. tabla A de estados byte-identica (eventos 0x045F0009/0x045F000C intactos)",
               data[ta_off:ta_off + 20 * 16] == V41[ta_off:ta_off + 20 * 16])

    # 18. stubs v32..v37 (0x9a9900..0x9a9af0) + pool de nodos intactos vs v41
    check("18. pool de nodos 0x9A9B00+ y stubs v37 intactos vs v41",
               data[0x6DD400:0x6DDFF0] == V41[0x6DD400:0x6DDFF0])

    # 19. cero referencias al bloque nuevo fuera de los 2 sites (dword scan en todo el archivo)
    refs = []
    want = struct.pack("<I", CAVE_VA)
    pos = 0
    while True:
        pos = data.find(want, pos)
        if pos < 0:
            break
        refs.append(pos)
        pos += 1
    check("19. cero dd-referencias al cave (solo rel32 de los sites)", len(refs) == 0,
               str([hex(r) for r in refs]))

    # 20. PE parse OK con la seccion extendida (vista loader)
    try:
        pe2 = pefile.PE(data=data)
        okp = pe2.OPTIONAL_HEADER.SizeOfImage == 0x9BC000
    except Exception as e:
        okp = False
    check("20. vista loader: PE parsea OK, SizeOfImage 0x9BC000", okp)

    return stats

t1 = battery(V42, "v42 angel x1.35", 1.35)
t2 = battery(CTRL, "ctrl x1.0", 1.0)
print(f"\n=== v42: {t1[0]}/{t1[1]} | ctrl: {t2[0]}/{t2[1]} ===")
assert t1[0] == t1[1] and t2[0] == t2[1], "FALLOS EN LA BATERIA ESTATICA"
print("STATIC: TODOS PASS")
