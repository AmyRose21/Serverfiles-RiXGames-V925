@echo off
rem ============================================================================
rem build-mingw.bat - compile RiXGM.dll with MinGW-w64 i686 (x86) toolchain.
rem Run from a console with i686-w64-mingw32-g++ in PATH.
rem
rem MinGW has no MSVC-style naked __asm, so this build uses the FORWARDER
rem mode: CreateBuddy2 is bound by the loader directly to Buddy2_orig.dll
rem (RiXGM-fwd.def). If Buddy2_orig.dll is missing the game will not start -
rem the install must be verified first.
rem
rem Output: Buddy2.dll (the name it must have in the game's Bin\ folder).
rem ============================================================================
setlocal
set CXX=i686-w64-mingw32-g++
if not defined CXX set CXX=g++ -m32

%CXX% -shared -O2 -Wall -static-libgcc ^
    -DRIXGM_NO_CODE_CREATEBUDDY2 ^
    -o Buddy2.dll src\rixgm.cpp ^
    -Wl,src\RiXGM-fwd.def ^
    -lkernel32 -luser32

if errorlevel 1 ( echo [ERR] build failed & exit /b 1 )

echo.
echo [OK] built Buddy2.dll (forwarder mode)
echo   - rixgm.cpp still exports the C++ fallback CreateBuddy2, harmless;
echo     if you need a PURE forwarder build, strip it to an empty DllMain and
echo     keep only -Wl with RiXGM-fwd.def.
echo Install steps: see LEEME-RiXGM-INSTALAR.txt
endlocal
