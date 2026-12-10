@echo off
title RiX - Instalar guardias de crash (SOLO 1 VEZ, pide Admin)
cd /d "%~dp0"

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Pidiendo permiso de Administrador (acepta la ventana de UAC)...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo ============================================================
echo  INSTALANDO GRABACION OBLIGATORIA DE CRASHES (nivel Windows)
echo  Carpeta del juego: C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin
echo ============================================================
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install-crash-guards.ps1"
echo.
echo ============================================================
echo  Si arriba todo dice [ok], las guardias quedaron instaladas.
echo  PROXIMO PASO: doble clic en 2-INICIAR-MONITOR.bat
echo ============================================================
pause
