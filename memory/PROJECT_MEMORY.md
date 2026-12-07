# PROJECT MEMORY — RAKION SERVER MOD (RiXGames)

> **RULE #1**: ALWAYS read this file (and CACHE.md, WORKLOG.md, HEXDICT.txt) FIRST in every new chat.
> This file is the permanent project memory. Keep it updated after EVERY session (mandatory).
> Language: English (per user request — easier for the model to parse across sessions).

## 1. WHAT THIS PROJECT IS

- **Game**: Rakion (Softnyx), a PvP/action game running on a **modified Serious Engine 1 (SE1)** architecture.
- **Client version**: **v925** (user's server; newer than openrakion's documented v258, but the SE1 skeleton is inherited — class names, ECC registration, vtables, damage pipeline are the same family; ADDRESSES/offsets do NOT transfer between versions and must be re-located per DLL).
- **Work type**: binary modding of `EntitiesMP.dll` (native MSVC C++, NOT .NET — decompiling does not give rebuildable source; the method is surgical byte patching + stubs informed by RE).
- **Mod**: boss creature "AngelKnightExp-BOSS" — an angel boss (slot 156 in creatures.dat series 156) that rains swords on enemies. Now renamed-to-be **"Grand Paladin Angel"** (queen protector concept).
- **Lineage**: v25 → ... → v31 (failed) → v32 (working) → v33 (delivered, pending stats/rename completion).

## 2. GOLDEN RULES (from user — follow EXACTLY)

1. ALWAYS do a fetch of reference repos/docs at the start of every session, no matter what, to keep the repertoire up to date.
2. The delivery ZIP contains ONLY modified/created files — never intact/retail files.
3. Re-analyze ONLY files that were really edited recently (or, in some cases, only the files I modified myself before a pull). Do not re-do wholesale analysis.
4. Investigate completely and keep a registry file of what was done, so later chats know what each thing does.
5. LEARN: scan files and record what each thing does and how it connects, as a safety cache. Register info in files; the memory base is a cache so things are located fast. The cache must be kept updated MANDATORILY. This cache + learning memory file must be IN ENGLISH and always included in the ZIP.
6. Always write what was learned into LEARNING.md (memory/learning mode: record hits and errors to keep improving).
7. Test to 100%, verify and re-verify until completely sure the code works; be extremely careful with errors; check the files I modified for open-time errors or runtime errors in the modified code path (e.g., if movement is used, movement must not throw).
8. This is a Rakion server. Anything learnable about Rakion is valuable.
9. Keep the WORKLOG so no section of progress loses context.
10. All decompiled data goes into the learning files, so later sessions can just "observe, compare, done" instead of re-decompiling every time.
11. Keep hex/offset dictionary files always updated with findings and corrections.
12. ALWAYS make a WORK COPY of every input file the moment it arrives, and work ONLY on the copy — never modify the user's uploaded original in place. Then start doing the ordered task immediately on that copy (do not re-ask or re-derive what is already known).
13. Support links: https://github.com/JohnPitter/openrakion (master) and https://github.com/Croteam-official/Serious-Engine

## 3. WHERE THINGS LIVE (workspace map)

- `/home/z/my-project/rakion/` — project memory (this file, CACHE.md, WORKLOG.md, HEXDICT.txt, LEARNING.md).
- `/home/z/my-project/upload/` — files the user uploads (DLLs, creatures.dat, items.dat, etc.).
- `/home/z/my-project/scripts/` — persisted scripts (RE, builders, emulators). Never inline long scripts.
- `/home/z/my-project/download/` — deliverables (ZIPs, LEEME). Only files here are visible to the user.

**NOTE**: the sandbox gets recycled between sessions. Processes don't survive; files under `/home/z/my-project/` do. If the user doesn't re-upload the DLLs, rebuilds are impossible — always ask for the data files when a task needs them.

## 4. CURRENT STATE (as of 2026-12-06, end of S73)

- **v32 AIRTOUCH-FIRECHAIN**: WORKING in-game (user confirmed). Swords rain damages the dragon while it flies.
- **v37 IMPARABLE NATIVO (angel)**: **WORKING IN-GAME** (user verified 2026-12-06, S67). Identity proof: repo HEAD
  be15a53e entitiesmp.dll == delivered (d87e9d97a4237b16cfafcaa3c1f8c1b0). In-game-verified findings tracked
  in **memory/DATOS-ENCONTRADOS-VERIFICADOS.txt** (#1 v32, #2 v37, #3 recovery-time bug, #4 v40 crash, #5 v41).
- **v41 BERSERKER ANIM-ATAQUE x1.25 — GEOMETRIA COLA EXTENDIDA**: **WORKING IN-GAME** (user verified
  2026-12-06, S73 — "Sucedió fue exitosa. Ahora sí funcionó"). Validates: extended .exp2 tail safe at
  runtime (fix of the #4 node-pool crash) + the variant-A clone technique speeds attack anims visibly
  without crashing. Also ran in that test without failures: v39 wolf recovery 2.5 (attack chain OK) and
  the wolf imparable (v38). Verified entry #5 has the reusable recipe.
- **v42 GRAND PALADIN ANGEL ANIM-ATAQUE x1.35 BOSS-ONLY (S73, CURRENT)**: same proven technique applied to
  the angel BOSS ONLY: CAVE_ANGEL @ .exp2 extended tail VA 0x359BB600 (file 0x6EF200, 141B) = wolf-proven
  variant-A clone + GATE `cmp [esi+0x38ac],0x9C` (creature slot; in-game-proven gate used by v32+ boss
  code) in the spd814 branch; 2 sites retargeted (Attack_01 0x351585A7 / Attack_02 0x351586F4 — the ONLY
  2 attack anim sites of the AngelKnight family tabla A); .exp2 header 0x12600→0x12800. MULT 1.35f
  =0x3FACCCCD @ file 0x6EF268. Retail AngelKnight1/BlackAngelKnight/Archangel stay retail (verified
  retail-speed in emulation). Wolf x1.25 coexists (regression-tested). entitiesmp.dll v42 MD5
  9ecc346c7bb4f3cba1f739d3a2b3a3f6; ctrl10 102a813de8aa39617735c8172eb5c518; rollback = v41 (verified).
  creatures.dat UNCHANGED = v39 (6b176e86ebcb497b2d75e1fe4fc6e0d5). Verified: static 23/23 x2 +
  unicorn 26/26 x2. **PENDING: user in-game test: (1) boss attack anim visibly x1.35 faster, boss
  idle/walk retail, sword rain + poison unchanged; (2) retail angel knights 8103/8115/8151 retail;
  (3) wolf still x1.25; (4) icewind slow on boss combines (0.675); (5) stability.**
- **v39 BERSERKER WOLF (S69)**: v38 buff + imparable with Recovery Time REVERTED to retail.
  creatures.dat: MD5 6b176e86ebcb497b2d75e1fe4fc6e0d5 — block 106 s15 back to 2.5 flat
  (byte-identical to retail) fixing the IN-GAME-VERIFIED attack-chain bug (recovery 1.9 made the 2nd
  attack not come out — verified-findings entry #3); Energy 385 / Attack 65 / AtkSpeed 1.2→0.5 /
  AtkSpd(d) 1.5→0.5 / SpeedDist 3.0 all kept. Ran without failures inside the verified v41 test (#5).


## 4b. CURRENT STATE ADDENDUM (S79 — 2026-12-07 — GM RESEARCH SESSION)

- **No game files modified this session.** Research + design only.
- **version.dll (client Bin) = "Raiber"**, RiXGames's own UPX-packed proxy
  platform, FULLY unpacked and documented (memory/DICCIONARIO-RAIBER.txt):
  graphics/borderless/language/P925-UI/multi-client mods + KeyHook Alt+Tab
  unlock + IAT hooks on Engine/EngineGUI/GameMP/UIToolKit. It is the
  PROVEN injection vehicle of the client — version.dll slot is TAKEN.
- **GM system fully mapped** (memory/DICCIONARIO-GM-COMANDOS.txt): authority
  matrix, 6 chat commands, 6 protocol ops, class-advance flow, observer,
  IP-gated GmOperation. v925 server == openrakion lineage (opcode 0x4283A0
  matches openrakion Ghidra).
- **GM DLL ("RiXGM.dll") design delivered** (LEEME-S79-GMDLL-INVESTIGACION.txt):
  3-layer architecture (local patches / lobby frame injection / P2P in-room
  power), feature matrix with feasibility per user wishlist item, MD5
  fingerprint risk assessed (memory-only injection stays invisible),
  phased plan. PENDING DATA for build start: client rakion.exe import
  table (or Raiber source for chain-load) + client Bin DLLs.

## 4c. CURRENT STATE ADDENDUM (S80 — 2026-12-07 — FASE 0 CLIENT + FASE 1 SOURCE)

- **User delivered FASE 0 data**: rix.exe + Bin.rar (32 client DLLs) + loose
  keyhook/shaders/uitoolkit/version. Work copies: repo-root rix.exe (identical
  MD5) + sandbox workspace/client-bin/ (Bin.rar extraction, uploads untouched).
- **Client Bin == repo DLLs byte-identical** (entitiesmp = v48 AAAE85AA): every
  entitiesmp RE offset from s65-s78 is valid for the client. CAPA-A recipes reuse.
- **rix.exe identity**: rakion.bin lineage, CUSTOM v925 build (PDB "Src_patch\
  Scavenger\Release_RIS", vs2010, .raib section appended by Raiber). NOT v258:
  openrakion RVAs verified NOT to transfer — semantics only.
- **VEHICLE DECIDED**: Buddy2.dll proxy slot (import #15 of rix.exe, 1 export
  CreateBuddy2 1-arg, Raiber untouched). Install = rename original to
  Buddy2_orig.dll + drop our Buddy2.dll + RiXGM.ini in Bin\.
- **Fingerprint = XFS files only** (client CMD5CheckSum + MD5.ini; server just
  string-matches huellas-v925.txt): Bin\ DLL changes do NOT touch the
  fingerprint. No re-approval needed.
- **FASE 1 delivered as source** (sandbox has no Windows compiler): work/s80/
  RiXGM/ — rixgm.cpp (proxy + init thread + ini + log + IAT chat hook + F7
  announce + version gate), .def thunk/forwarder, build-msvc.bat,
  build-mingw.bat, LEEME-RiXGM-INSTALAR.txt (install/acceptance/rollback).
- **Client API documented by NAME** (memory/DICCIONARIO-CLIENTE-RIX.txt):
  CreateEventCreature@CSessionState (creature throwing), SendChat/
  SendChatDataInGame, CTString ctor/dtor, singletons _pNetwork / g_Field_Info /
  _pRakionBrokerNet, spawn event family in entitiesmp (7053 exports), CNet
  embedded at +0x119C in CNetworkLibrary (verified), IAT slot table.
- **GM-relevant client gates**: 'ReportUseInvalidCreature' (RVA 0x20070A;
  NPC1-3 slot/level validation — FASE 4 target), lobby/room UI inside rix.exe
  (FASE 3 RE target), GameGuard dead.

**PENDING TASKS** (updated S91):
  0. **FASE 5 acceptance (user)**: per LEEME-S91 P1-P8 (anuncio [GM], m1
     echo + repeat warning, /rix spawn 156 in a no-cell round, second
     client sees the creatures, panel Invocar/x3, F10, regressions).
  1. User in-game test of v42 (see WORKLOG S73): boss anim x1.35 visible + retail
     angels/wolf retail + slow combines + stability. On confirmation -> verified
     entry #6.
  2. FASE 6 candidates: HUD (Raiber P925 patterns), FASE 3b RX opcode
     logger, server-side moderation commands (/kick in WorldServer +
     panel templates already wired).
  3. OPTIONAL (S65 finding): add 8147/8148 (Red/Black Diablo) to creaturebook.xml.

## 4d. CURRENT STATE ADDENDUM (S91 — 2026-12-07 — FASE 5 CRIATURAS + announce fix)

- **FASES 1-4 ACCEPTED in-game** (user: "todo al 85%": GM commands + GM
  panel work; the announce/macros complaint was root-caused and fixed —
  see WORKLOG S91: server-side ChatModerationEngine on plain lines +
  transmit-only in-match display; fix = /aviso template + code-99
  "[GM]" local echo + repeat warning + m4/m5 defaults).
- **FASE 5 DELIVERED (v1.7-fase5, pending user test)**: creature spawn
  engine mirroring the retail master-golem recipe (CreateEventCreature +
  entity vt[1] serialize + SendToOtherClientReliable 0x309 — server
  relays 0x309 with NO payload validation); /rix spawn <slot|id> [n],
  panel "Criaturas" section, F10 hotkey; game-thread discipline via the
  RX-pump detour (0x470EA0, per-frame heartbeat, sig A1 20 53 68 00 57
  33 FF). Verified s91_verify.py 186/186 (BINARY TRUTH section: the sig
  typo 0x688520→0x685320 was CAUGHT by the check).
- Key new RE (details in WORKLOG S91 + dictionary §15): CSessionState =
  *(CNetworkLibrary+0x24); GetCreatureStr(entitiesmp, cdecl sret, SLOT
  id); CNetMessage 0x3F0/ctor +0x3EA; notice vt192 state-gate-free =
  universal code-99 echo; pump called from main loop 0x59924B.

## 5. KEY KNOWLEDGE — DAMAGE CHAIN (the core discovery of v32)

Retail damage recipe (the only chain proven to damage the dragon):
```
sword touch (air) → Fire retail vt[158] call:
  push [esi+0x7c4]            ; state = 1
  push 50.0 (const @0x354c2580)
  push &bonePos                ; "R Hand" bone pos via 0x35166ef0(espada, "R Hand")
  push &[esi+0x368]            ; pointer to target field
  ecx = esi; call vt[158]      ; Fire
Fire → child CIceWind (0x56a01) with event EIceWind {owner=sword, target=dragon, range=50, DI}
  → IceBall (0x49a01 family 0x49a0000, DI at +0x14)
  → touch handler filter: ignore owner, ignore projectile classes, TeamCheck(toucher, owner) → vt[104] damage state → damage lands
```
- v31 failed because it passed the sword as ATTACKER; retail always passes a real combatant NPC (owner = THIS of the poison-owner NPC). Receiver validates attacker via team-check and rejects the sword.
- v32 spawns the retail chain itself — zero invented delivery — so it works.

## 6. KEY KNOWLEDGE — UNSTOPPABLE MODE (v33)

- Retail "unstoppable" NPCs are only the golems: in NPC ReceiveDamage (RVA 0x15c840), golems are exempted by NAME: `IsOfClass(this, "NpcMasterGolem")` / `IsOfClass(this, "NpcGoldGolem")` → skip stagger.
- The stagger function (RVA 0x175690) = pain animation + knockdown + hit visual effect.
- Damage is applied AFTER the dispatch (virtual slot 0x258 + damage math at the tail of 0x176b10) → skipping the stagger does NOT reduce HP.
- The boss vtable copy has slot[68] = RVA 0x176b10 (angel-family's own override, shared with musketeer king). Branch 0x72 (player weapons/swords) → damage saved → golem exemptions → call 0x175690 (stagger).
- v33: hook at the call site RVA 0x176c10 (`call 0x175690`, 5 bytes) + 18-byte stub in .exp2 @0x9a9a60 with a slot-156 gate: only the boss skips the stagger; everything else runs retail code byte-for-byte.
- 13 sites in the DLL call the stagger (one per NPC family variant); only the boss's site is hooked.

## 7. KEY KNOWLEDGE — CREATURES.DAT LAYOUT (stat panel)

- creatures.dat has 25 series; boss block is series/slot 156.
- Stat panel (creature book) field offsets within the series entry: s4=Energy, s9=vision, s10=recovery, s16=multiplier of damage, s7=432→SpeedDist, s11=504→AttackSpeedD (calibrated big-distance stats).
- Name lives in items.dat as NUL-terminated variable-length string → rename = file REBUILD, not a fixed-byte patch.
- creaturebook.xml + creaturelist.txt reference the display name (parser exact).

## 8. KEY KNOWLEDGE — PROJECTILE SYSTEM (Rakion v925 EntitiesMP.dll)

- All damaging projectiles (Blazer/Dragon FireBall, arrows, Golem stone) are `NpcProjectile` entities initialized:
  ```
  InitAsSkaModel()
  SetPhysicsFlags(0xa0000204)    ; PHYSICS flags
  SetCollisionFlags(0xa3ac08)    ; COLLISION flags  (Golem stone uses 0x40000207)
  SetSkaModel(projectile model id)
  ```
- Central projectile model registry: 0x1f529 FireBall Blazer, 0x1f52b ThrowStone Golem, 0x1f52c FireBall Dragon, 0x1f52d Arrow Crossbow, 0x1f52e PR_Arrow Longbow.
- Weapon-type map: 0x4e=FireBall Blazer, 0x50=Golem stone, 0x51=arrows, 0x52=Succubus, 0x53=BerserkerWolf, 0x54=Medusa, 0x57=FireBall Dragon...
- Projectile damage is NOT delivered by the projectile itself: on impact it spawns children + an area "dealer" (variant 04, id 0x1f504; event family 0x25b0000: 0x25b0000→handler 0x3503f6f0, 0x25b0001→0x3503f900, 0x25b0002→0x3503ec00, tick→0x3503eca0) — dealer is a pure logical entity (physics=0, collision=0), attacker at event +0x20, area vector radius +0x10..0x18, mode +0x8.
- Fire/CIceWind family events: 0x56a0000-0x56a0031 (handlers 0x35159890-0x3515bb10; 0x56a0008→0x3515b2e0 = sword init, matches S58).
- IAT of Engine.dll covers 0x354be000-0x354bf030 (1036 imports) — all slots resolvable; [0x354be06c]=CEntity::CreateEntity, [0x354be554]=GetNearestPolygon, [0x354be558]=CPlacement3D ctor, [0x354be430]/[0x354be2ac]/[0x354be2b0]/[0x354be360] = init-physics/collision/model functions, [0x354bf280]=memset (MSVCR100).
- The class registry pattern: descriptor records `[name*, binder 0x352B42D5, class_id, parent_def*, factory*]` — 116 classes in v258 (openrakion census); class ids: NpcProjectile 0x459, IceWind 0x49a, NpcBase 0x44D, NpcWatcher 0x44F, NpcBasicEffect 0x457, NpcMasterGolem 0x465, NpcGoldGolem 0x469, Player 0x191...

## 9. SUPPORT REPOS (fetched & verified 2026-12-05)

- **openrakion (JohnPitter/openrakion, master)**: open-source Rakion v258 private server in .NET 9. Layout: client/ (RakionLauncher, RakionClientCompat = version.dll proxy + RakionClientPatch.dll), server/ (Broker, World, Buddy, Common, LauncherWeb:80, Admin:8080), tools/ (xfs_repack/xfs_read, headless probes), database/ (MariaDB rakion_all.sql), docs/ (protocols, systems, guides, audits). Key docs: `docs/audits/entity-class-census.md` (116 classes with verdicts), `docs/audits/re-status-summary.md` (29 domains; 10 NPC family bases documented: Nak, Panzer, CrossBow, Blazer, Golem, SoulCannon, LongBow, Taurus, Dragon, IceWind; 3 special classes MasterGolem/GoldGolem/ChocolateCake), `docs/audits/dynamic-validation.md` (headless dual-client combat tests; World server authoritative for hitbox/damage/score/death/respawn; opcodes 0x030A movement, 0x0311/0x030F combat, 0x4F death, 0x4A round end, 0x44 match end; damage events "client-side authoritative + replicated" in retail Rakion).
- **Croteam-official/Serious-Engine**: SE1 v1.10 sources (GPLv2, 2016). Sources/ contains Engine, **EntitiesMP** (all gameplay entities as .es + generated .h), GameMP, Ecc (the .es compiler). This is the "golden source dictionary" used to understand Rakion binaries (same skeleton). Do NOT try to recompile & swap Rakion's DLLs with it (Rakion's Engine.dll is modified; ABI mismatch) — read-only reference.
- Croteam sources are the dictionary; openrakion docs are the applied map on Rakion v258.

## 10. KEY KNOWLEDGE — DIABLO NPC (S65 full breakdown)
- **Identity**: 4 variants — Diablo/BlackDiablo/BlueDiablo/YellowDiablo = items 8147-8150 = creatures.dat slots 147-150 = classes CNpcDiablo/Black/Blue/Yellow (DLLClass ids 1382-1385) over CNpcDiabloBase (1381). Same mesh/skeleton/animset (modelssv/npc/diablo), only the texture differs. Full sheet: memory/DICCIONARIO-DIABLO.txt + LEEME-DIABLO-RESEARCH.txt.
- **Anti-stagger (VERIFIED, 24/24 on v36)**: all 5 Diablo vtables override vt[68] with own 0x351a31d0 that contains ZERO of the 5 control-effect routes (stagger/AcidPoison/Weakening/Stun/Tried) => immune to pain anim, poison, stun and weaken; still takes damage + knockback (KickEntity) + gives CP to attackers. The model HAS Struck_* anims — immunity is code-side.
- **Damage**: per-skill table in the creatures.dat SECONDARY region (slot*363+1330560, 11 skills x 33 B: u16s hit1..hit4 + u8 flag + 6 floats geometry; file order +4,+2,+8,+6); damage = hitN x STR(s2) x 0.01. 8 armed skills (1,2,4,5,6,7,9,10); skill 6 = strongest (hit1 100).
- **Attack FSM**: [0x828] = attack state 1-10 set by SendE*AttackEvent; Main vt[73]=0x19ce00 dispatches by ANIMATION BONE FLAGS (HIT_Flag/FIRE_Flag/R_WEAPON) to handlers vt[156-160]. Skill 7 (Distance_Attack_01) launches the flame projectile (EID 0x56502, ELaunchProjectile, FIRE_Point bone, scale 40).
- **Polymorphic entity**: class 1381 (NpcDiabloBase DLLClass) doubles as summon + flame projectile (serial 2) + area effect (serial 0, ESpawnEffect type 0x47). EID = (classId<<8)|serial; class events = (classId<<16)|code.
- **s15** = [0x7e0] = FSM cycle delay (the v1.4 "attack speed" knob — ramp 2.0->0.9 @nv99 already applied to all 4 blocks).
- **Content gap (found S65)**: creaturebook.xml only lists 8149/8150 — 8147/8148 missing from the creature book.

## 12. KEY KNOWLEDGE — CREATURE PANEL LABELS + BERSERKER WOLF (S68)

- **Panel stat labels CALIBRATED** (dragon slot 9 + Rakion Fandom wiki values matched 100%):
  Attack=s2 | Energy=s4 | Attack Speed=s8 | Vision Range=s9 | Speed (distance)=s10 |
  Attack Speed (d.)=s12 | Recovery Time=s15 | Speed=s20. s7/s11 are INTERNAL (not panel labels).
  CORRECTION: s10 is Speed (distance) NOT recovery (S60/S63 were wrong); recovery = s15.
  Damage = hitN x STR(s2) x 0.01 (secondary table @1330560+slot*363).
- **Berserker Wolf** (slot 106, item 8106, class 0x52d → Base 0x52c → NpcBase; SEPARATE from
  Golden 0x527/White 0x526 → WolfBase 0x525). Runtime vtable = .rdata 0x4e6b2c (installed by New
  0x3517c560 / in-place ctor 0x3517c6d0 via `mov [esi], imm`); slot[68] @0x4e6c3c was the SHARED
  RD → v38 points it at the Diablo RD. ECC-mirror vtables (e.g. 0x4e694c) are DECOYS — always
  find the runtime vtable via its installer.
- Full sheet: memory/DICCIONARIO-BERSERKER.txt.

## 13. SESSION INDEX (see WORKLOG.md for details)

- S58: v32 built? (earlier sessions pre-history)
- S59: Plan B → v32 AIRTOUCH-FIRECHAIN delivered & working.
- S60: v33 IMPULSAR (unstoppable mode DLL) delivered; stats+rename pending data files.
- S61 (2026-12-05): context recovery from shared chat link + full memory rebuild (sandbox had been recycled, nothing survived). No DLLs available in sandbox — waiting for user uploads to finish v33.
- S62: v34 IMPARABLE-FIX (gate by vtable pointer 0x359a9000, replaces broken slot-156 gate — [0x38ac] is never written).
- S63: DIABLO DEEP-RE (first pass: 5 vtables, own ReceiveDamage, no stagger calls) + v35 IMPARABLE-REAL (5 routes hooked) + s10 reaction 1.5->0.5.
- S64: poison-broken diagnosis (callee-cleanup vs JMP hooks) + v36 (CALL-convention hooks, current DLL).
- S65 (2026-12-05): DIABLO FULL BREAKDOWN — stats table, damage table (11 skills), attack FSM, polymorphic entity, flame system, s15 semantics, content audit (creaturebook gap), 24/24 battery. Read-only.
- S66 (2026-12-05): v37 IMPARABLE NATIVO — the Diablo pattern applied to the Grand Paladin Angel (native vt[68] + retail restoration of the shared dispatch). Static 18/18 + unicorn 10/10.
- S67 (2026-12-06): v37 VERIFIED IN-GAME by the user (no stagger on the boss). Identity proof vs repo be15a53e. memory/DATOS-ENCONTRADOS-VERIFICADOS.txt created (registry of in-game-verified findings: #1 v32, #2 v37).
- S68 (2026-12-06): v38 BERSERKER WOLF — panel labels calibrated (s10=SpeedDist, s15=Recovery); runtime-vtable method (ECC mirrors are decoys); buff (6 series block 106) + imparable (slot68 → Diablo RD). Static 31/31 + unicorn 10/10. Delivered, pending in-game test.
- S69 (2026-12-06): v39 recovery-time retail fix (verified-findings #3).
- S70 (2026-12-06): ANIMSPEED research (why creature anims never accelerate + the Deathblow ring system). No changes.
- S71 (2026-12-06): v40 wolf attack-anim ×1.5 (clones in .exp2 hole — later found to be the node pool).
- S72 (2026-12-06): v40 CRASH root cause (runtime node pool) + v41 caves relocated to the extended .exp2 tail, ×1.25 + ctrl + rollback. Static 74/74 ×2 + unicorn 21/21 ×2.
- S73 (2026-12-06): v41 VERIFIED IN-GAME (entry #5: extended-tail geometry safe + clone technique works). v42 = the same technique for the GRAND PALADIN ANGEL ×1.35 BOSS-ONLY: angel FSM mapped (tabla A events 0x045F000X; attack sites 0x351585A7/0x351586F4), gate [npc+0x38ac]==0x9C (creature slot id; census of 167 hits; corrects S62's "never written"), CAVE_ANGEL @0x359BB600, 2 sites retargeted, wolf ×1.25 regression-tested. Static 23/23 ×2 + unicorn 26/26 ×2. Delivered, pending in-game test.

- S74 (2026-12-05): TIMERSYNC v44 — wolf attack-state timers divided by the wolf anim MULT (CAVE_TIMER_WOLF @0x359BBA00, gate 0x6A, reads CAVE_A's 1.25f dword via the EIP trick) + reconstruction of chat-v43 (angel timer ÷1.35, CAVE_TIMER_ANGEL @0x359BB800) since the v43 zip never reached the repo. 4 SetTimerAfter(GetAnimLength) sites hooked (E8+90). Root cause of the end-of-attack freeze documented (CACHE §6g). Static 97/97 ×2 + unicorn 28/28 (boss 2.0→1.4815 = the v43-documented value). Battery caught FSUB/FDIV (D8 24 24 vs D8 34 24). Delivered, pending in-game test → verified entry #7.

- S75 (2026-12-05): GHOSTFIX v45 — diagnosed the "sound but walks" ghost attack: variant C's IsAnimationPlaying dedup silently drops by-NAME attack anim plays (strike blocks run sound+timers unconditionally) when the previous instance is still "playing" (back-to-back strikes, no Run frame in between; NOT recovery time). Fix: CAVE_C_NDEDUP (C minus dedup, locks kept) + wolf CAVE_D internal retarget + CAVE_D_ANGEL (gate 0x9C, ×1.35 via shared tuning dword, retail tail-jmp with prologue restored). Static 38/38 + unicorn 14/14 (incl. the A/B ghost proof). Batteries caught 2 real build bugs (throwaway-copy delta patch; tail-jmp stack +8). Delivered, pending in-game test → verified entry #8.

- S76 (2026-12-06): user's v45 test = ghost NOT fixed (negative result logged; dedup wasn't the whole story — next suspects: sound origin of the boss strike sites, hopping locks [0x3920]/[0x3948]). Built the user's own hypothesis as v46-beta: paladin's attack-state clock = len/(MULT×BETA) with a NEW live-tunable BETA_CLOCK dword @0x6EF450 (default 2.0 = clock dies at half the ×1.35 anim; 1.0 = v45 exactly). CAVE_TIMER_ANGEL rewritten in place (63B), same file size, wolf/header untouched. Static 24/24 + unicorn 10/10. Delivered as a beta zip; outcome steers the next experiment.

- S77 (2026-12-06): user's v46-beta test CONFIRMED the ETimer governs the attack state end (swing cut exactly at half with BETA=2.0) — and exposed the v44/v45 flaw: clock==anim exactly + frame quantization = 1-3 frame dead window (state committed, anim done) = the "traba". Built v47 = v46 with only the BETA dword changed (2.0→1.10f, 4 bytes): clock at 90.9% of the anim (~3 frames margin). Answered the attack-speed question: no per-stat scaling needed (clock already ∝ per-swing length + MULT); [0x814] slow-effects the only desync edge case. Static 13/13 + unicorn 10/10. If chaining still limited after v47 → investigate AI-side cadence (think timer/cooldowns), not anim/clock.

- S78 (2026-12-06): v47 user test SUCCESSFUL ("exitoso, funciona a la perfección") — entry #10 CONFIRMED: the clock-margin strategy (state clock dies ~9% before the anim) is THE fix for the chaining traba. Built v48 = the same 63B recipe applied to the BerserkerWolf (CAVE_TIMER_WOLF, gate 0x6A, timer = len/(1.25×BETA_WOLF), new BETA_WOLF dword @0x6EF650 = 1.10f; paladin untouched). Static 18/18 + unicorn 12/12. Pending the wolf's in-game test (entry #11). Per-creature tuning map: paladin MULT 0x6EF268 + BETA 0x6EF450; wolf MULT animA+timer 0x6EF05C + animD 0x6EF09D + BETA_WOLF 0x6EF650.

- S79 (2026-12-07): GM SYSTEM RESEARCH + Raiber version.dll unpacked (unicorn
  UPX recipe) + GM DLL design (LEEME-S79 + DICCIONARIO-RAIBER +
  DICCIONARIO-GM-COMANDOS). No game files touched. Next: rakion.exe imports
  or Raiber source to pick the GM DLL vehicle.

- S80 (2026-12-07): FASE 0 executed on the user's uploads (rix.exe + Bin.rar):
  client Bin == repo DLLs (entitiesmp v48 shared!), rix.exe = custom v925
  rakion.bin lineage (NOT v258 — openrakion RVAs empirically rejected), proxy
  vehicle DECIDED (Buddy2.dll slot, Raiber-clean), fingerprint = XFS-only
  (Bin\ free real estate), full client API by NAME + IAT slots + CNet +0x119C
  geometry documented (DICCIONARIO-CLIENTE-RIX.txt). FASE 1 skeleton delivered
  as reviewed SOURCE (work/s80/RiXGM/, no Windows compiler in sandbox).
  New dictionary + LEEME-S80-FASE0-CLIENTE.txt. No game files modified.

- S81-S90 (2026-12-07, compacted): RiXGM FASES 1-4 built and ACCEPTED
  in-game. S84 client self-integrity kills + S85 baked-MD5 patch;
  S86/S87 the /rix console + local display (chat is transmit-only);
  S88 self-verifying console reads; S89 the lobby/room chat detours +
  GM hotkeys + context auto-routing; S90 the trainer-style GM PANEL
  (INSERT). Full details: WORKLOG S84-S90.

- S91 (2026-12-07): FASE 5 CRIATURAS + the announce fix (see 4d).
  Creature spawn engine = the retail golem recipe mirrored; heartbeat
  = the RX-pump detour; announce/macros fixed (server ChatModeration
  + code-99 universal echo). s91_verify 186/186 with BINARY-TRUTH
  checks (caught a real sig typo). Delivered, pending user test.
