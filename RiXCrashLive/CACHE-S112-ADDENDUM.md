CACHE.md S112 ADDENDUM — paste into CACHE.md (English on purpose, Golden Rule #5)

## 10. CRASH-LIVE KIT v2 (S112) — real game folder + double-click launchers
- CONFIRMED REAL GAME FOLDER (user, S112):
  C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin
  (rix.exe lives here; client Bin. The server folder next to it is covered by
  the GLOBAL LocalDumps rule; use -GameFolder to tail its logs specifically.)
- Deliverable: RiXGames-CRASH-LIVE-v2-S112.zip (folder RiXCrashLive/).
  Same mandatory layer (WER LocalDumps global + per-exe, DumpType=2,
  C:\RakionCrashes\dumps, DumpCount 20, DontShowUI=1) and same live layer
  (log classifier, per-second process-death detection, Event 1000 watcher,
  dump watcher + async cdb, dashboard :8787) as v1, PLUS:
  * default -GameFolder = the confirmed real path in start-live-monitor.ps1
    AND install-crash-guards.ps1 (precedence: explicit arg > rix.exe beside
    script > confirmed path > Desktop auto-locate depth 4);
  * 5 double-click .bat launchers (1-INSTALAR-GUARDIAS self-elevates UAC,
    2-INICIAR-MONITOR opens the titled monitor window + browser dashboard,
    3-ANALIZAR-DUMPS, 4-ABRIR-DUMPS, DESINSTALAR-GUARDIAS);
  * DICCIONARIO-*.txt INCLUDED in the kit -> cdb reports auto-resolve the
    EntitiesMP RVA to a function name via the analyze scripts' grep.
- Evidence protocol unchanged: .dmp (+ .dmp.txt if cdb) + snap-*.txt +
  live_log.txt red lines -> agent. RVA base EntitiesMP 0x35000000 (§2.2).
