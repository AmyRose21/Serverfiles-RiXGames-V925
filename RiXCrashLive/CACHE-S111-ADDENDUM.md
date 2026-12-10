CACHE.md S111 ADDENDUM — paste into CACHE.md (English on purpose, Golden Rule #5)

## 9. CRASH-LIVE KIT (S111) — mandatory crash recording + live streaming
- Deliverable: RiXGames-CRASH-LIVE-v1-S111.zip (folder RiXCrashLive/).
  See WORKLOG-S111.md inside the zip for the full sheet.
- MANDATORY layer: WER LocalDumps (HKLM\...\Windows Error Reporting\LocalDumps)
  global DumpType=2 + per-exe (rix.exe + everything under the client Bin);
  DumpFolder C:\RakionCrashes\dumps. ANY unhandled exception in ANY exe leaves
  a full dump even if the game logs nothing. DontShowUI=1 (no blocking popup).
- LIVE layer: start-live-monitor.ps1 — real-time RixErrorPop.log classifier:
  NOISE (collapsed to counter) = 0xC0000005 + AV READ page-aligned target
  (demand paging, S109 classification automated); CRITICAL (red+beep+
  log-snapshot) = AV WRITE / 0xC0000374 HEAP_CORRUPTION / 0xC0000409 /
  EIP=0x00000000 / EIP in rix.exe; WARN = E06D7363 C++ + AV READ non-aligned.
  Also: per-second process-death detection (pid level), Event 1000 watcher,
  dump watcher + async cdb !analyze (offline symbols), EntitiesMP RVA
  auto-grep over DICCIONARIO-*.txt placed next to the script, dashboard
  http://localhost:8787 (fetch /raw 1s), live_log.txt permanent record,
  log-snapshots\snap-*.txt on every crash (last 120 lines per tailed log).
- Crash-evidence protocol from now on: dump .dmp (+ .txt report if cdb) +
  snap-*.txt + red dashboard lines → send to agent. RVA mapping: EntitiesMP
  VA base 0x35000000 (CACHE §2.2); fault in MSVCR100/ntdll + 0xC0000374
  again would re-implicate the v60 property tables (v61 candidate).
