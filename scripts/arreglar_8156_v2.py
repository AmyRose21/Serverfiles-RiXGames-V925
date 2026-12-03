#!/usr/bin/env python3
r"""Fix v2 de la criatura experimental 8156 (sesión S18).

DIAGNÓSTICO (todo verificado contra el desensamblado y los datos):
El usuario puede VER el ítem 8156 (info del items.dat, registro clon) pero
NO puede equiparlo en la celda de criatura y NO tiene retrato.

Causas encontradas:
 1. RETRATO: los retratos de criatura viven en texturessv\ui\cells\
    charged_<slot>.tex y uncharged_<slot>.tex (N = slot de creaturelist).
    Existen 0..155 ¡y NO existe el 156! (precedente: el parche que añadió
    a los Diablos 147-150 envió también sus charged_/uncharged_147..150).
 2. LIBRO: datasetup/xml/creaturebook/creaturebook.xml lista las criaturas
    por ItemID (8103 está, 8156 falta).
 3. EFECTO: scripts/item/npceffect/<slot>.xml (el 103 tiene la corona del
    AngelKnight; copiar al 156 para la copia exacta).
 4. creatures.dat: la región SECUNDARIA por slot (363 B en 1330560+slot*363)
    quedó como plantilla vacía en el 156; el 103 tiene datos (floats de
    escala/efecto). Se copia para fidelidad de la copia exacta (los Diablos
    147-150 funcionan con secundaria en CERO => no es bloqueante, pero la
    copia exacta la lleva).
 5. SERVER (verificar aparte): CanPlaceInActiveZone -> FindItemDef (BD
    iteminfo) == null RECHAZA el equip ("0x31 objeto incompatible con slot
    activo" en world.log). La fila (8156,8,63,1,2,0,4000,...) DEBE existir.

Idempotente: aborta cada pieza si ya está aplicada. Backups .orig.
"""
import struct, sys, shutil, os, hashlib

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(REPO, "datos de rakion")          # árbol del cliente v925
CD = os.path.join(REPO, "client-data")               # espejo que lee el server

SLOT_SRC, SLOT_DST = 103, 156                        # 8103 -> 8156
CRE_BLOCK, SEC_LEN = 8316, 363
SEC_OFF = 160 * CRE_BLOCK                            # 1330560

CELLS = os.path.join(CLI, "texturessv", "ui", "cells")
CREBOOK = os.path.join(CLI, "datasetup", "xml", "creaturebook", "creaturebook.xml")
NPCEFF = os.path.join(CLI, "scripts", "item", "npceffect")
BOOK_LINE_DST = b'    <Creature ItemID="8156" />'
BOOK_LINE_SRC = b'    <Creature ItemID="8103" />'

def md5(b):
    return hashlib.md5(b).hexdigest()

def backup(path):
    if not os.path.exists(path + ".orig") and os.path.exists(path):
        shutil.copy2(path, path + ".orig")

def main():
    report, ok = [], True

    # ---------- 1) retratos charged_/uncharged_156.tex ----------
    for state in ("charged", "uncharged"):
        src = os.path.join(CELLS, f"{state}_{SLOT_SRC}.tex")
        dst = os.path.join(CELLS, f"{state}_{SLOT_DST}.tex")
        if not os.path.isfile(src):
            print(f"FALTA la fuente {src}"); ok = False; continue
        if os.path.exists(dst):
            report.append(f"[1] ya existe {dst}"); continue
        shutil.copy2(src, dst)
        report.append(f"[1] retrato: {state}_{SLOT_DST}.tex = copia de "
                      f"{state}_{SLOT_SRC}.tex ({os.path.getsize(dst)} B, "
                      f"md5 {md5(open(dst,'rb').read())[:8]} — mismo retrato del angel)")

    # ---------- 2) creatures.dat: secundaria 103 -> 156 ----------
    for base in (os.path.join(CLI, "datasetup"), CD):
        tag = "cliente" if base.startswith(CLI) else "server-espejo"
        p = os.path.join(base, "creatures.dat")
        d = bytearray(open(p, "rb").read())
        if len(d) != 1388640:
            print(f"ABORTA: {p} mide {len(d)}"); return 1
        src_sec = bytes(d[SEC_OFF + SLOT_SRC*SEC_LEN: SEC_OFF + (SLOT_SRC+1)*SEC_LEN])
        dst_now = bytes(d[SEC_OFF + SLOT_DST*SEC_LEN: SEC_OFF + (SLOT_DST+1)*SEC_LEN])
        if dst_now == src_sec:
            report.append(f"[2] {tag} creatures.dat: secundaria {SLOT_DST} ya copiada")
            continue
        backup(p)
        d[SEC_OFF + SLOT_DST*SEC_LEN: SEC_OFF + (SLOT_DST+1)*SEC_LEN] = src_sec
        open(p, "wb").write(bytes(d))
        report.append(f"[2] {tag} creatures.dat: secundaria {SLOT_SRC} "
                      f"({src_sec[:8].hex()}…) copiada al {SLOT_DST} (363 B); "
                      f"primaria intacta ({md5(d[SLOT_DST*CRE_BLOCK:(SLOT_DST+1)*CRE_BLOCK])[:8]})")

    # ---------- 3) creaturebook.xml: entrada 8156 ----------
    if os.path.exists(CREBOOK) and b'ItemID="8156"' in open(CREBOOK, "rb").read():
        report.append("[3] creaturebook.xml ya tiene la entrada 8156")
    else:
        backup(CREBOOK)
        xml = open(CREBOOK, "rb").read()
        # insertar antes de la línea del 8103, con el mismo estilo de línea
        eol = b"\r\n" if b"\r\n" in xml else b"\n"
        marker = BOOK_LINE_SRC if BOOK_LINE_SRC in xml else b'ItemID="8103"'
        if marker not in xml:
            print(f"ABORTA: no encontré el marcador 8103 en creaturebook.xml"); return 1
        i = xml.find(marker)
        ls = xml.rfind(b"\n", 0, i) + 1
        line = BOOK_LINE_DST + eol
        new = xml[:ls] + line + xml[ls:]
        open(CREBOOK, "wb").write(new)
        report.append(f"[3] creaturebook.xml: <Creature ItemID=\"8156\" /> insertada "
                      f"junto a la del 8103 (eol {'CRLF' if eol == chr(13).encode()+chr(10).encode() else 'LF'})")

    # ---------- 4) npceffect/156.xml (corona) ----------
    src = os.path.join(NPCEFF, f"{SLOT_SRC}.xml")
    dst = os.path.join(NPCEFF, f"{SLOT_DST}.xml")
    if os.path.exists(dst):
        report.append(f"[4] ya existe {dst}")
    elif os.path.isfile(src):
        shutil.copy2(src, dst)
        report.append(f"[4] npceffect/{SLOT_DST}.xml = copia del {SLOT_SRC}.xml "
                      f"(efecto corona, copia exacta)")
    else:
        report.append("[4] AVISO: no hay npceffect/103.xml que copiar (se omite)")

    print("\n".join(report))
    print()
    print("-- VERIFICA la fila en la BD en vivo (si falta, el SERVER rechaza el equip):")
    print("   SELECT id,type,Class,level FROM iteminfo WHERE id=8156;")
    print("   INSERT INTO iteminfo (id,type,Class,level,shop,gold,cash,hit1,hit2,hit3,hit4,chit,ap,hp,maxcp,power) VALUES (8156,8,63,1,2,0,4000,0,0,0,0,0,0,0,0,0);")
    print("-- si el world.log dice \"0x31 objeto incompatible con slot activo\" = falta la fila;")
    print("-- tras aplicar: reiniciar el World y approve-fingerprint si el login la pide")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
