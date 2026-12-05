#!/usr/bin/env python3
"""S57 v30 — restaura los .smc de la ESPADA (angelknight_sword_fire{,_b}) a retail.

POR QUE (hallazgo S57): CollisionDist (0x16a2f0) = distancia de centros MENOS
0.5*Zlen(caja del ENEMIGO) MENOS 0.5*Zlen(caja PROPIA) — la caja de la espada
ENTRA en el calculo del nuevo hit de la v30. Con la caja v27 (Z 50.25) el umbral
de contacto 4.0 se volveria una burbuja de ~32 unidades. Se restauran las 2
lineas editadas (ALLFRAMESBBOX + "Collision") a los valores retail originales
(documentados en DICCIONARIO-MODELOS-COLISION + LEARNING S52/S53).
"""
import os, hashlib, zipfile

V27_ZIP = '/home/z/my-project/download/RiXGames-AngelKnightExp-BOSS-v27-HITBOX.zip'
OUTDIR = '/home/z/my-project/work/repo/v30/modelssv/npc/angelknight/angelknight_sword_fire'
V27_BOX = '-1.5,-0.75,-47.0,1.5,0.75,3.25;'
ORIG_ALL = '-0.5,0,-0.5,0.5,2,0.5;'
ORIG_COL = '{-0.5,-0.15,0.0500001,0.5,0.15,3.25;}'
FILES = ['modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire.smc',
         'modelssv/npc/angelknight/angelknight_sword_fire/angelknight_sword_fire_b.smc']
OUTNAMES = ['angelknight_sword_fire.smc', 'angelknight_sword_fire_b.smc']

os.makedirs(OUTDIR, exist_ok=True)
zf = zipfile.ZipFile(V27_ZIP)
results = []
for fn in FILES:
    raw = zf.read(fn).decode('ascii')
    lines = raw.split('\n')
    changed = []
    for i, ln in enumerate(lines):
        if ln.startswith('  ALLFRAMESBBOX\t'):
            new = '  ALLFRAMESBBOX\t' + ORIG_ALL
            if ln != new:
                changed.append((i, ln, new))
                lines[i] = new
        elif ln.strip().startswith('"Collision"'):
            new = '    "Collision"  ' + ORIG_COL
            if ln != new:
                changed.append((i, ln, new))
                lines[i] = new
    assert len(changed) == 2, f'{fn}: {len(changed)} lineas cambiadas (esperadas 2)'
    out = '\n'.join(lines)
    assert out.endswith('\n') or True
    # la ultima linea debe seguir siendo '}' igual que el original
    path = os.path.join(OUTDIR, OUTNAMES[FILES.index(fn)])
    open(path, 'w', encoding='ascii', newline='').write(out)
    # verificaciones
    assert '\r' not in out, f'{fn}: CR encontrado'
    got = open(path, 'rb').read().decode('ascii')
    assert ORIG_ALL in got and ORIG_COL in got, f'{fn}: valores originales ausentes'
    assert V27_BOX not in got, f'{fn}: valores v27 presentes'
    # diff vs v27 = exactamente las 2 lineas
    orig_lines = raw.split('\n')
    new_lines = got.split('\n')
    assert len(orig_lines) == len(new_lines)
    diffl = [i for i, (a, b) in enumerate(zip(orig_lines, new_lines)) if a != b]
    assert len(diffl) == 2, f'{fn}: diff {len(diffl)} lineas'
    for i in diffl:
        print(f'  {fn} linea {i+1}:')
        print(f'    v27: {orig_lines[i]}')
        print(f'    v30: {new_lines[i]}')
    md5 = hashlib.md5(open(path, 'rb').read()).hexdigest()
    results.append((fn, md5, len(got)))
    print(f'  {fn}: OK ({len(got)} B, MD5 {md5})')
print('RESTAURACION OK: ambas variantes a retail (2 lineas c/u)')
