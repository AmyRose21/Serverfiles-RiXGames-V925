#!/usr/bin/env python3
"""Verificación independiente de la criatura 8156 (pre-zip, S17)."""
import struct, sys

REPO = "/home/z/my-project/rakion-server"
CLI = REPO + "/datos de rakion/datasetup"
CD = REPO + "/client-data"
CRE_BLOCK = 8316
ID_SRC, ID_DST = 8103, 8156
SLOT_SRC, SLOT_DST = 103, 156

def nul_at(d, i):
    j = d.find(b"\x00", i)
    if j < 0:
        raise ValueError("truncated")
    return j

def walk_items(d):
    num = 2
    out = []
    while num < len(d):
        start = num
        if start + 14 > len(d):
            break
        name_s = start + 14
        name_e = nul_at(d, name_s)
        p = name_e + 1 + 4
        s1 = nul_at(d, p)
        s2 = nul_at(d, s1 + 1)
        end = s2 + 1 + 114
        for _ in range(5):
            end = nul_at(d, end) + 1
        rid = int.from_bytes(d[start:start+2], "little")
        out.append((start, end, rid, d[name_s:name_e]))
        num = end
    return out

ok = True
for tag, base in (("cliente", CLI), ("server-espejo", CD)):
    # 1) creaturelist: slot 156 -> NpcAngelKnight1Exp.ecl
    cl = open(base + "/creaturelist.txt", "rb").read().decode(errors="replace")
    lines = [l for l in cl.splitlines() if l.strip()]
    slot156 = [l for l in lines if l.split("\t")[0] == "156"]
    good = slot156 and "NpcAngelKnight1Exp.ecl" in slot156[0]
    print(f"[{tag}] creaturelist slot 156 -> {slot156[0] if slot156 else 'FALTA'} : {'OK' if good else 'FALLO'}")
    ok &= bool(good)

    # 2) creatures.dat: bloque 156 == bloque 103, tamaño intacto
    cre = open(base + "/creatures.dat", "rb").read()
    b103 = cre[SLOT_SRC*CRE_BLOCK:(SLOT_SRC+1)*CRE_BLOCK]
    b156 = cre[SLOT_DST*CRE_BLOCK:(SLOT_DST+1)*CRE_BLOCK]
    same = b103 == b156 and len(cre) == 1388640
    print(f"[{tag}] creatures.dat {len(cre)} B, bloque 156==bloque 103: {'OK' if same else 'FALLO'}")
    ok &= same

    # 3) items.dat: 8156 presente, clon byte a byte del 8103 (id+nombre),
    #    y el parseo cubre TODO el archivo (sin bytes sin contar)
    d = open(base + "/items.dat", "rb").read()
    recs = walk_items(d)
    r103 = next((r for r in recs if r[2] == ID_SRC), None)
    r156 = next((r for r in recs if r[2] == ID_DST), None)
    clone = False
    if r103 and r156:
        a, b = d[r103[0]:r103[1]], d[r156[0]:r156[1]]
        clone = (a[2:6] == b[2:6] and a[8:14] == b[8:14]   # prefijo igual (salvo ids)
                 and a[14:14+12] == b"AngelKnight\x00"
                 and b[14:14+15] == b"AngelKnightExp\x00"
                 and a[14+12:] == b[14+15:]                  # resto del registro identico
                 and int.from_bytes(b[6:8], "little") == ID_DST)
    covered = recs[-1][1] == len(d)
    print(f"[{tag}] items.dat: {len(recs)} registros, parse cubre archivo completo: "
          f"{'OK' if covered else 'FALLO'}; 8103={'si' if r103 else 'NO'}, "
          f"8156={'si' if r156 else 'NO'}, "
          f"nombre={r156[3].decode(errors='replace') if r156 else '-'}, "
          f"clon={clone}: {'OK' if (r103 and r156 and clone and covered) else 'FALLO'}")
    ok &= bool(r156 and clone and covered)

# 4) .ecl
ecl = open(REPO + "/datos de rakion/classes/npcangelknight1exp.ecl", "rb").read()
good = b"Class: CNpcAngelKnight1" in ecl
print(f"[ecl] npcangelknight1exp.ecl ({len(ecl)} B) Class CNpcAngelKnight1: {'OK' if good else 'FALLO'}")
ok &= good

# 5) SQL
sql = open(REPO + "/database/rixgames-base.sql", encoding="utf-8", errors="replace").read()
good = "(8156,8,63,1,2,0,4000,0,0,0,0,0,0,0,0,0)," in sql
print(f"[sql] iteminfo fila 8156: {'OK' if good else 'FALLO'}")
ok &= good

# 6) ambas copias identicas entre si (items.dat: solo la diferencia preexistente
#    de 5 bytes de flags de tienda en 5 items ANTERIOR a la S17)
import hashlib
h = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
for f in ("creaturelist.txt", "creatures.dat"):
    same = h(CLI + "/" + f) == h(CD + "/" + f)
    print(f"[x] {f} identico en ambas copias: {'OK' if same else 'FALLO'}")
    ok &= same
# items.dat: el registro 8156 debe ser byte-identico en ambas copias
ra = next(r for r in walk_items(open(CD + "/items.dat", "rb").read()) if r[2] == ID_DST)
rb = next(r for r in walk_items(open(CLI + "/items.dat", "rb").read()) if r[2] == ID_DST)
da = open(CD + "/items.dat", "rb").read()[ra[0]:ra[1]]
db = open(CLI + "/items.dat", "rb").read()[rb[0]:rb[1]]
print(f"[x] items.dat: registro 8156 byte-identico en ambas copias: {'OK' if da == db else 'FALLO'}")
ok &= da == db

print("\nRESULTADO:", "TODO OK — listo para el zip" if ok else "HAY FALLOS")
sys.exit(0 if ok else 1)
