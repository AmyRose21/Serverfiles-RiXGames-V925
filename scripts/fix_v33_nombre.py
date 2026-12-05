#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
S60 fix_v33_nombre — renombra la criatura 8156 "AngelKnightExp" ->
"Grand Paladin Angel" en los datos. EJECUTAR cuando el usuario suba sus
archivos vivos. Toca EXACTAMENTE:

  1) items.dat (AMBAS copias: datasetup raiz + client-data)
     layout cliente (CACHE §6.16, parser ?Initialize@CConstItemData 0x3a59b0):
       [u16 id][u32 int_id][u32 ?][u32 link][name\\0][u32 ?][desc\\0][model\\0]
       [bA][bB=CLASS][bC][u32 x5][b x25 (idx13=TYPE)][u32 x7][b x3]
       [u16 x8][f32 x3][b x2][f32][b][str x5]
     archivo = [u16 sentinel 42501][records...] — el nombre es NUL-terminated
     de LONGITUD VARIABLE: el archivo se RECONSTRUYE (crece 5 bytes).
  2) datasetup/xml/creaturebook/creaturebook.xml — reemplazo del texto.

NO se toca: el .ecl (npcangelknight1exp.ecl — nombre interno invisible, lo
carga creaturelist.txt), el nombre de la clase en el DLL, ni la textura
del retrato. La BD iteminfo se re-sincroniza al boot (Catalog925 importa
items.dat y hace upsert); SQL opcional incluido en el LEEME.
"""
import hashlib, struct, sys

OLD = b"AngelKnightExp\x00"
NEW = b"Grand Paladin Angel\x00"
TARGET_ID = 8156
SENTINEL = 42501

def parse_records(data):
    """Réplica del walker del cliente: offset 0 = sentinel u16; registros desde 2."""
    assert struct.unpack("<H", data[:2])[0] == SENTINEL, "sentinel inesperado"
    recs, off = [], 2
    while off < len(data):
        start = off
        rid = struct.unpack("<H", data[off:off+2])[0]
        if rid >= SENTINEL:
            recs.append((start, off))          # registro final/sentinel-cierre
            off = len(data)
            break
        off += 2 + 4 + 4 + 4                   # id, int_id, ?, link
        nstart = off
        nend = data.index(b"\x00", off)
        name = data[nstart:nend]
        off = nend + 1
        off += 4                               # u32 ?
        off = data.index(b"\x00", off) + 1     # desc
        off = data.index(b"\x00", off) + 1     # model
        off += 1 + 1 + 1                       # bA bB bC
        off += 4*5                             # u32 x5
        off += 25                              # run25 (idx13=TYPE)
        off += 4*7 + 3                         # u32 x7 + b x3
        off += 2*8                              # u16 x8
        off += 4*3 + 2 + 4 + 1                  # f32 x3 + b x2 + f32 + b
        for _ in range(5):                     # str x5
            off = data.index(b"\x00", off) + 1
        recs.append((start, off, rid, name, nstart, nend+1))
    return recs

def rename_items(path):
    print(f"\n===== items.dat: {path} =====")
    data = open(path, "rb").read()
    print(f"MD5 actual: {hashlib.md5(data).hexdigest()}  ({len(data)} B)")
    recs = parse_records(data)
    con_id = [r for r in recs if len(r) > 4 and r[2] == TARGET_ID]
    assert len(con_id) == 1, f"registros con id {TARGET_ID}: {len(con_id)}"
    st, en, rid, name, nstart, nend = con_id[0]
    print(f"registro #{[i for i,r in enumerate(recs) if len(r)>4 and r[2]==TARGET_ID][0]+1} @ {st:#x}: "
          f"id={rid} nombre={name.decode(errors='replace')!r}")
    if name != OLD[:-1]:
        print(f"[ABORT] el nombre no es 'AngelKnightExp' (es {name!r}) — NO TOCO NADA")
        return None
    new_data = data[:nstart] + NEW + data[nend:]
    # verificación: re-parsear
    recs2 = parse_records(new_data)
    same = len(recs2) == len(recs)
    for r1, r2 in zip(recs, recs2):
        if len(r1) == 2 or len(r2) == 2:
            continue
        if r1[2] != r2[2]:
            same = False; break
    n2 = [r for r in recs2 if len(r) > 4 and r[2] == TARGET_ID][0]
    ok = same and n2[3] == NEW[:-1] and len(new_data) == len(data) + (len(NEW) - len(OLD))
    print(f"  re-parse: {len(recs2)} registros ({'==' if same else 'DIFIERE de ' + str(len(recs))}), "
          f"nuevo nombre = {n2[3].decode()!r}, tamaño {len(data)} -> {len(new_data)}")
    if not ok:
        print("[ABORT] verificación falló")
        return None
    out = path + ".v33"
    open(out, "wb").write(new_data)
    print(f"[LISTO] {out}  MD5 {hashlib.md5(new_data).hexdigest()}")
    print("  (todos los demás registros byte-idénticos; solo creció el campo nombre)")
    return out

def rename_creaturebook(path):
    print(f"\n===== creaturebook.xml: {path} =====")
    data = open(path, "rb").read()
    print(f"MD5 actual: {hashlib.md5(data).hexdigest()}  ({len(data)} B)")
    cnt = data.count(b"AngelKnightExp")
    if cnt == 0:
        print("  no aparece 'AngelKnightExp' (¿ya renombrado o usa otro nombre?) — nada que hacer")
        return None
    lines = [i+1 for i, l in enumerate(data.splitlines()) if b"AngelKnightExp" in l]
    print(f"  {cnt} ocurrencia(s) en linea(s) {lines[:10]}")
    new = data.replace(b"AngelKnightExp", b"Grand Paladin Angel")
    assert new.count(b"Grand Paladin Angel") == cnt
    out = path + ".v33"
    open(out, "wb").write(new)
    print(f"[LISTO] {out}  MD5 {hashlib.md5(new).hexdigest()}")
    return out

def check_creaturelist(path):
    print(f"\n===== creaturelist.txt (solo check): {path} =====")
    try:
        txt = open(path, "rb").read()
    except OSError as e:
        print(f"  no pude leer: {e}")
        return
    for i, l in enumerate(txt.splitlines()):
        if l.startswith(b"156 ") or b"156\t" in l[:8]:
            print(f"  linea {i+1}: {l.decode(errors='replace')!r}")
            if b"AngelKnightExp" in l:
                print("  (el nombre del .ecl es INTERNO — no hace falta renombrarlo)")
            break

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("uso: fix_v33_nombre.py <items.dat servidor> [items.dat cliente]"
              " [creaturebook.xml] [creaturelist.txt]")
        sys.exit(2)
    items, book, clist = [], None, None
    for p in sys.argv[1:]:
        low = p.lower()
        if low.endswith("items.dat"):        items.append(p)
        elif "creaturebook" in low:          book = p
        elif "creaturelist" in low:          clist = p
    done = True
    for p in items:
        done &= rename_items(p) is not None
    if book:
        done &= rename_creaturebook(book) is not None
    if clist:
        check_creaturelist(clist)
    print("\nNOTA BD: al reiniciar el World, Catalog925 importa items.dat y hace upsert de"
          " iteminfo — el nombre se sincroniza solo. Si prefieres hacerlo a mano:")
    print("  UPDATE iteminfo SET itemname='Grand Paladin Angel' WHERE itemid=8156;"
          "  (ajusta el nombre real de las columnas en tu esquema)")
    sys.exit(0 if done else 1)
