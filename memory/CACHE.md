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
| v35 | IMPARABLE-5RUTAS | 5 stagger routes gated by clone-vtable identity + reacción 0.5 | delivered 2026-12-05, pending in-game test |

## 2. DLL RE MAP — EntitiesMP.dll (v925, Rakion) [VA = preferred base 0x35000000; RVA = VA - 0x35000000]

### 2.1 Zones
| VA range | What lives there |
|---|---|
| 0x3510000-0x3517xxxx | fire/sword family (CIceWind handlers, Fire, ReceiveDamage NPC) |
| 0x352c0000-0x352e000 | NpcProjectile class (ctors, inits, dispatcher, impact) |
| 0x352d4360 | projectile Main / event handler dispatcher (switch [edi+4], events 0x50003..0x50011) |
| 0x353fe000 | thunk zone (jmp [IAT]) |
| 0x354be000-0x354bf030 | IAT Engine.dll (1036 imports, all named) |
| .exp2 @ RVA 0x9a9a60 | free zone for stubs (used by v32 stub; runtime node zone starts 0x9a9b00) |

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
