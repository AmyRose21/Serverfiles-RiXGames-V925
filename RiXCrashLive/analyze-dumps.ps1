<#
RiXGames S111 - analyze-dumps.ps1
Convierte cada dump grabado en C:\RakionCrashes\dumps en un reporte legible:
 codigo de excepcion, modulo culpable, offset, stack. Y si el modulo es EntitiesMP.dll,
 busca el RVA en los DICCIONARIO-*.txt que esten junto a este script.

Requisito: cdb.exe (Debugging Tools for Windows - instala el SDK y marca solo
"Debugging Tools", el x86 sirve para el juego 32 bits).
Descarga: https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/

Uso:
  powershell -ExecutionPolicy Bypass -File .\analyze-dumps.ps1
  powershell -ExecutionPolicy Bypass -File .\analyze-dumps.ps1 -Force
  powershell -ExecutionPolicy Bypass -File .\analyze-dumps.ps1 -CdbPath "C:\ruta\a\cdb.exe"
#>
[CmdletBinding()]
param(
    [string]$DumpFolder = 'C:\RakionCrashes\dumps',
    [string]$CdbPath = '',
    [switch]$Force
)

$ErrorActionPreference = 'Continue'

function Find-Cdb {
    $c = @()
    if ($CdbPath) { $c += $CdbPath }
    try { $c += Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\Debuggers\x86\cdb.exe' } catch { }
    try { $c += Join-Path $env:ProgramFiles       'Windows Kits\10\Debuggers\x86\cdb.exe' } catch { }
    try { $c += Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10\Debuggers\x64\cdb.exe' } catch { }
    try { $c += Join-Path $env:ProgramFiles       'Windows Kits\10\Debuggers\x64\cdb.exe' } catch { }
    $gc = Get-Command cdb.exe -ErrorAction SilentlyContinue
    if ($gc) { $c += $gc.Source }
    foreach ($p in $c) { if ($p -and (Test-Path -LiteralPath $p)) { return $p } }
    return $null
}

function Grep-Dictionaries {
    param([string]$Hex)
    if (-not $Hex) { return @() }
    $hits = @()
    $pats = @()
    $pats += $Hex.ToUpper()
    $pats += $Hex.ToLower()
    $pats += ('0x' + $Hex.ToUpper())
    $trimmed = $Hex.TrimStart('0')
    if ($trimmed) { $pats += $trimmed.ToUpper(); $pats += $trimmed.ToLower() }
    foreach ($f in (Get-ChildItem -LiteralPath $PSScriptRoot -Filter 'DICCIONARIO-*.txt' -ErrorAction SilentlyContinue)) {
        foreach ($p in ($pats | Select-Object -Unique)) {
            try {
                $m = Select-String -LiteralPath $f.FullName -Pattern ([regex]::Escape($p)) -ErrorAction SilentlyContinue | Select-Object -First 3
                foreach ($x in $m) { $hits += ('{0}:{1}: {2}' -f $f.Name, $x.LineNumber, $x.Line.Trim()) }
            } catch { }
        }
    }
    return @($hits | Select-Object -First 6)
}

$cdb = Find-Cdb
if (-not $cdb) {
    Write-Host ''
    Write-Host ' cdb.exe NO encontrado (viene con "Debugging Tools for Windows").' -ForegroundColor Yellow
    Write-Host ' Opciones:' -ForegroundColor Yellow
    Write-Host '  1) Instala el Windows SDK marcando solo "Debugging Tools for Windows":'
    Write-Host '     https://developer.microsoft.com/en-us/windows/downloads/windows-sdk/'
    Write-Host '  2) O pasale la ruta:  .\analyze-dumps.ps1 -CdbPath "C:\...\cdb.exe"'
    Write-Host ''
    Write-Host ' Mientras tanto, esto es lo que dice el registro de Windows (7 dias):' -ForegroundColor Cyan
    try {
        Get-WinEvent -FilterHashtable @{ LogName = 'Application'; Id = 1000; StartTime = (Get-Date).AddDays(-7) } -ErrorAction SilentlyContinue |
          Sort-Object TimeCreated -Descending | Select-Object -First 15 | ForEach-Object {
            $app = '-'; $mod = '-'; $exc = '-'; $off = '-'
            try {
                if ($_.Properties -and $_.Properties.Count -ge 8) {
                    $app = [string]$_.Properties[0].Value
                    $mod = [string]$_.Properties[3].Value
                    $exc = [string]$_.Properties[6].Value
                    $off = [string]$_.Properties[7].Value
                }
            } catch { }
            Write-Host ('  {0}  app={1}  MODULO={2}  EXCEPCION={3}  OFFSET={4}' -f $_.TimeCreated, $app, $mod, $exc, $off)
          }
    } catch { }
    exit 1
}

$sym = Join-Path (Split-Path $DumpFolder -Parent) 'sym'
New-Item -ItemType Directory -Force -Path $sym | Out-Null

$dumps = @()
if (Test-Path -LiteralPath $DumpFolder) {
    $dumps = @(Get-ChildItem -LiteralPath $DumpFolder -Filter '*.dmp' -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime)
}
if ($dumps.Count -eq 0) {
    Write-Host "No hay dumps en $DumpFolder (aun no crashea nada, o falta ejecutar install-crash-guards.ps1)." -ForegroundColor Yellow
    exit 0
}

Write-Host ("Encontrados {0} dump(s). Analizando con cdb (offline, puede tardar)..." -f $dumps.Count) -ForegroundColor Cyan
foreach ($d in $dumps) {
    $out = "$($d.FullName).txt"
    if ($Force -or -not (Test-Path -LiteralPath $out)) {
        Write-Host (" -> Analizando {0} ..." -f $d.Name)
        & $cdb -z $d.FullName -y $sym -logo $out -c '!analyze -v; q' 2>&1 | Out-Null
    } else {
        Write-Host (" -> Ya tiene reporte: {0} (usa -Force para repetir)" -f (Split-Path $out -Leaf))
    }
    if (Test-Path -LiteralPath $out) {
        Write-Host (" ===== RESUMEN {0} =====" -f $d.Name) -ForegroundColor Green
        $keys = @()
        try {
            $keys = @(Select-String -LiteralPath $out -Pattern '^(EXCEPTION_CODE|FAULTING_MODULE|MODULE_NAME|IMAGE_NAME|PROCESS_NAME|FAILURE_BUCKET_ID|SYMBOL_NAME|EXCEPTION_FAULTING_ADDRESS)\s*:' -ErrorAction SilentlyContinue |
                ForEach-Object { $_.Line.Trim() })
        } catch { }
        if ($keys.Count -gt 0) {
            foreach ($k in $keys) { Write-Host ('   ' + $k) -ForegroundColor White }
        } else {
            Write-Host '   (reporte sin campos clave; revisa el .txt completo)' -ForegroundColor Yellow
        }
        try {
            $raw = Get-Content -LiteralPath $out -Raw -ErrorAction SilentlyContinue
            if ($raw -match 'EntitiesMP\+0?x?0*([0-9A-Fa-f]{4,8})') {
                $rva = $Matches[1]
                Write-Host ('   EntitiesMP.dll RVA = 0x' + $rva + '  (mapa: CACHE.md seccion 2.2, base 0x35000000)') -ForegroundColor Cyan
                $hits = Grep-Dictionaries -Hex $rva
                foreach ($h in $hits) { Write-Host ('   DICCIONARIO HIT: ' + $h) -ForegroundColor Cyan }
                if ($hits.Count -eq 0) { Write-Host '   (sin hit en DICCIONARIO-*.txt; copialos junto a este script para busqueda automatica)' -ForegroundColor DarkGray }
            }
        } catch { }
        Write-Host ("   Reporte completo: {0}" -f $out) -ForegroundColor DarkGray
    }
}
Write-Host ''
Write-Host 'Listo. Cada dump tiene su .txt. El campo MODULE_NAME dice QUE dll lo mato; con RVA buscalo en el diccionario.' -ForegroundColor Cyan
