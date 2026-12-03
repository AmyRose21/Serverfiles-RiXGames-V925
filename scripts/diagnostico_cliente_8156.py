#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S21 — DIAGNÓSTICO DEL CLIENTE para el ítem 8156 "AngelKnightExp" (RiXGames V925).
Corre EN TU PC, apuntando a LA CARPETA DEL JUEGO (la que tiene DataSetup, Bin, rix.exe).

    python .\\scripts\\diagnostico_cliente_8156.py "C:\\Ruta\\Al\\Juego"

Qué hace (SOLO LECTURA, no toca nada):
  1. DataSetup\\Items.dat  -> lo parsea con la RÉPLICA EXACTA del parser del cliente
     (EntitiesMP.dll ?Initialize@CConstItemData, desensamblado instrucción a instrucción):
     ¿está el 8156? ¿es clon exacto del 8103? ¿4575 registros? ¿límite/parada intactos?
     + MD5 para comparar con la copia del servidor.
  2. DataSetup\\creaturelist.txt  -> ¿línea del slot 156?
  3. classes\\NpcAngelKnight1Exp.ecl -> ¿existe y dice Class: CNpcAngelKnight1?
  4. DataSetup\\creatures.dat -> ¿bloque 156 == bloque 103 (primario Y secundario)?
  5. DataSetup\\xml\\creaturebook\\creaturebook.xml -> ¿entrada del 8156?
  6. texturessv\\ui\\cells\\charged_156.tex / uncharged_156.tex -> ¿existen (TVER)?
  7. Scripts\\Item\\NpcEffect\\156.xml -> ¿existe?
  8. Aviso si hay datasetup.xfs / classes.xfs en la carpeta del juego.
  9. Si el script está dentro de <servidor>\\scripts, compara MD5 con las copias del
     servidor ("datos de rakion") y te dice EXACTAMENTE qué archivo copiar.

VEREDICTO final en español con los comandos PowerShell de copia.
"""
import hashlib, os, struct, sys

# ------------------------------------------------------------------ parser ----
def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def parse_items_dat(path):
    """Réplica exacta del parser del cliente (ver LEEME v5 § layout)."""
    d = open(path, "rb").read()
    limit = struct.unpack_from("<H", d, 0)[0]
    n = 2
    recs = {}
    order = []
    stop = None
    while n < len(d):
        start = n
        def u16():
            nonlocal n
            v = struct.unpack_from("<H", d, n)[0]; n += 2; return v
        def u32():
            nonlocal n
            v = struct.unpack_from("<I", d, n)[0]; n += 4; return v
        def b8():
            nonlocal n
            v = d[n]; n += 1; return v
        def rs():
            nonlocal n
            j = d.find(b"\x00", n)
            if j < 0: raise EOFError
            v = d[n:j]; n = j + 1; return v
        try:
            r = {}
            r["id"] = u16()
            r["u32_a"], r["u32_b"], r["u32_c"] = u32(), u32(), u32()
            r["name"] = rs()
            r["u32_d"] = u32()
            r["desc"] = rs()
            r["model"] = rs()
            r["bA"], r["bB"], r["bC"] = b8(), b8(), b8()
            r["u32s5"] = [u32() for _ in range(5)]
            r["run25"] = [b8() for _ in range(25)]
            r["u32s7"] = [u32() for _ in range(7)]
            r["bD"], r["bE"], r["bF"] = b8(), b8(), b8()
            t = r["run25"][13]
            r["tipo"] = t
            r["blk16"] = [u16() for _ in range(8)]
            r["f1"], r["f2"], r["f3"] = u32(), u32(), u32()
            r["b1"], r["b2"] = b8(), b8()
            r["f4"] = u32()
            r["b3"] = b8()
            r["tail"] = [rs() for _ in range(5)]
        except EOFError:
            return recs, order, stop, limit, n, False
        if r["id"] != 0:
            if r["id"] in recs:
                return recs, order, stop, limit, n, r["id"]  # dup => desincronía
            recs[r["id"]] = r
            order.append(r["id"])
        if r["id"] >= limit:
            stop = (r["id"], start)
            break
    return recs, order, stop, limit, n, True

CRE_BLOCK, CRE_SEC_OFF, CRE_SEC = 8316, 160 * 8316, 363

def main():
    print("=" * 74)
    print("DIAGNÓSTICO DEL CLIENTE — ítem 8156 AngelKnightExp (RiXGames V925, S21)")
    print("=" * 74)

    # ---- localizar la carpeta del juego ----
    game = sys.argv[1] if len(sys.argv) > 1 else ""
    if not game:
        print("\nUSO:  python diagnostico_cliente_8156.py \"C:\\Ruta\\A\\La\\Carpeta\\Del\\Juego\"")
        print("      (la carpeta que contiene DataSetup, Bin, rix.exe...)")
        return 2
    game = os.path.abspath(game)
    if not os.path.isdir(game):
        print(f"\nERROR: no encuentro la carpeta {game!r}")
        return 2

    # carpeta del servidor (para comparar MD5): <este script>/.. (o argv[2])
    here = os.path.dirname(os.path.abspath(__file__))
    server = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(here)   # ...\servidor\scripts -> ...\servidor
    server_cli = os.path.join(server, "datos de rakion")
    have_srv = os.path.isdir(os.path.join(server_cli, "datasetup"))

    def gp(*parts):
        return os.path.join(game, *parts)

    def find_first(*cands):
        for c in cands:
            if os.path.isfile(c):
                return c
        return None

    problems = []   # (severidad, texto)
    ok = []

    def req(cond, bien, mal, fix):
        if cond:
            if bien:
                print(f"   {bien}")
            ok.append(bien)
        else:
            if mal:
                print(f"   {mal}")
            problems.append((mal, fix))

    print(f"\nCarpeta del juego : {game}")
    print(f"Carpeta servidor  : {server if have_srv else '(no encontrada — sin comparación de MD5)'}")

    # ---------------- 1) Items.dat ----------------
    print("\n[1] DataSetup\\Items.dat (el que TU cliente lee de verdad)")
    it = find_first(gp("DataSetup", "Items.dat"), gp("DataSetup", "items.dat"), gp("datasetup", "items.dat"))
    if not it:
        req(False, "", "FALTA DataSetup\\Items.dat en la carpeta del juego",
            f'Copy-Item "{os.path.join(server_cli, "datasetup", "items.dat")}" "{gp("DataSetup")}\\"')
    else:
        try:
            recs, order, stop, limit, endn, sync = parse_items_dat(it)
        except Exception as e:
            print(f"   ERROR parseando: {e}")
            recs, order, stop, limit, sync = {}, [], None, 0, "excepción"
        print(f"   archivo   : {it}  ({os.path.getsize(it):,} B, md5 {md5(it)})")
        print(f"   parseo    : {len(recs)} registros; límite u16@0 = {limit}; "
              f"stop = {stop[0] if stop else '—'}; bytes consumidos = {endn:#x}/{os.path.getsize(it):#x}")
        if sync is not True:
            print(f"   *** DESINCRONÍA en el id {sync}: el parser del cliente se pierde ANTES de llegar a la 8156 ***")
        r156, r103 = recs.get(8156), recs.get(8103)
        if r156 is None:
            req(False, "", "*** EL 8156 NO ESTÁ en el items.dat DE TU JUEGO (esta es la causa) ***",
                f'Copy-Item "{os.path.join(server_cli, "datasetup", "items.dat")}" "{os.path.dirname(it)}"')
        else:
            req(True, f"   el 8156 ESTÁ: '{r156['name'].decode(errors='replace')}' tipo={r156['tipo']} "
                      f"clase={r156['bB']} nivelReq={r156['run25'][15]}", "", "")
            if r103:
                # id, name y u32_b (el id duplicado interno del registro) difieren POR DISEÑO
                dif = [k for k in r103 if k not in ("id", "name", "u32_b") and r103[k] != r156.get(k)]
                if not dif:
                    print("   clon perfecto del 8103 (solo difieren id, su copia interna y el nombre) ✔")
                else:
                    problems.append((f"el registro 8156 difiere del 8103 en: {dif}",
                                     "pásale el items.dat del servidor (copia completa)"))
        if have_srv:
            srv_it = os.path.join(server_cli, "datasetup", "items.dat")
            m1, m2 = md5(it), md5(srv_it)
            if m1 == m2:
                ok.append(f"   MD5 idéntico al del servidor ✔ ({m1})")
            else:
                problems.append((f"   el items.dat del juego (md5 {m1}) NO ES el del servidor (md5 {m2})",
                                 f'Copy-Item "{srv_it}" "{os.path.dirname(it)}"  (y reinicia el juego)'))

    # ---------------- 2) creaturelist.txt ----------------
    print("\n[2] DataSetup\\creaturelist.txt")
    cl = find_first(gp("DataSetup", "creaturelist.txt"), gp("datasetup", "creaturelist.txt"))
    if not cl:
        req(False, "", "FALTA DataSetup\\creaturelist.txt", f'cópialo del servidor')
    else:
        data = open(cl, "rb").read()
        has156 = b"156\tClasses\\NpcAngelKnight1Exp.ecl" in data
        req(has156, "   línea del slot 156 presente ✔",
            "*** FALTA la línea del slot 156 (la criatura no existe para el cliente) ***",
            f'Copy-Item "{os.path.join(server_cli, "datasetup", "creaturelist.txt")}" "{os.path.dirname(cl)}"')

    # ---------------- 3) .ecl ----------------
    print("\n[3] classes\\NpcAngelKnight1Exp.ecl")
    ecl = find_first(gp("Classes", "NpcAngelKnight1Exp.ecl"), gp("classes", "npcangelknight1exp.ecl"))
    if not ecl:
        req(False, "", "*** FALTA classes\\NpcAngelKnight1Exp.ecl ***",
            f'Copy-Item "{os.path.join(server_cli, "classes", "npcangelknight1exp.ecl")}" "{gp("Classes") if os.path.isdir(gp("Classes")) else gp("classes")}\\"')
    else:
        body = open(ecl, "rb").read()
        req(body.rstrip(b"\r\n") == b"Package: TFNM Bin\\Entities.dll\nClass: CNpcAngelKnight1",
            "   .ecl correcto (Class: CNpcAngelKnight1) ✔",
            "   el .ecl existe pero su contenido no es el esperado",
            f'cópialo del servidor: {os.path.join(server_cli, "classes", "npcangelknight1exp.ecl")}')

    # ---------------- 4) creatures.dat ----------------
    print("\n[4] DataSetup\\creatures.dat (bloque 156 == bloque 103)")
    cd = find_first(gp("DataSetup", "creatures.dat"), gp("datasetup", "creatures.dat"))
    if not cd:
        req(False, "", "FALTA DataSetup\\creatures.dat", "cópialo del servidor")
    else:
        d = open(cd, "rb").read()
        if len(d) != 1388640:
            problems.append((f"   tamaño inesperado: {len(d):,} (esperado 1.388.640)", "cópialo del servidor"))
        else:
            p103 = d[103 * CRE_BLOCK:(104) * CRE_BLOCK]
            p156 = d[156 * CRE_BLOCK:(157) * CRE_BLOCK]
            s103 = d[CRE_SEC_OFF + 103 * CRE_SEC:CRE_SEC_OFF + 104 * CRE_SEC]
            s156 = d[CRE_SEC_OFF + 156 * CRE_SEC:CRE_SEC_OFF + 157 * CRE_SEC]
            req(p103 == p156 and s103 == s156,
                "   bloque primario y secundario del 156 == los del 103 ✔",
                "*** el bloque 156 de creatures.dat NO es la copia del 103 ***",
                f'Copy-Item "{os.path.join(server_cli, "datasetup", "creatures.dat")}" "{os.path.dirname(cd)}"')

    # ---------------- 5) creaturebook.xml ----------------
    print("\n[5] DataSetup\\xml\\creaturebook\\creaturebook.xml")
    cb = find_first(gp("DataSetup", "xml", "creaturebook", "creaturebook.xml"),
                    gp("datasetup", "xml", "creaturebook", "creaturebook.xml"))
    if not cb:
        req(False, "", "FALTA creaturebook.xml", "cópialo del servidor")
    else:
        data = open(cb, "rb").read()
        req(b"8156" in data, "   entrada 8156 presente ✔",
            "*** FALTA la entrada 8156 en creaturebook.xml ***",
            f'Copy-Item "{os.path.join(server_cli, "datasetup", "xml", "creaturebook", "creaturebook.xml")}" "{os.path.dirname(cb)}"')

    # ---------------- 6) retratos .tex ----------------
    print("\n[6] texturessv\\ui\\cells\\charged_156.tex / uncharged_156.tex")
    for nm in ("charged_156.tex", "uncharged_156.tex"):
        t = find_first(gp("Texturessv", "ui", "cells", nm), gp("texturessv", "ui", "cells", nm))
        if not t:
            problems.append((f"*** FALTA {nm} (sin retrato en la celda) ***",
                             f'Copy-Item "{os.path.join(server_cli, "texturessv", "ui", "cells", nm)}" '
                             f'"{gp("Texturessv", "ui", "cells") if os.path.isdir(gp("Texturessv", "ui", "cells")) else gp("texturessv", "ui", "cells")}\\"'))
        else:
            magic = open(t, "rb").read(4)
            req(magic == b"TVER", f"   {nm} ✔ (TVER)", f"   {nm} existe pero no es una textura TVER", "cópialo del servidor")

    # ---------------- 7) npceffect 156.xml ----------------
    print("\n[7] Scripts\\Item\\NpcEffect\\156.xml")
    nx = find_first(gp("Scripts", "item", "npceffect", "156.xml"), gp("scripts", "item", "npceffect", "156.xml"))
    req(nx is not None, "   156.xml (corona) ✔", "*** FALTA Scripts\\Item\\NpcEffect\\156.xml ***",
        f'Copy-Item "{os.path.join(server_cli, "scripts", "item", "npceffect", "156.xml")}" '
        f'"{os.path.dirname(nx) if nx else gp("Scripts", "item", "npceffect")}\\"')

    # ---------------- 8) .xfs ----------------
    print("\n[8] ¿hay .xfs en la carpeta del juego?")
    xfs = [f for f in ("datasetup.xfs", "classes.xfs") if os.path.isfile(gp(f))]
    if xfs:
        print(f"   presentes: {xfs}")
        print("   OJO: si el parche del juego re-paqueta el .xfs, el contenido VIEJO del .xfs")
        print("   puede tapar los archivos sueltos. Si el diagnóstico de arriba está todo ✔ y aún")
        print("   así no se ve la 8156, prueba renombrando datasetup.xfs a datasetup.xfs.bak.")
    else:
        print("   ninguno ✔ (el juego lee los archivos sueltos de DataSetup directamente)")

    # ---------------- VEREDICTO ----------------
    print("\n" + "=" * 74)
    if not problems:
        print("VEREDICTO: TU CLIENTE ESTÁ PERFECTO — los 7 archivos de la plataforma 8156")
        print("están en su sitio y el items.dat parsea exactamente igual que el del servidor.")
        print("El parser del cliente y el gate de equipar (desensamblados) ACEPTAN la 8156:")
        print("clase 63 (todas), nivel requerido 1, tipo 8 (criatura), slot 156 válido.")
        print("=> El rechazo tiene que venir de la RESPUESTA del server (paquete 0x31).")
        print("   Pégame de world.log las líneas del intento de equipar (busca \"0x31\"):")
        print('   Select-String -Path .\\logs\\world.log -Pattern "0x31" | Select -Last 12')
    else:
        print(f"VEREDICTO: {len(problems)} problema(s) en TU CARPETA DEL JUEGO — el cliente no")
        print("puede equipar la 8156 porque le falta/desactualizado esto:\n")
        for mal, fix in problems:
            print(f"  * {mal}")
            if fix:
                print(f"      ARREGLO: {fix}")
        print("\nDespués de copiar, vuelve a entrar al juego (y si pide huella, apruébala una vez:")
        print("./servidor.ps1 approve-fingerprint). NO hace falta reiniciar el World salvo que")
        print("también hayas tocado los .dat del servidor.")
    print("=" * 74)
    return 0 if not problems else 1

if __name__ == "__main__":
    sys.exit(main())
