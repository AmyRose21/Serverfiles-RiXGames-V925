@echo off
rem ============================================================================
rem build-msvc.bat - COMPATIBILIDAD (desde S82 este nombre redirige a build.bat)
rem
rem build.bat localiza tu Visual Studio solo (vswhere + vcvarsall + MSBuild):
rem NO hace falta abrir el "x86 Native Tools Command Prompt" antes. Este
rem nombre se mantiene para no romper la documentacion de sesiones previas.
rem
rem Argumentos aceptados (los pasa a build.bat):
rem   ninguno = Release | debug | clean | mingw
rem ============================================================================
call "%~dp0build.bat" %*
exit /b %ERRORLEVEL%
