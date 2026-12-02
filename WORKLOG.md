# WORKLOG.md — Progress Log (RiXGames V925 Rakion server)

> **Purpose**: the chronological record of every piece of work done on this
> server, so no section of the advance ever loses context. Companion to
> CACHE.md (the knowledge) and LEARNING.md (the lessons/mistakes). Always ships
> in the zip. Newest sessions at the top; read top-down for a catch-up.

---

## Session index

| # | Date | Versions shipped | Theme |
|---|---|---|---|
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
