@echo off
setlocal EnableExtensions
rem ============================================================================
rem  build.bat - RiXGM (DLL "Modo GM") - COMPILACION AUTOMATICA DE 1 CLIC
rem  RiXGames - Rakion v925 - Sesion S82 - 2026-12-07
rem
rem  QUE HACE, EN ORDEN:
rem    1. Localiza tu Visual Studio (2026/2022/2019/BuildTools, cualquier
rem       edicion con herramientas de C++) - via vswhere o rutas estandar.
rem    2. Prepara el entorno de compilacion x86 (vcvarsall x86).
rem    3. Compila RiXGM.sln con MSBuild (Win32 SIEMPRE: el cliente es x86).
rem    4. Verifica el DLL resultante y muestra su MD5.
rem  RESULTADO:  build\Release\Buddy2.dll   (a copiar al Bin\ del cliente)
rem
rem  USO (doble clic vale, o desde cualquier consola):
rem    build.bat            -> Release (recomendado para instalar)
rem    build.bat debug      -> Debug (solo para depurar con VS)
rem    build.bat clean      -> borra la carpeta build\
rem    build.bat mingw      -> compila con MinGW (llama a build-mingw.bat)
rem
rem  No hace falta abrir nada de Visual Studio ni configurar nada.
rem  Si algo falla: mira build\msbuild-Release.log y la seccion de errores
rem  de LEEME-VS2026-COMPILAR.txt.
rem ============================================================================
title RiXGM build.bat
set "RC=0"
set "ROOT=%~dp0"
pushd "%ROOT%"

rem ---- pausa final solo si fue lanzado con doble clic ----------------------
set "PAUSEME=0"
echo %cmdcmdline% | find /i "/c" >nul 2>nul && set "PAUSEME=1"

rem ---- argumentos -----------------------------------------------------------
set "CFG=Release"
set "ARG=%~1"
if not defined ARG goto :args_ok
if /i "%ARG%"=="debug" set "CFG=Debug"
if /i "%ARG%"=="debug" goto :args_ok
if /i "%ARG%"=="mingw" goto :do_mingw
if /i "%ARG%"=="clean" goto :do_clean
if /i "%ARG%"=="help" goto :usage
if /i "%ARG%"=="/?" goto :usage
echo [AVISO] argumento desconocido: %ARG%
:usage
echo USO:  build.bat          Release, Win32 - default
echo       build.bat debug    Debug, Win32
echo       build.bat clean    borrar carpeta build
echo       build.bat mingw   compilar con MinGW
goto :end

:do_clean
if exist build rmdir /s /q build
echo [OK] carpeta build eliminada.
goto :end

:do_mingw
call "%ROOT%build-mingw.bat"
set "RC=%ERRORLEVEL%"
goto :end

:args_ok
rem ---- comprobar el proyecto ------------------------------------------------
if not exist "%ROOT%RiXGM.sln" (echo [ERR] no encuentro RiXGM.sln junto a build.bat & goto :fail)
if not exist "%ROOT%src\rixgm.cpp" (echo [ERR] no encuentro src\rixgm.cpp & goto :fail)

echo ==========================================================================
echo  RiXGM - compilacion %CFG% (Win32, MSVC)
echo ==========================================================================

rem ---- 1) entorno ya listo? (Developer Command Prompt) ----------------------
set "ENV_READY=0"
where cl >nul 2>nul && where msbuild >nul 2>nul && set "ENV_READY=1"
if not "%ENV_READY%"=="1" goto :find_vs
echo [1/3] entorno de compilador ya activo: Developer Command Prompt.
goto :build

:find_vs
rem ---- 2) localizar Visual Studio --------------------------------------------
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if exist "%VSWHERE%" goto :vswhere_try
set "VSWHERE=%ProgramFiles%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" goto :scan_hardcode
:vswhere_try
set "VS_PATH="
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS_PATH=%%i"
if defined VS_PATH if exist "%VS_PATH%\VC\Auxiliary\Build\vcvarsall.bat" goto :vs_found
set "VS_PATH="
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -property installationPath`) do set "VS_PATH=%%i"
if defined VS_PATH if exist "%VS_PATH%\VC\Auxiliary\Build\vcvarsall.bat" goto :vs_found
set "VS_PATH="

:scan_hardcode
for %%V in (18 2026 17 2022 16 2019) do call :probe_vs "%%V"
if defined VS_PATH goto :vs_found
echo [ERR] No encuentro Visual Studio con herramientas de C++ 2017-2026.
echo        Instala en Visual Studio el workload:
echo        "Desarrollo de escritorio con C++" (C++ desktop development),
echo        o abre el "x86 Native Tools Command Prompt" y ejecuta este bat ahi.
goto :fail

rem probe_vs: probar un identificador de version de VS en las 2 carpetas base
:probe_vs
for %%E in (Community Professional Enterprise BuildTools Preview) do call :probe_one "%ProgramFiles%\Microsoft Visual Studio\%~1\%%E"
for %%E in (Community Professional Enterprise BuildTools Preview) do call :probe_one "%ProgramFiles(x86)%\Microsoft Visual Studio\%~1\%%E"
exit /b 0

rem probe_one: quedarse con la primera ruta que tenga vcvarsall.bat
:probe_one
if not defined VS_PATH if exist "%~1\VC\Auxiliary\Build\vcvarsall.bat" set "VS_PATH=%~1"
exit /b 0

:vs_found
echo [1/3] Visual Studio: "%VS_PATH%"
echo [2/3] preparando entorno de compilacion x86: vcvarsall x86 ...
call "%VS_PATH%\VC\Auxiliary\Build\vcvarsall.bat" x86
if errorlevel 1 goto :no_tools
where cl >nul 2>nul && where msbuild >nul 2>nul || goto :no_tools
goto :build

:no_tools
echo [ERR] el Visual Studio encontrado no tiene las herramientas de C++ x86.
echo        Abre el Instalador de Visual Studio, marca la carga "Desarrollo
echo        de escritorio con C++" y reintenta este bat.
goto :fail

:build
rem ---- 3) compilar con MSBuild ------------------------------------------------
set "SLN=%ROOT%RiXGM.sln"
set "MSLOG=build\msbuild-%CFG%.log"
if not exist build mkdir build
echo [3/3] compilando con MSBuild: configuracion %CFG%, plataforma Win32 ...
echo       log completo en: %ROOT%%MSLOG%

set "TSARG="
call :msbuild_once
if not errorlevel 1 goto :built
call :is_toolset_error
if errorlevel 1 goto :fail_build
echo        el toolset v145 no esta instalado: reintentando con v143 ...
set "TSARG=/p:PlatformToolset=v143"
call :msbuild_once
if not errorlevel 1 goto :built
call :is_toolset_error
if errorlevel 1 goto :fail_build
echo        tampoco v143: reintentando con v142 ...
set "TSARG=/p:PlatformToolset=v142"
call :msbuild_once
if not errorlevel 1 goto :built
goto :fail_build

rem msbuild_once: una pasada de MSBuild sobre la solucion; el rc sale en
rem errorlevel. %TSARG% vacio = toolset del proyecto (v145).
:msbuild_once
msbuild.exe "%SLN%" /t:Rebuild /p:Configuration=%CFG% /p:Platform=Win32 %TSARG% /m /nologo /v:m /flp:LogFile=%MSLOG%;Verbosity=normal
exit /b %ERRORLEVEL%

rem is_toolset_error: 0 si el log indica fallo de toolset (falta v145...)
:is_toolset_error
findstr /i /c:"toolset" /c:"MSB8036" /c:"MSB8022" "%MSLOG%" >nul 2>nul
exit /b %ERRORLEVEL%

:built
set "OUTDIR=build\%CFG%"
set "OUTDLL=%OUTDIR%\Buddy2.dll"
if not exist "%OUTDLL%" (echo [ERR] msbuild termino OK pero falta %OUTDLL% - mira %MSLOG% & goto :fail)
echo.
echo  =================================================================
for %%A in ("%OUTDLL%") do echo   [OK] DLL compilado: %%~fA
for %%A in ("%OUTDLL%") do echo        tamano:  %%~zA bytes
echo   MD5 del DLL:
certutil -hashfile "%OUTDLL%" MD5
echo  -----------------------------------------------------------------
echo   INSTALAR EN EL CLIENTE - detalle en LEEME-RiXGM-INSTALAR.txt:
echo     1. en Bin\ del cliente renombra Buddy2.dll a Buddy2_orig.dll
echo     2. copia alli:  %OUTDLL%
echo        y tambien:   %ROOT%RiXGM.ini
echo     3. arranca el cliente y revisa Bin\RiXGM.log
echo  =================================================================
goto :end

:fail_build
echo.
echo [ERR] la compilacion fallo. Lineas de error de %MSLOG%:
findstr /i /c:": error" /c:"error MSB" "%MSLOG%"
echo.
echo - log completo: %ROOT%%MSLOG% - abrelo con notepad
echo - guia de errores: LEEME-VS2026-COMPILAR.txt, seccion "SI ALGO SALE MAL"
echo - causas tipicas: falta la carga de C++ en el VS, o la carpeta del
echo   proyecto tiene caracteres raros - copiala a C:\RiXGM y reintenta.
goto :fail

:fail
set "RC=1"
goto :end

:end
popd 2>nul
if "%PAUSEME%"=="1" pause
exit /b %RC%
