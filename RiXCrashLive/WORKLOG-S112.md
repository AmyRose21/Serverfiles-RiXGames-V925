# WORKLOG S112 — CRASH LIVE v2 (real game folder baked in + double-click)

## Date
2026-12-10

## Context
- User message: "enrealidad la direccion del juego es este:
  C:\Users\AM\Desktop\Server de rakion privado\Client V925RiXGames\Bin"
  -> the CONFIRMED REAL game folder (client Bin). The S111 kit required
  typing -GameFolder manually; that friction is now removed.

## Changes vs v1 (S111)
| File | Change |
|---|---|
| start-live-monitor.ps1 | DEFAULT -GameFolder is now the confirmed real path (priority: explicit -GameFolder > rix.exe next to script > confirmed path > Desktop auto-locate depth 4). Banner/dashboard S112. No command typing needed. |
| install-crash-guards.ps1 | DEFAULT -GameFolder = confirmed real path (empty param -> baked default). Banner S112; final "next step" now points to the double-click launcher. |
| uninstall-guards.ps1 | Banner S112. |
| 1-INSTALAR-GUARDIAS.bat | NEW. Double-click; self-elevates via UAC (Start-Process -Verb RunAs re-launch); runs install-crash-guards.ps1 with defaults. |
| 2-INICIAR-MONITOR.bat | NEW. Double-click; opens monitor in a titled window ("RiX MONITOR EN VIVO (dejar abierto)"), waits 4s, opens http://localhost:8787 in the default browser, prints instructions. |
| 3-ANALIZAR-DUMPS.bat | NEW. Double-click wrapper for analyze-dumps.ps1 (keeps window open). |
| 4-ABRIR-DUMPS.bat | NEW. Opens/creates C:\RakionCrashes\dumps in Explorer. |
| DESINSTALAR-GUARDIAS.bat | NEW. Double-click; self-elevates; runs uninstall-guards.ps1. |
| DICCIONARIO-*.txt (5) | NOW INCLUDED in the kit (~80 KB): dump analysis auto-greps EntitiesMP RVA and names the function without the user copying files. |
| LEEME-S112-CRASH-LIVE.txt | Rewritten: 3-step double-click flow; old LEEME-S111 removed from the kit folder (kept in the v1 zip). |

## Verification
- s111_ps_syntax_check.py: OK on all 4 .ps1 (S111 tokenizer checker reused).
- ASCII-only check: all .bat + .ps1 pure ASCII (no codepage risk in cmd).
- Startup-block logic reviewed: correct precedence, no duplicated Add-Event,
  here-string in Render-Page untouched (checker validates heredoc states).
- .bat quoting: paths with spaces always double-quoted; %~dp0/%~f0 used for
  self-reference; elevation pattern (net session + Start-Process -Verb RunAs)
  standard.

## How to use (user) — all double-click
1. 1-INSTALAR-GUARDIAS.bat (admin, once) — mandatory dump recording ON.
2. 2-INICIAR-MONITOR.bat — leave window open; dashboard opens itself.
3. Play, summon demon amelia, crash -> red lines + beep + dump recorded.
4. 3-ANALIZAR-DUMPS.bat after any crash (best with cdb installed).

## Next steps
- On the next crash: FAULTING_MODULE + RVA. If EntitiesMP.dll -> the v60
  property-table family needs a v61 look (enum*/offsets of the 132
  descriptors). If MSVCR100/ntdll + 0xC0000374 again -> heap corruption
  upstream of the free.
- Unrelated pending: XFS post-parse 0x362111E0 for Amelia_demon model files.
