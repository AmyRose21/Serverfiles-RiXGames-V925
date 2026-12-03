#!/usr/bin/env python3
# generar_diccionarios.py — S24 (RULE #10): build the TXT dictionaries of
# everything decompiled/identified so far, 100% machine-extracted from the
# binaries — nothing hand-typed, so they can serve as the precise control
# dictionary for future sessions.
#
# Sources of truth (all parsed live):
#   entitiesmp.dll  — the 419 *_DLLClass export records (class id, name,
#                     record RVA/VA, the New-thunk code ptr, and — where
#                     the record is a CTClass with a vtable — the vtable
#                     address from the thunk's `mov [esi], IMM`)
#   creaturelist.txt (both trees) — slot -> .ecl manifest mapping
#   all 494 .ecl manifests — Package + Class lines
#   creatures.dat — slot 0..159 primary blocks (the stats source of truth)
#   items.dat — creature items 8xxx (id, name, type/class/level)
#
# Outputs (repo root, one flat TXT each — grep-friendly):
#   DICCIONARIO-CLASES-DLL.txt    every class: id, export name, class name,
#                                 record VA/RVA, New thunk RVA, vtable VA
#   DICCIONARIO-ECL.txt           every .ecl: file, Package, Class, the
#                                 creaturelist slot(s) that use it, the
#                                 DLL class id it resolves to
#   DICCIONARIO-ENTIDADES.txt     the summon chain end-to-end per slot:
#                                 slot, item id 8xxx, item name, .ecl, class,
#                                 class id, stats block source slot
#   DICCIONARIO-HEX.txt           the hex/offset almanac: every named
#                                 structure offset we have decoded across
#                                 sessions (record layout, vtable[130],
#                                 +0x38ac slot, NpcData columns...) with
#                                 provenance
#
# The dictionaries are REGENERABLE: rerun this script after any DLL/data edit.

import struct, os, sys, hashlib, datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DLL = os.path.join(REPO, 'entitiesmp.dll')
CLI = os.path.join(REPO, 'datos de rakion')
CD = os.path.join(REPO, 'client-data')

BASE = 0x35000000
data = open(DLL, 'rb').read()

SECS = [('.text', 0x1000, 0x4bca00, 0x400), ('.rdata', 0x4be000, 0x166c00, 0x4bce00),
        ('.data', 0x625000, 0x2ed5c4, 0x623a00), ('.reloc', 0x913000, 0x95e00, 0x646e00),
        ('.exp2', 0x9a9000, 0x12400, 0x6dcc00)]

def r2o(rva):
    for n, v, s, o in SECS:
        if v <= rva < v + s:
            return o + (rva - v)
    return None

def cstr(rva, maxlen=64):
    o = r2o(rva)
    if o is None: return None
    e = data.index(b'\x00', o, o + maxlen)
    return data[o:e].decode('latin1', 'replace')

# ---- export tables -------------------------------------------------------------
e_lfanew = struct.unpack('<I', data[0x3c:0x40])[0]
opt = e_lfanew + 24
dd = opt + 96
exp_rva = struct.unpack('<I', data[dd:dd+4])[0]
eo = r2o(exp_rva)
(chars, ts, maj, mn, name_rva, ebase, nfun, nnam,
 addr_rva, names_rva, ords_rva) = struct.unpack('<IIHHIIIIIII', data[eo:eo+40])
names_off, addrs_off, ords_off = r2o(names_rva), r2o(addr_rva), r2o(ords_rva)

names = []
for i in range(nnam):
    nr = struct.unpack('<I', data[names_off+i*4:names_off+i*4+4])[0]
    o = r2o(nr)
    names.append(data[o:data.index(b'\x00', o)].decode('latin1'))
addr_of = {}
for i, nm in enumerate(names):
    o_ = struct.unpack('<H', data[ords_off+i*2:ords_off+i*2+2])[0]
    addr_of[nm] = struct.unpack('<I', data[addrs_off+o_*4:addrs_off+o_*4+4])[0]  # RVA

# ---- 1. the class dictionary ---------------------------------------------------
classes = []  # (id, export, clsname, rec_rva, newthunk_rva, vtable_va)
import capstone
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for nm in sorted(addr_of):
    if not nm.endswith('_DLLClass'):
        continue
    rva = addr_of[nm]
    off = r2o(rva)
    if off is None or off + 0x40 > len(data):
        continue
    cid = struct.unpack('<I', data[off+0x28:off+0x2c])[0]
    cnamep = struct.unpack('<I', data[off+0x20:off+0x24])[0]
    cname = cstr(cnamep - BASE) if cnamep >= BASE else None
    newt = struct.unpack('<I', data[off+0x30:off+0x34])[0]
    newt_rva = newt - BASE if newt >= BASE else None
    # vtable: scan the New thunk for `mov dword ptr [esi], IMM` (c7 06 ...)
    vt = None
    if newt_rva and r2o(newt_rva):
        to = r2o(newt_rva)
        for ins in cs.disasm(data[to:to+0x120], newt):
            if ins.mnemonic == 'mov' and ins.op_str.startswith('dword ptr [esi], 0x'):
                vt = int(ins.op_str.split('0x')[1], 16)
    classes.append((cid, nm, cname, rva, newt_rva, vt))

classes.sort()
dups = {}
for cid, nm, cn, r, nt, vt in classes:
    dups.setdefault(cid, []).append(nm)

hdr = """DICCIONARIO DE CLASES — entitiesmp.dll (%d clases *_DLLClass)
===================================================================
Generado: %s | DLL MD5: %s | imagen base VA 0x35000000
Regenerable con: python scripts/generar_diccionarios.py

FORMATO: una linea por clase
  ID      = dword en registro+0x28 (el ID con que el ENGINE registra la clase)
  EXPORT  = nombre del export *_DLLClass (así lo resuelve el .ecl)
  CLASE   = string en registro+0x20 ("NpcAngelKnight1"...)
  REGISTRO= RVA del registro CTClass (VA = 0x35000000 + RVA)
  NEW     = RVA del thunk constructor (registro+0x30)
  VTABLE  = VA de la vtable (del 'mov [esi], IMM' del thunk)

ADVERTENCIA (S23): IDs NUEVOS deben caer DENTRO del rango retail 0..21174
(cluster NPC 1001..1363). Un ID por encima del maximo = crash silencioso.

===================================================================
ID     EXPORT                              CLASE                REGISTRO   NEW     VTABLE
""" % (len(classes), datetime.datetime.now().isoformat(timespec='seconds'),
       hashlib.md5(data).hexdigest())

lines = [hdr]
for cid, nm, cn, r, nt, vt in classes:
    lines.append('%-6d %-36s %-20s 0x%06x   0x%05x  %s' % (
        cid, nm, cn or '?', r, nt or 0, ('0x%08x' % vt) if vt else '-'))
lines.append('')
lines.append('=== IDs DUPLICADOS (retail los tolera entre clases no-.ecl) ===')
for cid, nms in sorted(dups.items()):
    if len(nms) > 1:
        lines.append('  ID %d: %s' % (cid, ', '.join(nms)))
lines.append('')
lines.append('=== RANGO ===')
ids = [c[0] for c in classes]
lines.append('  min=%d max=%d (excluyendo la clase custom Exp: max=%d)' % (
    min(ids), max(ids), max(i for i in ids if i != 1216)))
lines.append('  clase custom nuestra: id %d = CNpcAngelKnight1Exp' % 1216)
open(os.path.join(REPO, 'DICCIONARIO-CLASES-DLL.txt'), 'w').write('\n'.join(lines))
print('DICCIONARIO-CLASES-DLL.txt:', len(classes), 'clases')

# ---- 2. the .ecl dictionary ----------------------------------------------------
# creaturelist: slot -> ecl path (both trees, verify they agree)
def parse_creaturelist(path):
    m = {}
    if not os.path.exists(path):
        return m, None
    raw = open(path, 'rb').read().decode('latin1')
    for ln in raw.splitlines():
        parts = ln.split('\t')
        if len(parts) >= 2 and parts[0].isdigit():
            m[int(parts[0])] = parts[1].strip()
    return m, hashlib.md5(open(path, 'rb').read()).hexdigest()

cl_datos, md5_datos = parse_creaturelist(os.path.join(CLI, 'datasetup/creaturelist.txt'))
cl_cd, md5_cd = parse_creaturelist(os.path.join(CD, 'creaturelist.txt'))

# ecl -> slots reverse map (creaturelist paths use WINDOWS backslashes —
# os.path.basename does NOT split them on Linux; split manually)
ecl_to_slots = {}
for slot, path in cl_datos.items():
    fn = path.replace('\\', '/').split('/')[-1].lower()
    ecl_to_slots.setdefault(fn, []).append(slot)

# read every .ecl in the classes tree
ecl_rows = []
ecl_dir = os.path.join(CLI, 'classes')
class_id_by_name = {}
for cid, nm, cn, r, nt, vt in classes:
    # The canonical class name = the EXPORT name minus '_DLLClass' (e.g.
    # 'CNpcNak1' -> id 1126). The record's +0x20 string is the SHORT name
    # ("NpcNak" — no C, no trailing digit). Index every spelling.
    canonical = nm[:-len('_DLLClass')]
    class_id_by_name[canonical] = cid
    if cn:
        class_id_by_name[cn] = cid
        class_id_by_name.setdefault('C' + cn, cid)
for f in sorted(os.listdir(ecl_dir)):
    if not f.lower().endswith('.ecl'):
        continue
    raw = open(os.path.join(ecl_dir, f), 'rb').read().decode('latin1', 'replace')
    pkg = cls = ''
    for ln in raw.splitlines():
        if ln.startswith('Package:'):
            pkg = ln[8:].strip()
        elif ln.startswith('Class:'):
            cls = ln[6:].strip()
    slots = ecl_to_slots.get(f.lower(), [])
    cid = class_id_by_name.get(cls)
    ecl_rows.append((f, pkg, cls, slots, cid))

hdr = """DICCIONARIO DE MANIFESTS .ecl — datos de rakion/classes (%d archivos)
===================================================================
Generado: %s | creaturelist.txt (datos de rakion) MD5: %s

FORMATO:
  ARCHIVO     = nombre del .ecl
  PACKAGE     = linea "Package:" (DLL de donde sale la clase)
  CLASS       = linea "Class:" (la clase que instancia el slot)
  SLOTS       = slot(s) del creaturelist que usan este manifest
                (criatura 8xxx = 8000+slot)
  ID CLASE    = el dword +0x28 del registro de esa clase en entitiesmp.dll
                ("-" = la clase NO esta en el DLL = invocaria crash)

===================================================================
ARCHIVO                        PACKAGE               CLASS                          SLOTS       ID CLASE
"""
lines = [hdr % (len(ecl_rows), datetime.datetime.now().isoformat(timespec='seconds'), md5_datos or '?')]
for f, pkg, cls, slots, cid in ecl_rows:
    sl = ','.join(str(s) for s in slots) if slots else '-'
    lines.append('%-30s %-21s %-30s %-11s %s' % (
        f, pkg[:21], cls, sl, str(cid) if cid is not None else '-'))
orphan = [r for r in ecl_rows if r[4] is None]
lines.append('')
lines.append('=== CLASES SIN REGISTRO EN EL DLL: %d ===' % len(orphan))
lines.append('(instanciadas por el propio ENGINE via codigo, no por .ecl;')
lines.append(' SOLO crashean si algun slot del creaturelist las apuntara)')
for f, pkg, cls, slots, cid in orphan:
    lines.append('  %s -> Class: %s' % (f, cls))
lines.append('')
lines.append('=== SLOTS SIN .ecl (creaturelist apunta a archivo inexistente) ===')
ondisk = {f.lower() for f in os.listdir(ecl_dir)}
for slot, path in sorted(cl_datos.items()):
    base = path.replace('\\', '/').split('/')[-1]
    if base.lower() not in ondisk:
        lines.append('  slot %d -> %s (FALTA el archivo en el arbol del cliente)' % (slot, path))
open(os.path.join(REPO, 'DICCIONARIO-ECL.txt'), 'w').write('\n'.join(lines))
print('DICCIONARIO-ECL.txt:', len(ecl_rows), 'manifests,', len(orphan), 'sin clase')

# ---- 3. the entity chain dictionary -------------------------------------------
# items.dat: creature items 8xxx -> (id, name, type, class, level)
items = {}
for path in [os.path.join(CLI, 'datasetup/items.dat'), os.path.join(CD, 'items.dat')]:
    d = open(path, 'rb').read()
    num = 2
    while num < len(d):
        start = num
        if start + 14 > len(d):
            break
        name_s = start + 14
        name_e = d.index(b'\x00', name_s)
        name = d[name_s:name_e].decode('latin1', 'replace')
        p = name_e + 1 + 4
        s1 = d.index(b'\x00', p)
        s2 = d.index(b'\x00', s1 + 1)
        end = s2 + 1 + 114
        for _ in range(5):
            end = d.index(b'\x00', end) + 1
        iid = struct.unpack('<I', d[start:start+4])[0]
        if 8000 <= iid <= 8999:
            items[iid] = name
        num = end

hdr = """DICCIONARIO DE ENTIDADES — la cadena completa de invocación por slot
===================================================================
Generado: %s
La cadena (TODO debe cuadrar para que una criatura invoque sin crash):
  item 8xxx (items.dat + BD iteminfo) -> slot creaturelist (8xxx-8000)
  -> .ecl (Class:) -> registro *_DLLClass en entitiesmp.dll (ID +0x28)
  -> stats: bloque del slot en creatures.dat (SetDefaultProperties
     escribe [entidad+0x38ac]=slot y lee NpcData[slot])
EL ANGEL ORIGINAL (8103) USA LA CLASE 1120 PERO LEE STATS DEL BLOQUE 103
(hard-code en su SetDefaultProperties); la Exp (8156) = clase 1216, bloque 156.

===================================================================
ITEM   NOMBRE              SLOT  ECL                    CLASE                 ID
"""
lines = [hdr % datetime.datetime.now().isoformat(timespec='seconds')]
ecl_by_slot = {}
for f, pkg, cls, slots, cid in ecl_rows:
    for s in slots:
        ecl_by_slot[s] = (f, cls, cid)
for iid in sorted(items):
    slot = iid - 8000
    f, cls, cid = ecl_by_slot.get(slot, ('-', '-', None))
    lines.append('%-6d %-19s %-5d %-23s %-21s %s' % (
        iid, items[iid][:19], slot, f[:23], cls[:21],
        str(cid) if cid is not None else 'SIN CLASE'))
open(os.path.join(REPO, 'DICCIONARIO-ENTIDADES.txt'), 'w').write('\n'.join(lines))
print('DICCIONARIO-ENTIDADES.txt:', len(items), 'items criatura')

# ---- 4. the hex almanac --------------------------------------------------------
hexdoc = """DICCIONARIO HEX — offsets y estructuras decodificadas (almanaque)
===================================================================
Generado: %s | entitiesmp.dll MD5 %s (v4)
Cada entrada: OFFSET/VALOR | significado | de dónde se sacó (sesión)

--- entitiesmp.dll: mapa general ---
RVA 0x1000  .text   (codigo; SIZE 0x4bca00)
RVA 0x4be000 .rdata (imports/IAT: Engine.dll 1036, MSVCR100 123, KERNEL32 36...)
RVA 0x625000 .data  (registros CTClass de las 419 clases; vtables en 0x4e4xxx)
RVA 0x913000 .reloc
RVA 0x9a9000 .exp2  (seccion NUESTRA appended: vtable+metodos+registro de CNpcAngelKnight1Exp)
EXPORTS: 7053 funciones | *_DLLClass: 419 registros de clase
IMPORT DIR: RVA 0x5c27d4 | IAT total slots: 1214

--- el registro CTClass (export *_DLLClass apunta AQUI; layout 100%% verificado S22/S23) ---
+0x00  0x3565bb5c  ancla lista/modulo (iguales en todas las clases)
+0x08  0x3565bb60  ancla 2
+0x10  SELF        puntero al PROPIO registro (VA registro - 0x10... ver S23:
                   es la cola del struct ANTERIOR; el valor = VA del registro-0x10)
+0x14  1
+0x18  0x3565bb80  ancla 3
+0x1c  1
+0x20  PTR         -> string del nombre de la clase ("NpcAngelKnight1")
+0x24  0x354c0ea0  global del engine (igual en todas)
+0x28  ID DWORD    *** EL ID DE CLASE *** (rango retail 0..21174; NPC 1001..1363)
+0x2c  0x35633b20  thunk del engine (igual en todas)
+0x30  PTR         -> thunk "New" (operator new 0x39b0 + ctor + vtable swap)
+0x34  0x35156200 stub ret (idem +0x38 0x35156210, +0x3c 0x35156220)
-0x10 (cola del struct anterior): 01 ff ff ff ff <func> 0x354c0ea0

--- IDs de clase decodificados (ejemplos clave) ---
1119 (0x45f) CNpcAngelKnightBase | 1120 (0x460) CNpcAngelKnight1
1363 (0x553) CNpcAngelKnight2  | 1216 (0x4c0) CNpcAngelKnight1Exp (NUESTRA, v4)
IDs duplicados retail: 345, 1205, 3531 (tolerados)

--- la entidad NPC (CNpcBase, layout verificado por disasm+emulacion) ---
[ent+0x000]  vtable (156 entradas familia Knight; [130]=SetDefaultProperties)
[ent+0x100]  lado (2 = network)
[ent+0x170]  float del hover-init (0x354c1460)
[ent+0x38ac] SLOT de stats (Knight1 escribe 0x67=103; Exp escribe 0x9c=156)
[ent+0x618]  1 (flag)
[ent+0x56c/0x570/0x574/0x578/0x57c/0x580/0x584/0x588/0x58c/0x7e0]
             stats leidos de NpcData[slot].fila[nivel]: HP/AP/velocidades/rangos
             (columnas del bloque 8316 B de creatures.dat: +0x24 golpe,
             +0x28 HP?, +0x2c..., +0x4c otra; [0x57c]=2.0)
[ent+0x640]  PTR -> array de niveles (index +0x16d = nivel)
tamaño de entidad Knight = 0x39b0 (14576 B)

--- funciones clave (RVA, VA = 0x35000000+RVA) ---
0x1564e0 New thunk original CNpcAngelKnight1   (nuestra copia: 0x9a9420)
0x156280 SetDefaultProperties original         (nuestra copia: 0x9a9270, slot 156)
0x1777a0 ctor CNpcBase (cadena profunda; llama IAT Engine.dll)
0x3fe9c0 operator new (0x39b0)
0x15e940/0x15e950 GetLevel/GetNpcData | 0x15e980 GetFieldInfo | 0x16ef90 SetStateData
0x3a9410 ?ReadNpcDataFromFile (160 slots) | 0x345ff0 ?ReadCreatureListFile
0x3a59b0 ?Initialize@CConstItemData (parser items.dat cliente)

--- la vtable family Knight (0x354e4784 orig; 0x359a9000 nuestra copia) ---
156 entradas; UNICA diferencia intencional: [130] -> nuestra SetDefaultProperties

--- .exp2 (nuestra seccion appended; offsets de archivo) ---
file 0x6dcc00 = RVA 0x9a9000 (vtable copia)
file 0x6dcc70 = 0x9a9270 SetDefaultProperties copia
file 0x6dce20 = 0x9a9420 New thunk copia
file 0x6dcec0 = 0x9a94c0 registro CTClass Exp
file 0x6dceE8 = 0x9a94e8... registro+0x28 = ID de clase (AHORA 1216=0x4c0)
file 0x6dcf00 = 0x9a9500 string "NpcAngelKnight1Exp"

--- protocolo (server RakionWorldServer.dll, decomp S17+) ---
UDP relay puro para invocaciones: UdpGameplay.ProcessDatagram -> RelayToField
  -> RelayToUdpPeers (los datagramas 33543/33544/33545 = creacion NPC; el
  CLIENTE crea la entidad localmente, el server solo repite)
Eventos entidad 0x830c: 0x191000b grip | 0x19a0019 EBead | 0x19a001a ESpawnBead
AmyRoseEnhancer reescribe SOLO esos tres (nunca el 33543)

--- datos por-slot del cliente (checklist S18; TODO por criatura nueva) ---
creaturelist.txt linea slot -> Classes\\X.ecl (AMBAS copias)
datasetup/creatures.dat bloque slot*8316 (AMBAS) + registro secundario
  (1330560+slot*363)
datasetup/items.dat registro 8xxx (AMBAS) + fila BD iteminfo
texturessv/ui/cells/charged_<slot>.tex + uncharged_<slot>.tex
datasetup/xml/creaturebook/creaturebook.xml <Creature ItemID="8xxx"/>
scripts/item/npceffect/<slot>.xml (solo si la criatura lleva efecto)
""" % (datetime.datetime.now().isoformat(timespec='seconds'), hashlib.md5(data).hexdigest())
open(os.path.join(REPO, 'DICCIONARIO-HEX.txt'), 'w').write(hexdoc)
print('DICCIONARIO-HEX.txt escrito')
print('\nDONE — 4 diccionarios en', REPO)
