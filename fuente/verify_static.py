#!/usr/bin/env python3
"""S109 - static verification battery (Golden Rule 7).

Checks every shipped binary WITHOUT running Windows:
  1. architecture = PE32 i386 (the client is 32-bit)
  2. every proxy exports the full name list generated from wine specs
  3. key exports the real client imports are present
  4. the core exports the rundll32/RixSetVector/SelfTestHeap entry points
  5. imports look sane (kernel32/user32 always; no accidental game-DLL deps)
  6. S109 NEW: the core actually contains the first-chance fatal machinery
     (version banner, FATAL-FC marker, heap-corruption popup text,
     demand-paging annotation, standby-thread log line)
  7. S109 NEW: test exes import WINMM so the proxies chain-load the core
Exit code 0 = ALL PASS.
"""
import re
import subprocess
import sys
import pefile

OUT = "/home/z/my-project/output"
OBJDUMP = "objdump"

PROXIES = {
    "winmm":   ["timeGetTime", "timeBeginPeriod", "timeEndPeriod", "timeGetDevCaps",
                "midiOutGetNumDevs", "waveOutOpen", "mciSendCommandA"],
    "ws2_32":  ["WSAStartup", "socket", "connect", "send", "recv", "htons",
                "WSAGetLastError", "inet_addr"],
    "wsock32": ["socket", "htons", "htonl", "ntohs", "inet_addr", "accept",
                "WSAStartup"],
    "imm32":   ["ImmGetContext", "ImmIsIME", "ImmGetCompositionStringA",
                "ImmSetCompositionWindow"],
}

CORE_EXPORTS = ["RixErrorPop_Uninstall", "RixSetVector", "SelfTest",
                "SelfTestCrash", "SelfTestHeap"]

# S109: the new machinery must exist in the shipped binary
CORE_STRINGS = [
    b"S109 v3.0",                  # version banner
    b"[FATAL-FC]",                  # first-chance fatal log marker
    b"CORRUPCION DE HEAP",          # popup/report text
    b"[fatal-fc] hilo de popup",    # standby thread ready line
    b"demand-paging del engine",   # AV page-boundary annotation
    b"first-chance fatal (standby thread)",  # dump reason
    b"[dump] preload dbghelp",      # preload log line
]

fails = []
passes = 0


def objdump_p(path):
    return subprocess.run([OBJDUMP, "-p", path], capture_output=True,
                          text=True, errors="replace").stdout


def check(cond, msg):
    global passes
    if cond:
        passes += 1
        print(f"  PASS  {msg}")
    else:
        fails.append(msg)
        print(f"  FAIL  {msg}")


def arch_of(path):
    out = subprocess.run([OBJDUMP, "-f", path], capture_output=True,
                         text=True, errors="replace").stdout
    return "pei-i386" in out and "i386" in out


def exports_of(path):
    """authoritative export-name list via pefile (objdump's table layout
    interleaves sections in a way that is easy to mis-parse)."""
    try:
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
        names = [e.name.decode(errors="replace")
                 for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name]
        pe.close()
        return names
    except Exception:
        return []


def imports_of(path):
    out = objdump_p(path)
    return re.findall(r"DLL Name:\s+(\S+)", out)


def expected_count(proxy):
    h = open(f"/home/z/my-project/scripts/s109/proxies/{proxy}/"
             f"{proxy}_names.h").read()
    m = re.search(r"#define \w+_EXPORTS (\d+)", h)
    return int(m.group(1))


print("== core RixErrorPop.dll ==")
core = f"{OUT}/RixErrorPop.dll"
check(arch_of(core), "RixErrorPop.dll es PE32 i386")
exps = exports_of(core)
for e in CORE_EXPORTS:
    check(e in exps, f"export {e} presente en core")
imps = imports_of(core)
check("KERNEL32.dll" in " ".join(imps).upper() or
      any("KERNEL32" in i.upper() for i in imps), "core importa kernel32")
check(any("USER32" in i.upper() for i in imps), "core importa user32")
bad = [i for i in imps if i.lower().startswith(("engine", "entities", "gamemp"))]
check(not bad, f"core sin dependencias del juego ({bad})")

# S109: machinery strings actually baked into the shipped binary
blob = open(core, "rb").read()
for s in CORE_STRINGS:
    check(s in blob, f"el core contiene {s!r}")

print("== ini S109 ==")
ini = open(f"{OUT}/RixErrorPop.ini", encoding="utf-8",
           errors="replace").read()
for key in ("popup_heap_fatal=1", "popup_wait_secs=120"):
    check(key in ini, f"RixErrorPop.ini contiene {key}")

for proxy, keys in PROXIES.items():
    print(f"== {proxy}.dll ==")
    path = f"{OUT}/{proxy}.dll"
    check(arch_of(path), f"{proxy}.dll es PE32 i386")
    exps = exports_of(path)
    want = expected_count(proxy)
    check(len(exps) >= want, f"{proxy}.dll exporta {len(exps)} >= {want} nombres")
    for k in keys:
        check(k in exps, f"{proxy}.dll exporta {k}")
    imps = imports_of(path)
    bad = [i for i in imps if i.lower().startswith(("engine", "entities", "gamemp"))]
    check(not bad, f"{proxy}.dll sin dependencias del juego ({bad})")

print("== test exes ==")
for t in ("test_time.exe", "test_crash.exe", "test_exit.exe"):
    check(arch_of(f"{OUT}/{t}"), f"{t} es PE32 i386")
    imps = imports_of(f"{OUT}/{t}")
    check(any("WINMM" in i.upper() for i in imps),
          f"{t} importa WINMM (carga el proxy al probar)")
check(any("WS2_32" in i.upper()
          for i in imports_of(f"{OUT}/test_time.exe")),
      "test_time.exe importa ws2_32")

print()
print(f"TOTAL: {passes} PASS / {len(fails)} FAIL")
if fails:
    print("FAILURES:")
    for f in fails:
        print(f"  - {f}")
    sys.exit(1)
print("ALL PASS")
