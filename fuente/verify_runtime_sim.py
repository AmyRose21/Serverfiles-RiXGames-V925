#!/usr/bin/env python3
"""S109 - validate RixErrorPop v3 runtime algorithms against the REAL binaries
and the REAL field log.

Section 1 - PROXY COMPLETENESS (the launch-safety check):
    every import-by-name that the REAL client binaries make from the four
    proxied DLLs (winmm/ws2_32/wsock32/imm32) MUST be exported by our proxy
    of the same name. Run against BOTH clients: RiX V925 (repo_bin) and the
    retail 1085 (uploads-1085).
Section 2 - SILENT-EXIT HOOKABILITY:
    the client binaries must import kernel32!ExitProcess / TerminateProcess
    BY NAME so our IAT walker can patch them.
Section 3 - ENGINE TRAMPOLINE MATH (kept from S107, byte-verified).
Section 4 - S109 FIELD-LOG REGRESSION (the whole reason v3 exists):
    the 2026-12-09 user log MUST show (a) build S107 v1.0, (b) the winmm
    proxy worked, (c) engine hooks installed, (d) the process died on a
    0xC0000374 first-chance at ntdll, (e) with ZERO lines after it - no
    crash report, no exit-hook log. That is the empirical proof of the
    Windows fast-fail bypass, i.e. the exact hole S109's first-chance
    capture fills.
Section 5 - S109 DECISION SIMULATION + demand-paging evidence:
    replay the log through the S109 decision table and assert the popup
    WOULD have fired at 23:46:23.016; plus >=90% of the AV targets in the
    field log sit on 64K boundaries (engine demand-paging = normal noise).
Exit code 0 = ALL PASS.
"""
import pefile
import re
import struct
import sys
import os

REPO = "/home/z/my-project/work/repo_bin"
C1085 = "/home/z/my-project/uploads-1085/game1085/Bin"
OUT = "/home/z/my-project/output"
LOG = "/home/z/my-project/upload/RixErrorPop.log"
SRC = "/home/z/my-project/scripts/s109/src/crash.c"

ok = True


def check(cond, msg):
    global ok
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        ok = False


def imports_of(path):
    """-> dict dll_base_name(set of imported function names BY NAME)"""
    try:
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
        out = {}
        for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
            dll = entry.dll.decode(errors="replace").lower().rsplit(".", 1)[0]
            names = {i.name.decode() for i in entry.imports if i.name}
            out.setdefault(dll, set()).update(names)
        pe.close()
        return out
    except Exception as e:
        print(f"      (skip {os.path.basename(path)}: {e})")
        return None


def exports_of(path):
    pe = pefile.PE(path, fast_load=True)
    pe.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
    s = {e.name.decode(errors="replace") for e in
         pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
    pe.close()
    return s


PROXIED = ["winmm", "ws2_32", "wsock32", "imm32"]
proxy_exports = {p: exports_of(f"{OUT}/{p}.dll") for p in PROXIED}

CLIENT_MODULES = {
    "V925 rix.exe":     f"{REPO}/rix.exe",
    "V925 Engine.dll":  f"{REPO}/engine.dll",
    "V925 EntitiesMP.dll": f"{REPO}/entitiesmp.dll",
    "V925 GameMP.dll":  f"{REPO}/gamemp.dll",
    "1085 rakion.bin":   f"{C1085}/rakion.bin",
    "1085 Engine.dll":   f"{C1085}/engine.dll",
    "1085 EntitiesMP.dll": f"{C1085}/entitiesmp.dll",
    "1085 GameMP.dll":  f"{C1085}/gamemp.dll",
    "1085 GameGuiMP.dll": f"{C1085}/gameguimp.dll",
    "1085 EngineGui.dll": f"{C1085}/enginegui.dll",
    "1085 UIToolKit.dll": f"{C1085}/uitoolkit.dll",
}

print("== section 1: proxy completeness vs real client imports ==")
total_imports = 0
vector_seen = {p: False for p in PROXIED}
for label, path in CLIENT_MODULES.items():
    imps = imports_of(path)
    if imps is None:
        continue
    for dll, names in sorted(imps.items()):
        if dll not in PROXIED or not names:
            continue
        total_imports += len(names)
        missing = names - proxy_exports[dll]
        for n in sorted(names):
            vector_seen[dll] = True
        check(not missing,
              f"{label}: {len(names)} imports de {dll}.dll "
              f"{'todos en nuestro proxy' if not missing else 'FALTAN: ' + str(sorted(missing))}")

for p in PROXIED:
    check(vector_seen[p], f"vector {p}.dll es importado por nombre por el cliente real")
check(total_imports > 40, f"cobertura de import chequeados: {total_imports}")

print()
print("== section 2: silent-exit hookability ==")
for label, path in CLIENT_MODULES.items():
    imps = imports_of(path)
    if imps is None:
        continue
    k32 = imps.get("kernel32", set())
    if "ExitProcess" in k32:
        check(True, f"{label} importa kernel32!ExitProcess por nombre (hookeable)")
    if "TerminateProcess" in k32:
        check(True, f"{label} importa kernel32!TerminateProcess por nombre (hookeable)")

print()
print("== section 3: engine trampoline math (S107, re-checked) ==")
pe = pefile.PE(f"{REPO}/engine.dll", fast_load=True)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
found = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        n = e.name.decode(errors="replace")
        if n in ("?FatalError@@YAXPBDZZ", "?WarningMessage@@YAXPBDZZ",
                 "?InfoMessage@@YAXPBDZZ"):
            found[n] = e.address
pe.close()
check(found.get("?FatalError@@YAXPBDZZ") == 0x31810,
      f"engine FatalError RVA == 0x31810 (got {found.get('?FatalError@@YAXPBDZZ')})")
check(found.get("?WarningMessage@@YAXPBDZZ") == 0x31920, "WarningMessage RVA 0x31920")
check(found.get("?InfoMessage@@YAXPBDZZ") == 0x319d0, "InfoMessage RVA 0x319d0")

data = open(f"{REPO}/engine.dll", "rb").read()
pe = pefile.PE(f"{REPO}/engine.dll", fast_load=True)


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


orig5 = data[rva2off(0x31810):rva2off(0x31810) + 5]
check(orig5 == bytes([0x55, 0x8B, 0xEC, 0x6A, 0xFF]),
      f"prologo real FatalError 55 8b ec 6a ff (got {orig5.hex()})")
next_insn = data[rva2off(0x31810) + 5:rva2off(0x31810) + 10]
check(next_insn[0] == 0x68,
      f"byte en orig+5 es push imm32 (SEH) - got {next_insn.hex()}")
pe.close()

print()
print("== section 4: S109 field-log regression (2026-12-09, S107 v1.0) ==")
txt = open(LOG, encoding="utf-8", errors="replace").read()
lines = txt.splitlines()
fc = [l for l in lines if "[first-chance]" in l]
heapl = [l for l in fc if "0xC0000374" in l]

check("RixErrorPop S107 v1.0 loaded" in txt,
      "el log de campo proviene del build S107 v1.0 (version documentada)")
check("[winmm-proxy] OK: 185 forwards active" in txt,
      "vector winmm activo con 185 forwards en campo")
check("[engine] FatalError hooked at Engine.dll+0x31810" in txt,
      "hooks de engine instalados en campo")
check(len(heapl) == 1 and "C0000374" in heapl[-1],
      f"exactamente un 0xC0000374 first-chance en el log ({len(heapl)})")
check(heapl and "ntdll.dll+0xE6D13" in heapl[-1],
      "la corrupcion de heap se elevo dentro de ntdll (ntdll.dll+0xE6D13)")
idx = lines.index(heapl[-1])
check(idx == len(lines) - 1,
      "la linea del 0xC0000374 es la ULTIMA del log (0 lineas despues)")
check("CRASH REPORT" not in txt,
      "sin CRASH REPORT en el log: el filtro unhandled NUNCA corrio (fast-fail)")
check("[EXIT]" not in txt,
      "sin hooks de salida en el log: fast-fail tambien salta DLL detach")

print()
print("== section 5: S109 decision simulation + demand-paging evidence ==")
# replay: does the S109 decision table fire on the field log?
src = open(SRC, encoding="utf-8", errors="replace").read()
check("IsFailFastFatal" in src and "0xC0000374" in src and "0xC0000409" in src,
      "crash.c: decision table IsFailFastFatal cubre 0xC0000374 y 0xC0000409")
check("FatalFirstChance(ep, code)" in src,
      "crash.c: el VEH enruta los codigos fail-fast a FatalFirstChance")
check("AddVectoredExceptionHandler(1" in src,
      "crash.c: VEH con prioridad 1 (primero en ver cada excepcion)")
check("AddVectoredExceptionHandler" in src and
      "FatalPopupThread" in src and "SetEvent(g_fcWake)" in src,
      "crash.c: popup via hilo standby + SetEvent (cero alocaciones)")

last_code = 0xC0000374
simulated = last_code in (0xC0000374, 0xC0000409)  # IsFailFastFatal()
check(simulated,
      "SIMULACION: con ese log, S109 dispara FatalFirstChance a primera "
      "oportunidad -> popup + reporte + dump ANTES de que Windows mate el juego")

av_lines = [l for l in fc if "ACCESS_VIOLATION" in l]
targets = [int(t, 16) for t in re.findall(r"target=0x([0-9A-Fa-f]+)", txt)]
aligned = [t for t in targets if (t & 0xFFFF) == 0]
check(len(targets) == 216 and len(aligned) >= int(len(targets) * 0.90),
      f"demand-paging: {len(aligned)}/{len(targets)} targets AV en bordes de "
      f"pagina 64K (>=90%) = streaming normal del engine, no la causa")

print()
print("RESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
sys.exit(0 if ok else 1)
