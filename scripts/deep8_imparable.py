#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deep8_imparable.py — v33 RE: ¿por qué musk-king / diablo / golem NO entran
en animación de dolor, y cómo dárselo a nuestro boss (slot 156)?

Objetivos:
 1) Localizar la vtable COPY del Exp (clase del boss) y su slot[68] ReceiveDamage.
 2) Desensamblar CNpcBase-family ReceiveDamage 0x3515c840 completo:
    la exención de los golems (0x354e570c / 0x354e56fc), el dispatch por
    [DamageInfo+0x50] y la rama de stagger/dolor (0x175690).
 3) Vtable del musk-king (think 0x35215070 = slot 73) → su slot[68].
 4) Buscar las clases Diablo (strings NpcDiablo*) y sus vtables → slot[68].
 5) Conclusión: ¿la exención es vtable-compare, override propio, o stat?
"""
import hashlib, struct, re
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = "/home/z/my-project/work/repo/v32/entitiesmp.dll"
EXPECT_MD5 = "c29596ad6512d5a45c79708e17b13dec"

data = open(DLL, "rb").read()
md5 = hashlib.md5(data).hexdigest()
print(f"[i] {DLL}")
print(f"[i] MD5 {md5}  {'OK (v32)' if md5 == EXPECT_MD5 else 'ESPERADO ' + EXPECT_MD5}")

pe = pefile.PE(DLL)
BASE = pe.OPTIONAL_HEADER.ImageBase
secs = []
for s in pe.sections:
    secs.append((s.Name.decode(errors='ignore').rstrip('\0'),
                 s.VirtualAddress, s.Misc_VirtualSize,
                 s.PointerToRawData, s.SizeOfRawData))
    print(f"[sec] {secs[-1][0]:8s} RVA {secs[-1][1]:#x} VSz {secs[-1][2]:#x} RAW {secs[-1][3]:#x} RSz {secs[-1][4]:#x}")
print(f"[i] ImageBase {BASE:#x}")

def rva2off(rva):
    for n, r0, vs, raw, rs in secs:
        if r0 <= rva < r0 + max(vs, rs):
            return raw + (rva - r0)
    return None

def va2off(va): return rva2off(va - BASE)
def rd_off(o, n): return data[o:o+n]
def rva32(rva):
    o = rva2off(rva)
    if o is None: return None
    return struct.unpack("<I", data[o:o+4])[0]
def va32(va): return rva32(va - BASE)

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

def disasm(va_start, count=400, stop_ret=True, label=""):
    print(f"\n===== DISASM {label} @VA {va_start:#x} (RVA {va_start-BASE:#x}) =====")
    o = va2off(va_start)
    code = data[o:o+count*16]
    out = []
    for ins in md.disasm(code, va_start):
        line = f"  {ins.address:#010x}  {ins.mnemonic:8s} {ins.op_str}"
        # anotar llamadas/jmps a .text conocidos
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            tgt = int(ins.op_str, 16)
            if tgt >= BASE + 0x1000 and tgt < BASE + 0x4be000:
                line += f"   ; -> RVA {tgt-BASE:#x}"
        print(line)
        out.append(ins)
        if stop_ret and ins.mnemonic == "ret":
            break
    return out

# ---------------------------------------------------------------- 1) vtable copy del Exp
# el wrapper v11 vive en .exp2 @RVA 0x9a9700 (VA BASE+0x9a9700); la vtable copy
# del Exp tiene slot[73] apuntando ahí (v11) — pero v32 puso el stub de espada
# en la vtable COMPARTIDA 0x4e5034. La copy del Exp sigue apuntando al wrapper v11
# (la lluvia de espadas del boss la dispara SU Main... verifiquemos ambas).
WRAP_V11 = BASE + 0x9a9700
STUB_V32 = BASE + 0x9a9900

print("\n--- 1) busqueda de vtables con slot[73] = wrapper-v11 / stub-v32 ---")
hits = []
for n, r0, vs, raw, rs in secs:
    if rs == 0: continue
    blob = data[raw:raw+rs]
    for target, tag in ((WRAP_V11, "v11-wrapper"), (STUB_V32, "v32-stub")):
        pat = struct.pack("<I", target)
        pos = 0
        while True:
            i = blob.find(pat, pos)
            if i < 0: break
            slot_rva = r0 + i
            base_rva = slot_rva - 0x124          # slot 73 = base + 73*4
            b0 = rva32(base_rva)
            s68 = rva32(base_rva + 0x110)         # slot 68 = base + 68*4
            if b0 and s68 and BASE+0x1000 <= s68 < BASE+0x4be000:
                print(f"  [{tag}] dword @RVA {slot_rva:#x} => vtable base RVA {base_rva:#x} "
                      f"(VA {BASE+base_rva:#x})  slot[68]=VA {s68:#x} (RVA {s68-BASE:#x})")
                hits.append((tag, base_rva))
            pos = i + 1

# ---------------------------------------------------------------- 2) ReceiveDamage NPC 0x15c840
RD_VA = BASE + 0x15c840
# contexto: qué vtables apuntan a 0x3515c840 en slot[68]?
print("\n--- 2) vtables cuyo slot[68] == 0x3515c840 (ReceiveDamage compartido) ---")
cnt = 0
for n, r0, vs, raw, rs in secs:
    if rs == 0: continue
    blob = data[raw:raw+rs]
    pat = struct.pack("<I", RD_VA)
    pos = 0
    while True:
        i = blob.find(pat, pos)
        if i < 0: break
        loc_rva = r0 + i
        if loc_rva % 4 == 0:
            base_rva = loc_rva - 0x110
            b0 = rva32(base_rva)
            if b0 and BASE+0x1000 <= b0 < BASE+0x9ca000:
                print(f"  vtable? RVA {loc_rva:#x} => base RVA {base_rva:#x} (VA {BASE+base_rva:#x}), [base]=VA {b0:#x}")
                cnt += 1
        pos = i + 1
print(f"  total candidatos slot[68]: {cnt}")

ins_rd = disasm(RD_VA, 420, label="CNpcBase::ReceiveDamage 0x3515c840")

# ---------------------------------------------------------------- 3) vtable del musk-king
KING_THINK = BASE + 0x215070
print("\n--- 3) vtable del musk-king (slot[73] = think 0x35215070) ---")
for n, r0, vs, raw, rs in secs:
    if rs == 0: continue
    blob = data[raw:raw+rs]
    pat = struct.pack("<I", KING_THINK)
    pos = 0
    while True:
        i = blob.find(pat, pos)
        if i < 0: break
        loc_rva = r0 + i
        if loc_rva % 4 == 0:
            base_rva = loc_rva - 0x124
            s68 = rva32(base_rva + 0x110)
            if s68 and BASE+0x1000 <= s68 < BASE+0x4be000:
                print(f"  KING vtable base RVA {base_rva:#x} (VA {BASE+base_rva:#x}) slot[68]=VA {s68:#x} (RVA {s68-BASE:#x})"
                      f"  {'== COMPARTIDO 0x3515c840' if s68==RD_VA else '*** OVERRIDE PROPIO ***'}")
        pos = i + 1

# ---------------------------------------------------------------- 4) clases Diablo
print("\n--- 4) strings Diablo / golem / musk en el binario ---")
for pat in (rb"NpcDiablo", rb"Diablo", rb"NpcMusk", rb"Musketeer", rb"NpcMasterGolem", rb"NpcGoldGolem", rb"NpcAngelKnight"):
    found = []
    for n, r0, vs, raw, rs in secs:
        if rs == 0: continue
        blob = data[raw:raw+rs]
        for m in re.finditer(re.escape(pat), blob):
            rva = r0 + m.start()
            # leer el string completo
            e = blob.find(b'\0', m.end())
            s = blob[m.start():e].decode(errors='replace')
            found.append((rva, s))
    if found:
        seen = set()
        for rva, s in found[:12]:
            if s in seen: continue
            seen.add(s)
            print(f"  RVA {rva:#x}: {s!r}   (x{sum(1 for _,x in found if x==s)})")

print("\n--- 5) vtables de los golems (los exentos): 0x354e570c / 0x354e56fc ---")
for vt in (0x354e570c, 0x354e56fc):
    s68 = va32(vt + 0x110); s73 = va32(vt + 0x124)
    print(f"  vtable VA {vt:#x}: slot[68]={'VA '+hex(s68) if s68 else '?'} slot[73]={'VA '+hex(s73) if s73 else '?'}")

print("\n[deep8] fase 1 completa")
