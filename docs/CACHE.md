# CACHE — RAKION MOD QUICK-LOCATION MAP
> Read together with PROJECT_MEMORY.md. English on purpose. Always keep updated (Golden Rule #5).
> Purpose: WHERE everything is and WHAT each thing does — so later sessions only observe/compare, never re-derive.

## 0. WORKSPACE LOCATIONS

| Item | Path |
|---|---|
| Memory core | `/home/z/my-project/rakion/` (PROJECT_MEMORY.md, CACHE.md, LEARNING.md, WORKLOG.md, HEXDICT.txt) |
| User uploads (input) | `/home/z/my-project/upload/` |
| Persisted scripts | `/home/z/my-project/scripts/` |
| Deliverables (user-visible) | `/home/z/my-project/download/` |
| Project name pattern | RiXGames-<Feature>-vNN-<TAG>.zip |

## 1. DELIVERABLE LINEAGE (zip contents = modified/created ONLY — Golden Rule #2)

| Version | Tag | What it does | Status |
|---|---|---|---|
| v25..v30 | (history) | boss sword rain iterations; v30 killed by team-check on attacker | superseded |
| v31 | (poison-tick copy) | direct damage delivery, attacker=sword | FAILED — receiver rejects sword-as-attacker |
| v32 | AIRTOUCH-FIRECHAIN | sword air-touch → retail Fire chain (EIceWind + CIceWind child) → damage | **WORKING in-game** |
| v33 | IMPULSAR | unstoppable mode (anti-stagger gate slot 156) | superseded by v34/v35 |
| v34 | IMPARABLE | vtable-identity gate (1 route 0x72) | superseded by v35 (5 routes + je fix) |
| v35 | IMPARABLE-5RUTAS | 5 stagger routes gated by clone-vtable identity + reacción 0.5 | superseded by v36 (JMP broke poison) |
| v36 | VENENO-FIX | 5 CALL-convention hooks (boss gate + exact callee cleanup) | superseded by v37 |
| v37 | IMPARABLE-NATIVO | clone vt[68] -> Diablo RD 0x351a31d0 (native pattern); shared dispatch restored to retail | **WORKING in-game — user VERIFIED 2026-12-06** |
| v38 | BERSERKER-BUFF+IMPARABLE | berserker runtime vt[68] @0x4e6c3c -> Diablo RD + stats block 106 (6 series) | in-game ok inside v41 test |
| v40 | ANIM-ATAQUE-x1.5 | 4 attack ChangeAnimation call sites -> clones parked at the node pool | CRASHED in-game (#4) |
| v41 | ANIM-ATAQUE-x1.25 CRASHFIX | same clones relocated to the .exp2 EXTENDED TAIL (VA 0x359BB400/490, header 0x12400→0x12600) | **WORKING in-game — user VERIFIED 2026-12-06 (entry #5)** |
| v42 | ANGEL ANIM-ATAQUE x1.35 BOSS-ONLY | CAVE_ANGEL @0x359BB600 (variant-A clone + gate [0x38ac]==0x9C); 2 angel attack sites retargeted; wolf ×1.25 coexists | delivered 2026-12-06 (S73), pending in-game test |
| v43 | ANGEL FIX-PAUSA TIMERSYNC | CAVE_TIMER @0x359BB800 divides attack-state timer by the same MULT (0x6EF268 controls anim+timer); SetTimerAfter sites 0x35158623/0x35158AEA retargeted | delivered 2026-12-06 in chat d5d77ecb (zip NOT pushed to repo; RECONSTRUCTED in S74 as part of v44) |
| v44 | TIMERSYNC LOBO+PALADIN | state timer = GetAnimLength/MULT via CAVE_TIMER caves; attack cadence truly x1.25/x1.35 | delivered 2026-12-05 (S74); user reported GHOST ATTACK (S75) |
| v45 | GHOSTFIX LOBO+PALADIN | user-tested 2026-12-06: ghost NOT fixed — dedup wasn't the (only) cause; see S76 |
| v46-beta | BETA CLOCK PALADIN (user-tested: state ends EXACTLY at half anim with BETA=2.0 — CONFIRMED the ETimer governs state exit, FSM does NOT wait for anim; also cut the swing at half) |
| v47 | BETA 1.10 "poquitín antes" (user-CONFIRMED 2026-12-06: "exitoso, funciona a la perfección" — the clock-margin strategy IS the fix; entry #10 verified) |
| v48 | BETA_WOLF applied | v47 + CAVE_TIMER_WOLF rewritten (42B→63B, same recipe): wolf timer = len/(1.25×BETA_WOLF), new BETA_WOLF dword @0x6EF650 (default 1.10f = same confirmed ~3-frame margin); paladin untouched | delivered 2026-12-06 (S78), pending user test | | v46 + BETA dword only (4 bytes: 2.0→1.10f): clock = 90.9% of the ×1.35 anim (~3 frames early) — kills the frame-quantization dead window (state alive with anim already done) that likely caused the retail/v44/v45 'traba' | delivered 2026-12-06 (S77), pending user test | | CAVE_TIMER_ANGEL rewritten: timer = len/(MULT×BETA); new BETA_CLOCK dword @0x6EF450 (2.0 = clock at half the ×1.35 anim; 1.0 = v45 exactly) — tests the user's clock hypothesis, paladin only | delivered 2026-12-06 (S76), pending user test | CAVE_C_NDEDUP @0x359BBC00 (variant C minus IsAnimationPlaying dedup; freeze/stun locks kept) + CAVE_D internal retarget + CAVE_D_ANGEL @0x359BBE00 (gate 0x9C, speed [0x814]×angel MULT, retail tail-jmp); boss D-sites 0x351A96C7/0x351A9940 | delivered 2026-12-05 (S75), pending in-game test | v43 reconstruction + CAVE_TIMER_WOLF @0x359BBA00 (gate ==0x6A, timer ÷ wolf CAVE_A MULT @0x6EF05C); wolf sites 0x3517d6a8/0x3517e06d; ONE tuning point per creature (angel 0x6EF268 anim+timer; wolf 0x6EF05C animA+timer + 0x6EF09D animD) | delivered 2026-12-05 (S74), pending in-game test |

In-game-verified findings registry: memory/DATOS-ENCONTRADOS-VERIFICADOS.txt (#1 v32, #2 v37, #3 recovery bug, #4 v40 crash, #5 v41 verified, #6 v42 pending).

## 2. DLL RE MAP — EntitiesMP.dll (v925, Rakion) [VA = preferred base 0x35000000; RVA = VA - 0x35000000]

### 2.1 Zones
| VA range | What lives there |
|---|---|
| 0x3510000-0x3517xxxx | fire/sword family (CIceWind handlers, Fire, ReceiveDamage NPC) |
| 0x352c0000-0x352e000 | NpcProjectile class (ctors, inits, dispatcher, impact) |
| 0x352d4360 | projectile Main / event handler dispatcher (switch [edi+4], events 0x50003..0x50011) |
| 0x353fe000 | thunk zone (jmp [IAT]) |
| 0x354be000-0x354bf030 | IAT Engine.dll (1036 imports, all named) |
| .exp2 @ RVA 0x9a9a60 | free zone for stubs (v37 stubs live 0x9a9a61-0x9a9aee — ALL proven in-game). ⚠ 0x9a9b00-0x9aa000 = RUNTIME NODE POOL (zeros at rest, game writes nodes stride 0x18; .text refs 0x359A9B00/B18/B30 — v40 parked caves HERE and CRASHED; see verified #4). Code goes in the EXTENDED TAIL: VA 0x359bb400+ (v41 wolf caves), 0x359bb600+ (v42 angel cave), 0x359bb800+ (v44 CAVE_TIMER_ANGEL), 0x359bba00+ (v44 CAVE_TIMER_WOLF) — header now 0x12C00 (v44); extended-tail geometry VERIFIED in-game (entry #5) |

### 2.2 Key functions (VA → RVA where used)
| Function | VA / RVA | Role |
|---|---|---|
| Fire retail (boss sword) | vt[158] of sword | spawns CIceWind child + EIceWind event |
| Fire full body | 0x3515c1e0 | builds event {owner, target, range=50, DI copy} → Initialize(child, event, 1) |
| EIceWind event ctor | 0x35110500 | event family 0x49a0000, DI at +0x14 |
| CIceWind child class id | 0x56a01 | the fire child that deals damage |
| IceBall / family handlers | 0x49a0001→0x3510fb90, 0x49a0002→0x3510fdc0, 0x49a0003→0x3510fc20 | EIceWind handling (touch filter: ignore owner, ignore projectile classes, TeamCheck(toucher, owner) → vt[104]) |
| Bone position getter | 0x35166ef0(sword, "R Hand") | hand bone pos for fire origin |
| Attacker stats filler | 0x35165140 | FillDamageInfoParam — attacker stats × level scale |
| Poison tick (retail reference) | 0x35214d60 @ call site 0x215011 | attacker = THIS (owner NPC), not the sword |
| NPC ReceiveDamage | RVA 0x15c840 | golem name-exemptions; damage applied after dispatch (vt slot 0x258 + tail math) |
| Angel-family ReceiveDamage override | RVA 0x176b10 (= boss vtable slot[68]; shared with musketeer king) | branch 0x72 (player weapons) → golem exemptions → stagger call |
| Stagger (pain anim + knockdown) | RVA 0x175690 | the "damage animation" to skip for unstoppable mode |
| Boss stagger call site (hooked) | RVA 0x176c10 (5 bytes: call 0x175690) | v33 hook point |
| Projectile impact common | 0x352cf0f0(weapon, [weapon+0x544]) | Blazer (0x4e) AND Dragon (0x58/0x5a) fireballs |
| Area scan | radius 3.5, [0x354cc0b8] const, sqrt distance; per-entity → 0x352ca7b0 | explosion area damage |
| Damage dealer spawn | CreateEntity(placement, 0x1f504) + SetParent(dealer, weapon) + Initialize(dealer, event{7, floats, CEntityID(weapon)}) | variant 04 area damage dealer |
| Dealer event family 0x25b | 0x25b0000→0x3503f6f0, 0x25b0001→0x3503f900, 0x25b0002→0x3503ec00, tick→0x3503eca0 | attacker +0x20, radius vector +0x10..0x18, mode +0x8 |
| Throw/launch event | ELaunchProjectile — {handler, global, id 0x1f5001a, param}; owner, weapon type [0x368], velocity, string, 120-byte DamageInfo template → [weapon+0x59c] | spawn of projectile |
| Projectile model loader | 0x350171e0 (Dragon FireBall; writes velocity [this+0x12c]); single caller 0x3501e70f | model setup |

### 2.3 Projectile init recipe (what damaging projectiles have that the sword didn't)
```
InitAsSkaModel()
SetPhysicsFlags(0xa0000204)
SetCollisionFlags(0xa3ac08)     ; Golem stone: 0x40000207
SetSkaModel(<model id>)
```

### 2.4 Class registry & model IDs
- Descriptor: `[name*, binder 0x352B42D5, class_id, parent_def*, factory*]`; 116 classes in v258 (census).
- Projectile model registry: 0x1f529 FireBall Blazer, 0x1f52b ThrowStone Golem, 0x1f52c FireBall Dragon, 0x1f52d Arrow Crossbow, 0x1f52e PR_Arrow Longbow.
- Weapon type map ([ent+0x368]): 0x4e FireBall Blazer, 0x50 Golem stone, 0x51 arrows, 0x52 Succubus, 0x53 BerserkerWolf, 0x54 Medusa, 0x57 FireBall Dragon, 0x58/0x5a Dragon fireball impact variants.
- Explosion child types: 0x38/0x39/0x3a/0x3c run 0x352d11a0 / 0x352d1480 / 0x352d1920 / 0x352d1930.
- Fire family events: 0x56a0000-0x56a0031, handlers 0x35159890-0x3515bb10 (0x56a0008→0x3515b2e0 = sword init, S58 anchor).
- NPC dispatch classes seen in name dispatch fn: NpcNakBase, NpcBombNakBase, NpcTwinHeadDragonBase...
- "Projectile" class: string 0x354dbb78, class id 0x1f5, ctor 0x352cc340; also "IceWind", "LongBow", "SoulCannon" strings nearby.

### 2.5 IAT / imports (Engine.dll)
| IAT slot | Import |
|---|---|
| 0x354be06c | CEntity::CreateEntity(placement, id, ...) |
| 0x354be554 | GetNearestPolygon |
| 0x354be558 | CPlacement3D ctor |
| 0x354be430 / 0x354be2ac / 0x354be2b0 / 0x354be360 | init-physics / physics-flags / collision-flags / set-model |
| 0x354bf280 | memset (MSVCR100) |
| thunk 0x353feab0 | jmp [0x354bf280] (memset) — used by DI ctor |

## 3. CREATURES.DAT (stat panel) — field map (series 156 = boss)
| Field slot | Meaning |
|---|---|
| s4 | Energy (1050 retail → target 3000) |
| s7 (432) | SpeedDist (×2 = +100%) |
| s9 | Vision range (+40%) |
| s10 | Recovery time (→ 1.5) |
| s11 (504) | AttackSpeedD (×2 = +100%) |
| s16 | Damage multiplier (×1.65 = +65%) |
| movement speed | MUST stay unchanged (user explicit) |

## 4. ITEMS.DAT
- Name = NUL-terminated variable-length string → rename is a REBUILD of the file (shift offsets), not a fixed-byte patch. Parser = exact client parser.
- creaturebook.xml + creaturelist.txt also carry display name references.

## 5. V33 PATCH GEOMETRY (unstoppable mode)
- Hook: RVA 0x176c10, original bytes = `call 0x175690` (5 bytes) → replaced with `call <stub>`.
- Stub: 18 bytes at .exp2 RVA 0x9a9a60. Gate: boss slot 156 → skip stagger (return), everything else → original `call 0x175690` behavior.
- Verification: 18/18 static checks, 5/5 unicorn emulation (2 relocated bases, balanced stack). MD5 prefix ddcc30a9.
- Boss vtable copy slot[68] = 0x176b10 (angel family own override; also musketeer king's).
- Golems' retail exemption: IsOfClass(this, "NpcMasterGolem"/"NpcGoldGolem") inside ReceiveDamage branches.

## 6. EXTERNAL KNOWLEDGE BASE
- openrakion v258 docs: entity-class-census.md (116 classes + verdicts), re-status-summary.md (29 domains, 10 NPC family bases: Nak, Panzer, CrossBow, Blazer, Golem, SoulCannon, LongBow, Taurus, Dragon, IceWind; IceWind has dedicated projectile CIceWind), dynamic-validation.md (opcodes 0x030A movement, 0x0311/0x030F combat, 0x4F death, 0x4A round end, 0x44 match end; World server authoritative hitbox/damage/score).
- SE1 sources (Croteam): Sources/EntitiesMP/*.es (Player.es, EnemyBase.es, Projectile.es, WorldBase...), Engine (CEntity, events). Read-only dictionary — never recompile/swap into Rakion.
- Rakion combat: client-side authoritative damage with replication (EPlayerDamage exists in binary but never used in normal play; EPlayerRemainHP publishes HP; entity events 0x830C; damage anim 0x0311 kind=2).

## 7. TOOLCHAIN (sandbox)
- capstone 5.0.7 (disassembly) — reinstall per session if sandbox recycled (pip install capstone).
- unicorn (emulation of stubs, relocated bases) — same.
- agent-browser (headless) — used to recover shared-chat context when API 403s.
- Packaging: zip with manifest + MD5s; LEEME per version.

### 6. V34 PATCH GEOMETRY (IMPARABLE real — S62)
- Root cause v33: gate field [this+0x38ac] does not exist (0 writers) → always retail stagger.
- Real identity: clone vtable @ .exp2 RVA 0x9a9000 (VA 0x359a9000), installed by clone ctor RVA 0x9a9420 (`mov [esi],0x359a9000`, reloc @0x9a948e).
- v34 stub @ 0x9a9a60 (14 B): `cmp [ecx],0x359a9000; je ret; jmp stagger; ret` + NEW reloc entry 0x3a62 (HIGHLOW) for the imm — ASLR-safe.
- Hook unchanged (0x176c10 → 0x9a9a60). MD5 v34 6689e77cee50e9b31afa69919d9f8028. Verified 13/13 (static + unicorn 2 bases: boss→no stagger; NPC→stagger).
- Bonus RE: IsOfClass=strcmp via entity->[0x78]->[0x20]->[0x20] (engine 0x139890); stagger guard [0x3920]/[0x391c]; RD early-guard [0x39a0]; pain-child entity 0x44d09.

### 6b. V35 PATCH GEOMETRY (IMPARABLE 5-RUTAS — S63; SUPERSEDES v34)
- v34 failed in-game for TWO reasons: (1) angel RD (0x176b10) dispatches FIVE stagger routes by damage-kind [edi+0x50] — 0x72→0x35175690, 0x7f→0x35167f80, 0x70→0x35168220, 0x81→0x351680c0, 0x83→0x35175410 — v34 only covered 0x72; (2) latent bug: stub `je +6` landed 1 byte PAST the ret (ret is at stub+13) — fixed to `je +5`.
- DIABLO's secret: CNpcDiablo::ReceiveDamage = RVA 0x1a31d0 (608 instrs) NEVER calls any stagger function (applies damage/knockback/sound/VFX only). 5 Diablo vtables .rdata 0x4ec3c4..0x4ecef4, all slot[68]=0x1a31d0. Diablo data: creaturelist 147-150, npcdiablo*.ecl (Class CNpcDiablo/BlackDiablo, Package TFNM Bin\Entities.dll), creatures.dat slots 147-150 (s10 recovery 5.0 curve), model modelssv/npc/diablo (ba/bm/bs/smc/tex + black/blue/yellow).
- v35: 5 hooks (0x176c10 call / 0x176c54,0x176ca4,0x176ce5,0x176d2b jmp) → 5 stubs .exp2 0x9a9a60/70/7e/8c/9a (14 B each: `cmp [ecx],0x359a9000; je +5(ret); jmp <stagger>; ret`) + 4 new relocs (0x3a72/0x3a80/0x3a8e/0x3a9c; block 374→380, terminator moved inside padding).
- MD5 v35 a28e49f856e3e461f75afaaa48b7bdc3 (rollback v34 6689e77cee50e9b31afa69919d9f8028). Verified static 7/7 + unicorn 20/20 (2 bases × 5 routes × boss-RET/npc-jmp; PC-final method; sections loaded BY RVA, map covers .exp2 VA 0x9bb400).
- v35 data: creatures.dat s10 recovery 1.5→0.5 flat (4 copies, MD5 be1d0bd9d9a2ddd1faf049d69481a0cb); v33 stats intact.
- .exp2 full map: 0x9a9000 vtable clon | 0x9a9420 ctor | 0x9a9500 string | 0x9a9900..0x9a9a4f stub v32 | 0x9a9a60..0x9a9aa7 stubs v34/v35 | 0x9aa000+ node arrays (DO NOT TOUCH).

### 6c. V37 PATCH GEOMETRY (IMPARABLE NATIVO — S66; CURRENT, IN-GAME VERIFIED 2026-12-06)
- ONE dword: .exp2 RVA 0x9a9110 (clone vtable VA 0x359a9000, slot[68]) 0x35176b10 -> 0x351a31d0 (CNpcDiablo::ReceiveDamage). The slot's .reloc entry pre-existed (type 3, page-block 0x9a9000) => ASLR-safe, nothing added.
- 5 call sites restored to retail E8: 0x176c10->0x175690, 0x176c54->0x167f80, 0x176ca4->0x168220, 0x176ce5->0x1680c0, 0x176d2b->0x175410 (shared angel RD == v23 gold byte-identical). v36 stubs 0x9a9a60..0x9a9af0 = documented dead bytes. Diff v36->v37 = 21 bytes.
- MD5 d87e9d97a4237b16cfafcaa3c1f8c1b0. Verified static 18/18 + unicorn 10/10 + IN-GAME by the user (2026-12-06): boss never staggers; damage/knockback/CP still apply.
- RECIPE (in-game proven) to make ANY NPC unstaggerable the Diablo way: point ITS vtable slot[68] at 0x351a31d0 (check the slot's reloc exists; the rest of the vtable stays original). Full recipe + caveats: memory/DATOS-ENCONTRADOS-VERIFICADOS.txt entry #2.

### 6d. V38 PATCH GEOMETRY + PANEL LABEL MAP (BERSERKER — S68; CURRENT)
- ONE dword: .rdata RVA 0x4e6c3c (runtime vtable of CNpcBerserkerWolf @0x4e6b2c, slot[68]) 0x35176b10 (shared RD) -> 0x351a31d0 (Diablo RD retail). Pre-existing .reloc (type 3). Diff v37->v38 = 3 bytes (0x35 high byte shared).
- GoldenWolf slot[68] @0x4f1d84 = 0x35169030, WhiteWolf @0x50875c = 0x35171dd0, BerserkerWolfBase @0x4e69c4 = 0x35176b10: ALL retail (verified in emulation on 2 ASLR bases).
- RUNTIME VTABLE METHOD (the S68 lesson): the real vtable is the one the New/factory installs (`mov [esi], imm32`); ECC ficha mirrors (e.g. 0x4e694c) are decoys. Berserker New = 0x3517c560 (sizeof 0x39b0, common ctor 0x351777a0), in-place ctor = 0x3517c6d0.
- PANEL LABEL MAP (calibrated dragon slot 9 vs Fandom wiki, 100% match): Attack=s2, Energy=s4, Attack Speed=s8, Vision=s9, Speed (distance)=s10, Attack Speed (d.)=s12, Recovery Time=s15, Speed=s20. s7/s11 internal. CORRECTION: s10 = Speed (distance), NOT recovery; recovery = s15.
- creatures.dat v38: root lineage be1d0bd9 -> f0dd5fb0 (block 106 only: s4 +165 whole curve, s2 +20, s8 linear 1.2->0.5, s12 linear 1.5->0.5, s10 -1.0 whole curve, s15 flat 1.9). The 3 non-root repo copies are a3b179b4 (stale angel) — LEEME says install v38 in all 4 paths.
- Full berserker sheet: memory/DICCIONARIO-BERSERKER.txt.

### 6e. V39 DATA FIX (BERSERKER RECOVERY TIME — S69; CURRENT)
- creatures.dat v39 = v38 with block 106 s15 (Recovery Time @off 5148, float, 99 lv) reverted
  1.9 flat -> 2.5 flat COPIED BYTE A BYTE from retail (e8540aa8). MD5 6b176e86ebcb497b2d75e1fe4fc6e0d5.
  ALL other v38 buffs kept (s4 385 / s2 65 / s8 1.2->0.5 / s12 1.5->0.5 / s10 3.0). DLL UNCHANGED (v38,
  cd9fe450b68b78bade3293cc4e6c6844) — data-only fix.
- WHY: in-game user test of v38 proved recovery < retail (1.9 < 2.5) bugs the attack chain (2nd combo
  attack animates but never comes out). Verified-findings entry #3. s15 is FSM-tied, NOT a free stat;
  never lower it below retail without auditing the attack state machine (golden/white = 20 flat).
- Verified static 21/21 (v39_static_verify.py): diff v39-vs-v38 = EXACTLY the 99 s15 dwords of block
  106; angel block 156 byte-identical vs v38; golden 137/white 138 byte-identical vs retail.

### 8. ANIMATION SPEED — player vs creatures (S70 research; NO patch applied)
- NPC anim speed = [npc+0x814], a DURATION DIVISOR (engine ?AddAnimation@CEntity RVA 0x13a1d0 ->
  sub_36174961 does time_scale = 1/speed). Read by ALL 4 ?ChangeAnimation@CNpcBase variants (0x16ac00/
  0x16ac70/0x16ab20/0x172190, 242 call sites). Hardcoded 1.0 for EVERY creature in
  CNpcBase::SetDefaultProperties 0x35167ee3 (fld1; fstp [esi+0x814]). No creatures.dat column feeds it;
  only writers in .text: that one + CTried::SetDefaultProperties+0x51f + Read_t/Fuss (not combat).
- [0x7dc]==2 forces speed 1.0 in ChangeAnimation, but [0x7dc] is only ever 0 in live play (writers:
  SetDefaultProperties=0, copy-ctor/operator= copy) => dead branch.
- creatures.dat Attack Speed: s8 -> NpcData col +0x30 -> [npc+0x588]; s12 -> +0x40 -> [npc+0x58c]
  (column formula: col = 0x10 + 4*series_index; validated s9/s13/s15 too). Consumed ONLY as next-hit
  delay in ?FireOrHit@CNpcBase 0x35172fbc ([0x5bc] = base*[0x588]+off) and FireOrHit_13 0x3517314f.
- PLAYER accel system (the Deathblow ring): scripts/item/<id>.lua table "Deathblow<itemid>"
  {SwingDrawSpeed, SwingShootSpeed} (items 19542/19543 type 7 + 19070 type 6; names in
  services/Panel/item_names.tsv; 0.05=+5%, dev comments Korean). CPlayer::Main -> SwingShotTimeResetRing
  (0x3528b360) loops 17 equip slots (stride 0x38, cap 0x3b8) accumulating into hopping props
  [player+0x2f14]/[player+0x2f1c]; per-class animators (?UpdateAttackStateChangeAnimationChild@
  CSwordManAnimator 0x353145d0, @CNinjaAnimator 0x351502d0) consume with t = t*(1+speed).
- v40 design (NOT applied): [npc+0x814]=1.3..1.67 in CNpcBerserkerWolf::SetDefaultProperties
  (0x3517c2f0, berserker-exclusive) after the base call; .exp2 stub, NO new reloc needed
  (push imm32 1.3f; fld [esp]; fstp [esi+0x814]; pop eax; ret). Full sheet:
  memory/DICCIONARIO-ANIMACION.txt; evidence work/s70/.


### 6g. V42 PATCH GEOMETRY — GRAND PALADIN ANGEL ANIM-ATAQUE x1.35 BOSS-ONLY (S73; CURRENT, pending in-game test)
- **What the user sees**: ONLY the boss (creature 156) swings visibly faster (×1.35 anim
  speed); retail AngelKnight1 (8103), BlackAngelKnight (8115), Archangel (8151) and every
  other creature stay retail. Wolf's ×1.25 (v41) coexists in the same DLL.
- CAVE_ANGEL @ .exp2 extended tail **VA 0x359BB600** (file 0x6EF200, 141 bytes): clone of
  ChangeAnimation variant A (byte-proven by the in-game-verified wolf CAVE_A) + boss gate
  inside the spd814 branch: `fld [esi+0x814]; cmp [esi+0x38ac],0x9C; jne retail(+0xB);
  push 1.35f; fmul [esp]; add esp,4; retail: fstp [esp]; fld1`. Non-boss → EXACT retail
  speed (same code path, no multiply). No absolutes, no relocs, no [0x814] writes (slow
  combinable: 0.5×1.35=0.675). [0x7dc]==2 (Struck) still forces 1.0 for everyone.
- 2 retargeted sites (E8 rel32): **0x351585A7** (Attack_01, state event 0x045F0009, fn
  0x35158540) + **0x351586F4** (Attack_02, event 0x045F000C, fn 0x35158670) → CAVE_ANGEL.
- Header: .exp2 VirtSize/RawSize 0x12600→0x12800; file 0x6EF200→0x6EF400. Tuning: MULT
  **1.35f=0x3FACCCCD @ file 0x6EF268** (single point; also ctrl10 build exists).
- MD5 v42 9ecc346c7bb4f3cba1f739d3a2b3a3f6, ctrl10 102a813de8aa39617735c8172eb5c518,
  rollback = v41 19d20ecf860eb0d827c22f3c6e7fb51d (in-game verified, entry #5).

### 6h. ANGELKNIGHT FAMILY FSM — RE MAP (S73; read before touching angel behavior)
- Boss clone vtable 0x359A9000 = copy of retail 0x354E4784; only slots 68 (Diablo RD,
  v37) / 73 Main (0x359A9700 = retail Main 0x35158520 call + boss poison/sword logic) /
  130 (0x359A9270 = retail 0x35156280 re-gated, writes slot 0x9C) differ. Everything
  else = shared retail family code.
- State tables in .data, entry = 16B {fn, tag 0x354C0EA0, evento, next}: **tabla A
  0x356339C8** (20 states, events 0x045F0001-14 = AngelKnightBase 1119 family →
  AngelKnight1/2 + boss) ; **tabla B 0x35633C18** (events 0x056A000X = ArchangelBase
  1386 → Archangel only, plays 'npcarchangel' sounds). Registration records after each
  table ({head 0x3565BBF0, 2, table, count}); FSM walker code ≈0x354987A9.
- Attack states (tabla A): 0x045F0009 → fn 0x35158540 'Attack_01' (site 0x351585A7),
  0x045F000C → fn 0x35158670 'Attack_02' (site 0x351586F4). Both: CTString ctor
  [0x354be074] + GetAnimID 0x3515EF30(this, CTString 8B) → ChangeAnimation A(animID, 8).
  Angel-family census: only 10 A-sites in 0x35150000-0x35164000 (2 idle, 2 replay[0x644],
  2 Rise_Front, 2 attacks above, 2 Archangel-B) + 10 wrapper 0x35172220 sites (Walk/
  Idle/Run only; wrapper = by-NAME variant → GetAnimID → A, with [0x3920]/[0x3948]
  guards + animID==-1 bail).
- Anim-name strings: 'Attack_01' 0x354C6E90, 'Attack_02' 0x354E4FF4, 'Idle00/01/02'
  0x354E4E80/88/98, 'Rise_Front' 0x354E4F60, 'Walk' 0x354CCA24, 'Run' 0x354CCA1C.
- **[npc+0x38ac] = CREATURE SLOT ID** (S73 census, 167 hits; CORRECTS S62's "never
  written" — v34's real bug was the je off-by-one found in v35): written hardcoded in
  every creature's Initialize (`mov [esi+0x38ac], <slot>`): AngelKnight1 0x67@0x35156284,
  AngelKnight2 0x73, Archangel 0x97, BerserkerWolf 0x6A, boss clone 0x9C@0x359A9274.
  Copy-writers 0x35399325/0x3539ACEF (copy-ctor); readers incl. Diablo RD 0x351A2F36,
  CNpcBase 0x35162004. The v32+ boss logic (clone Main + sword-rain fn) gates ==0x9C —
  in-game proven since v32. Gate recipe for ANY boss-only hook: cmp [esi+0x38ac], 0x9C.

### 6f. SLOW/STATUS SYSTEM + ANIM-SPEED ARCHITECTURE (S71 — answers "why slow works on NPCs but no haste exists")

- Property system = **xHoppingMemory@Xenesis**: per-entity properties whose raw field holds the
  EFFECTIVE value; statuses can stack OVERRIDES on a property. Setter = ?set@xHoppingMemory@Xenesis@@
  QAEXAAVxIndexer@2@K@Z (IAT 0x354be700; wrapper thunk-ish at 0x3504aa00 region). CNpcBase hopping
  properties: +0x2f8..+0x758 (stride 0xa0) and **+0x814** (anim speed); destroyed in dtors
  (0x3514cbb8/0x3514ccd3 write-lea sites).
- STATUS CHILD pattern: status entity holds [status+0x540] = HOST (the victim) and registers an
  override on host+0x814. Evidence: detach 0x350cedc0 (lea ecx,[host+0x814]; call unregister
  0x350d4f00); CEnemyBase::Read_t 0x350d38a1/0x350d397d (getter 0x3504aff0 on host+0x814);
  override iteration with priority [override+0x548] (fn 0x3514bfd0). THIS is why the slow hits
  players AND creatures: the property exists on every entity; statuses just attach to any victim.
- The S70 statement "[0x7dc] only ever 0" was IMPRECISE: the wolf's event dispatcher 0x3517c8e0
  sets [edi+0x7dc]=2 for the "Struck" state (that's the forced-1.0-speed branch). [0x644] = animID
  of the last dispatcher event anim (Struck_Left/Right etc.), replayed by state fn 0x3517cf30.
- Player-side ice enchants: [player+0x2ec8] += SlowProbability, [player+0x2ecc] += FreezeProbability
  (equipment lua, same 17-slot loop as Deathblow: 0x3528ada0-0x3528afc9). On-hit effect delivery =
  CEntityEvent ?SendEvent@CEntity@@QAEXABVCEntityEvent@@H@Z (IAT 0x354be2a0) to the victim.
- IceWind family: CIceWind (vtable 0x354c8ad4) = the "IceBullet" projectile (string 0x354c8ac4);
  fires children events 0x4f/0x50 (slot105 0x35110160 — the retail Fire chain replicated in v32).
  CBlackIceWind vtable 0x354c8c84 (ctor 0x35032d60). NPC cells: CNpcIceWind1-4 (slots 8/36/37/38,
  vtables 0x354f425c/450c/47f4/4aa4). Status-entity classes: CFreeze (vtable 0x354c8ad4-adjacent
  family), CStun, CWeakening, CBloodSucking, CTried (ecl 1182, vtable 0x35517ef4, its
  SetDefaultProperties+0x51f fmul-writes [0x814]).
- WOLF ATTACK ANIM PATHS (exact, complete census 0x3517c000-0x35184000): variant A sites
  0x3517d62c (Attack_01, state entry event 0x052c000b, fn 0x3517d5d0) + 0x3517dfdc (Attack_02,
  event 0x052c0008, fn 0x3517df80); variant D sites 0x3517fdd7 (Attack_01 attack-start fn
  0x3517fd80: [0x39a8]=3 + anim + PlaySoundA + [0x5a0]=0 hit timer) + 0x3517fef5 (fn 0x3517fec0).
  Non-attack wolf anims (retail in v40): Idle00/01/02 0x3517cb4d, [0x644]-replay 0x3517cf68,
  Rise_Front 0x3517d27b, Idle00-D 0x3517fd15/0x3517ffc5, Die str2anim 0x3517fba4, Run 0x35180a31,
  Recall 0x35181b41/0x351826f1. Wolf state table in .data 0x35635090+: (event 0x052c00XX, next,
  fn, 0x354c0ea0).
- SIGNATURES corrected (S70 misread): variant D = (CTString 8 bytes BY VALUE, float M) ret 0xc —
  the "K" was the CTString high-dword placeholder (ctor writes 8 bytes over BOTH pushes). Variant C
  = (CTString 8B, 1.0, M, speed) ret 0x14. Const [0x354c145c] = 0.05f = **0x3D4CCCCD** (not
  0x3DCCCCCD — that's 0.1f; hex-digit transposition caught by unicorn battery).
- IMPORT THUNKS jmp [IAT] exist in .text (full table ~0x353fd2xx-0x353fdaxx + 0x3547dxxx + 0x354bxxxx):
  CTString-from-char* 0x353fd1fa, GetPlacement 0x353fd200, AddAnimation 0x353fd24e, IsAnimationPlaying
  0x353fd9bc, NewClearState 0x353fd9b6, CTString copy-ctor 0x353fd5cc, CTString dtor 0x354bd8b5.
  => caves can call ANY import position-independently (call rel32 to thunk) — no new relocs ever.
- .exp2 (RWX, RVA 0x9a9000, VSize 0x12400) is 77% non-zero (DLLClass registration data) BUT has
  genuine alignment-padding holes: VA 0x359a9aee-0x359aa000 (0x512B, ends exactly on page boundary),
  plus small ones at 0x359a9512/0x359a9843. The 0x512 hole hosts the v40 caves (CAVE_A 0x359a9b00
  129B, CAVE_D 0x359a9b90 80B). Export dir lives in .rdata (RVA 0x5ceef0), NOT in .exp2.
- PE header facts (matters for caves): ImageBase 0x35000000, DYNAMIC_BASE=ON (ASLR!) + big .reloc
  (RVA 0x913000 size 0x95d0e, covers up to RVA 0x9a8d0e — .exp2 NOT covered => NO absolute
  addresses in .exp2 code, thunks/rel32 only). PE checksum = 0 (nothing validates it). FileAlign
  0x200 / SectAlign 0x1000. Reloc blocks do NOT point into the cave hole (verified).

### 6g. TIMER-SYNC ARCHITECTURE (S74 — the "why the freeze at the end of attacks" answer)

- **Attack states end by TIMER, not by anim**: every NPC attack-state entry handler runs
  `SetTimerAfter(GetAnimLength(anim))` (CRationalEntity::SetTimerAfter(float), thiscall
  callee-clean `ret 4`, IAT 0x354be278; GetAnimLength wrapper 0x3515f8b0 returns the RETAIL
  duration) and then Jumps to the "attack in progress" state. When the timer expires
  (ETimer) the FSM leaves the attack state. The visual anim speed ([npc+0x814]) is NOT
  part of this timer → anim ×MULT finishes early → model freezes at the last frame for
  len×(1−1/MULT) (~20% wolf ×1.25, ~26% angel ×1.35). Timer-sync cave divides the
  duration by the same MULT → state ends exactly when the anim ends AND real attack
  cadence becomes ×MULT.
- **THE 4 HOOKED SITES (v44)**: angel 0x35158623 (Attack_01, event 0x045F0009, fn
  0x35158540) + 0x35158AEA (Attack_02, event 0x045F000C, fn 0x35158670 — this handler
  ALSO spawns the 10 sword-rain children before scheduling); wolf 0x3517d6a8
  (Attack_01, event 0x052C000B, fn 0x3517d5d0) + 0x3517e06d (Attack_02, event
  0x052C0008, fn 0x3517df80). Pattern at every site: `fld [ebp-X]; push ecx; mov
  ecx,esi; fstp [esp]; call [0x354be278]` (ecx=this, 1 float stack arg).
- **CAVE_TIMER recipe (42B, reloc-free, ASLR-safe)**: `cmp [ecx+0x38ac],<slot>; jne
  retail; call $+5; pop eax; mov eax,[eax+delta]` (delta → the creature's ANIM MULT
  dword — the tuning point is SHARED: anim AND timer follow the same dword) →
  `fld [esp+4]; push eax; fdiv dword [esp] (D8 34 24 — NOT D8 24 24=fsub!); fstp
  [esp+8]; pop eax; retail: jmp 0x353FD4FA` (thunk jmp [IAT], tail-jump preserves the
  thiscall contract). EAX is the only clobber (volatile; verified no caller reads it).
- **SetTimerAfter census (wolf region 0x3517c000-0x35184000 / angel family
  0x35150000-0x35164000)**: 6 sites wolf / 14 sites angel-region. NOT hooked (stay
  retail): wolf 0x3517cf81 (Struck [0x644] replay — anim forced 1.0, timer must stay
  retail), 0x3517d112, 0x3517d294 (Rise_Front), 0x3518046b; angel 0x35157371/0x35157502/
  0x35157684 (idle/rise), 0x351598e1+0x35159a72+0x35159bf4+0x3515b3d7 ('Attack_01'!)+
  0x3515c0f6 ('Attack_0%d') + 0x351600bd + 0x35161ba2 — the Attack_* looking ones
  0x3515b2e0/0x3515bfc0 belong to TABLE B = ARCHANGEL (events 0x056A000X), not the
  boss. .exp2 has ZERO SetTimerAfter calls (boss clone fns included).
- **Wolf state table** @.data 0x35635090+, record = {event @+0, next @+4, fn @+8, tag
  0x354C0EA0 @+0xc}, stride 0x10 (wolf-family events 0x052C0000-0x052C001D). Angel
  tabla A @0x356339C8 record = {fn, tag, event, next} (fn FIRST — S73 format), tabla B
  (archangel) @0x35633C18 same format. ALWAYS dump the record layout, never assume.

### 6h. THE GHOST ATTACK (S75) — why attacks play sound but no animation

- **Attack anims are requested BY NAME** through the shared D wrapper (0x35172190,
  the ONLY caller of variant C 0x3516ab20; 64 call sites across ALL NPC families —
  census S75). Variant C bails silently when `CEntity::IsAnimationPlaying(animID,-1)`
  returns non-zero (plus the two hopping-property locks [0x3920]/[0x3948] = freeze/
  stun, and animID==-1). The strike blocks (wolf giant-Main 0x3517fd80/0x3517fec0;
  boss Exp AI 0x351a96c7/0x351a9940) play 'Attack_01/02' by name + PlaySoundA +
  hit timers ([0x39ac] tick, [0x39d0]/[0x39cc] length) — **the sound and timers run
  even when the anim play is skipped** => "ghost attack" (walks, sounds, no swing).
- **The trigger**: a back-to-back strike landing while the PREVIOUS instance of the
  same anim is still in the engine's "playing" set (no chase frame in between to
  replace it with 'Run'). v44's tighter state timers + fast aggression timers (s8/s12
  /1.8 from v38) make this frequent. NOT the recovery time — s15/[0x7e0] (cycleDelay,
  set at 0x3517efba) only paces WHEN the next attack decision comes.
- **THE FIX (v45)**: CAVE_C_NDEDUP = variant C clone WITHOUT the IsAnimationPlaying
  check (locks kept, so stun/freeze still blocks anims); wolf reaches it via CAVE_D's
  internal C-call (retargeted); boss via CAVE_D_ANGEL (gate 0x9C; boss: speed =
  [0x814]×the shared 1.35f tuning dword via the EIP trick; non-boss: pop esi; pop
  ebp; tail-jmp to the retail D wrapper — restore your pushes before a tail-jmp!).
  Attack anims now ALWAYS restart fresh (NewClearState + add = the engine's own
  restart path, the same thing C does when it doesn't bail).
- **Wolf giant-Main map** (0x3517eae0-0x351812xx, one fn): event switch 0x44D000X
  (jump table 0x351811D4) → RUNFN 0x35180a00 ('Run' via RETAIL D + IsOfClass
  "Player" on target) / STRIKE1 0x3517fd80 / STRIKE2 0x3517fec0 / struck ('Struck_*'
  + sounds) / idle; [0x39a8] = action id (0/2=chase-ish, 3=strike1, 4=strike2,
  5=struck, 6=idle2); [0x7c4] = combo index; damage delivered in the chase/idle
  blocks when tick ≥ [0x39ac]+[0x39d0] (0x3518087a/0x3518094f: the "pending hit"
  deadline — [0x39d0] = RETAIL GetAnimLength, so hits land ~20% late vs the ×1.25
  visual since v41 — 6 refs, 2 readers untraced: POSSIBLE FOLLOW-UP).
- **Boss Exp-region D sites** (S75 census): 0x351a9605 Idle00, **0x351a96c7
  Attack_01**, 0x351a9807 King_Attack_01, **0x351a9940 Attack_02**, 0x351a9a05
  King_Attack_02, 0x351a9b31 Idle00, 0x351aab61/0x351b60a5 Run; retail knight
  family equivalents at 0x351dc135-0x351dd111 (King_Attack_01/02 = boss-exp-only
  anims). Boss strike stores its own length at [0x39cc] (17 refs — NOT synced,
  out of scope).

### 6i. S76 — the v45 test result + the BETA_CLOCK experiment

- **v45 in-game test (user): the ghost attack PERSISTS.** The no-dedup fix on
  the strike D-plays (wolf CAVE_D internal + boss sites 0x351A96C7/0x351A9940)
  did NOT cure it. Consequences: (a) the sound the user hears may NOT come from
  those Exp sites (needs a PlaySoundA census of 0x351a9xxx), (b) the remaining
  variant-C/A guards — the hopping-property locks [npc+0x3920]/[npc+0x3948]
  (which v45 intentionally KEPT as retail stun/freeze locks) — may be getting
  set mid-combat (e.g., an attack-in-progress or "busy" lock) and blocking ALL
  anim plays during the ghost window while Run keeps playing and the sound
  runs, or (c) something else entirely (state machine).
- **v46-beta (BETA_CLOCK)**: the user's own hypothesis — the attack-state clock
  is the chaining blocker. CAVE_TIMER_ANGEL now computes timer = len/(MULT ×
  BETA) with a NEW live-tunable dword BETA_CLOCK @ file 0x6EF450 (VA 0x359BB850,
  default 2.0f = clock dies at half the ×1.35 anim). 1.0 = v45 exactly. If the
  ghost dies when the clock dies early → the state window was the blocker; if
  not → the hopping locks / sound-origin are next.
- Tuning offsets (file): paladin MULT 0x6EF268 (1.35f, anim+timer), BETA_CLOCK
  0x6EF450 (clock only), wolf 0x6EF05C/0x6EF09D. BETA values: 1.5 = 00 00 C0 3F,
  2.0 = 00 00 00 40, 3.0 = 00 00 40 40 (little-endian float, edit+restart).

### 6j. S77 — CONFIRMED: the ETimer governs the attack state end; frame-quantization dead window

- **User's v46-beta test (BETA=2.0): "el ataque termina a mitad del ataque"**
  — the attack state ended at exactly half the anim. This CONFIRMS in-game:
  the FSM attack state exits when the SetTimerAfter ETimer fires; it does NOT
  wait for anim completion. The clock is the governor.
- **Mechanism for the retail/v44/v45 'traba' (strong hypothesis)**: with
  clock == anim exactly (both len/1.35), frame quantization (discrete anim
  frames vs continuous timer seconds) can leave the timer alive 1-3 frames
  past the anim's actual completion → dead window: the state is still
  committed with nothing to show → the boss idles/walks in place → perceived
  as "trabarse". v47 (BETA=1.10 → clock at 90.9% of the anim) removes the
  race: the state frees ~3 frames BEFORE the anim completes, so the next
  decision happens immediately.
- **Attack-speed question (user's)**: no per-stat scaling needed — the clock
  is already proportional to each swing's real length (len read per attack
  from the model) and to the MULT anim speedup; BETA is a constant margin.
  Only edge case: the slow/haste property [0x814] (a slowed boss: anim
  lengthens, clock doesn't) — if that ever matters on the server, make the
  timer cave read [this+0x814] and fold it in. With the clock non-binding,
  cadence control passes to the game's own AI logic/attack speed — which is
  the desired end state.
- **If chaining is STILL limited after v47**: the limiter is AI-side cadence
  (think-timer interval, attack cooldown, creatures.dat stats) — separate
  investigation, don't touch the anim/clock again first.

### 6k. S78 — CONFIRMED strategy extended to the wolf; per-creature BETA dwords

- **v47 user test: SUCCESSFUL ("exitoso, funciona a la perfección").** The
  clock-margin strategy (state clock dies ~9% before the anim completes) is
  THE verified fix for the chaining 'traba'. Entry #10 CONFIRMED. Full arc:
  ghost → v45 no-dedup didn't cure → user's clock hypothesis → v46-beta
  BETA=2.0 proved the ETimer governs state exit → frame-quantization dead
  window identified → v47 margin (BETA=1.10) confirmed.
- **v48 extends it to the BerserkerWolf**: CAVE_TIMER_WOLF rewritten with the
  same 63B recipe (gate 0x6A; timer = len/(1.25×BETA_WOLF); EIP reads → the
  wolf's shared animA+timer MULT @0x359BB45C/file 0x6EF05C + the NEW
  BETA_WOLF dword @0x359BBA50/file 0x6EF650, default 1.10f).
- **Tuning map now (file offsets, float LE, edit+restart):**
  paladin: MULT anim+timer 0x6EF268 (1.35f) + BETA_CLOCK 0x6EF450 (1.10f);
  wolf: MULT animA+timer 0x6EF05C (1.25f) + MULT animD 0x6EF09D (strike
  anims, 1.25f) + BETA_WOLF 0x6EF650 (1.10f). Per-creature BETA dwords keep
  the margins independently tunable. BETA=1.0 on either = pre-margin
  behavior exactly.

---

## 9. S79 — RAIBER (client version.dll) QUICK MAP
> Full sheet: memory/DICCIONARIO-RAIBER.txt. Unpacked dump:
> rakion/uploads-s79/version_unpacked.bin (linear image, offset==RVA, base 0x10000000).

| Item | Address / fact |
|---|---|
| OEP (original DllMain) | RVA 0xaf17 — cmp [ebp+0xc],1 -> call 0xaf8c |
| Init thread proc | 0x9120 (spawned via CreateThread @ 0xa70c) |
| KeyHook Alt+Tab unlock | KeyHook.dll+0x1090 := 0xEB (sig check [0x10030b34]) |
| Module-name table | RVA 0x30904: L"Engine.dll", L"EngineGUI.dll", L"GameMP.dll" |
| Raiber API table | 0x10028000..0x10028200 (runtime-resolved) |
| Export forwarders | RVA 0xa460..0xa560 -> ptr table 0x100363f0 |
| Config INIs | RaiberGraficos.ini / RaiberPantalla.ini / RiXLanguage.ini / RiXData.on / Filtros\*.hlsl |
| P925 UI expansion | char-select 23 equipment rows, K925 kills/rank panel |
| Second client | env RAIBER_SEGUNDO_CLIENTE (writes `xor eax,eax; ret` neuter) |

UPX unpack recipe (works on any UPX PE32 DLL): scripts/upx_unpack3.py —
DllMain stack reason=1 + int3 API sentinels + UC_HOOK_BLOCK OEP stop.

## 10. S79 — GM SYSTEM QUICK MAP (server RiX v925)
> Full sheet: memory/DICCIONARIO-GM-COMANDOS.txt.

| Item | Fact |
|---|---|
| Authority | user.Authority 0/1/2/3; IsGm > 0; [GM]Name tag in rooms |
| Chat commands | /observer /observador /spectator, /avanzar (class advance), /aviso (>=2), /servidor (>=3), /roominfo <id>, /addbot [n][facil] |
| Protocol ops | 0x41F060 ServerOpenClose, 0x429030 SetVars, 0x41F5C0 QueryEntry (Status==5 required), 0x429140 GetVars, 0x41F480 SetClientMd5, 0x4283A0 GmOperation (IP gate, subStatus 0x34) |
| Class advance | /avanzar -> CharClass<5 && Advance==0 -> DB -> 0xCF ClassAdvanced frame |
| GmVars | uint[512] scratchpad, no consumers (legacy debug channel) |
| Observer | toggle BEFORE joining; next room; no Ladder |
| In-room authority | CLIENT (P2P replicated): movement 0x030A, combat 0x0311/0x030F, death 0x4F |

## 11. S79 — GM DLL DESIGN PENDING DATA (next session)
- rakion.exe + rakion.bin (client) import tables -> pick the 2nd proxy slot
  (version.dll taken by Raiber). Candidates: winmm/dinput8/dsound/ddraw/dbghelp.
- OR Raiber's source (RiXGames LLC property) -> add chain-load of RiXGM.dll.
- Client Bin's entitiesmp.dll (to confirm == server v48 lineage before
  applying the runtime cave recipes from the GM DLL).
- Client net layer RE (chat-send + CNet send functions in engine.dll) for
  the lobby-frame injection layer.

## 12. S80 — CLIENT (rix.exe + Bin.rar) QUICK MAP
- rix.exe = rakion.bin lineage, CUSTOM v925 build (PDB Src_patch\Scavenger\
  Release_RIS, vs2010). NOT v258: openrakion RVAs do NOT transfer (verified
  at 0x4124A0/0x411760). Their docs = semantics only.
- Client Bin DLLs byte-identical to repo root (entitiesmp = v48 AAAE85AA!)
  => all s65-s78 entitiesmp offsets valid client-side. CAPA-A recipes reuse.
- PROXY SLOT: Buddy2.dll (import #15, 1 export CreateBuddy2, 1-arg call
  @0x4907B9, Raiber untouched). version/keyhook/engine/gamemp/uitoolkit/
  entitiesmp all occupied or banned. Install: Buddy2.dll->Buddy2_orig.dll.
- rix.exe IAT: CreateBuddy2 0x5FE010, RecvData 0x5FE060, SendChatDataInGame
  0x5FE094, CreateEventCreature 0x5FE4E8, SendToOtherClientReliable
  0x5FE4EC, IsObserver@FieldInfo 0x5FE5A0, _pNetwork data-slot 0x5FE57C.
- CNet = *(_pNetwork)+0x119C (embedded in CNetworkLibrary, verified @
  0x59739C). engine.dll NAME exports: SendChatDataInGame, SendChat,
  CTString ctor/dtor, CreateEventCreature@CSessionState, g_Field_Info,
  _pNetwork, _pRakionBrokerNet, GetLocalPlayer, IsObserver.
- FINGERPRINT: client CMD5CheckSum hashes XFS files (MD5.ini list) only;
  server (Fingerprint925Policy) just string-matches huellas-v925.txt.
  => Bin\ DLL adds/replaces do NOT change the fingerprint. Zero approvals.
- Anti-cheat residue: 'ReportUseInvalidCreature' (RVA 0x20070A) = client
  creature-slot validation (FASE 4 must NOP the report or use server
  entitlements). GameGuard dead. Self-integrity strings exist, inert.
- Lobby UI/room locks live INSIDE rix.exe (CRakionChatBox/CRakionWorldNet
  RTTI, UI\Lobby textures) — FASE 3 RE target.
- FASE 1 delivered as source: work/s80/RiXGM/ (rixgm.cpp 455L + def/ini/
  build/install docs). Sandbox has no Windows compiler — user builds with
  build-msvc.bat (has VS per Raiber's own vs2010 PDB).
- Full detail: memory/DICCIONARIO-CLIENTE-RIX.txt (new).

## 13. S81 — VS 2026 PROJECT + V925 PROTOCOL DICT
- USER HAS Visual Studio 2026 (v145 toolset = MSVC 14.50+, sln header
  "# Visual Studio Version 18"). Delivered RiXGM as an IDE project:
  work/s80/RiXGM/RiXGM.sln + src/RiXGM.vcxproj (Win32 ONLY, v145, /MT,
  /W4, TargetName=Buddy2, ModuleDefinitionFile=src\RiXGM.def thunk mode,
  output build\Release\Buddy2.dll, .gitignore for build/).
  rixgm.cpp unchanged from S80 (verified: naked thunk + snprintf guard +
  thiscall macro all v145-compatible).
- NEW memory/DICCIONARIO-PROTOCOLO-V925.txt — full wire protocol from
  work/s17/decomp + openrakion PacketCrypto:
  * Lobby AES-128 ECB-per-block [IV 4B LE][12B plain], V925 session key
    9F 2A A5 12 6B BE AE 02 FC C1 E8 7E 76 24 D5 7D, IV 0xC47F (openrakion
    v258 key E1 3A 7E F5 ... same IV).
  * Client frame [u16 len][u8 H3][cipher|plain], plain=[u16 op][u16 seq]
    [data]; server frame [u16 len][cipher], plain=[u16 code][huffman body].
  * Seq rule +3 saturate-0-at-65000; op 12 sets, op 15 neutral, op 127
    seq0/8-zeros resets. Injection => rewrite the game's next frames' seq.
  * GM ops 3/5/8/9/10/11/100 (+Authority gates, [GM]Enabled/AllowedIps);
    chat op 71 CString + /command list; whisper op 22.
  * UDP: static key 80 7B 0C DD C3 87 D2 57 1D 1F 1A D0 52 90 2E 99 IV
    108489; wire = AES + [u16 LE len][u16 BE crc16_8005(seed62)]; msg
    [u16 type][u32 seq][u8 seat][body]; NPC create types 33543/44/45,
    MapNpcCreateRequest 33552 (10B); handshake 513/514 (23B, sessionKey@9);
    UdpPort1/2 default 40708/40709.
  * Server->client bodies Huffman (WorldCompression925) — code[0:2] plain.
- Server chat commands verified in decomp: /observer /observador
  /spectator, /avanzar, /aviso, /servidor, /roominfo <id>, /addbot.
- S82 build.bat (work/s80/RiXGM/build.bat) — ONE-CLICK build: vswhere
  (component VC.Tools.x86.x64; fallback any product; fallback hardcoded
  folders 18/2026/17/2022/16/2019 x 5 editions x both ProgramFiles) ->
  vcvarsall x86 -> msbuild RiXGM.sln /t:Rebuild /p:Configuration=%CFG%
  /p:Platform=Win32 [optional /p:PlatformToolset=v143|v142] /m /v:m
  /flp:LogFile=build\msbuild-<cfg>.log;Verbosity=normal -> verifies
  build\<cfg>\Buddy2.dll + certutil MD5 + install hints; pause only when
  double-clicked (cmdcmdline "/c" probe). Args: none=Release | debug |
  clean | mingw (delegates to build-mingw.bat). build-msvc.bat = redirector
  to build.bat since S82. RULE: msbuild must run on the SLN, never the
  vcxproj alone ($(SolutionDir) drives OutDir). Toolset retry gate =
  findstr /c:"toolset" /c:"MSB8036" /c:"MSB8022" on the log. All 3 bats:
  ASCII-only + CRLF + labels resolved (scripts/s82_verify.py, 28/28).
  rixgm.cpp untouched since S80 (md5 9836acc5437d6fc213f1354f73143633).
  Sandbox recycle note: staging dirs die with the sandbox; latest memory
  is inside the newest delivered zip (S81 zip memory/ > S80 zip memory/);
  overlay zips in delivery order when rebuilding staging.
- S83 C3865 fix (work/s80/RiXGM/src/rixgm.cpp, md5 16e69533f8575c5ea8c93e324bba6500):
  Hook_SendChatDataInGame now uses the __fastcall trampoline (new macro
  RIX_HOOKCC + dummy void* edx param) — MSVC forbids __thiscall on free
  functions (C3865, user's VS 2026 v145) but ALLOWS it on function
  pointers since VS2015 (typedef line unchanged, legal). HOUSE PATTERN
  for all future RiXGM hooks. _CRT_SECURE_NO_WARNINGS added before
  includes. Nothing else changed (+29/-3); .sln/.vcxproj/.def/.ini/
  build.bat untouched. Verify with scripts/s83_verify.py (25/25) +
  g++ -fsyntax-only -I scripts/winstub (new capability: real-compiler
  parse in sandbox; sed __try/__except -> if/else first). MinGW path
  CANNOT compile the file (GCC has no MS SEH in SendInGameChat) —
  dormant debt; user builds with MSVC v145 via build.bat.
- S83b: user's RiXGM BUILD VERIFIED (their upload Buddy2.dll = compiled
  FASE 1: 130560 B, md5 7fe149cd17a3a4f7b03294d22cd5b251, link 2026-12-06
  21:41 UTC, CreateBuddy2 by name, imports kernel32+user32 only, all
  FASE-1 strings). Original game DLL = their upload buddy2.dll (189440 B,
  2012-11-07, WS2_32, no RiXGM markers). C3865 fix CONFIRMED WORKING;
  FASE 1 acceptance step "compile" DONE. FASE 1 has NO GM commands yet
  (chat hook + F7 announce + CNet capture only); GM commands = FASE 2
  "/rix" parser / FASE 3 / FASE 4. Server "/" commands (/observer etc.)
  work WITHOUT dll if DB user.Authority + [GM] Enabled=1. Identify any
  uploaded binary with scripts/s83b_identify.py (pefile: link time +
  imports + baked strings).

## 15. S84 — FASE-1 CRASH ROOT CAUSE + INTEGRITY EXIT-GUARD
- SYMPTOM: user installed compiled Buddy2.dll + Buddy2_orig.dll -> "se
  cierra de una" (instant close, NO dialog). FASE-1 load mechanics were
  never guilty: loader parity PERFECT (rix.exe imports CreateBuddy2 BY
  NAME from Buddy2.dll, IAT 0x5FE010; original exports CreateBuddy2
  ordinal 1 by name; our DLL exports the same; call site 0x4907B9 is
  CDECL 1-arg with caller cleanup add esp,4 @0x4907D2 -> NullStub safe;
  NO other module imports Buddy2.dll; Raiber has 0 buddy strings).
- ROOT CAUSE (fully disassembled, see DICCIONARIO-CLIENTE-RIX.txt §12):
  rix.exe self-integrity system (CMD5CheckSum) — giant checker 0x43EA10
  MD5s the Bin\ DLLs + XFS; callers 0x426A4D/0x4273E3/0x42A0EC/0x42A6FF/
  0x589866/0x59E8C3 compare result and call MSVCR100!exit(1) SILENTLY on
  mismatch (kill at 0x426A8B-91, second at 0x426AA6 via 0x43F2B0).
  Baked table lists Bin\Buddy2.dll expected MD5 A03A9A44... -> replacing
  the file trips it. 'IAT Check' strings = save.dat/rakion.bin existence
  checks (MessageBox+exit), NOT anti-hook. No anti-IAT-hook check exists
  (Raiber redirects a rix.exe call into .raib and survives).
- FIX (S84, rixgm.cpp): integrity exit-guard in DllMain (BEFORE exe
  entry): IAT slots 0x5FEE98 exit / 0x5FED04 _exit -> Guard_exit/_uexit
  (cdecl void(int)); code!=0 -> LogLine caller VA (RIX_RETADDR) + RETURN
  (caller's success path continues); code==0 -> forward to real CRT
  (normal shutdown honored). Build-verified install (slot ==
  GetProcAddress(crt, "exit")), ini kill-switch [integrity]
  exit_guard=1. g++ winstub extended (GetModuleHandleExA+flags).
  Verify: scripts/s84_verify.py = 23/23 (S84 guard + S80-S83 regression
  + g++ -fsyntax-only). Forensic scripts s84_client_scan/b/c/d/e/f/g.py
  (pefile+capstone) = the reusable rix.exe RE toolkit.
- SERVER SIDE NOTE: if the swap changes the client huella, the World
  fingerprint policy (config/huellas-v925.txt, 76 lines, reread per
  login) may reject: approve with .\servidor.ps1 approve-fingerprint
  <MD5> (helper documented in the file header).
- USER EXPECTATION CORRECTED: GM "/" commands live SERVER-side (DB
  user.Authority + [GM] Enabled + GmOperationAllowedIps); the client DLL
  (FASE 2 /rix parser) is a launcher/QoL layer on top, not a power
  source. FASE 1 = passive only (no commands by design).

## 16. S85 — SECOND CHECK (0x43F2B0) FULL DECODE + THE TRANSFORM
- TABLE (file 0x201274..0x201720, VA 0x601274+): 9 name-only entries
  (no hashes, feed the huella) + 18 {hash, path} entries. Entry layout:
  32 obfuscated hex chars, 4 pad zeros, path string. Buddy2 slot:
  baked chars @VA 0x60136C ("A03A9A44CC8623C57F9567435A0A4D5C"),
  path "Bin\Buddy2.dll" @VA 0x601390.
- TRANSFORM (0x43E4B0, "expected build"): swapTuples — for i in
  2,5,8,...,29 (i<32, step 3): swap s[i] <-> s[i-2]. INVOLUTION.
  expected = swapTuples(baked). computed = plain MD5 of the file
  (UPPERCASE hex, 32 chars). VERIFIED: swapTuples(A03A9A44...) ==
  30AA9AC4468CC32F756593470A5D4A5C == MD5(original buddy2.dll).
- VERDICT 0x43DF00 (thiscall, ret 4): walk 0x38-byte pairs
  {path(28B string), expected(28B string)}; per pair call 0x43DCD0
  (this, &path): CreateFileA(GENERIC_READ, share, OPEN_EXISTING) ->
  GetFileSize -> malloc(0x5C3358) -> ReadFile -> MD5 -> hex string.
  Missing file -> computed = this->str38 (set empty) -> FAILS too.
  Compare 0x440BE0 = strncmp(computed, expected, min(len)) + len eq.
  MISMATCH -> 0x43E492 xor al,al -> FALSE. All pass -> 0x43E43A
  mov al,1 (+ resets obj+0x54 = the MD5.ini flag, one-shot).
- CALL SITES (kill #2 = `test al,al; jne ok; push 1; call [exit]`):
  0x426A9D(+kill 0x426AA8, ret 0x426AAE), 0x42753C, 0x42A24C,
  0x42A857 — all in the broker-login connect layer = fires when
  entering the server selection. Kill #1 (strcmp result vs global
  0x672720 via 0x433850) = the huella compare — passed even with our
  DLL (Bin\ DLL swap does not change the huella).
- FUNCTION SPANS (corrected — S84 §12 was wrong): 0x43EA10 = huella
  builder (9 name-only + XFS), ~0x43EA10..0x43F2AF. 0x43F2B0 = the
  file-hash check, 0x43F2B0..0x440B2C, PLAIN ret, no args, ecx=checker.
  0x441D20 = pair push (stride 0x38, +0x38 to end). The "cmp [x],0x10"
  groups in the body are CTString dtors (SSO threshold 16), NOT checks.
- S85 PATCH: at DllMain, rixgm.cpp rewrites the 32 chars at 0x60136C
  with swapTuples(MD5(own file, "%02X")) — content-verified first
  (retail baked + path string), VirtualProtect + FlushInstructionCache,
  ini [integrity] patch_buddy2_hash. Embedded RFC-1321 MD5 verified
  against hashlib (s85_verify.py 44/44).

## 17. S86 — FASE 2 /rix CONSOLE + SERVER CHAT-COMMAND MAP (from decomp)
- CLIENT SIDE (rixgm.cpp 1.2-fase2): /rix console in the in-match chat
  hook (SendChatDataInGame IAT 0x5FE094). Prefix from ini [commands]
  prefix (default "/rix", case-insensitive, whole-token). Commands:
  help|ayuda ver|version status|estado echo announce|anuncio f7 <texto>
  repeat <1-5> <texto> log on|off reload|recargar macros m1-m5. Consumed
  = never sent to server. Feedback = "[RiXGM] ..." lines through
  SendInGameChat (F7 path, server echo). Pure parser block marked
  RIX_CMD_PURE_BEGIN/END; unit-tested verbatim (s86_verify.py 40/40).
  Macros: [macros] m1..m5 (<=95B, raw bytes, accents OK if ini saved as
  ANSI). All literals ASCII.
- SERVER SIDE COMMAND MAP (v925 decomp, authoritative):
  * Op_FieldChat (op 71, IN-MATCH — the path our hook feeds):
    /observador /observer /spectator (toggle GM observer, needs IsGm);
    /aviso <texto> (Authority>=2); /servidor <texto> (Authority>=3);
    /addbot <facil|easy|normal|dificil|hard|...> [count]; ANY other
    "/"-leading text silently dropped (IsSlashCommand). Guards:
    len>=129B -> Disconnect(128); user.Status not in {2,3} ->
    Disconnect(127).
  * Op_ChannelChat (op 34, LOBBY/CHANNEL): /roominfo /avanzar /aviso
    /servidor /addbot + same swallow.
  * GM gates: IsGm => Authority>0 (DB user row); GmAuthorization:
    1=read/query, 2=notice+vars-write, 3=server-notice+lock; ini
    [GM] Enabled + AllowedIps (WorldConfig 296-300, live-reloadable,
    WorldServer.cs 3944).
- ARCHITECTURE (user expectation settled): the DLL = client QoL console
  (macros/announce/status). GM powers = server files + DB Authority +
  [GM] ini — already available TODAY without any DLL. FASE 3 = lobby
  SendChat hook (commands in channel too + gmkeys F8/F9). FASE 4 =
  CreateEventCreature spawn.

## 18. S87 — CHAT DISPLAY vs TRANSMIT (the FASE 2 invisible-replies fix)
- ROOT CAUSE (engine.dll RVA map, all verified by full disassembly):
  * SendChatDataInGame@CNet (RVA 0x117A30) = TRANSMIT-ONLY. Packet
    [slot][flag][len][text]; server relay via comm virtual (type 0x30E=782,
    gate global 0x3630FEC0+0x28, relay-only if slots[me].0x179!=0) and/or
    P2P UDP SendData_Unreliable to every OTHER slot state 3 (SKIPS OWN
    SLOT). Never displays anything on the sender. Real chat lines use
    flag=1 (both player text and the golem event notice observed).
  * Display = CSessionState::PrintChatMessage (RVA 0x122B50): __thiscall
    (DWORD mask, CTString& sender, CTString& text) ret 0xC, 'this' UNUSED
    (safe to call with any pointer), mask==0 = plain line (mask!=0 appends
    player names of bits set, array global 0x363316A8+0x18 stride 0x100).
    Writes shell symbols cmd_strChatSender (0x36331844) / cmd_strChat-
    Message (0x36331848), executes persistent cmd_cmdOnChat (0x3633184C,
    "" = none registered) via _pShell->Execute, then CPrintF("%s:
    ^o^cFFFFFF%s^r\n", sender, text) + counter 0x3633173C++.
  * rixgm.cpp 1.3-fase2b: RixReply/RixPrintLocal = LOCAL display (nothing
    sent); SendInGameChat = transmit with the mirrored real flag
    (g_dwChatFlag, default/observed 1); announce/macros/repeat/F7
    transmit + local echo; /rix test walks all three paths; ini
    [commands] local_print / echo_local.
  * Engine chat exports to remember: PrintChatMessage@CSessionState,
    CPrintF, CTString ctor/dtor (all name-resolved at runtime; ctor/dtor
    STORED since S87 - were NULL before).

## 21. S89 — FASE 3 DONE: /rix in lobby+room + gmkeys (v1.5-fase3)
- STATUS: FASE 2 ACCEPTED by the user (the T2 InfoMessage popup was the
  display proof; the 1.4 log shows the console ALIVE in-game and PCM
  lines landing in it — the S88 VERIFY "NOT in console" was a probe
  false-negative). FASE 3 delivered: full rix.exe lobby stack RE'd
  (see DICCIONARIO-CLIENTE-RIX §14), detours + context display + gmkeys.
- QUICK FACTS (details in DICCIONARIO-CLIENTE-RIX §14):
  * World-net obj ptr 0x685320 == handler 0x68B698, vtable 0x600804.
  * AES v925 key built at 0x45F5A1 (IV 0xC47F push 0x45F5DB) — the
    client binary CONFIRMS the server protocol dictionary.
  * Universal sender 0x45F710 (seq +3 saturate, H3 = logFlag byte);
    ours: 0x460DF0 op34 channel / 0x462090 op71 room, both
    thiscall(this,char*) ret 4, prologue 55 8B EC B8 04 20 00 00.
  * Display vt slots (state-gated): 128 channel line / 164 room line /
    192 notice; RX queue +0xACDC under CS +0x22CF8; pump 0x470EA0;
    dispatch 0x46F850 + jump table 0x470930.
  * Channel chat wire carries "CharName: text"; GM commands parse bare
    AND prefixed (only /roominfo needs the prefix in channel).
- DLL v1.5-fase3: 8-byte prologue detours (sig-gated, restored on
  detach), RixTryCommandRelay (raw + after-colon), context display
  (vt direct on game thread / fake RX node from hotkey thread),
  injection by CALLING the original senders (seq-safe), [gmkeys]
  key1..6+cmd+where, /rix announce|macros|repeat|F7 context-routed.
  Verify: scripts/s89_verify.py 128/128 (binary truth + detour math
  emulated with capstone + S86 regression + S84-S88 markers).
- NEXT: FASE 4 (CreateEventCreature spawn + ReportUseInvalidCreature
  xref @RVA 0x20070A) or FASE 3b (RX logger; recv IAT 0x5FF2D4 hook +
  client-side AES decrypt now that the key is confirmed in-binary).

## 14. S100 — THE BULL-BASE REPAIR v52 (from the v1085 INTERNATIONAL reference)
> Full sheet: DICCIONARIO-ENTITIESMP-1085.txt (in the delivery zip). Extractor:
> scripts/inno_extract.py + s100* scripts. This is the COMPLETE repair of the
> Alistar/Blackstar/Bull family — replaces the v51 count=0 workaround.

| Item | Fact |
|---|---|
| v1085 source | RIS_Ver190715_ver1085.zip (MEGA) — Inno 5.4.2, LZMA2, extracted Bin/ fully SHA1-verified |
| Root cause (final) | 925 NpcBullBase @0x35635AC0: comps NULL + count 2; the .es declared 2 comps the compiler never emitted |
| 1085 reference | NpcBullBase has exactly ONE comp: {3 ECT_CLASS, 0x4A301, "EFNMClasses\pwParticleEmitter.ecl"} |
| What 0x4A301 is | ENTITY CLASS ID of pwParticleEmitter (registered by its .ecl when loaded); bull code CreateEntity(0x4A301) @0x3518A6D1 (fn 0x3518A5C0) spawns the aura, stores at [npc+0x39B0] |
| v52 patch | record {3,0x4A301,0,0x354DF3BC,0,0} @.exp2 tail RVA 0x9BBE70 (file 0x6EFA70) + BullBase+0x18=0x359BBE70 (reloc PRE-EXISTS @0x635AD8!) + count 2->1 + NEW reloc block {0x9BB000,0xC,0x3E7C} appended @file 0x6DA670 |
| v52 MD5 | c079a1fd515b82aa5c9cb94e5adca897 (base: retail v48 aaae85aa lineage) |
| Verification | unicorn 12/12 (2 ASLR bases): walker finds the record through BullBase AND the full Alistar chain; REAL Alistar builder emulated + static record coexists; unknown id -> clean NULL; retail crash reproduced (T5); Obtain reads "Classes\pwParticleEmitter.ecl" -> class stock (T6) |
| MEGA scheme | API [{"a":"g","g":1,"ssl":2,"p":HANDLE}]; byte ranges = URL PATH SUFFIX g/start-end (HTTP Range ignored!); key: real = k[0:16]^k[16:32], AES-128-CTR, IV = k[16:24]||8 zeros. megajs-compatible |
| Inno 5.4.2 | 'idska32\x1a' = OFFICIAL 5.4.x DiskSliceID (not a Softnyx mod); setup.0 = SetupID(64B)+2 block streams ([CRC][stored][comp] + 4096-chunks w/ CRC; LZMA1=5B props header); slices = id + u32 size + chunks ('zlb\x1a' per file chunk, LZMA2 = 1 prop byte); PE/DLLs use the call-instruction filter 5309 (flip high byte) — all ported in inno_extract.py |
| 1085 exports | 7053 mangled C++ names in EntitiesMP-1085 — GOLDEN SYMBOL DICT (but export names SHIFTED vs internal class names — resolve the record's name field!) |

## 15. S100 — LESSONS APPLIED (see LEARNING.md S100 for the full list)
- The 925's "missing" BullBase components were NEVER in the 925 file: the fix is
  to DECLARE the 1085-proven component statically (record + reloc), not to hunt
  for lost bytes.
- BullBase+0x18's reloc entry EXISTS in retail (relocs were emitted for the NULL
  field too) — writing a VA there is ASLR-safe with ZERO reloc work; only the
  record's filename ptr needed the appended block.
- unicorn hook hygiene: each walk() on the same mu must use a FRESH mu or the
  previous walk's hooks (with their own state closures + emu_stop) fire first
  and eat the event.

## 16. S104 — MONITORRIX v5: AUTO-MD5 DICTIONARY (identity data out of code)
> Kit folder: `MonitorRix-v2/` (client-crash watchdog, ships to user's desktop).
> Problem killed: the hardcoded v21-era MD5 table flagged valid builds
> (v48, v54) as "unknown" every time a new entitiesmp shipped.

| Item | Where / What |
|---|---|
| Dictionary (curated) | `MonitorRix-v2/md5-diccionario.txt` — 60+ entries, format `MD5 \| file \| version \| note`, `#` comments; option 8 appends here |
| Learned (auto) | `MonitorRix-v2/md5-aprendidos.txt` — persistent harvest from manifests found in scanned folders (created at runtime) |
| Unknown queue | `MonitorRix-v2/md5-desconocidos.txt` — every unidentified MD5 auto-noted with ts+dll+ruta (send it back and I curate) |
| Last scan memory | `MonitorRix-v2/md5-ultima-ruta.txt` |
| Script functions (v5) | Read-Md5EntriesFromFile (4 manifest line formats), Get-Md5Dictionary (4-source merge, priority kit-manifests < aprendidos < diccionario < built-in fallback), Resolve-Md5 (dash/case/garbage tolerant), Register-UnknownMd5, Update-Md5Dictionary (menu opt 8, `-carpeta`/`-silencioso` params) |
| Version resolution points | watchdog startup ("=> version" lines), Save-ModuleSnapshot ("-> esa entitiesmp.dll es la ..."), post-mortem informe ("[version]" brackets) |
| ACTUAL entities MP5 | 27523EC4810F743F141C77C640EEDD2A = ACTUAL (post-v54) — USER-CONFIRMED 2026-12-09 (ahead of repo's last known build v54 5B557860); lives in dictionary + built-in fallback + LEEME + TABLA |
| Full lineage | `TABLA-MD5-versiones.txt` (repo master, S104-synced) == dictionary (kit copy); entitiesmp v1-era..v54, 1085 retail, motor/Game DLLs, creatures/items/creaturelist |
| Menu option 8 | scan any Bin: hash DLLs/dats -> resolve -> harvest manifests there -> register unknowns (interactive or silent) |
| Tests | `scripts/s104_syntax_check.ps1` + `scripts/s104_functional_test.ps1` (37/37, AST-extracts shipped functions; run with /home/z/tools/pwsh) |
| Kit history | v1 S26 -> v2 S40 (90s dll wait) -> v3 S41 (Toolhelp32 WoW64) -> v3.1 -> v4 S41b (full struct + disk MD5) -> v5 S104 (auto-MD5) |

- MEMORY LINEAGE WARNING: root CACHE/LEARNING/WORKLOG and memory/* copies
  are parallel lineages updated by different session threads. S101-S103
  updated only the copies that shipped in the v53/v55 zips (never
  committed). S104 appends to BOTH sets — keep doing that.
# CACHE — S108 section (append to master CACHE.md)

## S108 — RixErrorPop v2 delivery (2026-12-10)

Files produced (see MANIFEST-MD5-S108.txt for authoritative hashes):

| file                | role                                   | exported names |
|---------------------|----------------------------------------|----------------|
| RixErrorPop.dll     | core catcher (VEH, filters, trampolines, silent-exit hooks, dump, status/F12) | RixSetVector, RixErrorPop_Uninstall, SelfTest, SelfTestCrash |
| winmm.dll           | load-vector proxy                      | 185            |
| ws2_32.dll          | load-vector proxy                      | 133            |
| wsock32.dll         | load-vector proxy                      | 66             |
| imm32.dll           | load-vector proxy                      | 92             |
| RixErrorPop.ini     | Spanish-commented config               | -              |
| test_time.exe       | forward check (winmm+ws2_32)           | -              |
| test_crash.exe      | deliberate AV test                     | -              |
| test_exit.exe       | ExitProcess(123) hook test             | -              |

Security scan (Golden Rule 5, this session):
- All binaries compiled from the C/asm sources shipped in fuente/ with
  `zig cc -target x86-windows-gnu` (clang + lld + mingw-w64 runtime).
- No network calls, no injection into third-party processes, no registry
  writes, no file writes outside the game folder (RixErrorPop.log /
  RakionCrash.dmp only).
- In-memory hooking is confined to the game process itself; everything is
  undone at process exit (no on-disk modification of any game file).
- Import lists of every shipped binary verified: only kernel32 / user32 /
  UCRT api-ms-win-crt-* — zero game-DLL or exotic dependencies.
- v1 field result recorded: single-vector load failed silently for the
  user ("no salio nada, simplemente se cerro"); v2 adds 3 more vectors +
  startup popup + F12 so the failure mode is observable.
# CACHE — S108 section (append to master CACHE.md)

## S108 — RixErrorPop v2 delivery (2026-12-10)

Files produced (see MANIFEST-MD5-S108.txt for authoritative hashes):

| file                | role                                   | exported names |
|---------------------|----------------------------------------|----------------|
| RixErrorPop.dll     | core catcher (VEH, filters, trampolines, silent-exit hooks, dump, status/F12) | RixSetVector, RixErrorPop_Uninstall, SelfTest, SelfTestCrash |
| winmm.dll           | load-vector proxy                      | 185            |
| ws2_32.dll          | load-vector proxy                      | 133            |
| wsock32.dll         | load-vector proxy                      | 66             |
| imm32.dll           | load-vector proxy                      | 92             |
| RixErrorPop.ini     | Spanish-commented config               | -              |
| test_time.exe       | forward check (winmm+ws2_32)           | -              |
| test_crash.exe      | deliberate AV test                     | -              |
| test_exit.exe       | ExitProcess(123) hook test             | -              |

Security scan (Golden Rule 5, this session):
- All binaries compiled from the C/asm sources shipped in fuente/ with
  `zig cc -target x86-windows-gnu` (clang + lld + mingw-w64 runtime).
- No network calls, no injection into third-party processes, no registry
  writes, no file writes outside the game folder (RixErrorPop.log /
  RakionCrash.dmp only).
- In-memory hooking is confined to the game process itself; everything is
  undone at process exit (no on-disk modification of any game file).
- Import lists of every shipped binary verified: only kernel32 / user32 /
  UCRT api-ms-win-crt-* — zero game-DLL or exotic dependencies.
- v1 field result recorded: single-vector load failed silently for the
  user ("no salio nada, simplemente se cerro"); v2 adds 3 more vectors +
  startup popup + F12 so the failure mode is observable.
# CACHE — S109 delta (append to master CACHE.md)

## Build/toolchain (sandbox, 2026-12-10)
- Toolchain: `pip install ziglang pefile` (BOTH wiped by sandbox recycling;
  reinstall at session start). Build: `bash scripts/s109/build.sh`
  (zig cc -target x86-windows-gnu; lld: no --def-file, no --kill-at).
- Verification: `python3 scripts/s109/verify_static.py` (63/63 PASS)
  + `python3 scripts/s109/verify_runtime_sim.py` (ALL PASS).
- Sizes: RixErrorPop.dll 303104 B (v3), proxies ~275-283 KB each,
  test exes ~273 KB. All PE32 i386.

## Field log of record (do not re-analyze; facts extracted)
- Path: /home/z/my-project/upload/RixErrorPop.log (user upload, 2026-12-09)
- Build: S107 v1.0, vector=winmm (185 forwards OK), engine hooks OK
  (FatalError Engine.dll+0x31810 / Warning +0x31920 / Info +0x319D0).
- SUEF capture: Engine.dll+0x4877B installed its own filter; blocked.
- 55 modules; of note: aswhook.dll (Avast), apphelp/AcLayers (shims),
  BugTrap.dll, libtcmalloc_minimal.dll, KeyHook.dll, WININET, Buddy2.
- 436 first-chance lines: 216 AV (206 = 64K-aligned demand paging),
  3 C++ throws (handled), 1 heap corruption 0xC0000374 at
  ntdll.dll+0xE6D13 tid=7760 at 23:46:23.016 = LAST line (fast-fail proof).
- Session timeline: load 23:32:06, level/world streaming 23:32:12-13,
  gameplay burst 23:45:20-23:46:23 (~1 min), death at 23:46:23.
- Hot sites (counts): Engine+0x4CA13 x45, MSVCR100+0x1F77 x38,
  MSVCR100+0x10B7D x14, Engine+0x168143/0x168151 x8 each,
  EntitiesMP+0x3B501A x5, Engine+0x4CAC7 x6, Engine+0x4C903 x5.
  All = engine pager (handled). Killer = whoever corrupted the NT heap;
  next diagnostic step = the S109 RakionCrash.dmp + stack scan lines (s#NN).

## S109 architecture deltas (vs S108)
- crash.c: FatalFirstChance (0xC0000374/0xC0000409 -> full report + popup
  at FIRST chance) + FatalPopupThread (standby, created at install,
  woken via SetEvent) + WalkStackScan (raw stack scan, FPO-safe,
  32 entries, skips self) + AV 64K-boundary annotation.
- dump.c: Dump_Preload at startup; Dump_WriteTid(tid of crasher).
- exit_hook.c: static g_exitText; waits on g_fcDoneEvent while g_busy;
  popup gated by g_busy.
- util.c: g_modsTick freshness gate (no Toolhelp snapshot at crash time).
- main.c: Dump_Preload() before Crash_Install(); config line shows
  heapfatal=%d wait=%ds.
- selftest.c: SelfTestHeap export (rundll32 heap-corruption test);
  test_crash.exe heap mode; all test exes import WINMM so the proxies
  chain-load the core in tests too.
- ini: [popup] popup_heap_fatal=1, popup_wait_secs=120.

## Client binary facts (re-verified this session, unchanged from S108)
- V925 Engine.dll MD5 ae5791bceb213c43cbde13d3d3dd5261: FatalError RVA
  0x31810 prologue 55 8B EC 6A FF, +5 = 68 (push imm32 SEH) - trampoline-safe.
- Proxy export counts: winmm 185, ws2_32 133, wsock32 66, imm32 92.
- Proxy completeness vs real imports: 152 by-name imports checked across
  V925 + retail 1085 clients, 0 missing (verify_runtime_sim section 1).
- Engine error export names:
    ?FatalError@@YAXPBDZZ / ?WarningMessage@@YAXPBDZZ / ?InfoMessage@@YAXPBDZZ

## Open items (S110+)
- Read the S109 RakionCrash.dmp + the s#NN stack-scan lines from the next
  field log to identify the heap corruptor (suspect: EntitiesMP gameplay
  code, cf. Demon Amelia skill-spam crash; tcmalloc coexists with the NT
  heap - mixed-allocator free is a classic Rakion corruption source).
- MonitorRix MD5: DONE since S104/S106 (not this session's scope).
- texture 158: pending the XFS asset work.

## S110 quick map — THE FIELD-LOG VERDICT (12-09 log; who killed Amelia)
- VERDICT: killer = ntdll fail-fast 0xC0000374 @ ntdll+0xE6D13
  (23:46:23.016, no handler runs = why no popup ever appeared).
  Corruptor = the v58 slot-field dislocation: the user's EntitiesMP.dll
  (MD5 27523EC4..., the "ACTUAL") still has 24 [reg+0x3920] sites and
  ZERO [reg+0x38AC] sites (binary-proven, s110_verdict.py) => the
  crashing client ran v58; the natives read garbage slot -> OOB
  creatures.dat/NpcData -> NT-heap corruption ~39 s after the summon.
  Fix = v59 (S107), NEVER INSTALLED by the user.
- v59 re-verified S110: rebuilt on the user's base -> byte-exact
  b6fc815fa69852da8e3ae23c6c6ec8bc (TABLA lineage intact);
  s110_verify_v59.py 22/22; s102 loader check = 1 cosmetic checksum
  note only (0x83E20F S107-formula vs linker 0x831B53; loader ignores).
- ALL log AV sites resolved BY NAME (docs/DICCIONARIO-S110.txt): Engine
  = CTStream::ExpectID_t/GetID_t/PeekID_t/GetLine_t/operator>>(CTString),
  CAnimSet::Read_t, CEntity::Read_t, CBrushSector::Read_t,
  CBrushPolygonTexture::Read_t, CBrushShadowMap::ReadLayers_t;
  EntitiesMP = file-opener pattern (CTFileName ctor IAT 0x354BE4C8 +
  CTFileStream::Open_t IAT 0x354BE7F0) near ReadLanguageFile /
  LoadLevelFile / ReadLevelDescription + vector/alloc epilogue fn
  ~RVA 0x3E9B90. => the AV storms are NORMAL engine streaming; storm 2
  (23:45:20+) = Amelia's own model/animset loading (the port WORKS).
- KEY MEMORY: when the user reports "no popup, game just closes":
  that is 0xC0000374/0xC0000409 fail-fast — S109 v3.0 catches it;
  BEFORE suspecting new bugs, CHECK WHICH BUILD RUNS: the MD5 of
  Bin\EntitiesMP.dll vs TABLA-MD5-versiones.txt (v58 27523EC4 vs
  v59 b6fc815f). The 12-09 log session = v58.
- IAT quick map (EntitiesMP): 0x354BE224 CTFileName::~CTFileName,
  0x354BE4C8 CTFileName::CTFileName(char const*), 0x354BE7F0
  CTFileStream::Open_t, 0x354BE7F4 CTFileStream::CTFileStream,
  0x354BEB98 CWorld::CreateNpc_t.
