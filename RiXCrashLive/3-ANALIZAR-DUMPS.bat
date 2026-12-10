@echo off
title RiX - Analizar dumps grabados
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0analyze-dumps.ps1"
echo.
echo (Si cdb no esta instalado, arriba quedo el resumen del registro de Windows
echo  con MODULO + EXCEPCION + OFFSET de cada crash de los ultimos 7 dias.)
echo.
pause
