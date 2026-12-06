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
| .exp2 @ RVA 0x9a9a60 | free zone for stubs (v37 stubs live 0x9a9a61-0x9a9aee — ALL proven in-game). ⚠ 0x9a9b00-0x9aa000 = RUNTIME NODE POOL (zeros at rest, game writes nodes stride 0x18; .text refs 0x359A9B00/B18/B30 — v40 parked caves HERE and CRASHED; see verified #4). Code goes in the EXTENDED TAIL: VA 0x359bb400+ (v41 wolf caves, header 0x12400→0x12600) and VA 0x359bb600+ (v42 angel cave, header 0x12600→0x12800) — extended-tail geometry VERIFIED in-game (entry #5) |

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

### 6i. V43 PATCH GEOMETRY — TIMER SYNC POST-ATAQUE ANGEL (S74; CURRENT, pending in-game test)
- v42 IN-GAME VERIFIED (entry #6). New user report: ~0.5s freeze at the end of
  boss attack anims => diagnosed: attack states arm the FSM timer with the RETAIL
  anim length: SetTimerAfter(GetAnimLength(anim)) via IAT [0x354be278]; visual
  x1.35 finishes early => hold = dur x (1-1/1.35) = dur x 0.259 (~0.5s @ ~2s anim).
- IAT resolution (s74_iat.py): [0x354be278]=Engine!CRationalEntity::SetTimerAfter,
  [0x354be96c]=CAnimObject::GetAnimLength, [0x354be2a8]=CModelInstance::GetAnimLength,
  [0x354be050]=CRationalEntity::Jump, [0x354be2a4]=UnsetTimer, [0x354be264]=
  CSoundObject::Set3DParameters, [0x354be524]=CEntity::PlaySoundA, [0x354be44c]=
  pwRandF, [0x354be9d0]=RangeRand, [0x354be274]=EBegin::EBegin, [0x354be26c]=
  EInternal::EInternal, [0x354be560]=ska_StringToID, [0x354be55c]=
  CModelInstance::FindAnimationByID, [0x354be04c]=CEntity::GetModelInstance,
  [0x354be3d0]=CEntity::GetModelObject.
- ANGEL FSM (tabla estados @0x356339C0, 21 evs 0x45f0000-14): ev0 spawn, ev2
  recovery-wait (SetTimerAfter [0x7e0]=s15!), ev4 Rise_Front, ev8 Attack_01,
  ev9 timer-receiver, ev10 target search, ev11 Attack_02 (swords inside),
  ev12 R_WEAPON throw, ev17 HIT_Flag, ev20 FIRE_Flag. Attack timer sites:
  0x35158623 (Attack_01) + 0x35158AEA (Attack_02). NON-attack timer sites
  (DO NOT TOUCH): 0x35157371 spawn, 0x35157502 recovery-cycle, 0x35157684 rise.
- IMPORT THUNK TRICK: .text has thunks jmp [IAT] (e.g. SetTimerAfter @0x353FD4FA);
  caves in .exp2 reach ANY import via `jmp rel32 thunk` — fully position-
  independent (thunk table ~0x353fd1fa-0x354bxxxx, see CACHE §8).
- EIP-TRICK for reading CAVE_ANGEL's MULT from CAVE_TIMER without absolute
  addresses: call $+5 / pop eax / fdiv [eax+disp32]. SINGLE tuning point
  0x6EF268 now controls anim AND timer.
- v43: CAVE_TIMER @0x359BB800 (file 0x6EF400) 37B; 2 sites E8+NOP; header
  0x12800->0x12A00; base v42. MD5 v43 faf7e3b897f75d315e087c127aaef6da, ctrl
  30d60234f289bf72de3044e2ae9dc4f6. Static 88/88 + unicorn 83/83 (evidence
  work/s74/). Wolf NOT timer-synced (its ~20% freeze remains retail-post-anim).
- ENCODING TRAP: D8 /7 = FDIVR (m32/st0!) vs D8 /6 = FDIV (st0/m32). Capstone
  decode-check of every cave instruction is MANDATORY (caught a real inversion).
