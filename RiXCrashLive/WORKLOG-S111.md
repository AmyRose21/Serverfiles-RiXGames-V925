# WORKLOG S111 — CRASH LIVE kit (live streaming + mandatory recording)

## Date
2026-12-10

## Context
- User report: "v60 crashed again, the log says nothing concrete; I need
  something that STREAMS errors LIVE and records game crashes MANDATORILY."
- Evidence analyzed this session: `upload/RixErrorPop.log` (S107 v1.0,
  507 lines, session 12-09 23:32). Line census:
  - ~440 noise lines: `code=0xC0000005 (ACCESS_VIOLATION)` + `AV type=READ
    target=0xNNNN0000` (page-aligned) at Engine.dll/MSVCR100/EntitiesMP —
    demand paging, S109 already classified as NORMAL.
  - Lethal signals present that day: 1x `AV type=WRITE`, 3x E06D7363 C++
    exceptions, 1x AV at rix.exe, final `0xC0000374 HEAP_CORRUPTION` at
    ntdll+0xE6D13 → process died. (This is the crash v60 diagnosed/fixed:
    property tables +0x08 of CDLLEntityClass.)
- Gap: fatal line buried in noise; no guaranteed dump when the process dies
  silently; nothing live.

## Delivered — RiXGames-CRASH-LIVE-v1-S111.zip (folder RiXCrashLive/)
| File | Purpose |
|---|---|
| install-crash-guards.ps1 | ADMIN once. WER LocalDumps (DumpType=2 full) GLOBAL + per-exe (rix.exe always + every exe under -GameFolder). DontShowUI=1 so WER popup never blocks. WerSvc started. DumpFolder C:\RakionCrashes\dumps, DumpCount 20. Users-group write grant (SID S-1-5-32-545, locale-proof). |
| start-live-monitor.ps1 | LIVE: (1) tails RixErrorPop.log + any *.log under game folder (starts at EOF, only NEW lines; detects log recreation on restart); (2) CLASSIFIER — noise collapsed to counters (AV READ page-aligned), CRITICAL = AV WRITE / 0xC0000374 / 0xC0000409 / EIP=0x00000000 / EIP inside rix.exe, WARN = C++ E06D7363 + AV READ non-page-aligned; (3) process-death detection per-second (pid-level, per watched exe); (4) Event Log 1000/1001 watcher → app/module/exception/offset; (5) dump-folder watcher → announces + async cdb !analyze -v (offline symbols) → key fields + EntitiesMP RVA auto-grep across DICCIONARIO-*.txt next to script; (6) dashboard http://localhost:8787 (fetch /raw every 1s, dark feed, 30s meta fallback; /raw plain text; also writes dashboard.html); (7) everything persisted to live_log.txt; (8) crash → log-snapshots\snap-*.txt (last 120 lines of every tailed log); (9) optional -BindAll / -WithProcDump (auto-downloads Sysinternals ProcDump, attaches -accepteula -ma -e -t) / -CdbPath / -LogPaths / -WatchProcesses / -Port. |
| analyze-dumps.ps1 | Batch post-mortem: cdb (x86 first) !analyze -v per dump → <dump>.dmp.txt + console summary (EXCEPTION_CODE / FAULTING_MODULE / MODULE_NAME / STACK), EntitiesMP RVA extraction, DICCIONARIO auto-grep. If no cdb: prints Event 1000 fallback (module+exception+offset for 7 days) + SDK download link. |
| uninstall-guards.ps1 | Removes LocalDumps rules (dumps kept). |
| LEEME-S111-CRASH-LIVE.txt | Spanish install guide (3 steps) + what to send back. |

## Design decisions (why)
- LocalDumps chosen as the MANDATORY layer: OS-level, works even if the game
  swallows its own logging or dies without WER UI; independent of which
  RixErrorPop version is injected. ProcDump is OPT-IN only because a debugger
  attach can trip anti-cheat.
- cdb runs OFFLINE (no symbol server) by default: fast (5-15s), and game DLLs
  have no PDBs anyway — module+RVA is what feeds our hex dictionaries.
- Classifier keys off the WRITE vs READ distinction and page alignment
  (target % 0x1000 == 0 → demand paging noise). This matches the verified
  S110 diagnosis where the single corrupt WRITE was the smoking gun.
- Snapshot-on-death (last 120 log lines) closes the "the fatal line never got
  flushed" hole.

## How to use (user)
1. ADMIN: `install-crash-guards.ps1 -GameFolder <client Bin>`
2. Normal PS, keep open: `start-live-monitor.ps1 -GameFolder <client Bin>`
3. Browse http://localhost:8787 ; play; on crash send red lines + snap-*.txt
   (+ .dmp.txt if cdb installed).

## Next steps
- On next crash: read FAULTING_MODULE + RVA. If EntitiesMP.dll → map RVA
  against CACHE.md §2.2 / DICCIONARIO-ENTITIESMP-1085.txt (paste hit back to
  agent for function identification). If the module is MSVCR100/ntdll with
  HEAP_CORRUPTION again → property-table theory needs a v61 (check enum* or
  offsets of the 132 descriptors).
- Unrelated pending: XFS post-parse 0x362111E0 for Amelia_demon model files.
