#!/usr/bin/env python3
r"""Crea la criatura experimental 8156 = copia exacta del AngelKnight (8103).

Qué hace (S17, 2026-12-03):
 1. classes/npcangelknight1exp.ecl  — manifiesto nuevo, Class: CNpcAngelKnight1
    (misma clase = mismo comportamiento exacto del ángel original).
 2. creaturelist.txt (AMBAS copias)  — slot 156 -> Classes\NpcAngelKnight1Exp.ecl
    (criatura 8156 = 8000+156; el AngelKnight original es 8000+103=8103).
 3. creatures.dat (AMBAS copias)    — bloque primario de stats del slot 103
    copiado al slot 156 (stride 8316; la curva de EXP del server lee
    slot*8316+396 — ver CreatureCurve925.cs). La región secundaria NO se toca.
 4. items.dat (AMBAS copias)        — registro del ítem 8156 insertado tras el
    bloque 8xxx (copia del registro 8103 "AngelKnight", id->8156, nombre
    "AngelKnightExp"); parse idéntico al Catalog925 del server.
 5. database/rixgames-base.sql      — fila iteminfo 8156 (copia de la 8103) +
    imprime el INSERT para la BD en vivo.

Idempotente: si el 8156 ya existe, aborta sin escribir.
Deja copias .orig junto a cada archivo editado.
"""
import hashlib, struct, sys, shutil, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(REPO, "datos de rakion")          # árbol del cliente v925
CD = os.path.join(REPO, "client-data")               # espejo que lee el server

SLOT_SRC, SLOT_DST = 103, 156                        # 8103 -> 8156
ID_SRC, ID_DST = 8103, 8156
ECL_NAME = "NpcAngelKnight1Exp.ecl"
ECL_FILE = "npcangelknight1exp.ecl"
NAME_OLD, NAME_NEW = b"AngelKnight", b"AngelKnightExp"
CRE_BLOCK = 8316
CRE_SECONDARY_OFF = 160 * CRE_BLOCK                 # 1330560
CRE_SECONDARY_SIZE = 363

def md5(b):
    return hashlib.md5(b).hexdigest()

def nul_at(d, i):
    j = d.find(b"\x00", i)
    if j < 0:
        raise ValueError("registro truncado")
    return j

def walk_items(d):
    """Réplica del parser Catalog925.Parse del server (solo límites)."""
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
        rid = int.from_bytes(d[start:start + 2], "little")
        out.append((start, end, rid, d[name_s:name_e]))
        num = end
    return out

def backup(path):
    if not os.path.exists(path + ".orig"):
        shutil.copy2(path, path + ".orig")

def main():
    report = []

    # ---------- PRE-CONDICIONES ----------
    ecl_path = os.path.join(CLI, "classes", ECL_FILE)
    if os.path.exists(ecl_path):
        print(f"ABORTA: ya existe {ecl_path} (¿ya se creó la 8156?)")
        return 1

    for base in (CLI + "/datasetup", CD):
        cl = open(os.path.join(base, "creaturelist.txt"), "rb").read()
        if b"\tClasses\\" + ECL_NAME.encode() in cl:
            print(f"ABORTA: creaturelist de {base} ya tiene el slot {SLOT_DST}")
            return 1
        items = open(os.path.join(base, "items.dat"), "rb").read()
        recs = walk_items(items)
        if any(r[2] == ID_DST for r in recs):
            print(f"ABORTA: items.dat de {base} ya tiene el ítem {ID_DST}")
            return 1
        cre = open(os.path.join(base, "creatures.dat"), "rb").read()
        if len(cre) != 1388640:
            print(f"ABORTA: creatures.dat de {base} mide {len(cre)} (esperado 1388640)")
            return 1
        if cre[SLOT_DST * CRE_BLOCK:SLOT_DST * CRE_BLOCK + CRE_BLOCK].strip(b"\xff\x00"):
            print(f"AVISO: el bloque del slot {SLOT_DST} de {base} NO está vacío "
                  f"(se sobreescribirá con la copia del slot {SLOT_SRC})")

    # ---------- 1) el .ecl nuevo ----------
    body = b"Package: TFNM Bin\\Entities.dll\nClass: CNpcAngelKnight1"
    with open(ecl_path, "wb") as f:
        f.write(body)
    report.append(f"[1] .ecl creado: classes/{ECL_FILE} ({len(body)} B, "
                  f"Class: CNpcAngelKnight1 == clase del 8103)")

    # ---------- 2..4) parches en ambas copias ----------
    for base in (CLI + "/datasetup", CD):
        tag = "cliente" if base.startswith(CLI) else "server-espejo"

        # creaturelist.txt
        cl_path = os.path.join(base, "creaturelist.txt")
        backup(cl_path)
        cl = open(cl_path, "rb").read()
        if not cl.endswith(b"\n"):
            cl += b"\n"
        line = f"{SLOT_DST}\tClasses\\{ECL_NAME}".encode()
        open(cl_path, "wb").write(cl + line)
        report.append(f"[2] {tag} creaturelist.txt +slot {SLOT_DST} "
                      f"({len(cl)+len(line)} B)")

        # creatures.dat: bloque primario 103 -> 156
        cre_path = os.path.join(base, "creatures.dat")
        backup(cre_path)
        cre = bytearray(open(cre_path, "rb").read())
        blk = bytes(cre[SLOT_SRC * CRE_BLOCK:(SLOT_SRC + 1) * CRE_BLOCK])
        cre[SLOT_DST * CRE_BLOCK:(SLOT_DST + 1) * CRE_BLOCK] = blk
        open(cre_path, "wb").write(bytes(cre))
        report.append(f"[3] {tag} creatures.dat: bloque {SLOT_SRC} (AngelKnight) "
                      f"copiado a {SLOT_DST} ({CRE_BLOCK} B, md5 {md5(blk)[:8]}); "
                      f"región secundaria intacta")

        # items.dat: registro 8103 -> 8156 tras el bloque 8xxx
        it_path = os.path.join(base, "items.dat")
        backup(it_path)
        items = open(it_path, "rb").read()
        recs = walk_items(items)
        r103 = next(r for r in recs if r[2] == ID_SRC)
        s103, e103, _, nm = r103
        assert nm == NAME_OLD, nm
        rec = bytearray(items[s103:e103])
        # id en +0 y +6 (u16 ambos, patrón del catálogo v925)
        struct.pack_into("<H", rec, 0, ID_DST)
        struct.pack_into("<H", rec, 6, ID_DST)
        # renombrar: la primera cadena va tras el prefijo de 14 B
        ns = 14
        assert bytes(rec[ns:ns + len(NAME_OLD) + 1]) == NAME_OLD + b"\x00"
        rec[ns:ns + len(NAME_OLD) + 1] = NAME_NEW + b"\x00"
        # punto de inserción: fin del último registro 8xxx (después de 8155)
        ins = max((r[1] for r in recs if 8000 <= r[2] < 9000))
        new_items = items[:ins] + bytes(rec) + items[ins:]
        open(it_path, "wb").write(new_items)
        report.append(f"[4] {tag} items.dat: registro {ID_DST} \"AngelKnightExp\" "
                      f"({len(rec)} B) insertado en {ins} (tras el bloque 8xxx)")

    # ---------- 5) BD ----------
    sql_path = os.path.join(REPO, "database", "rixgames-base.sql")
    backup(sql_path)
    sql = open(sql_path, encoding="utf-8", errors="replace").read()
    old_row = "(8103,8,63,1,2,0,4000,0,0,0,0,0,0,0,0,0),"
    new_row = "(8156,8,63,1,2,0,4000,0,0,0,0,0,0,0,0,0),"
    if new_row in sql:
        print("AVISO: la fila 8156 ya estaba en el .sql")
    else:
        assert old_row in sql, "no encontré la fila 8103 en el .sql"
        sql = sql.replace(old_row, old_row + "\n" + new_row, 1)
        open(sql_path, "w", encoding="utf-8").write(sql)
    report.append("[5] database/rixgames-base.sql: fila iteminfo 8156 añadida "
                  "(copia de la 8103: type 8, Class 63, level 1, shop 2, gold 4000)")

    print("\n".join(report))
    print("\n-- INSERT para la BD EN VIVO (mysql -u root rakion):")
    print(f"INSERT INTO iteminfo (id,type,Class,level,shop,gold,cash,hit1,hit2,hit3,hit4,chit,ap,hp,maxcp,power) VALUES {new_row[:-1]};")
    print("\n-- fingerprints del cliente cambiarán: aprobar con ./servidor.ps1 approve-fingerprint")
    return 0

if __name__ == "__main__":
    sys.exit(main())
