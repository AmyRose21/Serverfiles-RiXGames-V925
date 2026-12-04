@echo off
REM ============================================================
REM  MONITOR_RIX.bat - lanzador del kit de monitoreo de rix.exe (v2)
REM  (S26, 2026-12-03; v3 S41: modulos WoW64 via Toolhelp32). Se auto-eleva a Administrador porque
REM  instala la captura de dumps (WER LocalDumps) para rix.exe.
REM ============================================================
setlocal
title MONITOR RIX - diagnostico del cierre del cliente
cd /d "%~dp0"

REM --- auto-elevacion a admin ---------------------------------
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Se necesitan permisos de Administrador para el kit completo...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

REM --- politica de ejecucion desatendida ----------------------
set "PSFLAGS=-NoProfile -ExecutionPolicy Bypass -File"

powershell %PSFLAGS% "%~dp0MonitorRix.ps1"
if errorlevel 1 (
    echo.
    echo [!] El monitor termino con error %errorlevel%.
    echo     Revisa MonitorRix.log en esta misma carpeta.
)
echo.
pause
endlocal
