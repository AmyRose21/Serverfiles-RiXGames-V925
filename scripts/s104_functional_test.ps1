# s104_functional_test.ps1 — functional test of the v5 auto-MD5 code.
# Extracts the SHIPPED functions from MonitorRix.ps1 via AST (tests the
# exact shipped code), then runs scenarios against a fake kit + fake Bin.
param(
    [string]$Script = '/home/z/my-project/repo/MonitorRix-v2/MonitorRix.ps1',
    [string]$Kit    = '/home/z/my-project/scripts/s104_testkit',
    [string]$Bin    = '/home/z/my-project/scripts/s104_testbin'
)
$ErrorActionPreference = 'Continue'
$fail = 0
function Check($name, $cond) {
    if ($cond) { Write-Output "PASS  $name" }
    else { Write-Output "FAIL  $name"; $script:fail++ }
}

# --- extract shipped functions by name (exact code, not a copy) ---
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Script, [ref]$tokens, [ref]$errors)
if ($errors.Count) { Write-Output "PARSE ERRORS: $($errors.Count)"; exit 1 }
$want = 'Get-Ts','Log','Read-Md5EntriesFromFile','Get-Md5Dictionary','Resolve-Md5','Register-UnknownMd5','Update-Md5Dictionary'
$funcs = $ast.FindAll({ param($a) $a -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $want -contains $a.Name }, $true)
if ($funcs.Count -ne $want.Count) { Write-Output "FALTAN FUNCIONES (tenia $($funcs.Count) de $($want.Count))"; exit 1 }
foreach ($f in $funcs) { Invoke-Expression $f.Extent.Text }

# --- fake kit dir: dictionary + real manifests dropped in it ---
if (Test-Path $Kit) { Remove-Item -Recurse -Force $Kit }
New-Item -ItemType Directory -Path $Kit | Out-Null
if (Test-Path $Bin) { Remove-Item -Recurse -Force $Bin }
New-Item -ItemType Directory -Path $Bin | Out-Null

# script-scope vars the functions expect (as in MonitorRix.ps1)
$root            = $Kit
$md5DictFile     = Join-Path $root 'md5-diccionario.txt'
$md5LearnedFile  = Join-Path $root 'md5-aprendidos.txt'
$md5UnknownFile  = Join-Path $root 'md5-desconocidos.txt'
$md5LastScan     = Join-Path $root 'md5-ultima-ruta.txt'
$script:md5Dict  = $null
$generalLog      = Join-Path $root 'test.log'

# ship the real dictionary into the fake kit
Copy-Item '/home/z/my-project/repo/MonitorRix-v2/md5-diccionario.txt' $md5DictFile
# drop REAL manifests/TABLA into the kit (auto-learn sources)
Copy-Item '/home/z/my-project/repo/MANIFEST-MD5-v34.txt'  (Join-Path $Kit 'MANIFEST-MD5-v34.txt')
Copy-Item '/home/z/my-project/repo/MANIFEST-MD5-v52.txt'  (Join-Path $Kit 'MANIFEST-MD5-v52.txt')
Copy-Item '/home/z/my-project/repo/MANIFIESTO-MD5-v15.txt' (Join-Path $Kit 'MANIFIESTO-MD5-v15.txt')
Copy-Item '/home/z/my-project/repo/TABLA-MD5-versiones.txt' (Join-Path $Kit 'TABLA-MD5-versiones.txt')
# an md5 in lower case in a manifest (case normalization test)
Set-Content -Path (Join-Path $Kit 'MANIFEST-MD5-TEST.txt') -Value "00112233445566778899aabbccddeeff  entitiesmp.dll v99 PRUEBA (deberia aprenderse)"

# ===== 1) dictionary build =====
$d = Get-Md5Dictionary
Write-Output "diccionario combinado: $($d.Count) entradas"
Check 'dict: ACTUAL 27523ec4 presente' ($d.ContainsKey('27523EC4810F743F141C77C640EEDD2A'))
Check 'dict: etiqueta ACTUAL correcta' ($d['27523EC4810F743F141C77C640EEDD2A'] -match 'ACTUAL' -and $d['27523EC4810F743F141C77C640EEDD2A'] -match 'confirmada por el usuario')
Check 'dict: v54 presente' ($d['5B5578609CEA6FFFCC9611EBE83D2143'] -match 'v54')
Check 'dict: v48 stock presente' ($d['AAAE85AA3B820BEA6F2DEE361BF915B5'] -match 'v48')
Check 'dict: v20 crasher presente' ($d['43DC18F32B405A2D46F654C37F4DEF71'] -match 'CRASHA')
# auto-learned from dropped manifests (all 4 line formats):
Check 'manifest v52 (nombre...hash) aprendido' ($d.ContainsKey('C079A1FD515B82AA5C9CB94E5ADCA897'))
Check 'manifest v34 (nombre...MD5 hash) aprendido' ($d.ContainsKey('6689E77CEE50E9B31AFA69919D9F8028'))
Check 'manifiesto v15 (hash...nombre) aprendido' ($d.ContainsKey('3302133C497FD5BC3FD4D9AAD0E013B4'))
Check 'TABLA v23 aprendida' ($d.ContainsKey('31AFE1ECB394EC2183A225E6965332B1'))
Check 'manifest minusculas normalizado a MAYUS' ($d.ContainsKey('00112233445566778899AABBCCDDEEFF'))
# dictionary has priority over TABLA for shared keys:
Check 'dict gana a TABLA (v23 sin "(ACTUAL)" rancio)' ($d['31AFE1ECB394EC2183A225E6965332B1'] -notmatch '\(ACTUAL\)' -or $d['31AFE1ECB394EC2183A225E6965332B1'] -match 'FUSION')
Check 'fallback: engine retail presente' ($d['AE5791BCEB213C43CBDE13D3D3DD5261'] -match 'Engine.dll')
Check 'fallback: rix.exe presente' ($d['BAE5928C657CC4BC2A41E88FFC85C94F'] -match 'rix.exe')

# ===== 2) Resolve-Md5 =====
Check 'resolve: MD5 con guiones (formato viejo del script)' ((Resolve-Md5 '2752-3EC4-810F-743F-141C-77C6-40EE-DD2A') -match 'ACTUAL')
Check 'resolve: minusculas' ((Resolve-Md5 '5b5578609cea6fffcc9611ebe83d2143') -match 'v54')
Check 'resolve: desconocido devuelve null' ($null -eq (Resolve-Md5 '0123456789ABCDEF0123456789ABCDEF'))
Check 'resolve: basura devuelve null' ($null -eq (Resolve-Md5 '(sin acceso)'))
Check 'resolve: vacio devuelve null' ($null -eq (Resolve-Md5 ''))

# ===== 3) Register-UnknownMd5 =====
Register-UnknownMd5 -dllName 'EntitiesMP.dll' -md5 '9999AAAABBBBCCCCDDDDEEEEFFFF0000' -ruta 'C:\Juego\Bin\EntitiesMP.dll'
Check 'desconocidos: se anoto el MD5' ((Get-Content $md5UnknownFile) -match '9999AAAABBBBCCCCDDDDEEEEFFFF0000')
Register-UnknownMd5 -dllName 'EntitiesMP.dll' -md5 '5B5578609CEA6FFFCC9611EBE83D2143' -ruta 'x'
Check 'desconocidos: NO anota los conocidos' (-not ((Get-Content $md5UnknownFile) -match '5B557860'))
Register-UnknownMd5 -dllName 'X' -md5 '(sin acceso)' -ruta 'x'
Check 'desconocidos: NO anota basura' (-not ((Get-Content $md5UnknownFile) -match 'sin acceso'))

# ===== 4) bloque del informe (mismo codigo que Invoke-PostMortem v5) =====
$script:dllMd5Snapshot = @{
    'EntitiesMP.dll' = '27523ec4810f743f141c77c640eedd2a'
    'Engine.dll'     = 'AE5791BCEB213C43CBDE13D3D3DD5261'
    'GameMP.dll'     = '8888AAAABBBBCCCCDDDDEEEEFFFF8888'
    'GameGUIMP.dll'  = '(sin acceso)'
}
$lines = @()
$lines += "DLL en juego al morir (MD5 del Bin):"
if ($script:dllMd5Snapshot) {
    foreach ($k in @('EntitiesMP.dll','Engine.dll','GameMP.dll','GameGUIMP.dll')) {
        $v = $script:dllMd5Snapshot[$k]
        if ($v) {
            if ((($v -replace '[^0-9a-fA-F]', '')).Length -eq 32) {
                $ver = Resolve-Md5 $v
                if ($ver) { $lines += "  $k : $v  [$ver]" }
                else {
                    $lines += "  $k : $v  [version NO REGISTRADA - anotada en md5-desconocidos.txt]"
                    Register-UnknownMd5 -dllName $k -md5 $v -ruta '(Bin del cliente al morir)'
                }
            } else { $lines += "  $k : $v" }
        }
    }
}
$informe = $lines -join "`n"
Write-Output "--- informe simulado ---"
Write-Output $informe
Write-Output "-------------------------"
Check 'informe: entities con version ACTUAL' ($informe -match 'EntitiesMP\.dll : 27523EC4810F743F141C77C640EEDD2A  \[.*ACTUAL')
Check 'informe: engine identificado' ($informe -match 'Engine\.dll : AE5791BCEB213C43CBDE13D3D3DD5261  \[Engine.dll v925 retail')
Check 'informe: gamemp marcado NO REGISTRADA' ($informe -match 'GameMP\.dll : 8888.*NO REGISTRADA')
Check 'informe: gameguimp sin acceso intacto' ($informe -match 'GameGUIMP\.dll : \(sin acceso\)')
Check 'informe: desconocido del informe anotado' ((Get-Content $md5UnknownFile) -match '8888AAAA')

# ===== 5) opcion 8 completa: escaneo + registro silencioso + reaprendizaje =====
# bin falso: dll rara (debera registrarse), manifest con otra version, dll de version ya registrada
Set-Content -Path (Join-Path $Bin 'nueva.dll') -Value 'contenido de prueba v99'
Set-Content -Path (Join-Path $Bin 'entitiesmp.dll') -Value 'contenido de prueba v99'
Set-Content -Path (Join-Path $Bin 'engine.dll') -Value 'motor'
Set-Content -Path (Join-Path $Bin 'creatures.dat') -Value 'datos'
Set-Content -Path (Join-Path $Bin 'md5-otro.txt') -Value 'no relevante'
Set-Content -Path (Join-Path $Bin 'MANIFEST-MD5-v99.txt') -Value "aabbccddeeff00112233445566778899  entitiesmp.dll (v99 PRUEBA de manifiesto en el Bin)"

$md5Nueva = (Get-FileHash -LiteralPath (Join-Path $Bin 'entitiesmp.dll') -Algorithm MD5).Hash
Write-Output "md5 del bin falso entitiesmp: $md5Nueva"
Update-Md5Dictionary -carpeta $Bin -silencioso | Out-Null
$dictTxt = Get-Content -LiteralPath $md5DictFile -Raw
Check 'op8: aprendio del manifest DEL BIN escaneado' ((Get-Md5Dictionary).ContainsKey('AABBCCDDEEFF00112233445566778899'))
Check 'op8: lo aprendido PERSISTE en md5-aprendidos.txt' ((Get-Content -LiteralPath $md5LearnedFile -Raw) -match 'aprendido de MANIFEST-MD5-v99.txt')
Check 'op8: registro la dll desconocida' ($dictTxt -match [regex]::Escape($md5Nueva))
Check 'op8: guardo la ultima ruta' ((Get-Content $md5LastScan -First 1) -eq $Bin)
# re-escaneo: ahora todo debe estar identificado
$script:md5Dict = $null
$out2 = (Update-Md5Dictionary -carpeta $Bin -silencioso | Out-String)
Check 'op8: re-escaneo reconoce lo recien registrado' ((Get-Md5Dictionary).ContainsKey($md5Nueva))
# resolucion via la linea nueva del diccionario
Check 'op8: la entrada nueva es resolvible' ((Resolve-Md5 $md5Nueva) -match 'auto-registrada|ACTUAL')
# sin duplicados en md5-aprendidos.txt tras doble escaneo
$aprendidas = @(Get-Content -LiteralPath $md5LearnedFile | Where-Object { $_ -match '^[0-9A-F]{32}' })
$uniques = @($aprendidas | ForEach-Object { ($_ -split '\|')[0].Trim() } | Select-Object -Unique)
Check ('op8: sin duplicados en md5-aprendidos ({0} lineas, {1} unicas)' -f $aprendidas.Count, $uniques.Count) ($aprendidas.Count -eq $uniques.Count)

Write-Output ""
Write-Output "--- contenido aprendido en el diccionario (ultimas lineas) ---"
Get-Content -LiteralPath $md5DictFile | Select-Object -Last 4 | ForEach-Object { Write-Output $_ }
Write-Output "--- md5-desconocidos.txt ---"
Get-Content -LiteralPath $md5UnknownFile | ForEach-Object { Write-Output $_ }

Write-Output ""
if ($fail -eq 0) { Write-Output "RESULTADO: TODOS LOS TESTS PASARON"; exit 0 }
else { Write-Output "RESULTADO: $fail TEST(S) FALLARON"; exit 1 }
