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

> NOTE (S110): root WORKLOG.md was last touched at S107. The S108/S109
> entries live in docs/WORKLOG.md (those sessions updated docs/ only).
> From S110 on, this file and docs/WORKLOG.md are kept in sync again.

### S110 — 2026-12-10 — THE FIELD-LOG VERDICT: killer identified, v59 re-delivered
The 12-09 crash log (re-sent by the user, "who was killing Demon
Amelia?") resolved against the user's EXACT build (repo binaries = the
crashing client, SizeOfImage match x4):
  * The Bin was STILL RUNNING v58 (MD5 27523EC4...): 24 [reg+0x3920]
    sites, 0 [reg+0x38AC] — the S107 slot-dislocation defect, binary-
    proven present. The summon worked (her model/animset streamed in:
    CAnimSet/CEntity/CBrushSector::Read_t storms = NORMAL engine
    paging), then ~39 s later ntdll fail-fast 0xC0000374 killed the
    process (garbage slot -> OOB creatures.dat/NpcData -> NT-heap
    corruption).
  * All log AV sites resolved BY NAME (docs/DICCIONARIO-S110.txt):
    engine stream readers + EntitiesMP file openers — none is the bug.
  * v59 (the S107 fix, never installed) rebuilt on the same base ->
    byte-exact b6fc815fa69852da8e3ae23c6c6ec8bc; verified 22/22
    (static + unicorn x2 bases); s102 loader check = 1 cosmetic
    checksum-formula note only (loader ignores user-DLL checksums).
  * Delivered: entitiesmp-v59-SLOT-UNIFY.dll + LEEME-S110-INSTALAR.txt
    (INSTALL IT as Bin\EntitiesMP.dll), docs updated (DICCIONARIO-S110,
    CACHE/LEARNING S110 sections, DICCIONARIO-DEMON-AMELIA addendum 14,
    TABLA-MD5 status), scripts s110_*.py + s110_slot_sites.json.
NEXT: user installs v59 -> spam-summon test -> if anything still dies,
the S109 v3.0 kit captures the corruptor (RakionCrash.dmp + s#NN).
