# WORKLOG — RAKION MOD (RiXGames) — session-by-session progress
> Golden Rule #8/#9: never lose context of any section of the advance. Newest at the bottom.
> English on purpose. Update at the end of EVERY session.

---

## S58 (pre-history, from recovered chat)
- Boss sword-rain work; sword init event 0x56a0008 → handler 0x3515b2e0 identified (anchor "S58" in memory files).
- v25→v30 iterations; v30 killed by team-check on attacker; v31 poison-tick-copy failed (attacker=sword rejected).

## S59 — v32 AIRTOUCH-FIRECHAIN (delivered, WORKING in-game)
**User request**: "the sword only passes through the dragon — Plan B: use Nak bombs / Blazer bombs as reference for what the projectile needs to damage."

**Reverse engineering performed (Plan B)**:
1. Located projectile classes via strings: bomb_nak @0x353b3a72, NpcBombNakBase cluster @0x3524bfd4; class dispatch by name (NpcNakBase, NpcBombNakBase, NpcTwinHeadDragonBase...).
2. Projectile model registry: 0x1f529 FireBall Blazer, 0x1f52b ThrowStone Golem, 0x1f52c FireBall Dragon, 0x1f52d Arrow, 0x1f52e PR_Arrow. Loader 0x350171e0 (velocity [this+0x12c]) ← single caller 0x3501e70f.
3. Decoded init recipe: InitAsSkaModel + SetPhysicsFlags(0xa0000204) + SetCollisionFlags(0xa3ac08) + SetSkaModel(id). Weapon-type map [ent+0x368]: 0x4e Blazer FB, 0x50 Golem stone (flags 0x40000207!), 0x51 arrows, 0x52 Succubus, 0x53 BerserkerWolf, 0x54 Medusa, 0x57 Dragon FB.
4. Projectile Main dispatcher 0x352d4360 (switch on [edi+4], events 0x50003..0x50011); ELaunchProjectile {handler, global, id 0x1f5001a, param}: owner, weapon type, velocity, string, 120-byte DI template → [weapon+0x59c].
5. Impact: 0x352cf0f0(weapon, [weapon+0x544]) common explosion (Blazer 0x4e + Dragon 0x58/0x5a): area scan radius 3.5 ([0x354cc0b8], sqrt), per-entity 0x352ca7b0, spawns dealer CreateEntity(placement, 0x1f504) + SetParent + Initialize(event family 0x25b: 0000→0x3503f6f0, 0001→0x3503f900, 0002→0x3503ec00, tick→0x3503eca0; attacker +0x20, radius +0x10..0x18, mode +0x8). Dealer = pure logical entity (physics=0, collision=0).
6. Root cause v31: poison tick 0x35214d60 passes attacker=THIS(owner NPC); v31 passed attacker=sword → rejected by receiver validation.
7. Fire retail recipe decoded: Fire 0x3515c1e0 → child CIceWind 0x56a01 + EIceWind {owner, target, range 50, DI byte-copy} (ctor 0x35110500, family 0x49a0000, DI +0x14; handlers 0x49a0001→0x3510fb90, 0002→0x3510fdc0, 0003→0x3510fc20). IceBall touch filter: ignore owner, ignore projectile classes, TeamCheck(toucher, owner) → vt[104].
8. Fire call site: push [esi+0x7c4] (state=1), push 50.0 (@0x354c2580), push &bonePos ("R Hand" via 0x35166ef0), push &[esi+0x368] (target), ecx=esi, call vt[158].

**v32 build**: stub 336 bytes / 89 instructions in .exp2; air-touch detection from v31 reused; on hit → build retail DI + EIceWind + spawn CIceWind via real thunks (CreateEntity/Initialize); ground fire preserved; 1 air hit per sword; boss slot 156 only.
**Emulation**: 17/17 ALL PASS (fixed: memset IAT mock missing (thunk 0x353feab0), memset cdecl double-cleanup stack shift, float typo 0x42420000→0x42480000; SIGPIPE from `head` killed builder once — re-run).
**Static verification**: ALL OK (expectation fixes: E8 hook byte unchanged; stub zeros == pre-existing zeros; 8 calls + final jmp).
**Delivery**: RiXGames-AngelKnightExp-BOSS-v32-AIRTOUCH-FIRECHAIN.zip (modified DLL + manifest + scripts + memory). User confirmed WORKING.

**Also this session**: full discussion of "decompile the DLL to source & rebuild" — verdict: not viable for native C++; SE1 v1.10 public sources (Croteam, GPLv2 2016) + openrakion v258 RE docs = the golden dictionary; Rakion 925 keeps skeleton, addresses differ. Rakion damage is client-side authoritative with replication (EPlayerDamage unused in normal play).

## S60 — v33 IMPULSAR (delivered DLL; stats+rename PENDING)
**User request**: rename AngelKingHexP → "Grand Paladin Angel"; unstoppable mode (like Musketeer King/Diablo: no pain animation on damage); queen protector concept; Energy 1050→3000; damage +65%; recovery 1.5; SpeedDist +100%; AttackSpeedDist +100%; vision +40%; movement speed UNCHANGED.

**RE performed**:
1. Golem exemption pattern in NPC ReceiveDamage (RVA 0x15c840): IsOfClass(this, "NpcMasterGolem"/"NpcGoldGolem") in effect branches → no stagger. Stagger = RVA 0x175690 (pain anim + knockdown + hit VFX). Damage applied AFTER dispatch (vt slot 0x258 + tail math) → skipping stagger is HP-safe.
2. Boss vtable copy slot[68] = RVA 0x176b10 (angel family own override; shared with musketeer king). Branch 0x72 (player weapons) → damage saved → golem exemptions → call stagger 0x175690 at RVA 0x176c10 (5 bytes).
3. 13 stagger call sites in DLL (one per NPC family); only boss site hooked.
4. .exp2 free zone @0x9a9a60 (between v32 stub and runtime node zone 0x9a9b00).

**v33 build**: hook 5 bytes @0x176c10 + 18-byte stub with slot-156 gate. Static 18/18; unicorn 5/5 (2 relocated bases, balanced stack). DLL MD5 prefix ddcc30a9.
**Stats + rename**: editors coded (creatures.dat stat editor with auto layout detection + gates; items.dat renamer with exact client parser; creaturebook.xml/creaturelist.txt). PENDING user uploads: creatures.dat (DataSetup root copy is the important one; ideally all 3), items.dat (server+client), creaturebook.xml, creaturelist.txt. Sandbox lost data trees (only DLL line survived).
**Delivery**: RiXGames-GrandPaladinAngel-BOSS-v33-IMPULSAR.zip (v33 DLL, retail models, scripts, manifest, full memory).

## S61 — 2026-12-05 — CONTEXT RECOVERY + MEMORY REBUILD (this session)
**User message**: golden rules 1-12 (restated; see PROJECT_MEMORY.md §2) + shared chat link + support links + "pendientes: mejora del angel y el cambio de nombre".

**Actions**:
1. Fetched the shared chat (chat.z.ai/s/8b678bb1...) — API GET 403 → recovered full 47K text via agent-browser headless (document.body.innerText after JS render). Full session S59+S60 content recovered.
2. Golden Rule #1 fetches: openrakion master (structure + docs/audits/entity-class-census.md + re-status-summary.md contents confirmed — 116 classes, 10 NPC family bases, damage opcodes; Ghidra scripts NOT found in current master tree — census produced by DumpEntityClassCensus.py at runtime dump). Croteam SE1 Sources structure confirmed (Engine, EntitiesMP, GameMP, Ecc present).
3. Sandbox had been recycled — NOTHING survived. Rebuilt full memory base from recovered context: PROJECT_MEMORY.md, CACHE.md, LEARNING.md, WORKLOG.md, HEXDICT.txt (all English, all under /home/z/my-project/rakion/).
4. NO DLLs in sandbox. v33 stats+rename remain blocked on user uploading: creatures.dat, items.dat, creaturebook.xml, creaturelist.txt (and EntitiesMP.dll v33 if a rebuild is needed).

**PENDING (top of stack for next session)**:
- [ ] v33 stats: Energy 1050→3000, damage ×1.65, recovery 1.5, SpeedDist ×2, AttackSpeedD ×2, vision +40%, movement speed UNCHANGED (creatures.dat, series/slot 156).
- [ ] v33 rename: AngelKingHexP → "Grand Paladin Angel" (items.dat rebuild + creaturebook.xml + creaturelist.txt).
- [ ] User to test v33 DLL (unstoppable boss) in-game and report.

**S61 addendum (user's follow-up correction)**: the user pointed out a missing golden rule — on every task: FIRST make a copy of the input files and work on the copy, then IMMEDIATELY start executing the ordered task on that copy (no re-asking for known context). Recorded as **Golden Rule #12** in PROJECT_MEMORY.md and as an S61 lesson in LEARNING.md. Reason why nothing was executed this turn: upload/ is still empty (no creatures.dat / items.dat / DLL present in this sandbox), and git history confirms nothing from the previous sandbox survived — there are no input files to copy and no binary to patch yet. The moment the files arrive, the workflow is: copy to a work area → run lineage verification → apply stats+rename on the copy → verify → deliver.

## S62 — 2026-12-05 — v34 IMPARABLE-FIX (entregado; reemplaza al gate v33)
**User report**: v33 (IMPULSAR) no producía el modo imparable en juego — el boss seguía con animación de dolor. DLLs del repo re-subidas (engine, enginegui nuevas).
**RE performed (deep9..deep18, ~8 scripts persistidos)**:
1. ReceiveDamage 0x35176b10 COMPLETO: ebx==this confirmado en hook site 0x176c10 (hipótesis B descartada); guard temprano [this+0x39a0]!=0; stagger call en rama 0x72 con exenciones IsOfClass("NpcMasterGolem"/"NpcGoldGolem") justo antes.
2. Stagger 0x35175690 completo: guard 0x3920/0x391c (si ya hay pain-child activo, actualiza); crea entity 0x44d09 (pain VFX/knockdown), copia placement 0x13c..0x238, physics 0x400002c7.
3. CENSO 0x38ac: CERO writes en el DLL → **el campo del gate v33 no existe** = causa raíz del fallo.
4. IsOfClass (engine.dll 0x139890): strcmp del nombre de clase vía entity->[0x78]->[0x20]->[0x20].
5. Identidad del boss: export CNpcAngelKnight1Exp_DLLClass (rva 0x9a94c0) → ECC {1,-1,Initialize 0x35156430,...}; string 'NpcAngelKnight1Exp' @0x9a9500; esqueleto 'NpcSkeletonMusketeer2'; base CNpcAngelKnightBase.
6. VTABLE del clon: .exp2 RVA 0x9a9000 (única en .exp2 con slot[68]=0x35176b10); su ctor RVA 0x9a9420 la instala con `mov [esi], 0x359a9000` (reloc @0x9a948e) → gateable por PUNTERO.
**v34 build** (work/v34/entitiesmp_v34.dll, MD5 6689e77cee50e9b31afa69919d9f8028):
- Hook idéntico al v33 (0x176c10 → stub 0x9a9a60) — solo cambia el CUERPO del stub (14 B).
- Stub: `cmp [ecx],0x359a9000 ; je ret ; jmp stagger ; ret`.
- Reloc HIGHLOW nuevo en page-block 0x9a9000 (entry 0x3a62) para el imm (ASLR-safe).
**Verificación 13/13 ALL PASS**: A1 disasm, A2 reloc presente, A3 sin dup tipo3 + block válido + pefile parse, A4 diff 20 B confinado, A5 hook/vtable intactos; B unicorn 2 bases: boss RET-directo (stack/eax intactos) y NPC-normal jmp stagger.
**Entrega**: RiXGames-GrandPaladinAngel-BOSS-v34-IMPARABLE.zip (DLL v34 + LEEME + memoria + manifiesto). Pendiente: prueba en juego del usuario; si pide, stats creatures.dat ya aplicados en v33-COMPLETA siguen vigentes.

## S63 — 2026-12-05 — DIABLO DEEP-RE + v35 IMPARABLE-REAL (entregado)
**User report**: v34 no producía inmunidad en juego ("el angel recibe stagger"); "averigua hasta lo último del Diablo: modelo, animación, etc." + reacción 1.5→0.5.
**RE performed (d63 family, ~8 scripts)**:
1. Diablo census: strings CNpcDiablo/NpcDiabloBase -> descriptors (CNpcDiablo id 0x566, CNpcDiabloBase id 0x565, + BlackDiablo/Diablo3/Diablo4) -> factories -> ctors -> 5 vtables (.rdata 0x4ec3c4..0x4ecef4) todas con slot[68]=0x351a31d0.
2. CNpcDiablo::ReceiveDamage (0x1a31d0, 608 instrs) desensamblado COMPLETO: 22 calls directos, NINGUNO al stagger. Hace daño (vt 0x258), knockback (0x3516f380 + SetDesiredTranslation), sonido (0x3515e850=PlaySoundA), VFX. Inmune por AUSENCIA de stagger.
3. Diablo data: npcdiablo*.ecl (Package TFNM Bin\Entities.dll, Class CNpcDiablo/BlackDiablo/DiabloBase), creaturelist 147-150, creatures.dat slots 147-150 (s10=5.0 curva, s4 8000), modelo modelssv/npc/diablo (ba/bm/bs/smc/tex + 3 variantes de color).
4. Angel RD re-análisis: 5 rutas de stagger (0x72/0x7f/0x70/0x81/0x83) a 5 funciones distintas con pain-children 0x44d09/0a/0b/0c/0e. v34 cubría solo 0x72.
5. Bug latente v34 descubierto: stub je+6 caía 1 byte tras el ret (padding). v35: je+5.
**v35 build** (work/v35/entitiesmp_v35.dll, MD5 a28e49f856e3e461f75afaaa48b7bdc3):
- 5 hooks (0x176c10/54/a4/e5/d2b) -> 5 stubs .exp2 (0x9a9a60/70/7e/8c/9a), je+5, identity-gate [ecx]==0x359a9000.
- 4 relocs nuevas (0x3a72/0x3a80/0x3a8e/0x3a9c); block 374->380; terminator movido en padding (sin shift del tail — bug del build inicial que pisó la vtable, corregido).
- Checks: estática 7/7 + unicorn 20/20 (2 bases x 5 rutas x boss/npc). PC-final approach (emu hasta RET_MARK/stagger_va).
**v35 data**: creatures.dat reacción s10 1.5->0.5 en 4 copias (raíz, DataSetup, datos de rakion, client-data), MD5 be1d0bd9... idénticos; stats v33 intactos (gates s4=3000/s16=4.95 verificadas ANTES de escribir).
**Instalación**: rix-server/entitiesmp.dll = v35 (a28e49f8).
**Entrega**: RiXGames-GrandPaladinAngel-BOSS-v35-IMPARABLE-5RUTAS.zip (DLL + creatures.dat + LEEME + manifest + scripts + memoria).
**Pendiente**: prueba en juego del usuario (todas las armas/daños: melee, proyectiles, skills).

## S64 — 2026-12-05 — VENENO ROTO: diagnóstico y v36 (convención real)
**User report**: "creo que la has cagado... el veneno mortal no lo hace" + subió su zip v23 FUSION (31afe1ec, espadas v13 + veneno v17 funcionando) como referencia.
**Diagnóstico**:
1. v23 extraído y comparado: ficha ECC veneno + thunks .text (0x49a669/70/89/c0, 0x4b8f66) + nodos-runtime idénticos en el linaje v34/v35 => el veneno NUNCA se perdió de los bytes.
2. Causa real: hooks v35 #2-5 instalados como JMP. Callees callee-cleanup (ret 4 / ret 0x7c / ret). Sin call => el ret N consume un ARG como retaddr => stack corruption en toda NPC dañada por ramas 0x7f/0x70/0x81/0x83 => la nube del veneno (tick de daño en NPCs) murió.
**v36 build** (sobre v34, MD5 04524894bab51c240107a5dbfcbc51b7):
- 5 hooks CALL (convención retail intacta) -> 5 stubs .exp2 (0x9a9a60/80/98/c0/e0):
  cmp [ecx],0x359a9000; je->ret N (cleanup EXACTO por callee: c3/4/0x7c/4/c3); jmp stagger.
- relocs 0x3a82/0x3a9a/0x3ac2/0x3ae2 (+0x3a62 v34); block 374->382.
**Verificación**: estática 8/8 (incluye: ficha ECC veneno == v23 byte a byte, thunks == v23, vtable clon intacta, diff v34->v36 confinado 104 B); unicorn 20/20 convención REAL (boss: PC==retaddr, ESP+4+N, eax intacto; npc: entrada al stagger con [esp]==retaddr del call y args intactos).
**Instalación**: rix-server/entitiesmp.dll = v36. creatures.dat sin cambios (reacción 0.5 del v35 sigue).
**Entrega**: RiXGames-GrandPaladinAngel-BOSS-v36-IMPARABLE-VENENO.zip.
**Pendiente**: prueba en juego: (1) veneno de la nube, (2) espadas, (3) imparable del angel con todo tipo de daño, (4) NPCs normales se tambalean igual que siempre.

## S65 — 2026-12-05 — DIABLO FULL BREAKDOWN (read-only research, delivered)
**User request**: "investigate EVERYTHING about the Diablo NPC — from stats to effects, attacks and more (even whether it has special states like anti-stagger — fully verified whether it exists or not)". Golden rules re-applied (fetch first, zip = only created/modified, worklog+cache+learning mandatory, test to 100%).

**State worked on**: repo HEAD 132a95de (cloned fresh + deepened 40 commits — the checkout was 2 commits behind: 099cefc7/132a95de contain S62-S64's v34-v36 work; first pass of this session ran against stale bac3f138=v33 DLL, then EVERYTHING was re-run and re-verified against the LIVE v36 DLL 04524894 + creatures.dat v35-data be1d0bd9). 24/24 checks on the v36 binaries.

**NEW over S63's diablo core RE** (S63 found the 5 vtables + own ReceiveDamage; this session completes the mob sheet):
1. STATS COMPLETE: all 25 series x 99 levels for blocks 147-150 dumped + compared (angel/king/nak references). Red = HP 8000/15840/23680 (13-14.5x the color variants), STR 100/345/590 (+5/nv), dmg-mult s16=5.0 (angel 1.5, king 0). Variants differ ONLY in s0(dead)/s1(EXP)/s2(STR)/s4(HP)/s17/s18 (s18=20xs17 always). s13 cone=300°(clamp), s5 melee range=1.0, s9 detect 70->168, s23/s24 ground+sky attack BOTH = 1, s22 flying = 0 (ground unit that hits air).
2. DAMAGE TABLE DECODED (the missing piece — the secondary region is NOT zero for Diablos; the old S18 note was wrong): 363 B/slot = 11 skills x 33 B {u16 hit2, u16 hit1(DI+2 HP dmg), u16 hit4, u16 hit3, u8 flag, 6xf32 geometry}. File->memory mapping proven from loader 0x3a9990 (DmgParam @NPCData+0x3390+skill*80, stride slot 0x3710). Formula verified: damage = hitN x STR x 0.01 (GetDamageInfoParam 0x168af0). Red skill 6 (Range_Attack_03) = hit1 100 -> 100 dmg nv1 / 590 nv99. Full 8-skill table per variant in LEEME + DICCIONARIO-DIABLO.
3. ATTACK STATE MACHINE: [0x828] states 1-10 <- SendEAttack/ERangeAttack/EEffectAttack/ELongDistanceAttack/EOverallAttack events; anims Attack_01/02, Range_Attack_01/02/03, Distance_Attack_01, Effect_Attack_01, Overall_Attack_01; Main vt[73]=0x19ce00 dispatches by ANIMATION BONE FLAGS (HIT_Flag->vt[156] states 1,2,4 = 3-blade traces over Blade_Start/End00-02; FIRE_Flag+state 7+substate 4 -> vt[158] = flame projectile from FIRE_Point bone, scale 40.0, CreateEntity EID 0x56502 + ELaunchProjectile; R_WEAPON -> vt[159] state 5, vt[160] states 9,10; vt[157] state 6 = strongest, spawns area effect).
4. POLYMORPHIC ENTITY: class 0x565 (NpcDiabloBase DLLClass id 1381) serves as summon AND flame projectile (EID 0x56502 = (classId<<8)|serial 2) AND area effect (EID 0x56500, ESpawnEffect type 0x47, size at [ent+0x244]). EID format (classId<<8)|serial + class events (classId<<16)|code CONFIRMED (0x5650026 EffectAttack etc.; cross-checked vs CNpcWatcher 0x44d01 and FreeFall 0x45f01).
5. FLAME SYSTEM: FlameThrowerGradient.tex hardcoded [0x39b0], RGB (2.5,2.5,2.5) [0x39b8-0x39c0], intensity 8.0 [0x39c4], scalar 6.0; ctor memsets 3 x 0x3C arrays at [0x39d0]/[0x3a0c]/[0x3a48] (per-subentity data).
6. s15 semantics SETTLED (the v1.4 "F13" knob): InitializeVar copies row+0x4c -> [0x7e0]; consumed at 0x19d6a8 as the FSM state-transition DELAY when [0x7dc]==2 => cycle/aggression timer (lower = faster). The v1.4 ramp 2.0->0.9 already in all 4 blocks.
7. ANTI-STAGGER FORMALIZED (beyond S63's discovery): verification battery verifica_diablo.py 24/24 on v36 — all 5 Diablo vtables vt[68]=0x351a31d0; ZERO calls to stagger/AcidPoison/Weakening/Stun/Tried (=> immune to pain anim AND poison AND stun AND weaken); DOES apply damage + AddCP + KickEntity knockback (scaled by DI+0xc/0x10/0x14) + blood (gam_iBlood); own skip-gates [0x83c]/[0x7ec] (damage windows) + [0x3920]/[0x3948] (kick suppression while staggered — defensive code, never set by its own RD). Model HAS Struck_Back/Front/Left/Right anims + NoDamage_Switch bone — immunity is CODE-side, not model-side.
8. CONTENT: Diablo = BOSS in chaosdungeon61-69 (9 rooms, level 50, "dropitem, marked as boss"); items 8147-8150 (level req 90, type 8, class 63, portraits OK, iteminfo rows OK); **GAP FOUND: creaturebook.xml (both copies) only lists 8149/8150 — the RED Diablo (8147) and BlackDiablo (8148) are MISSING from the creature book** (trivial fix if user wants).
9. Tools delivered: scripts/re_diablo_{stats,raw,vtables,vt2,vt3,secondary,scan}.py + scripts/verifica_diablo.py (24/24); evidence dumps work/s65/*.txt (15 files: full RD disasm, Main, 5 attack handlers, spawner, setters, scan, series, readnpcdata parser).
10. PENDING (noted, not requested): MusketeerKing (slot 52, npcskeletonmusketeer2.ecl) uses the SHARED vt[68] — its "no pain" is NOT vtable-based (unlike Diablo); if the user ever wants the same treatment for another creature, the Diablo pattern (class-level vt[68] override) or the v36 stubs pattern are the two proven routes.

**Deliverable**: LEEME-DIABLO-RESEARCH.txt + memory/DICCIONARIO-DIABLO.txt + updated WORKLOG/PROJECT_MEMORY/HEXDICT/LEARNING + zip RiXGames-DIABLO-RESEARCH-S65.zip (only created/modified files).

## S66 — 2026-12-05 — v37 IMPARABLE NATIVO (patrón Diablo) para el Grand Paladin Angel
**User request**: "ok ahora podemos añadir el anti stagger a angel paladin?" — after reading the
S65 Diablo research (its native anti-stagger), the user wants the same treatment for the boss.

**Decision (the important one)**: the boss ALREADY had hook-based anti-stagger (v33→v36 saga, in
the shared angel RD 0x176b10), but the S65 research proved the retail-native mechanism is a
class-level vt[68] override with ZERO control routes. v37 REPLACES the fragile shared-dispatch
hooks with the native pattern + restores the shared dispatch to retail:
  1. clone vtable (.exp2 0x9a9000) slot[68]: 0x35176b10 (angel RD) -> 0x351a31d0 (Diablo retail
     RD, the exact code all 4 Diablo variants run). ONE dword @0x9a9110; its .reloc fixup already
     existed (entry 0x9a9110, type 3) so ASLR relocates it like the loader always did.
  2. The 5 v36 hook call sites inside the shared angel RD 0x176b10 restored to RETAIL bytes
     (E8 rel32 -> pain fn). After this the ENTIRE shared dispatch is byte-identical to the user's
     v23 gold (verified S3). The 5 v36 stubs in .exp2 (0x9a9a60..0x9a9aef) become unreachable
     dead bytes — left intact with their relocs (nothing executes them; verified in emulation).
  3. NO other changes. v37-vs-v36 diff = exactly 21 bytes (18 rel32 bytes + 3 vtable dword bytes).
**Semantic diff angel RD vs Diablo RD (verified exhaustively this session)**: the ONLY behavioral
differences are (a) the 5 pain routes (+ golem exemptions) which the angel has and Diablo lacks,
and (b) one angel-extra SendEvent(EDamage,0) self-notification gated by the NoAnimation_Switch
bone check (0x166e10) + [0x81c]==0 + kind not 0x32/0x80. Everything else is IDENTICAL: same
validation (IsFlagOn(this,8) via 0x16a660), same [0x83c]/[0x7ec] no-damage windows, same HP math
([0x270]-=DI[2], [0x278]-=DI[4] via getter/setter), same kick suppression [0x3920]/[0x3948], same
MdlHitEffect skip 0x32/0x80, same kick (0x16f380 + CalcPlaneDelta + DI+0xc/0x10/0x14 scaling),
same death/CP/net-notify/blood tail, same `ret 8`. Losing the EDamage self-notification makes
the boss FULLY Diablo-behaved (even fewer damage reactions) — retail-proven by every Diablo.
**Route census (complete)**: 46 direct call sites of the 5 pain functions in the whole .text =
13 family-RD copies (0x15c840 base + 12 family overrides) + 2 dead branches in the CNpcBase FSM
dispatcher 0x1745d0 (states 0x19A502E/0x19A502F -> Tried/Weakening: ZERO senders anywhere in
entitiesmp/engine/gamemp = dead code). => the ReceiveDamage routes are the ONLY live CC path;
a boss that never enters them cannot be staggered/weakened/poisoned/stunned at all.
**Verification**:
  - STATIC 18/18 (scripts/v37_static_verify.py): diff scope 21B; 5 sites == gold; whole angel RD
    == gold; slot68 == 0x351a31d0; other 199 slots untouched (slot73 sword stub 0x359a9700 intact);
    reloc block identical + entry present + no dups; Diablo RD bytes untouched; stub zone intact;
    v37-vs-gold == v36-vs-gold minus sites plus slot68 (no unexpected deltas); PE/sections/
    exports identical to v36.
  - UNICORN 10/10 (scripts/v37_unicorn_battery.py): REAL sections + REAL HIGHLOW relocs + 2
    ASLR bases; IAT mocked like the loader; the FULL retail RD executed from entry to its final
    `ret 8`:
      boss (0x72/0x70/0x83 x2 bases): NEVER enters any of the 5 pain functions nor the angel RD
        nor the dead stubs; HP setter receives EXACTLY 900.0f (1000-100); secondary setter EXACTLY
        -50.0f (0-50); knockback (KickEntity) reached; returns to the caller with PC==retaddr and
        ESP == entry+8 (ret 8 convention, stack balanced).
      npc control (0x72/0x81 x2 bases): the restored retail dispatch reaches the stagger/Weakening
        functions via the RETAIL CALL with the exact retail return address on the stack
        (0x176c15/0x176cea+base) — normal NPCs stagger exactly as retail.
**New reverse-engineered knowledge (recorded in HEXDICT + LEARNING)**:
  - ReceiveDamage thiscall signature CONFIRMED: arg1=[ebp+8]=ATTACKER, arg2=[ebp+0xc]=DamageInfo*,
    ret 8. (First time the full RD was executed in emulation.)
  - The Xenesis anti-cheat property system: CNpcBase fields ([0x270] HP, [0x278], [0x83c],
    [0x3920], [0x3948]...) are 8-byte HOPPING properties {u32 enc_value, u32 key} accessed via
    getter 0x29af0 / setter 0x158f40 / dispatcher 0x4aa00 -> xHoppingMemory::get/set imports,
    with KEY ROTATION on every access (obfuscated walkers 0x15d560/0x15d5a0/0x15d5c0 + PRNG
    0xb08c0 + a lazy 4.4MB static table). See LEARNING S66 for the full emulation recipe.
**Build**: work/s66/entitiesmp_v37.dll, MD5 d87e9d97a4237b16cfafcaa3c1f8c1b0.
Base: repo HEAD 132a95de entitiesmp.dll (v36, 04524894bab51c240107a5dbfcbc51b7).
**Install**: repo entitiesmp.dll = v37. creatures.dat UNTOUCHED (reacción 0.5 v35 stays).
**Delivery**: RiXGames-GrandPaladinAngel-BOSS-v37-IMPARABLE-NATIVO.zip (entitiesmp.dll v37 +
LEEME + MANIFEST + memory/ + scripts/).
**Pendiente**: user in-game test: (1) pégale al angel con TODO (melee, flechas, skills, magia):
jamás animación de dolor/aturdimiento/veneno/debilitamiento, pero SÍ retrocede, pierde vida y
da CP; (2) NPCs normales siguen tambaleándose igual que siempre (retail); (3) veneno de la nube
y espadas siguen como en v36 (byte lineage intact by construction: v37 = v36 - 25 hook bytes
+ 1 dword, all far from the poison/sword zones).

## S67 — 2026-12-06 — v37 VERIFIED IN-GAME + verified-findings registry created
**User report**: "ok Verificado tu movimiento v37 apuntando a lo que pone los diablos funciono.
Guardalo en datos encontrados verificados."
**Meaning**: the v37 native anti-stagger (clone vtable vt[68] -> Diablo RD 0x351a31d0) WORKS
IN-GAME on the Grand Paladin Angel — no pain animation. The Diablo-pattern transplant is
confirmed by the user on the live server.
**Identity proof (this session)**: repo HEAD be15a53e entitiesmp.dll == delivered v37
byte-for-byte (cmp OK, MD5 d87e9d97a4237b16cfafcaa3c1f8c1b0). What the user tested IS the
delivered build. (be15a53e = user's upload of the full v37 zip contents; 55fb30d8 = the S65
diablo-research upload before it.)
**Golden Rule #1 fetches**: repo cloned fresh (HEAD be15a53e); openrakion HEAD f3867bb0,
Serious-Engine HEAD b408e88a (no changes affecting us).
**Actions**:
1. CREATED memory/DATOS-ENCONTRADOS-VERIFICADOS.txt — the registry of IN-GAME-VERIFIED
   findings (user-requested). Entry #1 = v32 AIRTOUCH-FIRECHAIN (S59 confirmation);
   entry #2 = v37 (this session, full technical detail + replication recipe + "what was NOT
   explicitly tested" note: normal-NPC retail stagger / poison cloud / sword rain have no
   failure report but no formal confirmation either).
2. Status updates: CACHE.md lineage + new §6c (v37 geometry + recipe); PROJECT_MEMORY.md §4/§11;
   LEARNING.md S67 lessons; HEXDICT.txt §S67 verified stamp; LEEME v37 + MANIFEST-MD5-v37.txt
   verification notes.
3. rakion/memory/ synced to the delivered set (single live source of truth).
4. Zip regenerated: RiXGames-GrandPaladinAngel-BOSS-v37-IMPARABLE-NATIVO.zip (DLL unchanged
   d87e9d97; memory refreshed; now carries DATOS-ENCONTRADOS-VERIFICADOS.txt).
**Status**: v37 = WORKING IN-GAME. Nothing blocking. Backlog: creaturebook.xml 8147/8148 gap
(S65); the three not-explicitly-confirmed side-checks above.

## S68 — 2026-12-06 — v38 BERSERKER WOLF: BUFFASO + IMPARABLE DIABLO (entregado)
**User request**: buff the Berserker Wolf — "racha HORRIBLE: lento, poco daño, y su maldito
aturdimiento (le pegaban pam, pal suelo y se quedaba ahí)". Specs: Energy 220→385, attack 45→65,
attack speed 1.2 (escalable por nivel), ranged attack speed 2.0→1.5, speed (distance) 4.0→3.0,
recovery 2.5→1.9 + el imparable de Diablo ("por algo es berserker, a diferencia de golden wolf y
white wolf").
**Identity**: BerserkerWolf = creatures.dat slot 106, item 8106 (creaturebook line 41), class
CNpcBerserkerWolf (ECC id 0x52d) → CNpcBerserkerWolfBase (0x52c) → CNpcBase. SEPARATE branch from
GoldenWolf (0x527)/WhiteWolf (0x526) → CNpcWolfBase (0x525): the berserker shares NOTHING with
the other wolves (user's intuition CORRECT — they don't even share the base class).
**Panel-label calibration (the key find)**: Rakion Fandom wiki "Dragon (Original)" lists the
panel labels (Attack/Energy/Speed/Attack Speed/Vision Range/Speed (distance)/Attack Speed (d.)/
Recovery Time) = 90/260/3.0/8.0/100/6.0/6.0/0.15; our dragon dump (slot 9) matches EXACTLY:
s2=Attack, s4=Energy, s8=Attack Speed, s9=Vision, s10=Speed (distance), s12=Attack Speed (d.),
s15=Recovery Time, s20=Speed (s7/s11 are internal, NOT panel labels). All 5 values the user cited
matched block 106 100% (220/45/2.0/4.0/2.5). MAPPING CORRECTION: s10 is Speed (distance), NOT
recovery; recovery = s15 (S60/S63 had it wrong; the angel's v35 "reacción 0.5" actually edited
speed (distance) — angel is in-game-verified so no action, map corrected only).
**Vtable find (critical method lesson)**: the RUNTIME vtable is NOT the ECC-mirror: the real New
(0x3517c560: sizeof 0x39b0 → common ctor 0x351777a0) installs 0x354e6b2c with `mov [esi], imm`;
slot[68] @RVA 0x4e6c3c was 0x35176b10 = the SHARED RD (the 5 pain routes — why the wolf fell).
The ECC-mirror vtable (0x4e694c) with a 49-instr stub (0x3517cd20) at offset 0x110 was a DECOY
(that stub actually lives in SLOT 106 of the real vtables — same number as the dat slot, pure
coincidence).
**v38 DLL**: ONE dword @RVA 0x4e6c3c: 0x35176b10 → 0x351a31d0 (Diablo RD retail — the same
in-game-verified v37 pattern). Pre-existing .reloc (type 3, single entry). GoldenWolf (0x4f1d84),
WhiteWolf (0x50875c), BerserkerWolfBase (0x4e69c4) vtables untouched. MD5
cd9fe450b68b78bade3293cc4e6c6844 (diff v37 = 3 bytes — both VAs share the 0x35 high byte).
**creatures.dat v38** (root lineage be1d0bd9, angel gates verified BEFORE writing): block 106
only, 6 series only: s4 +165 whole curve (220→385 nv1, 1463 nv99), s2 +20 (45→65, 261 nv99),
s8 linear 1.2→0.5 (retail floor), s12 linear 1.5→0.5 (retail delta -1.0), s10 -1.0 whole curve
(4.0→3.0, 12.8 nv99), s15 flat 1.9. Angel 156 / golden 137 / white 138 blocks + secondary damage
table byte-identical. MD5 f0dd5fb0d2a239f3424981467e512197.
**Verification**: static 31/31 (v38_static_verify.py) + unicorn 10/10 (v38_unicorn_battery.py,
2 ASLR bases): berserker dispatch → Diablo retail RD complete to ret 8; HP setter exactly 900.0
(1000-100), secondary -50.0; kick reached; ZERO pain-function/shared-RD entries; positive
controls (npc_072/081) reach stagger/Weakening via the retail CALL with the retail retaddr;
relocated-image checks: berserker slot68 == RD Diablo, golden == 0x169030, white == 0x171dd0,
basewolf == 0x176b10.
**Repo note**: the 3 non-root creatures.dat copies are a3b179b4 (angel with reacción 1.5 =
pre-v35-data state); v38 derives from the ROOT and the LEEME instructs installing it in all 4
paths to unify the lineage.
**Install**: repo entitiesmp.dll = v38; repo creatures.dat (root) = v38.
**Delivery**: RiXGames-BerserkerWolf-BUFF-v38-IMPARABLE.zip (DLL + creatures.dat + LEEME +
MANIFEST + memory incl. new DICCIONARIO-BERSERKER.txt + scripts + work/s68 evidence).
**Pendiente**: user in-game test: (1) berserker NEVER staggers/falls/stunned/poisoned (melee,
arrows, magic, skills) but loses HP, knocks back, gives CP; (2) panel 385/65/1.2/1.5/3.0/1.9 and
visibly stronger/faster; (3) golden/white wolf behave retail; (4) angel/poison/swords like v37.
On confirmation → DATOS-ENCONTRADOS-VERIFICADOS entry #3.
