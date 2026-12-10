<#
RiXGames S112 - install-crash-guards.ps1
GRABACION OBLIGATORIA de crashes (nivel Windows). Ejecutar UNA VEZ como Administrador.
(tambien: doble clic en 1-INSTALAR-GUARDIAS.bat)

Que instala:
 1. WER LocalDumps (volcado COMPLETO de memoria) para TODOS los procesos:
    cualquier excepcion no manejada de CUALQUIER exe deja un .dmp aunque el juego/log no diga nada.
 2. Regla por-exe para cada .exe encontrado en -GameFolder (y rix.exe siempre).
 3. Popup de WER desactivado (DontShowUI=1): el crash nunca deja la maquina trabada en un dialogo.

RUTA DEL JUEGO por defecto (confirmada por el usuario en S112):
  C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin
  (pasar -GameFolder "ruta" solo si quieres usar otra)
#>
#Requires -RunAsAdministrator
[CmdletBinding()]
param(
    [string]$GameFolder = '',
    [string]$DumpFolder = 'C:\RakionCrashes\dumps',
    [int]$DumpCount = 20
)

$ErrorActionPreference = 'Stop'
if (-not $GameFolder) { $GameFolder = 'C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin' }
$werRoot = 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting'
$ld      = "$werRoot\LocalDumps"

Write-Host '====================================================' -ForegroundColor Cyan
Write-Host ' RiXGames S112 - GUARDIAS DE CRASH OBLIGATORIAS' -ForegroundColor Cyan
Write-Host '====================================================' -ForegroundColor Cyan
Write-Host (" Carpeta del juego: {0}" -f $GameFolder) -ForegroundColor Cyan

# --- 1) WER activado + sin popup bloqueante
New-ItemProperty -Path $werRoot -Name Disabled   -Value 0 -PropertyType DWord -Force | Out-Null
New-ItemProperty -Path $werRoot -Name DontShowUI -Value 1 -PropertyType DWord -Force | Out-Null
try {
    Start-Service WerSvc -ErrorAction Stop
    Write-Host ' [ok] Servicio WerSvc: iniciado' -ForegroundColor Green
} catch {
    Write-Host ' [i ] WerSvc no se pudo iniciar ahora (arranca on-demand; normalmente esta bien)' -ForegroundColor Yellow
}

# --- 2) Regla GLOBAL de LocalDumps (todo exe: cliente, servidor, launcher...)
if (-not (Test-Path $ld)) { New-Item -Path $ld -Force | Out-Null }
New-ItemProperty -Path $ld -Name DumpFolder -Value $DumpFolder -PropertyType ExpandString -Force | Out-Null
New-ItemProperty -Path $ld -Name DumpType   -Value 2           -PropertyType DWord     -Force | Out-Null
New-ItemProperty -Path $ld -Name DumpCount  -Value $DumpCount   -PropertyType DWord     -Force | Out-Null
Write-Host (" [ok] Regla GLOBAL: todo crash de todo exe -> dump COMPLETO en {0}" -f $DumpFolder) -ForegroundColor Green

# --- 3) Reglas por-exe para el cliente/servidor
$exes = @('rix.exe')
if (Test-Path -LiteralPath $GameFolder) {
    $found = Get-ChildItem -LiteralPath $GameFolder -Recurse -Depth 2 -Filter *.exe -File -ErrorAction SilentlyContinue |
             Where-Object { $_.Name -notin @('procdump.exe','procdump64.exe') } |
             Select-Object -ExpandProperty Name -Unique
    foreach ($e in $found) { if ($exes -notcontains $e) { $exes += $e } }
} else {
    Write-Host (" [i ] GameFolder no encontrado ({0}) - aplica solo regla global + rix.exe" -f $GameFolder) -ForegroundColor Yellow
}
foreach ($exe in $exes) {
    $k = "$ld\$exe"
    if (-not (Test-Path $k)) { New-Item -Path $k -Force | Out-Null }
    New-ItemProperty -Path $k -Name DumpFolder -Value $DumpFolder -PropertyType ExpandString -Force | Out-Null
    New-ItemProperty -Path $k -Name DumpType   -Value 2           -PropertyType DWord     -Force | Out-Null
    New-ItemProperty -Path $k -Name DumpCount  -Value $DumpCount  -PropertyType DWord     -Force | Out-Null
}
Write-Host (" [ok] Reglas por-exe: {0}" -f ($exes -join ', ')) -ForegroundColor Green

# --- 4) Carpeta + permisos (para que el monitor sin admin pueda escribir snapshots)
New-Item -ItemType Directory -Force -Path $DumpFolder | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $DumpFolder 'log-snapshots') | Out-Null
& icacls (Split-Path $DumpFolder -Parent) /grant '*S-1-5-32-545:(OI)(CI)M' | Out-Null
Write-Host ' [ok] Carpeta lista (permiso de escritura para Users)' -ForegroundColor Green

Write-Host ''
Write-Host ' LISTO. Desde ahora TODO crash del juego deja:' -ForegroundColor Green
Write-Host ("   -> dump completo: {0}\<exe>.<pid>.dmp" -f $DumpFolder)
Write-Host '   -> Evento 1000 de Windows con modulo + codigo de excepcion + offset'
Write-Host ''
Write-Host ' PASO SIGUIENTE: doble clic en 2-INICIAR-MONITOR.bat y dejarlo abierto' -ForegroundColor Cyan
Write-Host ' (equivalente: powershell -ExecutionPolicy Bypass -File .\start-live-monitor.ps1)'
Write-Host ''
