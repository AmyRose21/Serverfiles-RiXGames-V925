@echo off
title RiX - Iniciar monitor en vivo
cd /d "%~dp0"

if not exist "%~dp0start-live-monitor.ps1" (
    echo ERROR: falta start-live-monitor.ps1 junto a este .bat
    pause
    exit /b
)

echo Abriendo el MONITOR EN VIVO (nueva ventana "RiX MONITOR EN VIVO")...
start "RiX MONITOR EN VIVO (dejar abierto)" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-live-monitor.ps1"

echo Abriendo el dashboard en el navegador (http://localhost:8787)...
timeout /t 4 /nobreak >nul
start "" "http://localhost:8787"

echo.
echo ============================================================
echo  MONITOR ACTIVADO. Deja la ventana "RiX MONITOR EN VIVO"
echo  ABIERTA mientras juegas. El dashboard se abrio en el
echo  navegador y se actualiza cada segundo.
echo.
echo  Carpeta del juego vigilada:
echo    C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin
echo.
echo  AHORA: abre el juego y reproduce el crash (invoca a la
echo  demon amelia). Todo queda grabado en C:\RakionCrashes
echo ============================================================
pause
