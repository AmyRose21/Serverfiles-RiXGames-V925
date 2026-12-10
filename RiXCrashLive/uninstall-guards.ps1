<#
RiXGames S112 - uninstall-guards.ps1
Quita las guardias de crash (LocalDumps) instaladas por install-crash-guards.ps1.
Los dumps ya grabados NO se borran (puedes borrar C:\RakionCrashes a mano).

Uso (PowerShell COMO ADMINISTRADOR o doble clic en DESINSTALAR-GUARDIAS.bat):
  powershell -ExecutionPolicy Bypass -File .\uninstall-guards.ps1
#>
#Requires -RunAsAdministrator
$ErrorActionPreference = 'Continue'
$ld = 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps'

Write-Host '== RiXGames S112 - quitar guardias de crash ==' -ForegroundColor Cyan

if (Test-Path $ld) {
    Get-ChildItem -Path $ld -ErrorAction SilentlyContinue | ForEach-Object {
        try {
            Remove-Item -Path $_.PSPath -Recurse -Force
            Write-Host (' - eliminada regla por-exe: {0}' -f $_.PSChildName)
        } catch {
            Write-Host (' ! no se pudo eliminar {0}: {1}' -f $_.PSChildName, $_.Exception.Message) -ForegroundColor Yellow
        }
    }
    Remove-ItemProperty -Path $ld -Name DumpFolder, DumpType, DumpCount -ErrorAction SilentlyContinue
}
Write-Host 'LocalDumps limpio (WER vuelve a su comportamiento por defecto).' -ForegroundColor Green
Write-Host 'Los dumps ya capturados siguen en C:\RakionCrashes (borrar a mano si quieres).' -ForegroundColor DarkGray
