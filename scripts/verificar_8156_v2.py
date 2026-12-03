#!/usr/bin/env python3
"""Verificación completa v2 de la criatura 8156 (S17+S18, pre-zip)."""
import struct, sys, hashlib

REPO = "/home/z/my-project/rakion-server"
CLI = REPO + "/datos de rakion/datasetup"
CD = REPO + "/client-data"
CELLS = REPO + "/datos de rakion/texturessv/ui/cells"
CREBOOK = REPO + "/datos de rakion/datasetup/xml/creaturebook/creaturebook.xml"
NPCEFF = REPO + "/datos de rakion/scripts/item/npceffect"
CRE_BLOCK, SEC_LEN, SEC_OFF = 8316, 363, 160*8316
ID_SRC, ID_DST = 8103, 8156
SLOT_SRC, SLOT_DST = 103, 156
ok = True

def chk(cond, msg):
    global ok
    print(("OK  " if cond else "FALLO ") + msg)
    ok &= bool(cond)

def nul_at(d, i):
    j = d.find(b"\x00", i)
    if j < 0: raise ValueError
    return j

def walk_items(d):
    num, out = 2, []
    while num < len(d):
        s = num
        ns = s + 14
        ne = nul_at(d, ns)
        p = ne + 1 + 4
        s1 = nul_at(d, p)
        s2 = nul_at(d, s1 + 1)
        end = s2 + 1 + 114
        for _ in range(5):
            end = nul_at(d, end) + 1
        rid = int.from_bytes(d[s:s+2], "little")
        out.append((s, end, rid, d[ns:ne]))
        num = end
    return out

for tag, base in (("cliente", CLI), ("server-espejo", CD)):
    cl = open(base + "/creaturelist.txt", "rb").read().decode(errors="replace")
    lines = [l for l in cl.splitlines() if l.strip()]
    s156 = [l for l in lines if l.split("\t")[0] == "156"]
    chk(bool(s156) and "NpcAngelKnight1Exp.ecl" in s156[0], f"[{tag}] creaturelist slot 156")

    cre = open(base + "/creatures.dat", "rb").read()
    b103 = cre[SLOT_SRC*CRE_BLOCK:(SLOT_SRC+1)*CRE_BLOCK]
    b156 = cre[SLOT_DST*CRE_BLOCK:(SLOT_DST+1)*CRE_BLOCK]
    sec103 = cre[SEC_OFF+SLOT_SRC*SEC_LEN:SEC_OFF+(SLOT_SRC+1)*SEC_LEN]
    sec156 = cre[SEC_OFF+SLOT_DST*SEC_LEN:SEC_OFF+(SLOT_DST+1)*SEC_LEN]
    chk(len(cre) == 1388640, f"[{tag}] creatures.dat tamano intacto")
    chk(b103 == b156, f"[{tag}] primaria 156 == primaria 103")
    chk(sec103 == sec156, f"[{tag}] secundaria 156 == secundaria 103 (v2)")
    chk(cre[SEC_OFF+SLOT_DST*SEC_LEN+2:SEC_OFF+SLOT_DST*SEC_LEN+4] == b"\x0f\x00",
        f"[{tag}] secundaria 156 tiene datos reales (19000f00...)")

    d = open(base + "/items.dat", "rb").read()
    recs = walk_items(d)
    r103 = next((r for r in recs if r[2] == ID_SRC), None)
    r156 = next((r for r in recs if r[2] == ID_DST), None)
    chk(r103 and r156, f"[{tag}] items.dat tiene 8103 y 8156 ({len(recs)} registros)")
    a, b = d[r103[0]:r103[1]], d[r156[0]:r156[1]]
    chk(a[2:6] == b[2:6] and a[8:14] == b[8:14] and a[14+12:] == b[14+15:]
        and b[14:14+15] == b"AngelKnightExp\x00" and int.from_bytes(b[6:8], "little") == ID_DST
        and recs[-1][1] == len(d),
        f"[{tag}] registro 8156 clon byte-exacto y parse cubre todo el archivo")

# retratos
for st in ("charged", "uncharged"):
    src = open(f"{CELLS}/{st}_{SLOT_SRC}.tex", "rb").read()
    dst = open(f"{CELLS}/{st}_{SLOT_DST}.tex", "rb").read()
    chk(src == dst, f"retrato {st}_{SLOT_DST}.tex == {st}_{SLOT_SRC}.tex ({len(dst)} B)")
    chk(dst[:4] == b"TVER", f"retrato {st}_{SLOT_DST}.tex cabecera .tex valida ({dst[:8].hex()})")

# creaturebook
xml = open(CREBOOK, "rb").read()
chk(b'ItemID="8156"' in xml, "creaturebook.xml tiene la entrada 8156")
chk(xml.count(b"<Creature ") == 108, f"creaturebook.xml 108 entradas (107+1)")
import xml.etree.ElementTree as ET
try:
    ET.fromstring(xml.decode("utf-8-sig"))
    chk(True, "creaturebook.xml XML bien formado")
except Exception as e:
    chk(False, f"creaturebook.xml XML MAL: {e}")

# npceffect
a = open(f"{NPCEFF}/{SLOT_SRC}.xml", "rb").read()
b = open(f"{NPCEFF}/{SLOT_DST}.xml", "rb").read()
chk(a == b and b"AngelKnight" in b, "npceffect/156.xml == 103.xml (corona)")

# ecl + sql
ecl = open(REPO + "/datos de rakion/classes/npcangelknight1exp.ecl", "rb").read()
chk(b"Class: CNpcAngelKnight1" in ecl, "npcangelknight1exp.ecl -> CNpcAngelKnight1")
sql = open(REPO + "/database/rixgames-base.sql", encoding="utf-8", errors="replace").read()
chk("(8156,8,63,1,2,0,4000,0,0,0,0,0,0,0,0,0)," in sql, "SQL iteminfo fila 8156")

# ambas copias de creatures.dat iguales entre si
h = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
chk(h(CLI + "/creatures.dat") == h(CD + "/creatures.dat"), "creatures.dat identico en ambas copias")
chk(h(CLI + "/creaturelist.txt") == h(CD + "/creaturelist.txt"), "creaturelist identico en ambas copias")

print("\nRESULTADO:", "TODO OK — listo para el zip v2" if ok else "HAY FALLOS")
sys.exit(0 if ok else 1)
