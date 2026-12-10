#!/bin/bash
# S107 - build RixErrorPop.dll + winmm.dll proxy with zig cc (x86 32-bit).
# Toolchain: pip install ziglang  (zig cc = clang + lld + mingw-w64 runtime)
set -e
cd "$(dirname "$0")"
PY=python3
ZIG="$PY -m ziglang cc"
OUT=../../output
mkdir -p "$OUT"

CFLAGS="-target x86-windows-gnu -O1 -fno-omit-frame-pointer -fno-stack-protector \
  -D_WIN32_WINNT=0x0501 -DWIN32_LEAN_AND_MEAN -Isrc -Wall -Wextra -Wno-unused-parameter -Wno-format"

echo "== regenerating winmm proxy tables =="
$PY gen_winmm.py

echo "== building RixErrorPop.dll =="
$ZIG $CFLAGS -shared -o "$OUT/RixErrorPop.dll" \
  src/main.c src/config.c src/log.c src/util.c src/saferead.c \
  src/report.c src/crash.c src/mirror.c src/engine_hook.c src/selftest.c \
  src/hooks.S \
  -Wl,--image-base,0x33000000 -Wl,--dynamicbase \
  -lkernel32 -luser32 -ladvapi32
echo "   -> $OUT/RixErrorPop.dll"

echo "== building winmm.dll proxy =="
$ZIG $CFLAGS -shared -o "$OUT/winmm.dll" \
  src/winmm_proxy/winmm.c src/winmm_proxy/thunks.S \
  -Wl,--export-all-symbols -Wl,--dynamicbase -Wl,--nxcompat \
  -Wl,--image-base,0x70000000 \
  -lkernel32 -luser32 -ladvapi32
echo "   -> $OUT/winmm.dll"

echo "== building test exes =="
$ZIG $CFLAGS -o "$OUT/test_crash.exe" src/test/test_crash.c -lkernel32 -luser32
$ZIG $CFLAGS -o "$OUT/test_time.exe"  src/test/test_time.c  -lkernel32 -luser32 -lwinmm
echo "built all"
