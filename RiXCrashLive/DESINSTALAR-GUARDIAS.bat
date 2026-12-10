@echo off
title RiX - Quitar guardias de crash
cd /d "%~dp0"

net session >nul 2>&1
if %errorlevel% neq 0 (
    echo Pidiendo permiso de Administrador (acepta la ventana de UAC)...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall-guards.ps1"
pause
