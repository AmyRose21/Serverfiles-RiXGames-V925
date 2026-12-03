# WORKLOG.md — Progress Log (RiXGames V925 Rakion server)

> **Purpose**: the chronological record of every piece of work done on this
> server, so no section of the advance ever loses context. Companion to
> CACHE.md (the knowledge) and LEARNING.md (the lessons/mistakes). Always ships
> in the zip. Newest sessions at the top; read top-down for a catch-up.

---

## Session index

| # | Date | Versions shipped | Theme |
|---|---|---|---|
| S18 | 2026-12-03 | AngelKnightExp-v2 (8156 fix) | THE "NO EQUIP / NO PORTRAIT" FIX: root-caused why the 8156 couldn't be equipped and had no portrait — the creature PORTRAIT lives in per-SLOT textures `texturessv/ui/cells/charged_<slot>.tex`/`uncharged_<slot>.tex` (0..155 existed, 156 missing; UIToolKit.dll builds the names at runtime — precedent: the Diablo patch 147-150 shipped portraits with the creatures); + the creaturebook.xml entry + npceffect/156.xml (crown) + the creatures.dat SECONDARY region (103→156, 363 B — Diablo proves it non-blocking, copied for fidelity); decoded the client parsers (?ReadCreatureListFile 0x345FF0 — no slot cap, unterminated last line OK; ?ReadNpcDataFromFile 0x3a9410 — 160 slots, 99 levels, then 11 sub-records per slot from the secondary region) and the SERVER equip gate (HandleInventoryMoveAsync → CanPlaceInActiveZone → FindItemDef from the iteminfo DB row — NULL row ⇒ "0x31 objeto incompatible con slot activo"; with the row: Type 8 → slots 14-16, Class 63 = all-classes bitmask). Fix = scripts/arreglar_8156_v2.py, verify = verificar_8156_v2.py (25 checks OK), zip = RiXGames-AngelKnightExp-v2.zip (incremental) |
| S17 | 2026-12-03 | creature 8156 + CREATURAS-AI.md + work/s17 dumps | THE AI CATALOG + THE EXPERIMENTAL CREATURE: decoded the creature-AI semantics from entitiesmp.dll (AIR-vs-LAND targeting = the creatures.dat +0x78 flying flag → [ent+0x38d0], attack choice via Active_01 with +0x7c ground/+0x80 sky flags; CNpcWatcher::Watch per-family strategies — LongBow flying-first, BombNak NPC-only; patrol = CEnemyBase-only with markers+tactics 1/2/3; full state tables) — all documented in the NEW root file CREATURAS-AI.md; CREATED creature 8156 "AngelKnightExp" = byte-exact clone of AngelKnight 8103 (new .ecl → same CNpcAngelKnight1 class + creaturelist slot 156 + creatures.dat block 103→156 + items.dat 8156 + iteminfo row), verified with Python replicas of the server's Catalog925/CreatureCurve925 parsers. Rebuilt the S16 dumps as work/s17 (sandbox had recycled them) + the 3 generator scripts now in scripts/ |
| S16 | 2026-12-03 | docs (CACHE §6.11/§11.7 + dumps) | CREATURE-AI LOCATED: dumped entitiesmp.dll's 7052 exports (CNpcBase 364 methods, CNpcWatcher targeting brain, ~418 classes) + decoded the user-pushed classes/ folder: every .ecl is a 47-byte TEXT redirector (`Package: TFNM Bin\Entities.dll` + `Class: CNpcXxx`) ⇒ behavior-class swap = one text line (47 dead classes flagged). The 4 ranked ways to change creature behavior (creatures.dat / .ecl redirect / DLL patch / NpcSpawn). Pull of the user's 5 commits done stash-safe |
| S15 | 2026-12-03 | RakionAdmin.dll patch v1 | THE PANEL INVENTORY FIX: the admin panel read/wrote the LEGACY itembox table (empty since the world server migrates it to useriteminfo at boot) — the account page showed equipped items but NEVER the inventory, and added items needed a world restart to reach the player. Rewired to the real useriteminfo (SQL swap + UI filters + audited add/remove helpers via ILRepack-merge + dnlib surgery) + NEW page /account/{Id}/items with the item-level editor (+0..+20 equipment / Nv 1..99 creatures). LIVE-TESTED in-sandbox with MariaDB 10.5.27 (boot/login/render + 14/14 API checks incl. audit trail + equipped-row protection). CACHE §13 |
| S14 | 2026-12-03 | CP1c (client-only) | THE CRASH FIX: CP1b's stub dereferenced the NULL field-state mirror [net+0x25530] at login/lobby → write at 0xF2 → client closed at channel entry; +3 more stub bugs (loop fall-through, stale eax, ecx-zeroed LEA). CP1c rebuilt+EMULATED (unicorn 10/10 incl. the crash scenario; the old exe faults reproduced) — server v3.1 UNCHANGED (§6.10) |
| S13 | 2026-12-03 | v3.1 + CP1b | THE REAL dress fix: ACTIVE-zone 0xE7 (slots 0x80|celda) writes the equip/creature cells flashless at LOGIN — char-select preview EQUIPPED like the user demands; CP1 stub rewritten (reg-clobber fixed); DRESS/PRIME neutralized |
| S12 | 2026-12-03 | v3.0 + CP1 | FLASHLESS login sync: rix.exe patched (0xE7 model-only path) + server v3.0 — character dressed at channel entry, no storage-room flash (§6.8) — DESIGN FLAW found in S13: box-only never dresses (see §6.9) |
| S10 | 2026-12-03 | docs v3.1 | Server-entry op map (§6.7) — login→channel→char-select→lobby, verified vs world.log |
| S9 | 2026-12-03 | docs v3.0 | Golden-rules pack + ONE-TIME full desglosamiento + WORKLOG born (this entry) |
| S8 | 2026-12-02 | v2.1 | Timed char-select inventory auto-sync; stuck-bug fix |
| S7 | 2026-12-02 | v2.0 | Inventory auto-sync at char selection (introduced the race bug) |
| S6 | 2026-12-02 | v1.4, v1.5 | Reflect 30 s window, projectile parry, Diablo attack-speed ramp, bead exclusivity gate |
| S5 | 2026-12-02 | v1.3 | Bead PARRY guard + damage reflect (the user's real ask) |
| S4 | 2026-12-02 | v1.2 | Bead damage guard, EBead RE, section-aware INI loader |
| S3 | 2026-12-02 | v1.1 | Repair of the v1.0 incomplete-fusion production bug |
| S2 | 2026-12-01 | v1.0 | AmyRose puppet-grip buff (dnlib type-fusion workflow born) |
| S1 | 2026-12-01 | — | Repo born (initial commit 3613034, pristine DLL) |

---

## S18 — 2026-12-03: the 8156 "can't equip / no portrait" fix (per-slot assets)

**User report**: "sale su info y todo pero no puedo equiparla en el slot de
criatura ni tampoco tiene retrato" (the 8156 item shows its info but can't
be equipped into the creature slot and has no portrait).

**Investigation** (work/s18/ disassemblies; the sandbox reverted the repo to
the git state TWICE mid-session — everything rebuilt from the v1 zip):
1. The portrait is NOT in the items.dat record (no icon path — the record
   carries the model path `ModelsSV\npc\Angelknight\Angelknight.SMC`);
   portraits are per-SLOT textures in `texturessv/ui/cells/`
   (charged_0..155 + uncharged_0..155, NO 156). The Diablo precedent
   (147-150 shipped with their own .tex) proves new slots need them.
2. creaturebook.xml (datasetup/xml/creaturebook/) lists creatures by ItemID —
   8103 present, 8156 missing.
3. npceffect/<slot>.xml = per-slot bone effects (103 = the angel's crown);
   only 102/103/144 exist.
4. creatures.dat secondary region (363 B/slot after the 160 primaries):
   103 has packed floats; 147-150 (working Diablos) have ALL-ZERO — so not a
   blocker, but copied 103→156 for the exact clone.
5. Server equip gate (decomp): CanPlaceInActiveZone → FindItemDef = the
   iteminfo DB ROW; NULL ⇒ MoveResult(4) + "0x31 objeto incompatible con
   slot activo" in world.log. With the row: Type 8 → active slots 14-16,
   Class 63 (all classes), Level 1 → passes.
6. Creaturelist parser (?ReadCreatureListFile): GetLine_t-based, no slot cap,
   unterminated last line parses fine (slot 155 works) — the v1 missing
   trailing newline was NEVER the problem.

**Fix shipped** (scripts/arreglar_8156_v2.py, idempotent, .orig backups):
charged_156.tex + uncharged_156.tex (= 103's, magic TVER, 16480 B),
creaturebook 8156 entry (108 total, XML well-formed), npceffect/156.xml,
secondary 103→156 in BOTH creatures.dat copies. Verified:
verificar_8156_v2.py → 25/25 OK. Zip RiXGames-AngelKnightExp-v2.zip
= incremental (2 .tex + creaturebook.xml + npceffect/156.xml + 2
creatures.dat + scripts + docs + LEEME v2 with the DB-row SELECT check
FIRST). PENDING (user): apply over v1, verify the iteminfo row exists,
restart the world, approve-fingerprint if the login asks, re-test equip.

---

## S17 — 2026-12-03: creature-AI semantics decoded + creature 8156 born (the experiment platform)

**User ask**: "Primero hay que investigar bn. Debes registrar que cosa hace
cada cosa (cual es la de patrulla y etc) pero la que me interesa es los tipos
de objetivos (aire/tierra)… además quisiera crear otra versión del
AngelKnight 8103, copia exacta para experimentar; crearla primero con el
comportamiento del angel original, después la modificaremos."

**Research** (work/s17/ regenerated: exports_all.txt 7052 symbols + annotated
batch disassemblies with Engine.dll IAT names; scripts: pe_exports.py,
disfn.py, batch_dis.py):
- The air/land mechanics: flying flag creatures.dat +0x78 → [ent+0x38d0];
  dispatcher Active_01 picks AttackSkyEnemy vs AttackEnemy with the sky/ground
  flags (+0x80/+0x7c); the 7 flying base classes; vision cones 3D vs plane
  (IsInPlaneFrustum ignores height); watcher per-family search order.
- The patrol: CEnemyBase DoPatrolling/MoveToRandomPatrolPosition/
  MoveThroughMarkers + the tactics system (types 1/2/3 + TacticsHolder fields).
- The CNpcBase FSM (0x44d0025..0x44d009b) and CNpcWatcher FSM
  (0x44f0002..0x44f000b) fully mapped. Everything in CREATURAS-AI.md (new
  root file that ships in the zip).

**The creature 8156 "AngelKnightExp"** (scripts/crear_angelknight_exp.py,
idempotent, .orig backups):
- classes/npcangelknight1exp.ecl → Class: CNpcAngelKnight1 (EXACT copy of the
  8103 behavior; the class hard-codes its stats slot 103 so the copy fights
  identically);
- creaturelist.txt slot 156 (both copies) → the new .ecl; creature number
  8156 = 8000+156;
- creatures.dat: block 103 copied over the (template) block 156 in both
  copies — the server's exp-curve reader now has the real curve for 8156
  (CellLevelExp uses ItemId−8000);
- items.dat: record 8156 (byte-clone of 8103's, id/name changed, inserted
  after the 8xxx block) in both copies;
- database/rixgames-base.sql: iteminfo row 8156 + the live-DB INSERT printed.

**Verification**: Python replicas of the SERVER's parsers (Catalog925.Parse
boundaries + CreatureCurve925.Parse with its exact assertions) — 4575 items
records zero gaps, curve 156 == curve 103, both .dat copies identical;
creaturelist slot maps checked. PENDING live steps (user): run the INSERT,
restart the world, approve-fingerprint ONCE (4 client files changed), give
8156 to a test account and summon — then the experiments begin (first
candidates: block 156's +0x78/+0x7c/+0x80 air/land flags).

**Delivery (added post-session, user asked for the zip)**: pre-zip re-verify
with `scripts/verificar_8156.py` → TODO OK (slot 156 maps to the new .ecl in
BOTH copies; block 156 == block 103 byte-exact; items.dat 8156 record is a
true byte-clone of 8103 at offset 494481 in both copies and the
Catalog925-style walk covers the file exactly; SQL row present; 8156 record
identical across copies). NOTE: items.dat has a PRE-EXISTING 5-byte delta
between client-data/ and "datos de rakion"/datasetup/ (shop-flag byte on
items 10165/13002/13003/13004/14001 — present BEFORE S17, untouched by it,
offsets 596067/671023/671266/671534/675884). Zip =
RiXGames-AngelKnightExp-v1.zip: all changed files (4 .dat/.txt/.sql pairs +
new .ecl) + CREATURAS-AI.md + LEEME-AngelKnightExp-v1.txt (Spanish install
guide: INSERT, world restart, approve-fingerprint, summon test) + the 3
generator/verify scripts + memory files + work/s17 dumps.

---

## S16 — 2026-12-03: creature AI located + the .ecl redirector decoded (docs/dumps)

**User ask**: "hay datos nuevos los ecl y otras cosas… Vuelvo a repetir: ¿cómo
modificar su comportamiento (de las criaturas)?" + the golden-rules pack
re-confirmed (fetch every consult; zip = ONLY changed files; re-analyze only
recently-edited files; keep CACHE/LEARNING/WORKLOG current, in English).

**Pull (stash-safe)**: fetched the user's 5 commits (cd4d308..65e3875) — 643
ADDED files: `datos de rakion/classes/` (490 .ecl + save.dat + locale.ini +
junk txt), `datos de rakion/models/editor/` (~80 editor .mdl/.tex), plus my
own s15 panel scripts the user upstreamed (scripts/s15_panel/*). Local WIP
was stashed (2 stashes kept: full-local-wip + wip-local-s16), pulled clean,
my CACHE §6.11 re-applied onto HIS version — nothing of his overwritten.
NOTE: his push advanced the DLL lineage — server v3.1 MD5 ee65a0e9… is
current, and S15 already shipped the panel inventory fix (item-level editor
included; the earlier session summary's pending "panel items" task is DONE).

**The answer (docs: CACHE §6.11 + §11.7 rows; dumps: scripts/dump_npc_exports.py
→ work/s16/exports_all.txt 7052 symbols + exports_npc.txt 1545 filtered)**:
1. NO AI script file exists — the behavior is compiled x86 inside
   entitiesmp.dll: CNpcBase (364 methods, H0x044d00XX dispatched state steps),
   CNpcWatcher (the targeting brain, reads creatures.dat F13), CEnemyBase
   (tactics/patrol + TacticType), ~418 *_DLLClass creature/enemy classes.
2. THE .ecl DECODED: every classes/*.ecl is a ~47-BYTE TEXT manifest
   (`Package: TFNM Bin\Entities.dll` + `Class: CNpcXxx`) — the engine
   resolves the class inside entitiesmp.dll's TFNM package. So: a one-line
   text edit swaps a creature's ENTIRE behavior class (visuals follow the
   class; per-level stats still come from creatures.dat by creaturelist
   slot). 204/251 classes verified present in the DLL; 47 dead (LeopardSoccer
   ×39 country variants, bare SnowMan/Spider/Knight, dummy variants) —
   must-check before redirecting.
3. Ranked modification routes: (A) creatures.dat series (proven, v1.4),
   (B) .ecl redirect (new — no binary work), (C) entitiesmp.dll binary
   patch (SetDefaultProperties@CNpcX / state handlers, CP1-style workflow),
   (D) leveldata NpcSpawn (what spawns in stages).
4. LEARNING S16 + CACHE §11.7 updated (classes/ + models/editor/ rows).

**Next (user decision pending)**: pick a target behavior change (e.g. more
aggressive Nak / different watcher timing / a creature acting like another
class) and the route; then build the .ecl editor/validator or the DLL patch
with the full verification ladder + fingerprint re-approval reminder.

---

## S15 — 2026-12-03: the admin panel inventory fix + the item level editor

**User report**: "panel admin en el apartado account — no muestra el inventario
del personaje, muestra lo equipado pero no el inventario del mismo; tampoco hay
un editor de niveles de los objetos (a +1 +15 etc)". (Verified working state
carried from S14: CP1c client + v3.1 server — the channel crash is FIXED and
login stays synced across server changes.)

**Root cause (RakionAdmin.dll, decompiled)**: the panel's "Almacén" section
queried the LEGACY `itembox` table; the World server migrates itembox →
useriteminfo at every boot and DELETES the migrated rows, so the list was
always empty. Add/remove wrote itembox too (items only reached the player at
the next world boot). And no editor existed for `useriteminfo.level` (the +N
enchant of equipment / the creature Lv).

**Done** (new pipeline: helper classlib → ILRepack merge → dnlib surgery —
§13.4 has the exact recipe):
1. `AdminBoxItems` helper (fused into the DLL): audited writes through
   ExecuteAuditedBatchAsync (reflection, private) — add (free cell, serial
   8000000+id with canonical repair first), remove (characterid=0 only),
   SetItemLevelAsync (clamp +0..+20 / Nv 1..99, exp handling), list reads with
   level + type.
2. `AccountItemsEditor` — new page `/account/{Id}/items` (Blazor Server,
   InteractiveServer, [Authorize]) with equipped + inventory tables, per-row
   level editor, remove buttons, add-by-ID. Discovered by the Router
   (AppAssembly = the merged assembly).
3. dnlib surgery on the merged DLL: ListBoxAsync SQL → useriteminfo
   (characterid=0); 5 AccountDetail lambdas QSlot filters → Type filters
   (non-potions grid / potions row); AddItemBoxAsync/DeleteBoxItemAsync stubs →
   helper calls; link "Editor de niveles →" injected into the account page.
4. Verification: decompile diff, structural diff (344→369 types, 0 missing, 0
   donor refs), LIVE boot on portable MariaDB 10.5.27 + libaio/libtinfo5:
   login OK, account page shows the REAL inventory (8 items, names resolved),
   items page renders the levels, and a reflection API test against the real
   DLL passed 14/14 (clamps, add, delete, audit rows, equipped protection).
   Rolled into services/Panel/RakionAdmin.dll (MD5 b38c0e71d0989b6ef898c8e35f23784a → 6baaa66063c36c0aab27f3d566d911e9).

**IN-GAME VALIDATION (user)**: replace `services/Panel/RakionAdmin.dll` ONLY
(world server + rix.exe unchanged), restart the Panel (servidor.ps1 restart
Panel), open the panel → Cuentas → the account → the "Almacén" now lists the
character's inventory; click "Editor de niveles →" → the items page shows
+N/Lv per item with a level editor (type a level → Guardar; con la sesión del
personaje abierta, reloggear el personaje para ver el cambio en el juego).
Add-by-ID now lands in the inventory INSTANTLY (no world restart). Rollback:
restore RakionAdmin.dll from git.

---

## S14 — 2026-12-03: CP1c — the CP1b crash fix (client-only; server v3.1 stays)

**User report**: with v3.1+CP1b deployed, "se cierra solo el rakion apenas
entro al canal" — the client closes itself at channel entry.

**Root cause (RE + reproduction, full detail in CACHE §6.10):** the shipped
CP1b stub dereferenced the field-state mirror [net+0x25530] — NULL from the
net ctor (0x426570, ebx=0) until the player enters a room (assigner
0x42a2d5) — so at login/lobby its mirror write went to address 0xF2 →
access violation. Three more stub bugs: the mirror LEA used ecx AFTER rep
movsd zeroed it (every record hit mirror cell 0); the tail never re-read
the slot byte (stale eax); a box-only frame's loop end fell through into
the ACTIVE trampoline (wild write at net+0x25E89 + endless loop) — even a
plain box 0xE7 was lethal at any non-inventory state.

**Done:**
1. Fresh disasm of the pristine sink 0x40fa10 (the wire frame = {count,
   records ptr at +1}; [ebp-0x10] = this+0x2c model) and of the op-49 move
   handler (0x42b338-0x42b36d: main ACTIVE = vtable[3]()+0xF2+cell*56 —
   vtable[3] = 0x408830 = lea eax,[ecx+0x241df] ✓; mirror = [ebx+0x25530]
   unguarded, only safe in-room); the mirror LIFETIME mapped (ctor NULL /
   room-enter assign).
2. **CP1c built from the pristine 4388881e** (MD5 →
   bae5928c657cc4bc2a41e88ffc85c94f): cave 75/79 B (per-record dispatch,
   box branch, count==0 clean exit, no loop fall-through, ACTIVE mask +
   cell≤0x16 bounds) + tail 52/54 B (eax carries cell*56 across both LEAs;
   clean push0xE/pop ecx counts; mirror write ONLY when non-NULL; ebx/esi/
   edi preserved; epilogue = the original drop target). Byte-diff = 3
   regions (3+75+52 B), size unchanged. Patcher:
   scripts/rix_patch_cp1c.py (capstone round-trip self-check inside).
3. **EXECUTION verification (the missing S13 step):** unicorn battery
   (work/s14/verify_cp1c_emu.py) — 10/10 scenarios (count=0; box-only;
   active+NULL mirror = the crash scenario; active+valid mirror; mixed;
   malformed cells; the REAL 120-box/23-active frames; stack balance +
   callee-saved + no-stray-writes asserted everywhere). The SAME battery
   run against the shipped CP1b reproduces every fault (destination 0xF2,
   cell-0 pileup, box-only crash) = the root-cause proof. The battery
   itself caught three bugs in my first CP1c build (SIB 0x0A vs 0x02;
   disp8 0x92 sign-extends; mov cl over dirty ecx → 1038-dword copy).
4. Server v3.1 UNCHANGED (ee65a0e9…): the frames it sends are correct;
   CP1c consumes them safely at every state. servidor.ps1 unchanged.
5. Docs: CACHE v3.4 (§6.10 + §6.9 SUPERSEDED note + lineage row), LEARNING
   S14, this entry. Delivery zip = ONLY modified/created files: rix.exe
   (CP1c), rix_patch_cp1c.py, CACHE.md, LEARNING.md, WORKLOG.md.

**IN-GAME VALIDATION (user)**: replace ONLY rix.exe, keep the v3.1 server
DLL + servidor.ps1 already deployed, `./servidor.ps1 approve-fingerprint
bae5928c657cc4bc2a41e88ffc85c94f`, restart, login → equipped preview,
Enter → dressed channel entry, the client STAYS OPEN. Rollback: restore
rix.exe from git (server untouched).

---

## S13 — 2026-12-03: v3.1 + CP1b — the REAL dress fix (ACTIVE cells flashless)

**User evidence (two screenshots, 17:08 vs 17:13)**: at login the char-select
preview shows the character UNEQUIPPED (empty slots, base outfit, base stats,
no creatures); the "correct" screenshot shows it EQUIPPED (4 items, black
costume, 3 creatures, +HiddenStat, boosted stats). "Failed sigue igual".

**Root-cause hunt (all RE-verified on the pristine client 4388881e...)**:
1. Production world.log PROOF: the user NEVER deployed v3.0/CP1 (zero
   flashless lines; the old experimental DRESS at 250 ms was firing instead)
   AND v3.0's own design was insufficient anyway.
2. The char-select preview + channel lobby render the ACTIVE cells
   (net+0x242D1+cell*56, mirror [net+0x25530]+0xF2+cell*56) — NOT the box.
   v3.0 sent box-only 0xE7 → the char could never look dressed.
3. Every client writer of the ACTIVE cells (op-49 moves 0x42b110, op-93
   0x412ee0, the op-231 full body 0x40fa10) is gated on menu state
   {0x19..0x21} — outside = modal (moves) / drop (others). The R925
   equipment bridge (op 336, magic 892483922) = dead protocol artifact (the
   client never sends op-336, does not recognize the magic, 0 raw hits).
4. The shipped CP1 stub CLOBBERED ebx/esi/edi (callee-saved) — latent crash
   bug (never exercised: the user never ran it).

**v3.1 + CP1b (both rebuilt from the canonical bases)**:
- rix.exe CP1b (MD5 4388881e... → 6089985f b4f1db79d40f5790ad74d23f): the
  op-231 gate-fail path now runs a rewritten stub (cave 0x4ebef1, 60/79 B +
  .text tail slack 0x5FD5CA, 53/54 B — the only exec slack left in .text):
  slots with bit7 CLEAR → box cells (model+0x92+slot*56) as CP1; bit7 SET
  (0x80|cell) → ACTIVE cells (main + mirror, the same two writes the op-49
  move does). ebx/esi/edi pushed/popped (clobber FIXED). Inventory-ish
  states keep the original full path. Byte-diff = exactly 110 B in the gate
  + cave + tail regions; disassembled instruction-by-instruction post-write.
- Server v3.1 (v2.1 base f9aa65 → MD5 ee65a0e90d30299b09b9fc96f8dce563):
  LoginActiveSync925 rebuilt with TWO hooks — Apply at EnterChannelLobby
  (wallet + box + ACTIVE frame) and ApplyAtLogin at the END of
  SendLoginResponse (box + ACTIVE frame, right after the login burst, while
  the char-select screen is still being created ~500 ms later → the preview
  renders EQUIPPED at login). The ACTIVE frame = a 1314-B op-231 with 23
  records [0x80|cell][56 B] built from ActiveZoneRecord(cell) via
  reflection; the 56-B record layout is byte-exact WriteStorageRecord
  (FuncTest31 'serialize' scenario verifies EVERY field offset against the
  real record: id/level/count/expiry/posted/serial/6 sockets/grade/options/
  appearance/dye/periodStart/bless). Records are C# records → the reader
  tries GetField THEN GetProperty (the S12 donor read fields only — would
  have written all-zero records; caught by the byte-exact test).
- DRESS + PRIME neutralized IN THE BINARY (ParseDelay → -1 always): the
  user's old servidor.ps1 (DRESS_MS=250 + EXPERIMENTAL_DRESS=1) made the
  OLD experimental dress send 0x31 moves at char-select = the
  "Move Item. Not Invenotry" modal + a client crash (ConnectionReset in
  world.log 1.2 s after the repaint). Neutralization makes that impossible
  whatever the env says.
- servidor.ps1: RAKION_V925_LOGIN_ACTIVE_SYNC=1 (both moments), LOBBY_AUTO_SYNC=0.
- Verification: FuncTest31 13 scenarios / 27 checks ALL PASS (both hooks,
  env gating, guards, empty cells → zeroed records, real-plan on the REAL
  ClientSession, neutralizations, serializer byte-exact, module load 1818
  types); CP1b post-patch disassembly verified end-to-end; byte-diffs exact.
  NOT run: MariaDB boot + live UDP E2E (sandbox lost them again) — user's
  boot = final proof as always.

**IN-GAME VALIDATION (user)**: replace rix.exe AND RakionWorldServer.dll
(this time BOTH — v3.0 was never deployed), approve
`./servidor.ps1 approve-fingerprint 6089985fb4f1db79d40f5790ad74d23f`,
restart. Login → the char-select preview shows AmyRose EQUIPPED (screenshot
2 state) BEFORE pressing Enter; Enter → the channel entry dressed; world.log
shows "active-sync de login (flashless): caja 0xE7=ok, equipo activo=ok"
right after "datos de ingreso enviados". Unpatched clients: both frames
dropped silently = old behavior, zero risk.

## S12 — 2026-12-03: the FLASHLESS login sync — v3.0 server + CP1 client patch

**State at start**: repo HEAD dc1916c (v2.1 binaries live, the user's memory-pack
commit); LOBBY_AUTO_SYNC already turned 0 upstream by the user (the flash ritual
rejected); sandbox recycled (MariaDB portable gone; dotnet SDK + ilspycmd
survived at /home/z/.dotnet).

**User ask**: entering the channel must show the character WITH items/creatures/
potions "como siempre" (original behavior), no inventory flash, no modal.

**Done**:
1. Fresh RE pass of rix.exe (the S12 RE toolkit under work/s11/): found the
   REAL dispatch (router 0x46f850 + jump table 0x470930; the 0x600800 region =
   the net object's VTABLE — the prior session's table was an accidental alias;
   CACHE §6.6/§10 corrected). Hunted every model-write path: the op-231 (0xE7)
   SINK 0x40fa10 is gated on inventory-ish menu states and DROPS the whole
   snapshot otherwise; op-49/50 sub-ops write model bytes ungated but no
   ungated full-record write exists → server-only flashless sync impossible →
   the client patch is the only door.
2. **CP1 (rix.exe)**: retargeted the sink's rejected-state jne (0x40fa43, 4
   bytes) into a 49-byte model-only stub at the int3 cave 0x4ebef1: the 0xE7 now
   writes the inventory MODEL at ANY state without touching any UI. MD5
   4388881e23b1… → **17f083ef4aa158299723ca378aaaeba2** (size unchanged; diff =
   exactly 52 bytes in 2 regions; gate+stub+epilogue re-disassembled from the
   patched file). Patcher preserved: scripts/rix_patch_cp1.py.
3. **v3.0 (RakionWorldServer.dll)**: fused `LoginActiveSync925` (reflection
   donor, v2.1 plumbing style) + prepended its hook at EnterChannelLobby before
   the retained v2.1 hook; Apply sends SendStorageBalances() (wallet) +
   SendStorageSnapshot925() (whole box 0xE7) right after the char-select ack —
   the client is still at char-select, the model fills, then the client's own
   0x2D re-creates the lobby which READS the model → the character enters the
   channel DRESSED, ZERO flash. Built on the LIVE v2.1 base (f9aa65…); MD5
   **c3a99f750d21728e8798f4b071bb3e52**.
4. servidor.ps1: RAKION_V925_LOGIN_ACTIVE_SYNC=1 (new), RAKION_V925_LOBBY_AUTO_SYNC=0
   (ritual retired; still available as the unpatched-client fallback).
5. Verification: CP1 byte+disasm proof; Verify30 (30 structural checks, ALL
   PASS incl. the const-All S4 check); ilspy decompile proof; FuncTest30 10/10
   scenarios (one process each); module GetTypes 1818 types / 0 loader
   exceptions. MariaDB smoke boot + UDP E2E NOT run (portable gone — LEARNING
   S12); user's boot + login = final proof. Rollback: env=0 + git restore.
6. Docs: CACHE v3.2 (§6.8 + §6.6/§10 corrections + §12 lineage + §9 assets),
   LEARNING S12 (7 lessons incl. the vtable trap + the fakes-properties re-burn),
   this entry.

**IN-GAME VALIDATION (user)**: approve the CP1 MD5 (approve-fingerprint
17f083ef4aa158299723ca378aaaeba2), distribute the patched rix.exe, restart,
login → the character enters the channel dressed with NO flash; re-select
re-syncs; unpatched clients keep the old behavior with zero risk.

---

## S10 — 2026-12-03: the server-entry op map (docs v3.1)

**State at start**: HEAD cd4d308 (v2.1 binaries live); memory pack v3.0 in
 download/ (NOT yet committed at repo root — repo-root copies are still the
old v2.1 docs; user action pending from S9).

**User question**: exact data of the player-entry flow (channel selection →
char-select) + can the server load DB info at entry to sync the client, like
RAKION_V925_INVENTORY_ACTIVE_SYNC does?

**Done**: dotnet SDK + ilspycmd reinstalled (sandbox recycled); ONE decompile
pass of the live RakionWorldServer.dll (f9aa65…, verified = v2.1); extracted
the complete entry op map — wire frame format, DispatchAsync chain, op 12
login payload + the LoadAndLogAsync DB-query list, SendLoginResponse burst
(char list 0x0C contents, dead op 752/753 confirmed from source, wallet
0xE3/0xF4 at login), op 14 SuccessUdp, op 1 EnterChannel (pre-assigned
group), op 20 CharacterSelect → EnterChannelLobby (first line = v2.1 sync).
Cross-checked every step against world.log 11:57:39→11:57:45. CACHE.md →
v3.1 (new §6.7); LEARNING.md S10; WORKLOG.md this entry.

**Answer shipped to the user**: the mechanism they describe already exists and
is live = v2.1 (fires at EVERY character selection; world.log confirms the
full 5-step sequence). The server loads the whole DB at login and pushes what
the client can accept at each screen state; inventory data can never be
delivered earlier than char selection (client screen-gating). Open idea from
CACHE §8 that WOULD add value: the post-match re-sync.

---

## S9 — 2026-12-03: golden rules + the full breakdown (docs v3.0)

**State at start**: repo HEAD cd4d308 = v2.1 binaries shipped and LIVE
(production world.log shows the v2.1 success line); CACHE v2.1 + LEARNING
current (last touched 5d132c9); no WORKLOG existed; sandbox asset trees
(work/, scripts/) from all previous sessions were GONE.

**The user's golden rules established as standing law** (full text in LEARNING
S9): (1) fetch the repo on EVERY query; (2) zip = ONLY modified/created files;
(3) re-analyze only recently-edited files, never re-desglosar what CACHE
covers; (4+5) investigate fully and keep the record (the CACHE dictionary);
(5b) write every lesson into LEARNING.md; (6) verify/test 100 %, re-check
every file I modified; (7) Rakion server — learn everything; (8) WORKLOG.md
tracks progress; (9) the breakdown is done ONCE and lives in the cache.

**Done this session** (no binary changes — docs only):
1. Fresh clone (GitHub REST API rate-limited from the sandbox IP; plain
   `git clone --depth 1` + `git fetch --depth 30` worked fine).
2. Integrity verification BEFORE writing (CACHE §12, all PASS): shipped
   RakionWorldServer.dll MD5 = documented v2.1 f9aa65e6a423…; SQL = 127
   tables; no file drift between the docs commit and HEAD.
3. Gap analysis of the knowledge base: no WORKLOG.md; CACHE §1 tree missed
   "datos de rakion"/ (2,879 files), gamemp.dll, gameguimp.dll, logs/; a
   dangling "§10" reference in §6.6; §9 test assets lost with the sandbox.
4. **Completed the ONE-TIME full desglosamiento**: PE dictionary of the four
   native client binaries (§10: rix.exe shell + EntitiesMP.dll = the entity
   with 7,052 exports + GameMP.dll GAME_Create + GameGUIMP.dll CGameGUI), the
   complete file dictionary of every folder (§11: root, config/ all 70,
   services/ the five, Settings/, database/ 127-table families, client-data/,
   "datos de rakion"/, logs/), and the DLL lineage map with recovery commands
   (§12: 9 versions, pristine 11fe9d98… at 3613034, rebuild base v1.5
   0dac52… at bce8441, current v2.1 f9aa65…).
5. CACHE.md → v3.0 (header, §1 tree, §9 reality check, new §10/§11/§12);
   fixed the dangling §10 reference in §6.6; WORKLOG.md born (this file);
   LEARNING.md + session S9.
6. Delivery zip = ONLY the modified/created files: CACHE.md, LEARNING.md,
   WORKLOG.md.

**Next actions (open)**: user commits the 3 memory files to the repo root so
the pack is durable; in-game validations pending in CACHE §8 (v1.4 Diablo F13
cadence, v1.5 gate vs. another player, v2.1 re-select re-sync); optional
ideas in CACHE §8 (post-match re-sync, pearl 6 s gem RECETA B, puppet-grip
teleport variant).

---

## S8 — 2026-12-02: v2.1 — timed char-select inventory auto-sync (fix of the v2.0 stuck bug)

- v2.0 sent ack 0x2C + box 0xE7 + repaint 0x31 + close 0x2D in a ~30 ms burst;
  the client's op-49 move handler is gated on menu state 0x19 (Inventory) which
  only becomes true AFTER the storage-room scene loads (hundreds of ms). Slow
  client → 0x31 hits a non-inventory state → rix.exe modal "Move Item. Not
  Invenotry" over the storage room → player STUCK (user screenshot 11:27).
- v2.1 = the manual ritual's wire sequence WITH the manual pauses, re-armed on
  EVERY EnterChannelLobby (v2.0 fired once per session — second char selection
  was not synced): balances 0xE3/0xF4 → ack 0x2C → box 0xE7 → wait STEP_MS=900
  → repaint 0xE7+0x31 → wait CLOSE_MS=150 → close 0x2D. Guards per step:
  session dead/Status!=2 abort, player's manual inventory open = stand down.
- Fused type CharSelectAutoSync925 (21 methods) on the v1.5 base (bce8441);
  1 hook at WorldServer.EnterChannelLobby; env-tuned by servidor.ps1.
- Verification: 19 structural checks, deepscan clean, 14-scenario functional
  battery (incl. the timing assertion that would have caught the v2.0 bug and
  the re-entry second-sequence test), MariaDB smoke boot, 5-datagram UDP E2E.
- Shipped in 5d132c9 (MD5 f9aa65e6a423503e05a8a5bbe5ea9ea2). Production log
  line confirmed: "auto-sync de inventario en el lobby: cartera=ok, ack 0x2C=ok,
  caja 0xE7=ok, zona activa=ok, cierre 0x2D=ok".
- Full details: CACHE §6.6 + LEARNING S7(v2.1 entry).

## S7 — 2026-12-02: v2.0 — the first auto-sync attempt (superseded same day)

Goal: items must load at character selection WITHOUT the player opening the
inventory every login ("no que me mande al puto inventario"). v2.0 implemented
the burst sequence above; the PRIME mechanism (opens the inventory panel AT
char-select) was retired as the hated behavior, DRESS never worked (client
rejects 0x31 outside inventory state — dead by design). Shipped in d464c30
(MD5 53112b5e0f35) — replaced by v2.1 within 2 h because of the race bug.
Details: CACHE §6.6.

## S6 — 2026-12-02: v1.4 + v1.5 — reflect window, projectiles, Diablo ramp, bead gate

- v1.4 (dcc1a65, d49ec6f844cc): ReflectWindowMs=30000 — the parry reduce+reflect
  becomes a 30 s buff armed by the first parried hit (re-arms after releasing
  Guard+direction); projectile coverage VERIFIED (all weapon damage rides the
  same PlayerDamage event — melee and arrows/bolts/fireballs/shurikens alike);
  Diablo attack-speed ramp = creatures.dat series F13 edited for NPC blocks
  147-150 (linear 2.0 → 1.45 @Lv50 → 0.9 @Lv99) in BOTH copies (client-data +
  "datos de rakion"/datasetup), 1,568 bytes total, file size unchanged.
- v1.5 (bce8441, 0dac520383f8): OthersParryLimitMs=200 — SERVER-enforced bead
  exclusivity: every other player's EBead/ESpawnBead is DEFANGED (EventId →
  0xFFFFFFFF) unless it arrives within the limit of his Guard+direction press;
  the configured character is always exempt; the v1.3/v1.4 server guard is
  untouched (different event).
- Verification: donor-set structural verifiers, deepscan clean, 12- and
  16-scenario functional batteries, MariaDB smoke boots, live UDP E2E.
- Details: CACHE §6.4, §6.5, LEARNING S6.

## S5 — 2026-12-02: v1.3 — the bead PARRY (the user's real ask) + reflect

User clarification: the complaint was never the flat reduction — it was the
0.2 s client parry window ("solo dura unos instantes"). Fixed on BOTH sides:
client 16001.lua BeadButtonLimitTime 0.2 → 30.0 (everyone) + server-side
parry-gated reduce (DamageFactor) and reflect (ReflectPercent via synthesized
PlayerDamage through the attacker's own op-87 tunnel) for the configured
character, gated on Guard+direction animations (17-26, learned from relayed
785/783/778 datagrams). Shipped in 5a7f72d (9bd1c7ddf955). Details: CACHE §6.3.

## S4 — 2026-12-02: v1.2 — bead damage guard + the INI loader fix

Bead guard v1: flat HP/AP × DamageFactor for the configured character;
discovered EBead/ESpawnBead (0x019A0019/1A) are 8-byte EMPTY-payload events
(the repel is computed client-side). Section-aware INI loader (first-match-wins
per key, [AmyRoseGrip] vs [AmyRoseBead] isolation, $RAKION_WORLD_INI + the
config/ CWD resolution fix). Fusion lesson #2: value types through dnlib
Importer break (ValueTuple TypeLoadException) — carry system sigs AS-IS.
Shipped in 001edcc (049744763a07). Details: CACHE §4, §6.2, LEARNING S4.

## S3 — 2026-12-02: v1.1 — the fusion repair (a REAL latent production bug)

v1.0's type fusion rebound body operands but left method signatures (returns/
params/locals) + the volatile field's modreq signature pointing at the dead
satellite AssemblyRef → FileNotFoundException at first Apply call → the grip
buff was 100 % dead in production, silently (swallowed by try/catch). Repair:
rebind 15 references module-wide (2 returns, 1 param, 2 locals, 9 field/call
operands, 1 field-decl sig preserving IsVolatile); dnlib pruned the orphan rows.
Lesson: rebind EVERYTHING, verify with the exhaustive deepscan. Shipped in
41e7a70 (a20ef1c95568). Details: CACHE §6.1, LEARNING S3.

## S2 — 2026-12-01: v1.0 — AmyRose puppet-grip buff (the dnlib workflow born)

+50 % grip range (MaximumDistance × 1.5 rewritten in the relay — attacker-
authoritative: the victim validates against the PACKET value), wider fan
(FanCosine 0 = ±90°), vertical grip (3D distance check already includes Y).
Helper written as normal C#, compiled with Roslyn, FUSED into
RakionWorldServer.dll with dnlib (clone TypeDef + methods, remap branches by
index, rebind self-references). 3 hooks: RelayToField, Op_FieldGameTunnelingAll/
One. Shipped in eadb844 (92e2e6c3cbb4) — later found to carry the v1.0 latent
bug (S3). Details: CACHE §3, §5, §6, LEARNING S2.

## S1 — 2026-12-01: repo born

Initial commit 3613034 (17:58): the complete RiXGames V925 server file set —
the five .NET services, Servidor.exe panel, servidor.ps1, config/, Settings/,
database/rixgames-base.sql, client-data/, "datos de rakion"/ (original v925
client data tree), the four native client binaries (rix.exe, EntitiesMP.dll,
GameMP.dll, GameGUIMP.dll — all stamped 2016-06-29) and the README.
RakionWorldServer.dll pristine MD5 11fe9d989c9f14cc13eacfd645255f7a
(3,497,472 B) — THE rollback point for every future patch.
