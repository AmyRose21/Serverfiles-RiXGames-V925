# WORKLOG — RiX Rakion Server (running progress record)

> Golden Rule #9/#10/#12: keep a running worklog so no session loses context.
> Append-only, English, newest session LAST. Zips must always carry the
> latest copy of this file.

## Session log

### S107 — 2026-12-10 — RixErrorPop: in-game error catcher with popups
REQUEST: build a DLL that pulls errors directly from the game and shows them
in popup dialogs, to finally see WHY the client dies (Amelia spam crash).

DONE (all verified, see verify_static.py + verify_runtime_sim.py = ALL PASS):
1. Fetched repo tree (Rule 1). Located: MonitorRix-v2 is a PowerShell kit;
   prior session docs exist (LEARNING.md 81KB, CACHE.md 62KB, DICCIONARIO-*);
   binaries at repo root: rix.exe, Engine.dll, EntitiesMP.dll (MD5
   27523ec4... = the ACTUAL the user confirmed), GameMP.dll, version.dll
   (= Raiber platform, DO NOT touch), Servidor.exe (x64 .NET, irrelevant
   for the 32-bit hooks).
2. Verified TASK "MonitorRix MD5 update + auto-finder" was ALREADY DONE by
   S104/S106: ps1 line ~154 registers 27523EC4... as ACTUAL; md5-diccionario
   line 21 carries it; option 8 = the auto-finder. No work needed.
3. Downloaded real binaries; built the hex map of Engine.dll error reporting
   (DICCIONARIO-RIXERRORPOP-S107.txt section A): FatalError RVA 0x31810
   (ordinal 1637), Warning 0x31920, Info 0x319d0, MessageBoxA IAT
   0x3627957c, exit IAT 0x3627931c, reentry guard 0x31df78.
4. KEY REVERSING FIND: Engine.dll exports SetErrorFatalErrorCallback (ordinal
   3428) BUT the callback global Engine+0x2fdbd8 is write-only - NOTHING ever
   calls it. The API is vestigial Rakion-era dead code. Clean callback
   registration is impossible -> trampolines on the three exports instead.
5. Built RixErrorPop.dll (32-bit, zig cc / clang+lld, x86):
   - VEH: logs EVERY first-chance exception with Module+offset (the channel
     that sees errors the engine swallows); C++ throw text decoding heuristic;
     ring buffer of last 16 events.
   - Unhandled exception filter: popup with exception name, module+offset,
     registers, stack snapshot, EBP call stack, recent events; returns
     CONTINUE_SEARCH so WER/MonitorRix dumps still happen.
   - SUEF block: IAT-rewrites SetUnhandledExceptionFilter in every module +
     periodic reassert (game cannot silence us); chained filters logged.
   - Engine trampolines: 5-byte steal (55 8b ec 6a ff), near-RWX springboard
     page (base-relative, rel32 always fits), naked varargs forwarders
     forwarding the raw stack (no arg reconstruction needed). Byte-verified
     against the retail Engine.dll before patching; auto-skip on mismatch.
   - MessageBoxA/W IAT mirror in every module: captures the text of every
     game dialog (including the engine "Exception!!" box) into the log +
     optional context popup for error-ish captions.
   - Rate limiting (per-site popups), clipboard copy, rotating log,
     RixErrorPop.ini config, SelfTest/SelfTestCrash rundll32 exports.
6. Built winmm.dll proxy: 185 name exports (wine winmm.spec), thunks
   jmp [g_ptrs+4N] to the REAL System32\winmm (absolute-path load); loads
   RixErrorPop.dll automatically. rix.exe+Engine+GameMP all import
   WINMM!timeGetTime BY NAME (pefile-verified) -> safe. version.dll slot
   intentionally NOT used (Raiber lives there - S79 lesson).
7. Verification (Rule 7): PE/export/import checks, machine-code check of the
   three naked forwarders (found via g_hooks data pointers after lld
   stripped symbols), IAT-walker simulation against the real rix.exe /
   Engine.dll (found thunk VAs match objdump ground truth: 0x3627957c etc.),
   trampoline byte math simulation (E9->spring->handler; trampoline -> orig+5
   lands exactly on the SEH scope push 0x3625e028). ALL PASS.
8. MEGA client 1085: BLOCKED in sandbox (megatools builds server 503;
   mega.py incompatible with python 3.12 asyncio; apt needs root). Asked the
   user for an HTTP mirror (Drive/Dropbox/GitHub release) or a repo upload
   of the Bin folder / Rakion.xfs. The S106 xfs research needs that file.

BUILD NOTES for future sessions:
- zig cc (pip ziglang 0.17.1) works for i686 PE: `python3 -m ziglang cc
  -target x86-windows-gnu -shared ...`. lld via zig REJECTS some flags:
  --def-file, -Map, --kill-at are all "unsupported linker arg". Use
  .drectve /export:NAME=SYMBOL@N blocks in C __asm__ strings instead of
  def-files; symbol in directive has NO leading underscore (lld adds one).
- --gc-sections silently deleted the rundll32 exports (nothing calls them
  internally). Do not use it on DLLs with external-only exports.
- zig links against UCRT (api-ms-win-crt-*) -> Windows 10+ only. Fine for
  this user (INFORME shows 10.0.19041). For Win7 support we would need to
  avoid CRT or link msvcrt instead.
- STD call exports get @N decorated: use drectve aliases for clean names.

NEXT (S108+):
- User runs SelfTest + plays an Amelia spam session; we read RixErrorPop.log
  first-chance lines, resolve the crashing offset in EntitiesMP.dll, fix it.
- Need client 1085 via HTTP mirror for Rakion.xfs -> real Amelia assets ->
  spam-error root fix + texture 158.
- Optional: hook CTStream::ExceptionFatalError (RVA 0x4aca0) if the xfs
  read path throws stream errors during the Amelia session.
### S108 — 2026-12-10 — RixErrorPop v2: multi-vector + proof-of-life + silent-exit capture

USER REPORT (v1 in the field): "pegue los 2 dll y nada paso. no salio ni
error ni nada. simplemente se cerro el rakion" -> nothing visible triggered.
Diagnosis: v1 (a) had only ONE load vector (winmm.dll) that fails silently
if pasted into the wrong folder or quarantined by the AV, (b) gave the user
no way to verify it was loaded, and (c) did not watch the engine's silent
exit path (ExitProcess/TerminateProcess after swallowing an exception).

DONE (all verified, see batteries below):
1. Golden Rule 1: repo re-checked via `git ls-remote` -> HEAD
   c87e27585845c101b022ee38bfaa46148c97b35e + client binaries re-analyzed
   with objdump/pefile (V925 repo_bin + retail 1085 uploads).
2. REAL client import tables mapped (both clients):
   - V925 rix.exe imports WINMM.dll, WS2_32.dll, IMM32.dll (by NAME) and
     a CUSTOM VERSION.dll (Raiber platform - NOT touched, S79 lesson).
   - V925 Engine.dll imports WINMM.dll + WSOCK32.dll.
   - retail 1085 rakion.bin imports WINMM, WS2_32, IMM32, VERSION, WTSAPI32,
     BugTrap, ATL100; its Engine.dll imports WINMM + WSOCK32.
   - FACT: rix.exe uses TerminateProcess; rakion.bin uses ExitProcess.
3. Built 4 load-vector proxies from wine .spec name lists:
   winmm.dll (185 exports), ws2_32.dll (133), wsock32.dll (66),
   imm32.dll (92). Each forwards every export to the REAL SysWOW64 dll via
   absolute-path LoadLibrary + naked jmp thunks, LoadLibrary()s
   RixErrorPop.dll, reports its name via the new RixSetVector export, and
   keeps a named presence event alive for the F12 status list.
4. New core components:
   - status.c: startup popup (proof-of-life, cfg show_startup=1), F12
     status popup (vector + active proxies + counts + log path, ACEPTAR
     opens the log in notepad), proxy presence events, RixSetVector.
   - exit_hook.c: IAT hooks on kernel32!ExitProcess + TerminateProcess and
     user32!PostQuitMessage (log-only) in EVERY module; popup + one-shot
     dump when the exit is "interesting" (non-zero code OR a first-chance
     exception within 15s) and no crash popup was shown in the last 30s.
   - dump.c: one-shot RakionCrash.dmp via dbghelp!MiniDumpWriteDump
     (system dbghelp preferred, the client's bundled copy as fallback;
     works because MiniDumpWriteDump exists since dbghelp 5.1).
5. crash.c: Dump_Write(ep) on unhandled exceptions BEFORE the popup;
   g_firstChanceCount / g_nativePopups counters; Ring_RecentWithin(ms)
   helper; one-line Spanish intro inside reports (user language).
6. engine_hook.c: Dump_Write(NULL) on engine FatalError (state snapshot).
7. Config: [popup] show_startup / show_silent_exit, [status] status_vk
   (F12=123, 0=off), [dump] write_dump; monitor_secs default 7200 so F12
   lives the whole session. Full Spanish-commented RixErrorPop.ini.
8. GOTCHA fixed during build: CreateEventA handles MUST be kept or the
   event dies when the last handle closes (presence events in the proxies
   + core now store their handle in a static).
9. Verification (Golden Rule 7):
   - verify_static.py: 51/51 PASS (all PE32 i386; all proxy export lists
     complete vs generated counts; key exports present; core exports
     RixSetVector/SelfTest/SelfTestCrash/RixErrorPop_Uninstall; no
     game-DLL dependencies anywhere).
   - verify_runtime_sim.py: ALL PASS - proxy COMPLETENESS against the real
     binaries: every by-name import from winmm/ws2_32/wsock32/imm32 of
     rix.exe + Engine + EntitiesMP + GameMP (V925) and rakion.bin +
     Engine + EntitiesMP + GameMP + GameGuiMP + EngineGui + UIToolKit
     (retail 1085) exists in our proxies (152 imports checked, 0 missing);
     silent-exit APIs confirmed hookable in 11 modules; Engine trampoline
     math (0x31810, prologue 55 8B EC 6A FF, SEH push at +5) re-verified.
   - Wine runtime: NOT possible in this sandbox (no root for apt wine32);
     runtime verification is user-side by design: startup popup, F12
     status, rundll32 SelfTest/SelfTestCrash.

BUILD NOTES for future sessions:
- objdump's PE "[Ordinal/Name Pointer] Table" lines carry "+base[N]" and a
  hint column; regex parsing produced phantom failures twice. Use pefile.
- ziglang 0.17.1 reinstalled via pip (sandbox recycling wipes it).
- named events must keep their handles (see #8).

NEXT (S109+):
- Read the user's RixErrorPop.log from an Amelia spam session; resolve the
  module+offset; root-cause fix (entitiesmp patch or XFS asset fix via the
  S106 research; retail 1085 assets already in uploads-1085).
- MonitorRix MD5 task: confirmed DONE since S104/S106.
- texture 158: pending on the XFS work (assets available now).
### S109 — 2026-12-10 — RixErrorPop v3: first-chance fatal capture (heap corruption popup)

USER REPORT (v1/S107 in the field, this session): "si salio... no vi pop pero
si dejo un log el anterior estaba bn" -> the S107 kit DID work (winmm proxy
loaded, 185 forwards, engine hooks installed, SUEF capture active) but the
popup never appeared and Rakion closed silently.

LOG ANALYSIS (upload/RixErrorPop.log, 2026-12-09 session, 507 lines):
- 436 first-chance exceptions over ~14 minutes of play.
- 216 AVs, 206/216 (95.4%) with targets on 64K page boundaries, sequential
  pages, raised from the Engine.dll pager cluster (0x167F00-0x168300,
  0x4C903-0x4CAC7) + MSVCR100 checked-memcpy sites + EntitiesMP model reads:
  Serious Engine demand-paging, ALL handled by engine SEH = normal noise.
- THE KILLER: [12-09 23:46:23.016] 0xC0000374 HEAP_CORRUPTION at
  ntdll.dll+0xE6D13 - and it is the LAST line of the log. No crash report,
  no [EXIT] lines, no unhandled-filter run. Empirical proof of the Windows
  fast-fail bypass: for 0xC0000374/0xC0000409 the kernel kills the process
  right after the first-chance pass; the unhandled filter never runs, DLL
  detach never runs. That is the exact hole that made the user's popup
  impossible in every previous version.

DONE (S109 v3.0, all verified - batteries below):
1. Golden Rule 1: repo re-checked (WebFetch) - HEAD c87e275, 82 commits, no
   new Bin/winmm/error-DLL changes; nothing to re-analyze there. This
   session's delivery is tooling only; no repo file modified.
2. crash.c: FIRST-CHANCE FATAL capture for 0xC0000374 + 0xC0000409:
   full report (registers, EBP walk, NEW raw stack scan, recent ring) into
   a static 16 KB buffer -> full-text log via Log_RawLine (no 2048-byte
   truncation) -> popup via a PRE-CREATED standby thread woken by SetEvent
   -> clipboard -> one-shot dump; crashing thread waits (bounded,
   popup_wait_secs=120) on a manual-reset done event, then returns
   CONTINUE_SEARCH (process dies exactly as before - never worse).
3. Allocation-free crash path (the crashing thread usually sits on an
   ntdll heap lock): static buffers, CreateFileA/WriteFile logging,
   freshness-gated module table (no CreateToolhelp32Snapshot at crash
   time), dbghelp PRELOADED at startup (Dump_Preload), no thread creation
   at crash time.
4. WalkStackScan: raw DWORD scan above Esp resolved to Module+Offset
   (FPO-safe) - for heap corruption this exposes who called into the NT
   heap = the corruptor's frames (s#NN lines in every report).
5. exit_hook.c: waits on the same done event before real ExitProcess, so
   a dying thread cannot kill the popup while the user reads it; report
   buffer now static (g_exitText); silent-exit popup gated by g_busy.
6. dump.c: Dump_WriteTid(ep, reason, tid) - the exception stream records
   the CRASHING thread id even when the standby thread writes the dump;
   Dump_Write kept for old callers.
7. VEH AV lines annotated: 64K-boundary targets are marked "demand-paging
   del engine - NORMAL" so the next log reads like a diagnosis, not noise.
8. Config: [popup] popup_heap_fatal=1 (default on), popup_wait_secs=120;
   version banner "S109 v3.0" (log line tells us which kit runs in the
   field - last session cost us a round on this).
9. Tests for the USER (the real runtime battery, sandbox has no wine):
   - test_crash.exe           -> AV: popup + report + dump (unchanged path)
   - test_crash.exe heap      -> 0xC0000374: v3 popup MUST appear where
                                 S107/S108 died silently (the exact bug)
   - test_exit.exe            -> silent-exit hook logs ExitProcess(123)
   - test_time.exe            -> proxies forward correctly
   - rundll32 RixErrorPop.dll,SelfTest / SelfTestCrash / SelfTestHeap (new)
   All test exes now import WINMM so pasting the kit + running the test
   exercises the FULL proxy->core chain, exactly like in the game.
10. Verification (Golden Rule 7):
   - verify_static.py: 63/63 PASS (PE32 i386 everywhere; export lists
     complete; SelfTestHeap export present; core contains the S109
     machinery strings; ini keys present; test exes import WINMM).
   - verify_runtime_sim.py: ALL PASS. Sections 1-3 (proxy completeness vs
     152 real imports, silent-exit hookability, engine trampoline math)
     + NEW section 4: field-log regression - the uploaded log proves
     S107 v1.0, winmm vector, engine hooks, and the 0xC0000374-at-ntdll
     last-line/fast-fail pattern (7 assertions) + NEW section 5: S109
     decision simulation - replaying that log through the v3 decision
     table fires FatalFirstChance -> popup would have shown at
     23:46:23.016; demand-paging ratio 206/216 >= 90% asserted.
11. Golden Rules 4/5/6/11: docs updated and shipped in the zip:
    LEARNING/CACHE S109 sections (English), DICCIONARIO-S109.txt
    (sections J-M: field-log facts, hot sites, S109 internals, manifest),
    this WORKLOG entry; LEEME-S109-INSTALAR.txt in Spanish for the user.

BUILD NOTES:
- pip ziglang + pefile wiped by sandbox recycling - reinstalled first.
- One harmless clang warning (_WIN32_WINNT redefined) - same as S107/S108.

NEXT (S110+):
- Field log + RakionCrash.dmp from the v3 kit will contain the s#NN stack
  scan at the heap-corruption raise -> identify the corruptor (suspect
  EntitiesMP gameplay / Demon Amelia skill spam; tcmalloc + NT heap
  mixed-allocator free is a classic Rakion cause).
- MonitorRix MD5: DONE (S104/S106). texture 158: pending XFS work.

### S110 — 2026-12-10 — THE FIELD-LOG VERDICT: killer identified, v59 re-delivered
REQUEST: user re-sent the 2026-12-09 crash log ("who was killing Demon
Amelia?") — the same log S109 catalogued; now the deep culprit analysis.

DONE (all binary-proven against the user's EXACT build; repo binaries =
the crashing client's build, SizeOfImage match on all 4 modules):
1. Rule 1: repo cloned fresh (HEAD 2e188cac "ewe", 34,441 files). Found
   prior state: docs/WORKLOG has S108/S109; root WORKLOG stops at S107.
2. Q1 v58-or-v59: scanned all 5468 ported functions of the repo
   entitiesmp.dll (MD5 27523EC4... = the user's ACTUAL Bin build) with
   portmap-v58.json boundaries: 24 [reg+0x3920] sites (the DEFECT),
   0 [reg+0x38AC]. => the crashing session ran v58 WITHOUT the S107 fix.
3. Q2/Q3 every log site resolved BY NAME (new, beyond S109's classification):
   all Engine sites = CTStream Expect/Get/PeekID_t / GetLine_t /
   operator>>(CTString), CAnimSet::Read_t (the 0x167F00-0x168300
   cluster), CEntity::Read_t, CBrushSector::Read_t,
   CBrushPolygonTexture::Read_t, CBrushShadowMap::ReadLayers_t; all
   EntitiesMP sites = file openers (CTFileName ctor + CTFileStream::Open_t
   IATs 0x354BE4C8/0x354BE7F0) near ReadLanguageFile/LoadLevelFile/
   ReadLevelDescription/CBuddyFishingDefense + one vector/allocator
   epilogue at fn ~0x3E9B90 (+0x3EB94F). => both AV storms are NORMAL
   engine SEH streaming (storm 2 = Amelia's own model/animset loading:
   the port WORKS that far).
4. VERDICT: killer = ntdll fail-fast 0xC0000374 at 23:46:23 (no handler —
   why no popup); corruptor = the v58 slot-field dislocation (garbage
   slot -> OOB creatures.dat/NpcData indexing -> NT-heap corruption,
   ~39 s after the summon). Fix = v59, delivered in S107 but NEVER
   INSTALLED by the user (their Bin still runs 27523EC4).
5. Rebuilt v59 on the user's exact base (s110_build_v59.py): reproduced
   the recorded MD5 byte-for-byte b6fc815fa69852da8e3ae23c6c6ec8bc
   (24 redirects + 4 clamps + checksum = 54 bytes).
6. Verification (Rule 6): s110_verify_v59.py 22/22 PASS (byte-diff,
   5468-fn re-disasm: 0 old / 24 new sites, 5 slot writes all 158,
   PE structure + 7054 exports + 316616 relocs unchanged, Amelia record
   intact, checksum, unicorn x2 bases: [0x38AC]=158 / [0x3920]=0 for all
   5 family Initialize). s102_loader_check: 1 COSMETIC hygiene fail —
   v59's checksum (0x83E20F) uses S107's carry formula, the linker-exact
   is 0x831B53; loader ignores checksums for user DLLs (user's v58 ran
   14 min in this very log). Kept byte-exact on purpose for the
   MonitorRix/TABLA lineage.
7. Rules 4/5/6/8/11: docs updated + shipped in the zip: this entry,
   docs/DICCIONARIO-S110.txt (full verdict registry), LEARNING/CACHE S110
   sections, DICCIONARIO-DEMON-AMELIA.txt addendum 14, TABLA-MD5 v59
   status note, root WORKLOG S110 pointer, memory/WORKLOG S110 append,
   LEEME-S110-INSTALAR.txt (Spanish: verdict + install), MANIFEST,
   scripts/s110_*.py + s110_slot_sites.json.

NEXT (S111+):
- USER ACTION: install entitiesmp-v59-SLOT-UNIFY.dll as Bin\EntitiesMP.dll
  (backup the v58 first). Then spam-summon Amelia: no more 0xC0000374.
- If it still dies: S109 v3.0 kit captures it (popup + RakionCrash.dmp +
  s#NN stack scan) -> tcmalloc/NT-heap mixed-allocator theory next.
- XFS 1085 asset work (real Amelia model deps + charged/uncharged_158
  icons + Demon_Amelia wavs) still pending — the model the user copied
  in already loads, but the real cell icons/texture 158 remain to do.
