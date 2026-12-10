#!/bin/bash
# S109 - build RixErrorPop.dll v3 + 4 system-DLL proxies with zig cc (x86 32-bit).
# Toolchain: pip install ziglang  (zig cc = clang + lld + mingw-w64 runtime)
# lld quirks (S107 WORKLOG): NO --def-file, NO -Map, NO --kill-at.
# Use -Wl,--export-all-symbols for proxies + .drectve exports for the core.
set -e
cd "$(dirname "$0")"
PY=python3
ZIG="$PY -m ziglang cc"
OUT=../../output
mkdir -p "$OUT"

CFLAGS="-target x86-windows-gnu -O1 -fno-omit-frame-pointer -fno-stack-protector \
  -D_WIN32_WINNT=0x0501 -DWIN32_LEAN_AND_MEAN -Isrc -Wall -Wextra -Wno-unused-parameter -Wno-format"

echo "== regenerating proxy tables =="
$PY gen_proxies.py

echo "== building RixErrorPop.dll (core v3: first-chance fatal capture) =="
$ZIG $CFLAGS -shared -o "$OUT/RixErrorPop.dll" \
  src/main.c src/config.c src/log.c src/util.c src/saferead.c \
  src/report.c src/crash.c src/mirror.c src/engine_hook.c src/selftest.c \
  src/status.c src/exit_hook.c src/dump.c \
  src/hooks.S \
  -Wl,--image-base,0x33000000 -Wl,--dynamicbase \
  -lkernel32 -luser32 -ladvapi32
echo "   -> $OUT/RixErrorPop.dll"

declare -A BASES=( [winmm]=0x70000000 [ws2_32]=0x71000000 [wsock32]=0x72000000 [imm32]=0x73000000 )
for P in winmm ws2_32 wsock32 imm32; do
  echo "== building $P.dll proxy =="
  $ZIG $CFLAGS -shared -o "$OUT/$P.dll" \
    proxies/$P/$P.c proxies/$P/thunks.S \
    -Wl,--export-all-symbols -Wl,--dynamicbase -Wl,--nxcompat \
    -Wl,--image-base,${BASES[$P]} \
    -lkernel32 -luser32
  echo "   -> $OUT/$P.dll"
done

echo "== building test exes (all import winmm so the proxies chain-load us) =="
$ZIG $CFLAGS -o "$OUT/test_time.exe" test/test_time.c -lkernel32 -luser32 -lwinmm -lws2_32
$ZIG $CFLAGS -o "$OUT/test_crash.exe" test/test_crash.c -lkernel32 -luser32 -lwinmm
$ZIG $CFLAGS -o "$OUT/test_exit.exe" test/test_exit.c -lkernel32 -luser32 -lwinmm

cp -f src/RixErrorPop.ini "$OUT/"
echo "built all -> $OUT"
ls -la "$OUT" | grep -Ei "RixErrorPop|winmm|ws2_32|wsock32|imm32|test_"
