#!/usr/bin/env python3
"""
MonitorRix v4 — generador a partir del v3 (ASCII+BOM, del zip v20).

Parches v4 (S41b, tras el crash 00:35 de v20):
  P1  struct MODULEENTRY32W COMPLETO con szModule[256] + szExePath[260]:
      era el bug real de la enumeracion (dwSize quedaba corto y
      Module32FirstW fallaba silencioso -> 6 filas WoW64 en el CSV).
  P2  List() devuelve szExePath (ruta) + modBaseSize.
  P3  guard de error de snapshot con comentario GetLastError.
  P4-P5  Get-ModuleRows: fusion Toolhelp32 (vivo) + DISCO (red de seguridad):
      aunque la enumeracion en vivo falle, el MD5 de las DLL criticas
      del Bin queda en el CSV (atribucion de crashes). Base='(en disco)'.
  P6  tabla MD5 + v21 (D44561F8...) marcando v20 como la que CRASHA
      (#UD 0xC000001D @ 0x9a99fa) + vigilancia Engine.dll/GameMP.dll.
  P7  INFORME: MD5 de EntitiesMP/Engine/GameMP/GameGUIMP al morir
      (script:dllMd5Snapshot).
  P8  captura dllMd5Snapshot al arrancar rix.exe.
  P9  version del script v4.
  P10 mapeo RVA del crash a la region de stubs (0x9a9800/0x9a9900) +
      explicacion de 0xC000001D = encoding x87 invalido.
  P11 wait-loop: esperar enumeracion VIVA (Base real) hasta 90 s aunque
      la fila del disco ya exista.

Escribesalida ASCII + BOM UTF-8 (regla #58).
"""
import sys, codecs

SRC = '/tmp/monv3/MonitorRix-v2/MonitorRix.ps1'
DST = '/home/z/my-project/download/MonitorRix-v2/MonitorRix.ps1'

src = open(SRC, encoding='utf-8-sig').read()

# ---------- P1: struct completo ----------
old = '''        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=256)]
        public string szModulePath;
    }'''
new = '''        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=256)]
        public string szModule;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)]
        public string szExePath;
    }'''
assert old in src, 'P1'
src = src.replace(old, new)

# ---------- P2: List() con szExePath + modBaseSize ----------
old = '''                outl.Add(new string[] {
                    me.szModulePath,
                    me.modBaseAddr.ToString("X"),
                    me.th32ProcessID.ToString()
                });'''
new = '''                outl.Add(new string[] {
                    me.szExePath,
                    me.modBaseAddr.ToString("X"),
                    me.th32ProcessID.ToString(),
                    me.modBaseSize.ToString()
                });'''
assert old in src, 'P2'
src = src.replace(old, new)

# ---------- P3: comentario GetLastError ----------
old = '''        if (snap == IntPtr.Zero || snap == (IntPtr)(-1)) return outl;'''
new = '''        if (snap == IntPtr.Zero || snap == (IntPtr)(-1)) return outl;  // error en GetLastError()'''
assert old in src, 'P3'
src = src.replace(old, new)

# ---------- P4: encabezado de Get-ModuleRows ----------
old = '''function Get-ModuleRows {
    param([System.Diagnostics.Process]$proc)
    $rows = @()
    try {
        # 1) Toolhelp32: SI ve los modulos 32-bit dentro del proceso WoW64
        $mods = [ModEnum]::List([uint32]$proc.Id)'''
new = '''function Get-ModuleRows {
    param([System.Diagnostics.Process]$proc)
    $rows = @()
    try {
        # 1) Toolhelp32: SI ve los modulos 32-bit dentro del proceso WoW64
        #    (struct completo v4: dwSize correcto; v3 fallaba silencioso)
        $mods = [ModEnum]::List([uint32]$proc.Id)'''
assert old in src, 'P4'
src = src.replace(old, new)

# ---------- P5: red de seguridad del DISCO ----------
old = '''    } catch { return $null }
    return $rows
}

function Save-ModuleSnapshot {'''
new = '''    } catch { return $null }

    # 3) red de seguridad v4: DLL criticas DIRECTO DEL DISCO (Bin\\).
    #    Aunque la enumeracion en vivo falle, el MD5 queda en el CSV:
    #    con eso atribuimos el crash a la version que toca.
    if ($proc -and $proc.Path) {
        $bin = Split-Path -Parent $proc.Path
        $criticas = @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll',
                      'UIToolKit.dll','KeyHook.dll','Buddy2.dll','libtcmalloc_minimal.dll')
        foreach ($dll in $criticas) {
            $p = Join-Path $bin $dll
            if (Test-Path -LiteralPath $p) {
                $md5 = ''
                try { $md5 = (Get-FileHash -LiteralPath $p -Algorithm MD5 -ErrorAction Stop).Hash } catch { $md5 = '(sin acceso)' }
                $ver = ''
                try { $ver = ([System.Diagnostics.FileVersionInfo]::GetVersionInfo($p)).FileVersion } catch { }
                if (-not ($rows | Where-Object { $_.Modulo -ieq $dll })) {
                    $rows += [pscustomobject]@{
                        Modulo    = $dll
                        Ruta      = $p
                        Version   = $ver
                        Base      = '(en disco)'
                        MD5       = $md5
                    }
                }
            }
        }
    }
    return $rows
}

function Save-ModuleSnapshot {'''
assert old in src, 'P5'
src = src.replace(old, new)

# ---------- P6: tabla MD5 con v21 + vigilancia Engine.dll ----------
old = """    $mapa = @{
        '43DC18F32B405A2D46F654C37F4DEF71' = 'v20 (S41: snapshot de victimas) <-- ACTUAL'
        '13F116E5EA00C458591AACBE4DF78C9B' = 'v19 (S40: box per-eje + capacity)'
        '7D595D5871A1371B8A94DBA8BA4B280F' = 'v18 (S39: guard spawn-zone)'
        'CAC0B11DE9986A3EE7CC295C9FE08401' = 'v19-beta (capacity sin box fix)'
        '9D29238984A36D5D62888AAE39F4046C' = 'v4 (S23, id 1216)'
        '9B20BC25A930F6F6542E401AB4C4B446' = 'v5 (S25, donante)'
        'CD967EC6E02E5C962D765A75D2705101' = 'v3 (S22, id 32011)'
    }"""
new = """    $mapa = @{
        'D44561F8BE255ACEB211D0AC7E0D6CBD' = 'v21 (S41b: encodings fcomip/fsubrp) <-- ACTUAL'
        '43DC18F32B405A2D46F654C37F4DEF71' = 'v20 (S41) - CRASHA: #UD 0xC000001D @ 0x9a99fa'
        '13F116E5EA00C458591AACBE4DF78C9B' = 'v19 (S40: box per-eje + capacity)'
        '7D595D5871A1371B8A94DBA8BA4B280F' = 'v18 (S39: guard spawn-zone)'
        'CAC0B11DE9986A3EE7CC295C9FE08401' = 'v19-beta (capacity sin box fix)'
        '9D29238984A36D5D62888AAE39F4046C' = 'v4 (S23, id 1216)'
        '9B20BC25A930F6F6542E401AB4C4B446' = 'v5 (S25, donante)'
        'CD967EC6E02E5C962D765A75D2705101' = 'v3 (S22, id 32011)'
    }"""
assert old in src, 'P6'
src = src.replace(old, new)

old = """    foreach ($e in $ent) {
        $k = ($e.MD5 -replace '-', '')
        if ($mapa.ContainsKey($k)) { Log ("-> esa entitiesmp.dll es la {0}" -f $mapa[$k]) }
        else { Log "-> MD5 de entitiesmp.dll NO esta en la tabla: $k (mandalo para identificarla)" }
    }
}"""
new = """    foreach ($e in $ent) {
        $k = ($e.MD5 -replace '-', '')
        if ($mapa.ContainsKey($k)) { Log ("-> esa entitiesmp.dll es la {0}" -f $mapa[$k]) }
        else { Log "-> MD5 de entitiesmp.dll NO esta en la tabla: $k (mandalo para identificarla)" }
    }
    # Vigilancia v4 de Engine.dll y GameMP.dll (motor nativo):
    $eng = $rows | Where-Object { $_.Modulo -ieq 'Engine.dll' }
    if ($eng) {
        Log ("DLL EN JUEGO: {0}  MD5 {1}  Base {2} (motor nativo)" -f $eng.Ruta, $eng.MD5, $eng.Base)
    } else {
        Log 'AVISO: Engine.dll no aparece en la enumeracion (revisala en el CSV).'
    }
}"""
assert old in src, 'P6b'
src = src.replace(old, new)

# ---------- P7: MD5 criticas en el INFORME ----------
old = """    if ($modCulpa) {
        $lines += "Modulo culpable (WER): $modCulpa\""""
new = """    # MD5 de las DLL criticas al morir (atribucion de version):
    $lines += "DLL en juego al morir (MD5 del Bin):"
    if ($script:dllMd5Snapshot) {
        foreach ($k in @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll')) {
            $v = $script:dllMd5Snapshot[$k]
            if ($v) { $lines += "  $k : $v" }
        }
    } else {
        $lines += "  (no capturado: el proceso no arranco bajo vigilancia)"
    }
    $lines += ""
    if ($modCulpa) {
        $lines += "Modulo culpable (WER): $modCulpa\""""
assert old in src, 'P7'
src = src.replace(old, new)

# ---------- P8: dllMd5Snapshot al arrancar ----------
old = """                Log "Volcando los modulos cargados (con MD5)..."
                Save-ModuleSnapshot -proc $p -destCsv (Join-Path $outDir ("modulos_pid$($p.Id).csv"))"""
new = """                Log "Volcando los modulos cargados (con MD5)..."
                Save-ModuleSnapshot -proc $p -destCsv (Join-Path $outDir ("modulos_pid$($p.Id).csv"))
                # MD5 de las criticas para el informe post-mortem:
                $script:dllMd5Snapshot = @{}
                if ($p.Path) {
                    $bin = Split-Path -Parent $p.Path
                    foreach ($dll in @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll')) {
                        $pf = Join-Path $bin $dll
                        if (Test-Path -LiteralPath $pf) {
                            try { $script:dllMd5Snapshot[$dll] = (Get-FileHash -LiteralPath $pf -Algorithm MD5 -ErrorAction Stop).Hash } catch { $script:dllMd5Snapshot[$dll] = '(sin acceso)' }
                        } else { $script:dllMd5Snapshot[$dll] = '(no existe en Bin)' }
                    }
                }"""
assert old in src, 'P8'
src = src.replace(old, new)

# ---------- P9: version ----------
old = """#  MonitorRix.ps1  -  Kit de monitoreo y diagnostico de rix.exe
#  Sesion S26 (2026-12-03). Companero: MONITOR_RIX.bat"""
new = """#  MonitorRix.ps1  -  Kit de monitoreo y diagnostico de rix.exe
#  v4 (S41b): struct Toolhelp32 completo (szExePath) + MD5 del disco
#  + Engine.dll vigilada + tabla v21. Companero: MONITOR_RIX.bat"""
assert old in src, 'P9'
src = src.replace(old, new)

# ---------- P10: mapeo RVA + explicacion 0xC000001D ----------
old = """        if ($modCulpa -match 'entitiesmp') {
            $lines += ""
            $lines += ">>> El crash esta DENTRO de entitiesmp.dll (NUESTRO parche)."
            $lines += ">>> RVA aproximado del fallo = $faultOff (offset desde la base del modulo)."
        } elseif ($modCulpa -match 'engine') {"""
new = """        if ($modCulpa -match 'entitiesmp') {
            $lines += ""
            $lines += ">>> El crash esta DENTRO de entitiesmp.dll (NUESTRO parche)."
            $lines += ">>> RVA aproximado del fallo = $faultOff (offset desde la base del modulo)."
            $offN = 0
            try { $offN = [Convert]::ToInt64(($faultOff -replace '^0x',''), 16) } catch { }
            if ($offN -ge 0x9a9800 -and $offN -lt 0x9a9b40) {
                $lines += ">>> ESE RVA CAE EN NUESTRO STUB (.exp2 0x9a9800-0x9a9b40):"
                $lines += ">>>   0x9a9800 = hitbox aerea v13 | 0x9a9900 = bucle de dano v14-v21"
            }
            if ($excCode -match 'c000001d') {
                $lines += ">>> 0xC000001D = INSTRUCCION ILEGAL: encoding x87 invalido en el stub"
                $lines += ">>> (v20 tenia fcomip mal codificado en 0x9a99fa; v21 lo corrige)."
            }
        } elseif ($modCulpa -match 'engine') {"""
assert old in src, 'P10'
src = src.replace(old, new)

# ---------- P11: wait-loop a enumeracion VIVA ----------
old = """    while (-not ($rows | Where-Object { $_.Modulo -like '*entitiesmp*' })) {"""
new = """    # v4: la fila del DISCO (Base '(en disco)') llega al instante; esperamos
    # la enumeracion VIVA (Base real de ASLR, util para leer el dump):
    while ($true) {
        $vivo = $rows | Where-Object { $_.Modulo -like '*entitiesmp*' -and $_.Base -ne '(en disco)' }
        if ($vivo) { break }"""
assert old in src, 'P11'
src = src.replace(old, new)

open(DST, 'wb').write(codecs.BOM_UTF8 + src.encode('ascii'))

# ---------- validacion ----------
raw = open(DST, 'rb').read()
assert raw[:3] == codecs.BOM_UTF8
assert all(b < 128 for b in raw[3:]), 'no-ASCII!'
import re
out = re.sub(r'(?s)Add-Type -TypeDefinition @"(.*?)"@(\s*#.*\n)*', '', src)
out = out.replace('`n', '\n')
out = re.sub(r'"(?:[^"`]|\n|.)*?"', '""', out)
out = re.sub(r"'[^']*'", "''", out)
out = re.sub(r'#.*', '', out)
bal_brace = out.count('{') - out.count('}')
bal_paren = out.count('(') - out.count(')')
print(f'v4 generado: {len(raw)} bytes | BOM OK | ASCII puro | {{}} balance {bal_brace} | () balance {bal_paren}')
for pat in ('szExePath', 'SizeConst=260', 'D44561F8BE255ACEB211D0AC7E0D6CBD',
            'dllMd5Snapshot', '0x9a9800', 'c000001d', 'Engine.dll', '(en disco)'):
    assert pat in open(DST, encoding='utf-8-sig').read(), f'falta {pat}'
print('marcos clave: todos presentes')
assert bal_brace == 0 and bal_paren == 0, 'BALANCE ROTO'
print('MonitorRix v4 OK')
