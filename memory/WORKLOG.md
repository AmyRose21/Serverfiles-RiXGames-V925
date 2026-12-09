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

## S69 — 2026-12-06 — v39 BERSERKER: RECOVERY TIME A RETAIL (fix bug de ataque)
**User report (in-game test of v38)**: "devuelvele su recovery time a como estaba
ya note que si es menor entonses se bugea al atacar. osea hace 1 ataque bug o en
si es como que hace el ataque (el 2 ataque) pero no sale."
**Meaning**: recovery 1.9 (< retail 2.5) BUGS the berserker attack chain in-game:
the 2nd attack animates but never comes out. VERIFIED BY USER IN-GAME (negative
finding, recorded as DATOS-ENCONTRADOS-VERIFICADOS entry #3).
**Golden Rule #1 fetches**: git lineages re-read; retail creatures.dat = cac239b4
(e8540aa8), pre-v38 = 099cefc7 (be1d0bd9), current repo = v38 (f0dd5fb0 dat +
cd9fe450 DLL). No reference-repo changes needed (data-only session).
**The fix (v39, creatures.dat ONLY — DLL stays v38 untouched)**:
block 106 series s15 (Recovery Time @off 5148, float, 99 levels): flat 1.9 ->
flat 2.5, copied BYTE A BYTE from retail (verified: retail s15 == 2.5 flat all
99 levels; golden 137/white 138 have s15=20 flat — context only).
Everything else from v38 STAYS: s4 Energy 385, s2 Attack 65, s8 1.2->0.5,
s12 1.5->0.5, s10 3.0 (whole curve), + the Diablo imparable in the DLL.
**Build**: scripts/v39_build.py (gates angel checked BEFORE writing; retail
series copied verbatim, not re-derived). work/s69/creatures_v39.dat,
MD5 6b176e86ebcb497b2d75e1fe4fc6e0d5.
**Verification**: static 21/21 (scripts/v39_static_verify.py):
s15 flat 2.5 == retail byte-identical == pre-v38 byte-identical; the other 5
buff series byte-identical vs v38; angel block 156 byte-identical vs v38; gates
s4=3000/s10=0.5/s16=4.95; golden 137 + white 138 byte-identical vs retail;
diff v39-vs-v38 = EXACTLY 99 dwords all inside s15@block106 (nothing else);
diff vs pre-v38 = only the 6 series of block 106; diff vs retail = only blocks
106+156; DLL still v38. No unicorn needed (zero code bytes changed).
**Install**: repo creatures.dat (root) = v39. entitiesmp.dll stays v38.
**Delivery**: RiXGames-BerserkerWolf-BUFF-v39-RECOVERY-RETAIL.zip (creatures.dat
v39 ONLY — the DLL is unchanged, golden rule #2: no intact files in the zip;
LEEME explains: keep the v38 DLL installed) + LEEME + MANIFEST-MD5-v39 + memory/
(incl. DICCIONARIO-BERSERKER.txt now synced to live memory/) + scripts + work/s69.
**Pendiente**: user in-game test: (1) attack chain FIXED (2nd golpe sale normal,
sin bug) con recovery 2.5; (2) resto del buff intacto (panel 385/65/1.2/1.5/3.0,
pegando mas fuerte/rapido); (3) imparable sigue (espada/flechas/magia/stun/veneno
nunca lo tiran); (4) golden/white retail; (5) angel igual que v37.
On confirmation -> verified entry #4 (imparable berserker) and v39 = working.

## S70 — 2026-12-06 — RESEARCH: ANIMACION vs ATTACK SPEED + anillo Deathblow (no changes)
**User question**: "ya puse mas velocidad de ataque pero la animacion no parece
acelerarse (como seria con los jugadores) xq? es algo malo que no configure? o es
que las animaciones de las criaturas estan disenadas para no acelerarse...?
analicemos el anillo Deathblow que su efecto es acelerar al personaje."
**Golden Rule #1 fetches**: repo unchanged (dat v39 6b176e86 + DLL v38 cd9fe450);
tools capstone/pefile/unicorn OK. Research-only session: ZERO file changes.
**ANSWER (100% static-verified, see memory/DICCIONARIO-ANIMACION.txt + work/s70/)**:
1. NOT user error. creatures.dat s8 (Attack Speed)->[npc+0x588] / s12->[npc+0x58c]
   are consumed ONLY in FireOrHit (0x35172fbc / 0x3517314f) as the NEXT-HIT DELAY
   multiplier ([0x5bc] = base*[0x588]+off) — cadence, never animation.
2. The NPC ANIM speed = [npc+0x814], a DIVISOR (engine 0x36174961 does
   time_scale=1/speed), read by ALL 4 ChangeAnimation variants (0x16ac00/
   0x16ac70/0x16ab20/0x172190; 242 call sites) and HARDCODED to 1.0 for every
   creature in CNpcBase::SetDefaultProperties 0x35167ee3 (fld1; fstp [esi+0x814]).
   No creatures.dat column feeds it; no NPC combat path writes it (only Read_t
   stream-restore + Fuss). [0x7dc]==2 forces 1.0 but [0x7dc] is only ever 0 in
   live play (writers: SetDefaultProperties=0 + copy-ctor copy).
3. The Deathblow ring (items 19542/19543 type 7 + 19070 type 6, names in
   services/Panel/item_names.tsv) accelerates the PLAYER via a per-item LUA:
   scripts/item/<id>.lua `Deathblow<itemid> = {SwingDrawSpeed=0.05,
   SwingShootSpeed=0.05}` (dev comments in Korean: 0.2=+20%).
   Chain: CPlayer::Main+0xc8b -> CPlayer::SwingShotTimeResetRing (0x3528b360)
   loops the 17 equipment slots (stride 0x38, cap 0x3b8), sprintf("Deathblow%d",
   itemid), lua reads, accumulates via hopping get/set (0x29af0/0x4aa00) into
   [player+0x2f14]/[player+0x2f1c]; consumed by per-class ANIMATORS
   (?UpdateAttackStateChangeAnimationChild@CSwordManAnimator 0x35314 5d0,
   @CNinjaAnimator 0x351502d0) as t = t*(1+speed) -> the swing PHASE (model pose
   timeline) advances faster. Players have this system; creatures DON'T.
**v40 patch design (NOT applied, awaiting user's value choice)**: write
[npc+0x814]=1.3/1.5/1.67 in CNpcBerserkerWolf::SetDefaultProperties (0x3517c2f0,
berserker-exclusive) after the base call; .exp2 stub WITHOUT new reloc (push
imm32 1.3f; fld [esp]; fstp [esi+0x814]; pop eax; ret). 1.67 = exact visual match
to the buffed cadence (s8 2.0->1.2). Caveats documented (affects ALL wolf anims;
[0x7dc]==2 branch dead in live play). Evidence: work/s70/01..09*.txt; scripts
an_*.py (10 scripts).
**Delivery**: RiXGames-ANIMSPEED-RESEARCH-S70.zip (LEEME + DICCIONARIO-ANIMACION +
evidence + scripts + memory). NO binary/data changes — v39 install untouched.
**Pendiente**: user decision on v40 (value 1.3/1.5/1.67) + v39 in-game test still
pending (attack chain fix + imparable).

## S71 — 2026-12-06 — v40 BERSERKER: ANIMACION DE ATAQUE x1.5 (SOLO ATAQUE) + respuesta slow-icewind
**User**: "Me interesa solamente el de ataque... eso no puede escalar por nivel no? es un sistema que
de por si deberia estar asi solo... xq el slow de la icewind (black icewind) puede ralentizar las
animaciones? el efecto le afecta tanto al jugador como criatura pero no existen buff de speed para
las mismas, no tiene sentido... aplicale el buff de speed al berserker... tampoco seria chistoso
ver que su animacion vaya a millon."
**Golden Rule #1 fetches**: repo = dat v39 (6b176e86) + DLL v38 (cd9fe450) intactos. S70 research
recovered from memory/DICCIONARIO-ANIMACION.txt + work/s70/.
**Answers (100% estatico, evidencia en scripts an_s71_*.py + work/s71/)**:
1. Escala por nivel: NO existe ni en retail: ninguna columna de creatures.dat alimenta [npc+0x814]
   (set 1.0 fijo en CNpcBase::SetDefaultProperties 0x35167ee3); retail s8 baja 2.0->0.5 (4x cadencia)
   con anim SIEMPRE 1.0 — Softnyx jamas acoplo anim con nivel/stat. Los stats s8/s12 solo escalan
   la CADENCIA (FireOrHit 0x35172fbc/0x3517314f).
2. Slow vs haste (la asimetria que el usuario detecto — correcta): el slow es un SISTEMA DE ESTADO
   compartido: la entidad de estado se cuelga de la victima ([status+0x540]=host) y registra OVERRIDES
   sobre la propiedad de la victima — el sistema de propiedades es xHoppingMemory@Xenesis (setter
   ?set@xHoppingMemory@Xenesis@@QAEXAAVxIndexer@2@K@Z via IAT 0x354be700/thunk 0x3504aa15; las
   propiedades NPC: +0x2f8..+0x758 stride 0xa0 y +0x814). Evidencia: detach 0x350cedc0
   (lea ecx,[host+0x814]; call unregister 0x350d4f00), CEnemyBase::Read_t 0x350d38a1 (getter 0x3504aff0
   sobre host+0x814), lista de overrides con prioridad [ovr+0x548] (iterador 0x3514bfd0), dtor de
   propiedades 0x3514cbb8/0x3514ccd3. Como [npc+0x814] existe en TODAS las entidades, el slow afecta
   a jugadores Y criaturas por el mismo camino. El haste del jugador NO es un estado: es el sistema
   per-item LUA (Deathblow 19542/19543/19070 -> [player+0x2f14]/[0x2f1c] -> animators t*(1+speed)).
   Nadie construyo nunca un writer que SUBA [npc+0x814] — por eso slow si, haste no. Hallazgos extra:
   [player+0x2ec8]+=SlowProbability y [player+0x2ecc]+=FreezeProbability (encantos de hielo del
   equipo, mismo loop de equipamiento 0x3528ada0-0x3528afc9); IceBullet (CIceWind vtable 0x354c8ad4,
   string 'IceBullet' 0x354c8ac4) dispara children eventos 0x4f/0x50 (slot105 0x35110160, = la
   cadena EIceWind+child replicada en v32); CBlackIceWind vtable 0x354c8c84; clases de estado:
   CFreeze/CStun/CWeakening/CTried (ecl 1182)/CBloodSucking.
3. [0x7dc]==2 (speed forzado 1.0) = estado "Struck" (el dispatcher de eventos del lobo 0x3517c8e0
   lo setea; writers reales si existen — S70 decia "siempre 0" y era impreciso para struck).
**v40 design (APLICADO)**: el lobo reproduce Attack_01/Attack_02 por exactamente 4 caminos (censo
completo region 0x3517c000-0x35184000): A-sites 0x3517d62c (evento 0x052c000b) + 0x3517dfdc
(evento 0x052c0008) llaman variante A (0x3516ac00); D-sites 0x3517fdd7 (fn 0x3517fd80: anim+sonido+
timers, [0x39a8]=3) + 0x3517fef5 llaman variante D (0x35172190 -> C 0x3516ab20). Tabla de estados
del lobo en .data 0x35635090+ (entradas (evento 0x052c00XX, next, fn, 0x354c0ea0)); [0x644] = anim
del ultimo evento del dispatcher (Struck_Left/Right, Rise...), replay site 0x3517cf68 — NO es ataque.
Otros anims del lobo: Idle00/01/02 (site 0x3517cb4d), Rise_Front (0x3517d27b), Idle00-D (0x3517fd15/
0x3517ffc5), 'Die' (str2animID 0x3517fba4), Run (0x35180a31 D), Recall (0x35181b41/0x351826f1) —
todos retail. Firma real de D: (CTString 8B BY VALUE, float M) ret 0xc; C: (CTString 8B, 1.0, M,
speed) ret 0x14 — el "K" de S70 era el dword alto del CTString placeholder (el ctor escribe 8 bytes
encima). Cambio UNICO: clones de A y D en el hueco de .exp2 (padding de alineacion VA 0x359a9aee-
0x359aa000, verificado 0x300 ceros + sin relocs) con speed = [npc+0x814] * 1.5 (0x3FC00000); 4 call
sites redirigidos E8 rel32 (5 bytes cada uno). [0x814] JAMAS se escribe (slow intacto y combinable:
0.5*1.5=0.75). Clones 100% posicion-independientes (ASLR-safe, 0 relocs): push imm32 para constantes,
thunks jmp [IAT] para imports (ctor CTString 0x353fd5cc, dtor 0x354bd8b5, from-char* 0x353fd1fa,
AddAnimation 0x353fd24e, IsAnimationPlaying 0x353fd9bc — tabla de thunks en .text 0x353fd2xx-
0x353fdaxx + 0x3547dxxx + 0x354bxxxx), rel32 para calls internos, frame SEH del clon D omitido
(cadena FS intacta = seguro bajo excepciones). Constante A: [0x354c145c] = 0.05f = 0x3D4CCCCD
(corregido de la evidencia S70 que decia "0.05" — el raw real).
**Build**: scripts/v40_build.py (mini-ensamblador 2 pasadas) -> work/s71/entitiesmp_v40.dll
MD5 e1f8b3f76852b3d12d51cba2a2279da1. **Verificacion**: estatica 60/60 PASS
(v40_static_verify.py: diff v40-vs-v38 == exactamente 4x5 bytes .text + rangos cave; caves lineales
completos sin int3; sites redirigidos; 8 anim sites no-ataque intactos; sin absolutos en caves;
sin relocs en rango; constantes correctas) + unicorn 21/21 PASS (v40_unicorn_battery.py: CAVE_A
arg6=1.5/0.75/1.2 con base 1.0/0.5/0.8, forzado 1.0 con [0x7dc]=2, guard bail intacto, 16 corridas
sin fuga x87/stack, [0x814] intacto; CAVE_D pasa a C (CTString marker 8B, 1.0, M, speed*1.5), dtor
del caller en &arg1). LAS BATERIAS ATRAPARON 3 BUGS ANTES DE ENTREGAR: fmul codificado D8 04 24
(=fadd!) en vez de D8 0C 24; fst codificado D9 1C 24 (=fstp, desapilaba el 1.0 del arg3) en vez de
D9 14 24; constante 0.05f escrita 0x3DCCCCCD (=0.1f) en vez de 0x3D4CCCCD (transposicion de digito
hex). Los 3 habrian pasado inspeccion visual: unicorneallos siempre.
**Install**: repo/entitiesmp.dll = v40; creatures.dat INTACTO v39 (6b176e86).
**Delivery**: RiXGames-BerserkerWolf-ANIMACION-ATAQUE-v40.zip (entitiesmp.dll v40 SOLO — regla de
oro #2: el dat no cambia, no va en el zip) + LEEME (con offsets hex 0x6DD75C/0x6DD79D para tunear
el multiplicador y tabla 1.3..1.67) + MANIFEST-MD5-v40 + memory/ + scripts/ + work/s71.
**Pendiente**: test in-game del usuario: (1) attack anims 1.5x visible; (2) idle/walk/run/die normal;
(3) slow se combina (0.75 con icewind); (4) golden/white/angel/diablo retail; (5) estabilidad.
On confirmation -> verified entry #4. Opcional v41: formula stat-driven (leer [npc+0x588]) si el
usuario quiere que siga al stat por nivel.

## S72 — 2026-12-06 — CRASH v40: causa raiz (pool de nodos runtime) + v41 geometria corregida
**User**: "Pues adivina crash. se pego y de cerro el juego" (testeando v40 en juego).
**Recuperacion del contexto**: sandbox reciclado — memory/scripts/work restaurados del zip v40
(rakion/ intacto: repo = dat v39 6b176e86 + DLL v40 e1f8b3f7; retail/v37/v38 recuperados del git).
**Auditoria S72 (todo lo que la bateria v40 NO verifico)**:
1. PE: .exp2 = RWX, caves cubiertos por VirtSize+RawSize, checksum campo=0 tambien en v38 (el juego
   no lo verifica), ASLR+DEP on. Q6 vista loader: bytes de caves intactos en imagen mapeada.
2. Relocs MANUAL completo (el check 6 del v40 habia fallado al parsear 'PageRVA' y dio PASS VACUO
   con "0 hits"): 295,396 entries — 0 dentro de caves/sites. QUIRK: el ULTIMO bloque (pagina .exp2
   0x9A9000, 185 entries) sobresale 4-8 bytes del Size declarado del directorio — retail lo tolera;
   parsear hasta fin de seccion, no del directorio.
3. Diff linaje: retail ddcc30a9 -> v37 d87e9d97 (4B .text @0x35176C13 + .reloc +71B + stubs .exp2
   0x9A9A61-0x9A9AEE) -> v38 cd9fe450 (3B .rdata slot68 imparable) -> v40 (4 sites + caves .exp2).
   => LA TECNICA (retarget .text + stubs .exp2) ESTABA PROBADA por v37 verificado in-game.
4. Thunks 0x353fd5cc/0x354bd8b5 == jmp [0x354be308]/[0x354be248] = MISMOS IAT que los originales.
5. Diff clon-vs-original instruccion a instruccion: CAVE_A == ORIGINAL A + 2 inserciones exactas;
   CAVE_D == happy path identico (SEH/cookie/spill omitidos = solo ruta de excepciones).
   CONCLUSION: el CODIGO v40 era correcto byte a byte.
**CAUSA RAIZ ENCONTRADA — POOL DE NODOS RUNTIME**: CACHE.md §2.1 (linea 42, era v32) decia
"runtime node zone starts 0x9a9b00" y el builder del v40 puso los caves JUSTO en 0x359A9B00.
PRUEBA: .text contiene 0x359A9B00 en 2 instrucciones (file 0x499A71->VA 0x3549A671, 0x4B836B->VA
0x354B8F6B) + 1 puntero en las tablas .exp2 (0x6DD0D8); y punteros a los slots 0x359A9B18 y
0x359A9B30 (stride 0x18 = nodos de 24B). El pool 0x9A9B00-0x9AA000 esta EN CEROS en el archivo
(por eso el builder lo leyo como "padding libre") pero el juego lo LLENA DE NODOS en runtime
(xHoppingMemory/status) -> escribieron encima de los clones -> el lobo ataca -> ejecuta nodos como
codigo -> freeze + crash. "Se pego y cerro" = el proceso del server murio. Los stubs v32..v37
siempre vivieron ANTES de 0x9A9B00 (0x9A9A61-0x9A9AEE) — por eso funcionan.
**v41 FIX GEOMETRICO**: caves a la COLA EXTENDIDA de .exp2 — VA 0x359BB400/0x359BB490 (archivo
0x6EF000/0x6EF090), dentro del SizeOfImage YA reservado (0x359BC000) pero mas alla de TODO el
contenido (verificado: 0 referencias a [0x359BB400,0x359BC000) en todo el archivo, 0 relocs, .exp2
ultima seccion con raw == EOF). Header: .exp2 VirtualSize/SizeOfRawData 0x12400->0x12600 (+0x200 al
archivo). Pool de nodos INTACTO byte a byte vs retail; stubs v37 intactos. Mismo clon exacto, MULT
1.25 (conservador tras el crash; 1.5 tunable por hex). Build de CONTROL incluido: ctrl x1.0
(misma arquitectura, comportamiento retail — diagnostico diferencial arquitectura vs valor).
**Verificacion**: estatica 74/74 x2 + unicorn 21/21 x2 (work/s72/): diff exacto vs v38 (4 sites +
2 dwords header + cola nueva), clon==original semantico, thunks, relocs COMPLETAS, vista loader
con .exp2 extendida, pool intacto, cero refs a la zona nueva, multiplicadores correctos.
**Install**: repo/entitiesmp.dll = v41 19d20ecf860eb0d827c22f3c6e7fb51d; creatures.dat INTACTO v39.
**Delivery**: RiXGames-BerserkerWolf-ANIMACION-ATAQUE-v41-CRASHFIX.zip (v41 + ctrl x1.0 + rollback
v38 + LEEME con escalon de pruebas + MANIFEST + memory + scripts + work/s72).
**Pendiente**: test in-game con el ESCALON: (1) ctrl x1.0 estable (valida geometria); (2) v41 x1.25
anim visible; (3) si algo sale mal -> rollback v38 incluido. On confirmation -> entry #4.

## S73 — 2026-12-06 — v41 VERIFICADO EN JUEGO + v42 GRAND PALADIN ANGEL ANIM-ATAQUE x1.35 (BOSS-ONLY)
**User**: "Succed fue exitosa. Ahora si funciono. apliquemos esa misma tematica al angel
el aumento de velocidad de ataque. colocale 1.35 osea la velocidad de animacion o haste
al paladin." (confirmacion v41 + pedido del angel con MULT 1.35)
**v41 = VERIFICADO EN JUEGO** -> verified entry #5 (geometria cola extendida segura +
tecnica clon-A acelera anims de ataque sin crash; v39 recovery e imparable lobo sin
fallos en la misma prueba). Receta reutilizable registrada en el entry.

**INVESTIGACION S73 — FSM del angel (todo sobre v41, evidencia work/s73/ + scripts s73_*)**:
1. El boss NpcAngelKnight1Exp (slot 156, ecl 1216) = clon de CNpcAngelKnight1: vtable
   .exp2 0x359A9000 = COPIA de retail 0x354E4784 con solo 3 slots distintos: 68 (RD
   Diablo, v37), 73 Main (clone 0x359A9700 -> llama retail Main 0x35158520 + logica
   veneno/sword-rain boss-gated) y 130 (clone 0x359A9270 = retail 0x35156280 re-gateado
   0x67->0x9C). Todo lo demas SON las funciones retail de la familia AngelKnight.
2. Tablas de estado de la familia (formato 16B: {fn, tag 0x354C0EA0, evento, next}):
   TABLA A @0x356339C8-0x35633B28 (20 estados, eventos 0x045F0001-0x045F0014, base
   AngelKnight 1119=0x45F) = ANGELKNIGHT1/ANGELKNIGHT2/BOSS. TABLA B @0x35633C18
   (eventos 0x056A000X, base ArchangelBase 1386=0x56A) = ARCHANGEL SOLO.
   Registro: record @0x35633B28 {0x3565BBF0, 2, 0x356339C0, 0x16}; el walker vive en
   .text ~0x354987A9 (push 0x3565BBF0).
3. Ataques de la familia (tabla A): evento 0x045F0009 -> fn 0x35158540 (Attack_01,
   site 0x351585A7) y evento 0x045F000C -> fn 0x35158670 (Attack_02, site 0x351586F4).
   Ambos: CTString('Attack_01'/'Attack_02') -> GetAnimID 0x3515ef30 -> ChangeAnimation
   A(animID, flags 8). Son los UNICOS 2 sites de ataque (censo: 10 sites A en la region
   angel 0x35150000-0x35164000: idle x2, replay-[0x644] x2, Rise_Front x2, Attack_01/02
   (los 2 nuestros), Archangel Attack_01/Attack_0%d (tabla B, no boss); + 10 sites del
   wrapper name-based 0x35172220 todos Walk/Idle/Run; + 1 site C en toda la DLL).
4. **[npc+0x38ac] = SLOT DE CRIATURA** (censo 0x38ac: 163 instrucciones .text + 4 .exp2):
   cada Initialize escribe el suyo (retail AngelKnight1 0x67=103 @0x35156284; AngelKnight2
   0x73=115; Archangel 0x97=151; BerserkerWolf 0x6A=106; el clone vt130 del boss escribe
   0x9C=156 @0x359A9274). El clone Main y el fn sword-rain ya gatean ==0x9C (in-game
   probado desde v32+). CORRECCION IMPORTANTE: la conclusion S62 "[0x38ac] nunca se
   escribe" era ERRONEA — el bug real de v34 era el je off-by-one (hallado en v35); el
   v32+ lo demuestra gateando el veneno/espadas con ese campo todo este tiempo.
5. Nombres de anim via strings .rdata: 'Attack_01' 0x354C6E90, 'Attack_02' 0x354E4FF4,
   'Idle00/01/02' 0x354E4E80/88/98, 'Rise_Front' 0x354E4F60, 'Walk' 0x354CCA24,
   'Run' 0x354CCA1C; wrapper name-based 0x35172220(CTString, flags) -> GetAnimID -> A.
   Getter GetAnimID 0x3515EF30(this, CTString-by-value 8B) ret 4.
6. COMPARTIDO: los 2 sites de ataque son compartidos AngelKnight1(8103)/AngelKnight2
   (8115)/BOSS -> v42 NECESITA GATE. Gate elegido: cmp [esi+0x38ac], 0x9C (constante
   inmediata, position-independent, cero relocs, probado in-game por v32+).

**v42 APLICADO (entitiesmp.dll v41 -> v42)**:
- CAVE_ANGEL @ .exp2 cola extendida VA 0x359BB600 (file 0x6EF200), 141 bytes = clon
  variante A (identico al CAVE_A lobo v41 verificado) + gate en la rama spd814:
  fld [0x814]; cmp [esi+0x38ac], 0x9C; jne retail (skip push+fmul+add = 11B);
  push 1.35f; fmul [esp]; add esp,4; retail: fstp [esp]; fld1. NO-boss => velocidad
  RETAIL EXACTA (misma formula, sin multiplicar).
- 2 sites E8 retarget: 0x351585A7 + 0x351586F4 -> 0x359BB600.
- .exp2 header VirtSize/RawSize 0x12600->0x12800; archivo 0x6EF200->0x6EF400.
- Cave del lobo/pool de nodos/stubs v37/tabla A/sites no-ataque: INTACTOS.
- MULT 1.35f = 0x3FACCCCD @ file 0x6EF268 (UN solo punto de tuneo, hex).
- Lecciones de conteo: fmul [esp] = D8 0C 24 = 3 bytes (no 2) => el salto del gate
  salta 11 bytes, el mini-ensamblador por labels lo calculo bien (los checks hechos
  a mano con 10 bytes fallaban; SIEMPRE dejar que el assembler mida los labels).
**Build**: scripts/v42_build.py + v42_static_verify.py + v42_unicorn_battery.py ->
work/s73/entitiesmp_v42.dll MD5 9ecc346c7bb4f3cba1f739d3a2b3a3f6 (x1.35) y
entitiesmp_v42_ctrl10.dll MD5 102a813de8aa39617735c8172eb5c518 (control x1.0).
**Verificacion**: estatica 23/23 x2 (geometria, gate, cave==lobo estructural,
sin absolutos, relocs intactos y sin entries nuevas, caves lobo intactos, sites
lobo intactos, fns de estado intactas salvo el call, tabla A intacta, 19 dd-refs
al cave = 0, PE loader OK) + unicorn 26/26 x2 (BOSS 1.35/0.675/1.08 con bases
1.0/0.5/0.8; RETAIL 0x67/0x73/0x97/0x6A y retail+slow => velocidad RETAIL;
struck [0x7dc]==2 forzado 1.0 boss y retail; guards bail; animID -1 bail; 16
corridas esp/x87 estables; REGRESION lobo 1.25 intacta en v42).
**Install**: repo/entitiesmp.dll = v42; creatures.dat INTACTO v39 (6b176e86).
**Delivery**: RiXGames-GrandPaladinAngel-ANIMACION-ATAQUE-v42-HASTE.zip (v42 +
ctrl x1.0 + rollback v41-verificado + LEEME + MANIFEST + memory + scripts/s73+v42 +
work/s73). El lobo sigue x1.25 dentro del mismo DLL (ambas features conviven).
**Pendiente**: test in-game del usuario: (1) boss pega con anim de ataque VISIBLEMENTE
mas rapida (x1.35), idle/walk del boss retail, espadas/lluvia + veneno igual que
siempre; (2) retail angel knights (8103/8115) y archangel 8151 RETAIL (anim normal);
(3) lobo sigue x1.25 (regresion); (4) slow de icewind al boss se combina
(0.5x1.35=0.675); (5) estabilidad. On confirmation -> verified entry #6.

## S74 — 2026-12-05 — TIMERSYNC: lobo (nuevo) + paladin (v43 reconstruido) — v44
**User**: "Necesito que arregles el timersyc para el berserker wolf como hisiste
con el paladin." (aplicar al lobo la misma receta TimerSync del v43 del chat
d5d77ecb — fix de la pausa/congelado post-ataque del paladin).
**Contexto**: el repo termina en v42; el v43 (zip del chat, FIX-PAUSA del angel)
NO llego al repo -> se RECONSTRUYE desde v42 con la receta documentada en ese
chat y se le suma el pedido nuevo del lobo = v44.

**INVESTIGACION S74 (todo sobre v42, evidencia work/s74 + scripts s74_*)**:
1. CAUSA RAIZ (identica a la del paladin): cada estado de ataque agenda su fin
   con CRationalEntity::SetTimerAfter(GetAnimLength(anim)) — IAT 0x354be278,
   thunk jmp [IAT] @ .text 0x353FD4FA (ff2578e24b35) — con la duracion RETAIL
   de la anim. Con la anim acelerada (lobo x1.25 / angel x1.35), el modelo
   termina el gesto antes y queda CONGELADO en el ultimo frame hasta que vence
   el timer: pausa = len*(1-1/MULT) (~20% lobo, ~26% angel). La cadencia real
   nunca se acelero — solo lo visual.
2. Los 4 sites (censo completo de call [0x354be278] en ambas regiones +
   clasificacion por anim-string 'Attack_0X' via [0x354be074]+GetAnimID 0x3515ef30):
   ANGEL tabla A (familia AngelKnight1/2 + BOSS, eventos 0x045F000X):
     Attack_01 = evento 0x045F0009 -> fn 0x35158540 -> site 0x35158623;
     Attack_02 = evento 0x045F000C -> fn 0x35158670 -> site 0x35158AEA
     (el handler de Attack_02 ADEMAS lanza las 10 espadas de la lluvia —
     loop cmp eax,0xa con call [0x354be068] ANTES del timer: "el ataque que
     lanza las espadas" del resumen v43 ES Attack_02, no un 3er estado).
     Los fns 0x3515b2e0 ('Attack_01') y 0x3515bfc0 ('Attack_0%d') son de la
     tabla B = ARCHANGEL (eventos 0x056A000X) — NO se tocan.
   LOBO tabla @0x35635090 (eventos 0x052C000X — formato {event,next,fn,tag}):
     Attack_01 = evento 0x052C000B -> fn 0x3517d5d0 -> site 0x3517d6a8;
     Attack_02 = evento 0x052C0008 -> fn 0x3517df80 -> site 0x3517e06d.
     Handlers EXCLUSIVOS de la familia BerserkerWolf (xref unico desde su
     tabla; Golden/WhiteWolf = familia NpcWolfBase 1317-1319, OTRA tabla).
   Patron thiscall identico en los 4 sites: fld [ebp-X]; push ecx; mov
   ecx,esi; fstp [esp]; call [0x354be278] (callee-clean ret 4).
3. Otros sites SetTimerAfter de la region NO tocados (quedan retail): angel
   0x35157371/0x35157502/0x35157684/0x351598e1/0x35159a72/0x35159bf4/0x3515b3d7/
   0x3515c0f6/0x351600bd/0x35161ba2 (idle/rise/archangel/base), lobo
   0x3517cf81 (Struck [0x644]-replay — su anim va a 1.0 forzado, timer retail
   correcto)/0x3517d112/0x3517d294 (Rise_Front)/0x3518046b.
4. .exp2 NO contiene ningun call a SetTimerAfter (los fns clon del boss
   0x359a9700/0x359a9270 tampoco): la cobertura del boss = exactamente los
   2 sites de la tabla A.

**v44 APLICADO (entitiesmp.dll v42 -> v44)**:
- CAVE_TIMER_ANGEL @ VA 0x359BB800 (file 0x6EF400, 42B): gate
  cmp [ecx+0x38ac],0x9C; si pasa: truco EIP (call $+5/pop eax) +
  mov eax,[eax-0x1A9] lee el MISMO dword MULT 1.35f del CAVE_ANGEL
  (VA 0x359BB668 = file 0x6EF268); fld [esp+4]; push eax; FDIV dword [esp]
  (D8 34 24); fstp [esp+8]; pop eax; tail-jmp al thunk 0x353FD4FA. No-boss ->
  jmp directo al thunk (retail exacto).
- CAVE_TIMER_WOLF @ VA 0x359BBA00 (file 0x6EF600, 42B): identico, gate 0x6A
  (slot 106), MULT <- dword 1.25f del CAVE_A del lobo (VA 0x359BB45C =
  file 0x6EF05C). UN punto de tuneo por criatura que controla anim Y timer
  (lobo: 0x6EF05C anim-A+timer + 0x6EF09D anim-D; angel: 0x6EF268 todo).
- 4 sites: E8 rel32 (call cave) + 90 (footprint 6B == FF 15 IAT que reemplaza).
- .exp2 header 0x12800 -> 0x12C00; EOF 0x6EF400 -> 0x6EF800. Caves lobo/angel
  v41/v42, pool de nodos, stubs v37: INTACTOS byte a byte.
- RESULTADO: el estado de ataque termina justo cuando termina la anim (sin
  congelado) y la cadencia pasa a ser REALMENTE x1.25 (lobo) / x1.35 (angel).
- Build: scripts/v44_build.py + v44_static_verify.py + v44_unicorn_battery.py
  -> work/s74/entitiesmp_v44.dll MD5 ca2a2d8e9a85cfe8078586474273f408 y
  entitiesmp_v44_ctrl10.dll MD5 18474e14387de391b895f5c2284694b0 (3 MULT a
  1.0 => TODO retail con la misma arquitectura; probado en emulacion 2.0->2.0).
**Verificacion**: estatica 97/97 x2 builds (geometria/loader, caves decodifican
lineal 11 insns, deltas resuelven EXACTOS a los dwords MULT, 0 absolutos, 0
relocs en 295,395 entries parseadas hasta fin de seccion, 4 sites E8+90 con
contexto intacto, 14 otros sites SetTimerAfter intactos, diff v42 == exacto
4x6B + 2 dwords + cola) + unicorn 28/28 (ANGEL boss 2.0->1.4815 = 2.0/1.35
IDENTICO al valor documentado del v43; LOBO 2.0->1.6; retail slots 0x67/0x73/
0x97/0x6A/0x9C SIN CAMBIOS; retune LIVE del dword MULT probado; los 4 SITES
reales ejecutados desde .text con thiscall ret 4 limpiando el arg; x87 TOP
balanceado; edx/ebp/esi/edi/ecx preservados; esp bajo de pagina ok; 16
corridas estables).
**BUG ATRAPADO POR LA BATERIA (antes de entregar)**: codifique D8 24 24
(FSUB [esp] — ModRM reg=/4) en vez de D8 34 24 (FDIV /6 con SIB) — el cave
habria RESTADO el MULT en vez de dividir. Cuarto bug x87 de la saga (v40:
FADD/FMUL, FST/FSTP, 0.3DCCCCCD; v43-chat: FDIVR/FDIV; S74: FSUB/FDIV). LA
BATERIA SIEMPRE GANA.
**Install**: repo/entitiesmp.dll = v44; creatures.dat INTACTO v39 (6b176e86).
**Delivery**: RiXGames-BerserkerWolf-TIMERSYNC-v44-LOBO-PALADIN.zip (v44 +
ctrl x1.0 + rollback v42-verificado + LEEME + MANIFEST + memory + scripts +
work/s74).
**Pendiente**: test in-game: (1) lobo sin la pausita del final del bocado
(ataques seguidos, cadencia realmente x1.25); (2) paladin igual que v43 (sin
congelado, mas golpes por minuto); (3) resto de criaturas retail (angel
knights 8103/8115, archangel, golden/white wolf, diablo); (4) slow de icewind
se sigue combinando con la anim; (5) estabilidad. On confirmation ->
verified entry #7.

## S75 — 2026-12-05 — GHOSTFIX v45: el ataque fantasma (suena, camina, no pega)
**User**: "hay ocasiones que se escucha el sonido del ataque pero la criatura no
hace su animacion de ataque si no que camina... se la pasa caminando el tiempo
en el que se supone que deberia estar haciendo el ataque... deja vendida al
paladin y al berserker. tendra que ver con el recovery time?"
**Diagnostico (NO es el recovery time)**: la variante C de ChangeAnimation
(0x3516ab20, la unica ruta by-NAME, con un solo caller: el wrapper D 0x35172190
compartido por TODAS las familias — 64 sites) hace 4 bails: hopGet(npc+0x3920)
[lock freeze/stun], hopGet(npc+0x3948) [lock], **IsAnimationPlaying(animID,-1)
[EL FANTASMA]** y animID==-1; luego NewClearState(M,-1) + vt[0xB](animID, str,
1.0, 1, -1, speed, 0.05, 0x29). Los bloques de GOLPE piden el anim POR NOMBRE:
lobo = giant-Main 0x3517fd80/0x3517fec0 ('Attack_01/02' via CAVE_D->C + PlaySoundA
+ [0x39ac]/[0x39d0] hit timers); boss = Exp AI 0x351a96c7/0x351a9940 ('Attack_01/
02' via D RETAIL->C). Si una instancia previa de la MISMA anim sigue en el set
"playing" (ataque tras ataque sin un frame de persecucion que la reemplace con
'Run'), el pedido se descarta EN SILENCIO — el SONIDO y los timers corren igual
=> fantasma. La cadencia apretada de v44 (timer estado = len/MULT) + los timers
de agresion rapidos hacen caer el proximo golpe dentro de esa ventana. El lobo
ademas tiene el giant-Main 0x3517eae0-0x351812xx: switch de eventos 0x44D000X
(jump table 0x351811D4) que rutea a RUNFN 0x35180a00 / STRIKE1 / STRIKE2 con
[0x39a8]=accion (2=chase,3/4=strike,5=struck) y [0x7c4]=comboIdx. El recovery
(s15/[0x7e0] cycleDelay en 0x3517efba) solo pacea CUANDO viene la decision.
**v45 APLICADO (entitiesmp.dll v44 -> v45, MD5 f8a548a862e61599242dd724db34818e)**:
1. CAVE_C_NDEDUP @ VA 0x359BBC00 (file 0x6EF800, 160B): clon de la variante C
   con el chequeo IsAnimationPlaying OMITIDO (los 2 locks freeze/stun hopGet se
   CONSERVAN retail; SEH omitido estilo CAVE_D; thunks CTString-copy 0x353FD5CC
   / NewClearState 0x353FD9B6 / CTString-dtor 0x354BD8B5; 0.05f como inmediato
   estilo CAVE_A; firma thiscall ret 0x14 identica) => el anim de ataque SIEMPRE
   arranca fresco (NewClearState + add = restart limpio del engine).
2. CAVE_D (lobo v41): su call interno a C (VA 0x359BB4CC) -> CAVE_C_NDEDUP.
   Los 2 sites de golpe del lobo ya no se deduplican (siguen x1.25).
3. CAVE_D_ANGEL @ VA 0x359BBE00 (file 0x6EFA00, ~108B): clon del wrapper D con
   gate [npc+0x38ac]==0x9C; boss => speed=[0x814]xMULT(1.35f, leido del MISMO
   dword de tuneo 0x6EF268 via truco EIP, delta -1973) + C_NDEDUP; NO-boss =>
   pop esi; pop ebp; jmp wrapper D retail (0x35172190) = byte-exacto.
4. 2 sites del boss redirigidos: 0x351A96C7 ('Attack_01') + 0x351A9940
   ('Attack_02') — E8 rel32, mismo tamano.
5. .exp2 header 0x12C00 -> 0x13000; EOF 0x6EF800 -> 0x6EFC00.
NO tocado (documentado): King_Attack sites del boss (0x351a9807/0x351a9a05 —
anim distinto, no hay cross-dedup con Attack_*), Idle/Run de todos, TODOS los
sites D de los retail knights (0x351dc1xx) y del resto del zoo, los deadlines
de golpe [0x39d0] (lobo: 6 refs, 2 sin trazar) / [0x39cc] (boss: 17 refs) —
posible follow-up de hit-timing, y creatures.dat (v39 intacto).
**Verificacion**: estatica 38/38 (caves decodifican lineal; SIN llamada a
IsAnimationPlaying en C_NDEDUP; hopGet x2 conservado; gate 0x9C; delta EIP
resuelve EXACTO; tail-jmp retail; los otros 20 sites D intactos; stores
[0x39d0] intactos; v44 byte-identico; 0 relocs; 0 absolutos) + unicorn 14/14:
**LA PRUEBA A/B DEL FANTASMA** (con IsAnimationPlaying=1: C RETAIL => vt NO
alcanzado [reproduce el bug]; C_NDEDUP => vt alcanzado [lo arregla]); locks
freeze/stun conservados (hopGet=1 => ambos bail); CAVE_D lobo full-path =>
speed 1.25; CAVE_D_ANGEL gate (boss 1.35 / retail dedup intacto); retune live;
regresion v44 (2.0->1.4815/1.6); 8 corridas estables.
**BUGS ATRAPADOS POR LAS BATERIAS (3 en S75!)**: (1) el parche del delta EIP se
aplicaba a una copia bytearray desechable => el archivo salia con disp32=0
(statica lo cazo); (2) la rama retail del CAVE_D_ANGEL saltaba al wrapper D con
+8 bytes de stack (mi prologo push ebp/esi sin deshacer) => el ret del retail
caia a 0x0 (unicorn lo cazo); (3) en las BATERIAS: mocks solapados (ISANIM 23B
no cabia en 0x10; CTCOPY 17B + CTDTOR a 0x10 => el ret 4 quedaba C2 04 FF =
ret 0xFF04!) y el mock de xHoppingMemory::get necesita ret 4 (thiscall 1 arg).
**Install**: repo/entitiesmp.dll = v45; creatures.dat INTACTO (6b176e86).
**Delivery**: RiXGames-BerserkerWolf-PALADIN-FIX-GHOST-v45.zip (v45 + rollback
v44 + LEEME + MANIFEST + memory + scripts s75_*/v45_* + work/s75).
**Pendiente**: test in-game: (1) lobo y paladin sin ataques fantasma (cada
ataque con sonido = con anim y golpe visible); (2) ataque tras ataque (back-to-
back) se ve como golpes rapidos de verdad; (3) retail knights/archangel/
golden-white/diablo sin cambios; (4) stun/freeze sigue bloqueando anims (locks
conservados); (5) estabilidad. On confirmation -> verified entry #8.

## S76 — 2026-12-06 — BETA CLOCK PALADIN (v46-beta): test de la hipotesis del usuario
**User**: probo v45 y el ataque fantasma SIGUE ("sigue causando el problema").
Hipotesis del usuario a testear: el clock de seguridad del estado de ataque
(el SetTimerAfter que v44 sincronizo a len/1.35) es lo que traba el encadenado
— si el clock acaba ANTES de que termine el ataque, la FSM vuelve a Active
antes y encadena mas golpes. Solo PALADIN (el lobo queda en v45).
**DATO CLAVE DEL TEST v45**: el no-dedup de los strike D-plays NO elimino el
fantasma => o los sites que suenan no son los parcheados, o el bloqueo esta en
los locks hopping [0x3920]/[0x3948] (que v45 CONSERVO intencionalmente), o el
fantasma es otra cosa. SIGUIENTES SOSPECHOSOS si el beta falla: (1) census de
PlaySoundA en la region Exp del boss (0x351a9xxx) para confirmar que el sonido
viene de los sites 0x351a96c7/0x351a9940; (2) los locks hopping — test de bypass
para el path de ataque; (3) trace de quien llama los sites D del boss durante
el fantasma.
**v46-beta APLICADO (v45 -> v46, MD5 24f591da46a078e756bf39bf862e600a; MISMO
tamano de archivo, ni el header cambia)**: reescritura IN PLACE del
CAVE_TIMER_ANGEL @ VA 0x359BB800 (file 0x6EF400, 42B -> 63B):
  - gate [ecx+0x38ac]==0x9C intacto (retail knights = retail exacto)
  - timer = len / (MULT x BETA) con DOS fdiv y DOS lecturas EIP:
    deltaM -> 0x359BB668 (el inmediato 1.35f del push en CAVE_ANGEL — el
    MULT compartido anim+timer de siempre, file 0x6EF268) y
    deltaB -> 0x359BB850 (dword NUEVO BETA_CLOCK, file 0x6EF450, = 2.0f)
  - BETA_CLOCK: 1.0 = exactamente v45; 2.0 = clock a la MITAD del anim x1.35
    (37% del retail); 3.0 = un tercio. Editable con hex editor + reinicio (NO
    requiere rebuild). NO poner 0 ni negativo (SetTimerAfter(inf) = traba).
**Verificacion**: estatica 24/24 (diff v45->v46 == solo el bloque del cave +
el dword; deltas EXACTOS; lobo/caves v45/sites/header 0 relocs 0 absolutos) +
unicorn 10/10 (2.0/(1.35x2)=0.7407; BETA=1 -> 1.4815=v45 EXACTO; BETA=3;
MULT+BETA live; retail knight passthrough 2.0 intacto; lobo 1.6 intacto;
regresion ghostfix v45: CAVE_D lobo sin dedup speed 1.25 + CAVE_D_ANGEL boss
1.35 + no-boss dedup retail; 8 corridas estables).
**Delivery**: RiXGames-PALADIN-BETA-CLOCK-v46.zip (v46-beta + rollback v45).
**Pendiente**: test in-game del usuario con BETA=2.0: (1) el paladin encadena
mas golpes sin trabarse? (2) el fantasma desaparece o persiste? (3) el estado
termina "demasiado pronto" (se ve raro/corta el swing)? Con el resultado:
- SI FUNCIONA -> convertir a estable + considerar el lobo.
- SI NO FUNCIONA -> siguiente test: confirmar el origen del SONIDO (PlaySoundA
  census en 0x351a9xxx) + el bypass de los locks hopping para el path de
  ataque del boss.

## S77 — 2026-12-06 — v47: BETA 1.10 (el "poquitin antes") + DATO CONFIRMADO in-game
**User**: probo v46-beta (BETA=2.0): "el ataque termina a mitad del ataque"
= el swing se corto justo a la mitad. LO ELIGIO COMO BUENA SENAL Y ES UN
DATO CONFIRMADO IN-GAME: el estado de ataque muere EXACTAMENTO cuando muere
el ETimer (2.0 => mitad del anim) — la FSM NO espera la completitud del
anim. El clock es el gobernador del fin de estado (prediction v46 verificada).
**MECANISMO QUE ESTO EXPLICA (hipotesis fuerte del porque v44/v45 trababa)**:
en v44/v45 clock == anim EXACTAMENTE (ambos len/1.35). Con cuantizacion por
frames (el anim completa en frames discretos, el timer dispara en segundos
continuos), el timer puede caer 1-3 frames DESPUES de que el anim ya acabo =>
ventana muerta: estado comprometido sin animacion que mostrar => el boss se
queda "parado/caminando" mientras el estado vive => SE TRABA. El fix del
usuario (clock estrictamente < anim) elimina la carrera de raiz.
**v47 APLICADO (v46 -> v47, MD5 c78a19bc86da49e7d1f4f6ed01073d1e; diff = 4
BYTES, solo el dword BETA_CLOCK @ 0x6EF450: 2.0f -> 1.10f)**:
  clock = len/(1.35 x 1.10) = 90.9% del anim x1.35 (margen 9.1% ~ 3 frames a
  30fps). El swing se ve completo (el 9% final es la cola de recovery) y el
  estado se libera ANTES de que acabe el anim => sin ventana muerta.
**Tabla de tuneo (float LE en 0x6EF450)**: 1.00=00 00 80 3F (v45 exacto) |
1.05=66 66 86 3F (margen 4.8%) | 1.10=CD CC 8C 3F (DEFAULT v47, 9.1%) |
1.25=00 00 A0 3F (20%) | 2.00=00 00 00 40 (mitad, el que probo el usuario).
**Pregunta del usuario respondida (vel de ataque)**: NO hace falta escalar el
clock por stat de velocidad de ataque: ya es proporcional a la duracion REAL
de cada swing (len se lee por ataque del modelo) y al MULT de anim (1.35) —
BETA es solo un margen constante. Unico caso borde: la propiedad slow/haste
[0x814] (si el boss es ralentizado por un efecto, el anim se alarga pero el
clock no) — raro; si pasa en el server, hacer que el cave lea [0x814] y lo
pliegue. CONCLUSION DEL USUARIO (correcta): con el clock no-bindante, el
ritmo pasa a controlarlo la vel de ataque / logica de IA del propio juego —
nuestro parche deja de ser el cuello de botella.
**Verificacion v47**: estatica 13/13 (diff==4 bytes del dword; cave intacto
17 insns 2 fdiv deltas exactos; lobo/caves v45/sites/header 0 relocs) +
unicorn 10/10 (baked 1.10: 2.0->1.3468; BETA=1.0->1.4815=v45 EXACTO; retunes
1.05/1.25; retail passthrough; lobo 1.6; ghostfix v45 vivo; 6 corridas).
**Pendiente**: test in-game del usuario con BETA=1.10: (1) el swing se ve
completo? (2) encadena sin trabarse? (3) el fantasma (audio sin golpe)
desaparece? Si el encadenado sigue limitado DESPUES de esto, el limitador es
la cadencia de la IA (think timer / cooldown de ataque / stats de
creatures.dat) — investigacion aparte.

## S78 — 2026-12-06 — v48: ESTRATEGIA CONFIRMADA APLICADA AL BERSERKER WOLF
**User**: "Exitoso. el metodo funciona a la perfeccion" (v47 paladin
CONFIRMADO — entry #10 verificado) + "aplica lo mismo para el berserker wolf".
**v48 APLICADO (v47 -> v48, MD5 aaae85aa3b820bea6f2dee361bf915b5; MISMO tamano
de archivo, ni el header cambia)**: reescritura IN PLACE del CAVE_TIMER_WOLF
@ VA 0x359BBA00 (file 0x6EF600, 42B -> 63B) con la MISMA receta v46/v47:
  - gate [ecx+0x38ac]==0x6A intacto (solo BerserkerWolves; retail knights y
    angel pasan por su propio camino)
  - timer = len / (MULT x BETA) con DOS fdiv y DOS lecturas EIP:
    deltaM -> 0x359BB45C (el dword 1.25f compartido animA+timer del lobo,
    file 0x6EF05C — el MULT de siempre) y
    deltaB -> 0x359BBA50 (dword NUEVO BETA_WOLF, file 0x6EF650, = 1.10f)
  - BETA_WOLF: 1.0 = exactamente v47 para el lobo (len/1.25); 1.10 = clock al
    90.9% del anim x1.25 (el mismo margen ~3 frames confirmado en el paladin).
    Editable con hex editor + reinicio (float LE @ 0x6EF650). NO poner 0.
  - PALADIN: SIN CAMBIOS (BETA angel 1.10 confirmado, @ 0x6EF450 intacto).
**Verificacion**: estatica 18/18 (diff v47->v48 == solo el bloque del cave del
lobo + el dword BETA_WOLF; deltas EXACTOS 0x359BB45C/0x359BBA50; angel
byte-identico; caves v45/sites x6/header 0 relocs 0 absolutos) + unicorn 12/12
(lobo baked 1.10: 2.0->1.4545; BETA_W=1.0->1.6 EXACTO ancla; retunes
1.05/1.25; MULT lobo 2.0+BETA 2.0->0.5; paladin regression 1.3468 intacto;
slot 0x67 passthrough por AMBOS caves; ghostfix v45 vivo; 6 corridas).
**Delivery**: RiXGames-LOBO-PALADIN-CLOCK-MARGIN-v48.zip (v48 + rollback v47
= el confirmado del usuario).
**Pendiente**: test in-game del usuario del LOBO con BETA_WOLF=1.10: encadena
sin trabarse como el paladin? Nota: el lobo tiene 2 estados de ataque (2
sites de timer) y su MULT de animA (1.25) es compartido anim+timer — el
margen BETA solo afecta el clock (el anim queda a 1.25).

---

## S79 — 2026-12-07 — GM SYSTEM RESEARCH + version.dll (Raiber) UNPACKED + GM DLL DESIGN
**User request**: investigate how GM commands work + feasibility of an additional
"GM mode" DLL (auto-inject, give cells, remove room restrictions, spawn
creatures, basic<->super mode switch, everything server commands can't do).
Uploaded: client Bin\version.dll (UPX-packed proxy).

**Fetches (Golden Rule #1)**: V925 repo (2.7 GB, 34,047 files, full serverfiles
pack), openrakion (reference), Serious-Engine API-checked (not cloned; 93 MB,
read-only dictionary already distilled in PROJECT_MEMORY §9).

**version.dll UNPACKED (the big unlock of this session)**:
- It is NOT a stock proxy: it is "Raiber" — RiXGames LLC's own client
  enhancement platform (UPX 3.9x, MSVC 14.44), full sheet in
  memory/DICCIONARIO-RAIBER.txt.
- Unpacked via unicorn emulation (scripts/upx_unpack3.py recipe): the stub
  checks DLL_PROCESS_ATTACH ([esp+8]==1) BEFORE decompressing; API fakes =
  int3 pages + UC_HOOK_INTR; OEP = first block in UPX0. 829,417 blocks.
  The LoadLibrary/GetProcAddress log recovered the original imports (144).
- Raiber architecture (the vehicle the GM DLL will copy): proxy exports ->
  CreateThread(init @0x9120) -> waits for modules -> patches
  KeyHook.dll+0x1090=0xEB (Alt+Tab unlock) -> IAT hooks on Engine.dll/
  EngineGUI.dll/GameMP.dll/UIToolKit.dll + d3d9/d3d8 + reads its INIs
  (RaiberGraficos.ini, RaiberPantalla.ini, RiXLanguage.ini, RiXData.on,
  Filtros\*.hlsl) + P925 UI expansion (23 equipment rows, K925 panel) +
  RAIBER_SEGUNDO_CLIENTE multi-client.
- Cross-validated against openrakion's client-compat doc (same
  version.dll 17-export proxy pattern + KeyHook neutralization).

**GM SYSTEM FULLY MAPPED (server, decompiled source work/s17/decomp)**:
- Authority 1/2/3 in table `user`; GmPermission matrix; chat commands
  /observer, /avanzar (class advance = the basic->super mechanism),
  /aviso, /servidor, /roominfo, /addbot; protocol ops 0x41F060 ServerOpenClose,
  0x429030 SetVars, 0x41F5C0 QueryEntry (room entry bypass, needs Status 5),
  0x429140 GetVars, 0x41F480 SetClientMd5, 0x4283A0 GmOperation (IP-gated,
  subStatus 0x34). Dictionary: memory/DICCIONARIO-GM-COMANDOS.txt.
- Opcode 0x4283A0 matches openrakion's Ghidra ENTRY 0x004283A0 exactly
  (v925 server == openrakion lineage confirmed at protocol level).

**GM DLL DESIGN (LEEME-S79-GMDLL-INVESTIGACION.txt, full blueprint)**:
- Vehicle options: (A) chain-load from Raiber (user may have its source),
  (B) second proxy slot — needs rakion.exe import table (PENDING: user must
  upload rakion.exe/rakion.bin), (C) loader stub.
- Feature matrix mapped to: local client patches (proven v32-v48 entitiesmp
  recipes apply at runtime via VirtualProtect, keeping files/fingerprint
  clean), lobby frame injection (hotkeys for every GM command), in-room
  client-authoritative P2P power (movement/combat/summon datagrams), and
  server-side relaxations (user owns the server).
- MD5 fingerprint risk assessed: file-hash system only -> process-memory
  DLL injection is invisible to it.

**No game files were modified this session. Deliverable = research +
design + dictionaries + memory updates only.**

## S80 — 2026-12-07 — FASE 0 (client) EXECUTED + FASE 1 SOURCE DELIVERED
**User**: delivered the FASE 0 data requested in S79 ("eso son todos los dll
que hay"): rix.exe, Bin.rar (32 DLLs), loose keyhook/shaders/uitoolkit/
version.dll. Repo fetch (rule #1) pulled a new user commit ("aqui no!"):
config/huellas-v925.txt (71 approved fingerprints), live server logs,
version.dll at repo root (same MD5 as client's).
**Restoration**: S79 memory state restored from the S79 zip into repo memory/
(the previous session's zip was newer than the repo copy; CACHE 470L,
WORKLOG 852L) before any new work.
**FASE 0 findings** (full detail: memory/DICCIONARIO-CLIENTE-RIX.txt):
1. Client Bin DLLs == repo-root DLLs BYTE-IDENTICAL (entitiesmp = v48
   AAAE85AA = current patched) => all s65-s78 entitiesmp offsets valid
   client-side; CAPA-A recipes directly reusable.
2. rix.exe = custom v925 "rakion.bin" lineage (PDB C:\Rakion\vs2010\
   Src_patch\Scavenger\Release_RIS\Rakion.pdb; .raib section = Raiber boot
   stub; entry 0x1CAA55; base 0x400000). NOT v258: disassembled the
   openrakion-documented anchors 0x4124A0/0x411760 — code mismatches their
   semantics => openrakion docs transfer as protocol semantics ONLY.
3. 18 imported DLLs; load order ... EntitiesMP(253), GameMP(3), Engine(385),
   MSVCP100, UIToolKit(179), IMM32, Buddy2(1), MSVCR100, VERSION(3).
   PROXY VEHICLE DECIDED: Buddy2.dll (only import slot in Bin\ that Raiber
   never touches; CreateBuddy2 = single export, 1-arg call verified at
   rix.exe:0x4907B9). Install: Buddy2.dll->Buddy2_orig.dll + ours in place.
4. Fingerprint system settled: client's own CMD5CheckSum hashes XFS files
   (per MD5.ini; strings 'CMD5CheckSum XFS : %s'); server Fingerprint925-
   Policy just string-matches the report. => Bin\ DLL changes DO NOT change
   the fingerprint (no re-approval, no client rejection risk).
5. Client API by NAME (engine.dll exports, version-safe): SendChatDataInGame
   (void thiscall (char*,int)) in-match chat; SendChat@CNetworkLibrary
   (lobby, FASE 3); CTString ctor/dtor; CreateEventCreature@CSessionState
   (CPlacement3D&, CTString)->CEntity* = the "throw creatures in maps"
   primitive; CreateMasterGolem; g_Field_Info & _pNetwork & _pRakionBrokerNet
   DATA symbols; IsObserver@FieldInfo; entitiesmp 7053 exports (ESpawnNpc/
   EMapItemSpawnMapNpc/ENetSpawnEntity/ELaunchProjectile family).
   CNet embedded at +0x119C inside CNetworkLibrary (verified at call site
   rix.exe:0x59739C). IAT slots (abs VA): CreateBuddy2 0x5FE010, RecvData
   0x5FE060, SendChatDataInGame 0x5FE094, CreateEventCreature 0x5FE4E8,
   SendToOtherClientReliable 0x5FE4EC, IsObserver@FieldInfo 0x5FE5A0,
   _pNetwork data slot 0x5FE57C.
6. Client-side gates for the GM features: 'ReportUseInvalidCreature'
   (string RVA 0x20070A — creature slot/level validation, FASE 4 must NOP
   the report or use server entitlements); lobby UI/room locks inside
   rix.exe (CRakionChatBox/CRakionWorldNet RTTI — FASE 3 RE target);
   GameGuard dead; 'Quit Rakion due to program damage' self-check strings
   inert in practice (Raiber + v48 run fine).
**FASE 1 delivered as SOURCE** (sandbox has no Windows compiler — verified:
no mingw/wine, no sudo): work/s80/RiXGM/ = rixgm.cpp (455L: buddy2 naked
thunk + null stub, init thread w/ module wait (Raiber pattern), RiXGM.ini
reader, RiXGM.log, name-resolved API table w/ OK/MISSING logging, IAT chat
hook w/ engine.dll-range version gate + CNet capture, F7 announce hotkey
= E2E test of the whole chain, unhook on detach), RiXGM.def (thunk) +
RiXGM-fwd.def (loader forwarder), RiXGM.ini, build-msvc.bat, build-mingw.bat,
LEEME-RiXGM-INSTALAR.txt (2-step install, acceptance criteria, failure
diagnosis, 10-second rollback). Static verification: brace/paren balance,
7/7 baked export names checked against engine.dll, both call-site signatures
disassembly-confirmed, forwarder/thunk dual-build paths documented.
**Delivery**: RiXGames-GMDLL-FASE0-S80.zip (LEEME-S80-FASE0-CLIENTE.txt +
work/s80/RiXGM/* + memory updates). NO game files modified.
**Pendiente**: FASE 1 acceptance test by the user (compile -> install ->
RiXGM.log "fase1 ready" -> in-match chat line logged -> F7 announce visible).
Then FASE 2 (HUD + runtime recipes) / FASE 3 (lobby chat RE in rix.exe +
RecvData opcode logger) / FASE 4 (creature spawn + ReportUseInvalidCreature
neutralization).

---
## S81 — VS 2026 PROJECT FOR RiXGM + PROTOCOL DICT (2026-12-07)
**User request**: "tengo el visual studio 2026... puedes hacer una que use
eso?" — deliver the GM DLL as a VS 2026 IDE project (build by pressing F7,
not by .bat). Repos fetched (rule #1; only local CACHE.md dirty pre-work).
**Verified VS 2026 facts** (web): ships v145 platform toolset = MSVC Build
Tools 14.50+, solution header "# Visual Studio Version 18" (Format 12.00).
**Delivered** (FASE 1 source untouched, byte-identical rixgm.cpp):
- work/s80/RiXGM/RiXGM.sln (VS 18 format, single project, Win32 configs).
- work/s80/RiXGM/src/RiXGM.vcxproj (+ .filters): DynamicLibrary, Win32
  ONLY (game is x86), PlatformToolset v145, /W4, /EHsc, static CRT
  (/MT Release, /MTd Debug), MultiByte, TargetName=Buddy2,
  ModuleDefinitionFile=src\RiXGM.def (thunk mode; fwd.def switchable via
  Linker->Input property, documented), deps only kernel32+user32,
  OutDir=$(SolutionDir)build\<cfg>\, .gitignore build/.
- work/s80/RiXGM/LEEME-VS2026-COMPILAR.txt (Spanish: open sln -> Release
  + Win32 -> Ctrl+Shift+B -> build\Release\Buddy2.dll; requirements,
  v143/v142 fallback if v145 missing, Debug attach notes, troubleshooting).
- LEEME-RiXGM-INSTALAR.txt updated: compile options now C) VS2026 sln
  (recommended) / A) MSVC bat / B) MinGW bat.
**Static validation (19/19 PASS)**: XML well-formed x2, sln<->vcxproj GUID
match, only-Debug/Release-Win32 configs, v145 both cfgs, TargetName=Buddy2,
ModuleDefinitionFile both cfgs, DynamicLibrary, static CRT, def exports
CreateBuddy2 = naked thunk present in source, MSVC-version guards in code
(snprintf + naked x86) fine for v145.
**Knowledge bonus** (this session's decomp dive, FASE 3/4 fuel): full V925
wire protocol extracted from work/s17/decomp + openrakion PacketCrypto ->
new memory/DICCIONARIO-PROTOCOLO-V925.txt (lobby AES key/IV + 12->16 block
layout, client/server frame layouts, seq rule, full opcode table with GM
ops 3/5/8/9/10/11/100 + Authority gates, chat/whisper formats + "/" command
list, UDP static key + CRC16_8005 seal, NPC-create datagram types 33543/44/45
+ MapNpcCreateRequest 33552 layout, UDP handshake 513/514, Huffman on
S->C bodies). Sandbox still has NO Windows compiler (S80 finding stands) —
user compiles in their VS 2026.
**Delivery**: RiXGames-GMDLL-VS2026-S81.zip (sln/vcxproj/filters + LEEME
VS2026 + updated INSTALAR + .gitignore + DICCIONARIO-PROTOCOLO-V925.txt +
CACHE/WORKLOG/LEARNING updates).
**Pendiente**: FASE 1 acceptance on user's machine (now buildable via VS
2026 in 3 clicks); then FASE 2 HUD / FASE 3 lobby chat+frames (dict ready) /
FASE 4 creature spawn (CreateEventCreature by name + 33552 datagram).

---

## S82 — 2026-12-07 — build.bat: ONE-CLICK FULL BUILD AUTOMATION
**User**: "y si pones un bat que haga todo ese operativo de compilacion?..."
— the whole compile operation (find VS -> prepare env -> MSBuild -> DLL) in
one double-clicked .bat; nothing to open, no prompt to launch first.
**Repos fetched (rule #1)**: both clean, no new commits. Memory restored
from the S81 zip (the sandbox recycle wiped work/s80/s81 staging; latest
memory lived inside the delivered zips — extraction order matters: overlay
S80 FIRST, then S81 memory/, else S80's older memory clobbers S81's).
**Delivered**: work/s80/RiXGM/build.bat (NEW, ~180 lines, ASCII+CRLF):
- Flow: arg parse (default Release|Win32; debug | clean | mingw) -> project
  presence check -> env detect (cl+msbuild in PATH = Developer Prompt, skip
  discovery) -> vswhere (component VC.Tools.x86.x64, then any product) ->
  hardcoded scan (folders 18/2026/17/2022/16/2019 x Community/Professional/
  Enterprise/BuildTools/Preview x both ProgramFiles) -> vcvarsall x86 ->
  MSBuild ON RiXGM.sln (never the bare vcxproj: $(SolutionDir) drives
  OutDir=build\<cfg>\) /t:Rebuild /p:Configuration=%CFG% /p:Platform=Win32
  /m /v:m /flp:LogFile=build\msbuild-<cfg>.log -> verify Buddy2.dll ->
  size + MD5 (certutil) -> install hints -> pause only when double-clicked
  (cmdcmdline "/c" probe) -> exit /b RC.
- Toolset resilience: pass 1 = project default v145; on toolset-ish failure
  (findstr gate "toolset"/MSB8036/MSB8022 in the log) auto-retry v143 then
  v142 -> VS 2019-2026 all build WITHOUT editing the vcxproj.
- cmd hygiene: linear goto style (no paren blocks around var sets — parse
  time expansion footgun), set "VAR=val", pushd (UNC-safe), no pipes/parens
  in echo text, `if defined`/`if errorlevel` (live-eval) as the only in-
  block predicates.
- build-msvc.bat -> thin redirector to build.bat (old docs keep working);
  build-mingw.bat hygiene-fixed (was LF + UTF-8 em-dashes in rem; now CRLF
  + ASCII; logic untouched).
- Docs: LEEME-VS2026-COMPILAR.txt rewritten around METODO 1 = build.bat
  (METODO 2 = IDE unchanged); LEEME-RiXGM-INSTALAR.txt compile options now
  0) build.bat / C) IDE / A) redirector / B) MinGW; vcxproj + filters list
  ..\build.bat (visible in Solution Explorer).
**Verification (28/28 PASS, scripts/s82_verify.py)**: ASCII+CRLF on all 3
bats; goto/call label resolution (18 labels / 33 gotos / 8 calls); XML
well-formed vcxproj+filters; sln<->vcxproj GUID match; Win32-only configs;
v145/TargetName=Buddy2/def/MT assertions; msbuild-on-sln; rixgm.cpp byte-
identical to S80 (md5 9836acc5437d6fc213f1354f73143633). Sandbox still has
NO cmd.exe/MSVC (S80 finding stands): the bat's runtime behavior lands on
the user's VS 2026; every interface it chains (vswhere/vcvarsall/msbuild
switches) is documented-stable, and the code it compiles is the same
rixgm.cpp the S80 static analysis validated.
**Delivery**: RiXGames-GMDLL-BUILD-BAT-S82.zip (LEEME-S82 + build.bat +
build-msvc.bat + build-mingw.bat + 2 LEEME + vcxproj/filters + memory
updates; new/modified files only). NO game files touched; rixgm.cpp
untouched.
**Pendiente**: user acceptance — double-click build.bat on their VS 2026 ->
build\Release\Buddy2.dll + MD5 on screen; then FASE 1 install test
(RiXGM.log "fase1 ready" -> in-match chat line -> F7 announce); then
FASE 2 HUD / FASE 3 lobby chat+frames / FASE 4 creature spawn per S81 plan.

---

## S83 — 2026-12-07 — C3865 FIX: MSVC refuses __thiscall on free functions
**User**: build.bat on their VS 2026 failed: rixgm.cpp(224,26) error C3865
"'__thiscall': solamente se puede utilizar en funciones miembro nativas".
First REAL-compiler run of the S80 source (S80-S82 were static-verified
only — the oracle finally spoke).
**Root cause**: Hook_SendChatDataInGame was declared `static void
RIX_THISCALL ...(...)` — a FREE function. MSVC allows __thiscall ONLY on
native member functions; on FUNCTION POINTER types it is legal since
VS2015 (proof: the line-91 typedef produced no error, only line 224 did).
**Fix (+29/-3 lines, 4 surgical hunks, nothing else touched)**:
1. Hook redeclared with the canonical thiscall-hook trampoline:
   RIX_HOOKCC = __fastcall (MSVC) / __attribute__((fastcall)) (MinGW)
   + dummy 2nd parameter (void* /*edx*/). ABI identical to the thiscall
   slot the game calls: ECX=self (fastcall arg 1), EDX=scratch (arg 2,
   thiscall callers never set it), text/flag on stack, callee-cleans
   both conventions ("ret 8"). Works on MSVC AND MinGW x86.
2. RIX_THISCALL macro now documented as FUNCTION-POINTER-TYPES-ONLY
   (long comment: the C3865 rule + why line 91 is legal).
3. #define _CRT_SECURE_NO_WARNINGS 1 before includes (fopen/strncpy
   C4996 noise at /W4 silenced; no /WX in the vcxproj — never an error).
4. Header comment "Fix S83" note.
**Verification**: scripts/s83_verify.py 25/25 (brace/paren balance, ZERO
__thiscall-on-free-function left, exact trampoline signature, pass-through
call (self,text,flag) intact, diff-vs-S80 removals == exactly the 3
replaced lines, 7/7 engine.dll symbol names, thunk/stub/SEH/IAT constants
intact). NEW capability: g++ -fsyntax-only + scripts/winstub/windows.h +
sed-transform of __try/__except = real-compiler parse on Linux (exit 0,
-Wall -Wextra clean apart from expected x86-attribute-ignored warnings on
x64). Still NO MSVC in the sandbox — the user's VS 2026 is the oracle.
**Known limitation registered**: the MinGW path CANNOT compile rixgm.cpp
as-is: GCC has no MS SEH (__try/__except in SendInGameChat, S80 legacy;
the naked thunk is already _MSC_VER-guarded). User is on MSVC v145, so
the fallback stays dormant — guard it with #if defined(_MSC_VER) before
ever relying on build-mingw.bat.
**Delivery**: RiXGames-GMDLL-C3865FIX-S83.zip (src/rixgm.cpp + 2-line fix
in LEEME-VS2026-COMPILAR.txt + LEEME-S83-C3865-FIX.txt + scripts/
s83_verify.py + scripts/winstub/windows.h + memory updates). NO game
files touched; .sln/.vcxproj/.def/.ini/build.bat untouched.
**Pendiente**: user re-runs build.bat -> build\Release\Buddy2.dll (MD5 on
screen) -> FASE 1 acceptance (RiXGM.log "fase1 ready" -> in-match chat
line logged -> F7 announce visible) -> then FASE 2 HUD / FASE 3 lobby
chat + frames (protocol dict ready) / FASE 4 creature spawn.

---

## S83b — 2026-12-07 — USER BUILD VERIFIED + DLL identity (no code changes)
**User**: uploaded 2 DLLs asking "con el buddy2 ya tengo los comandos gm?"
  upload/Buddy2.dll  130560 B md5 7fe149cd17a3a4f7b03294d22cd5b251
  upload/buddy2.dll  189440 B md5 30aa9ac4468cc32f756593470a5d4a5c
**Identification (pefile, scripts/s83b_identify.py)**:
- Buddy2.dll (UPPERCASE) = THE USER'S RiXGM BUILD: link time 2026-12-06
  21:41 UTC (one minute after the S83 zip landed), x86, exports
  CreateBuddy2 BY NAME, imports ONLY kernel32(82)+user32(1) exactly per
  the S81 vcxproj, sections .text/.rdata/.data/.fptable/.rsrc/.reloc,
  ALL FASE-1 markers present (RiXGM.log/.ini, Buddy2_orig.dll,
  "[RiXGM] modo GM activo", "fase1 ready", "ingame-chat",
  "buddy_orig loaded").  => C3865 FIX CONFIRMED WORKING: FASE 1 IS
  COMPILED. S83 acceptance step 1/4 DONE (compile).
- buddy2.dll (lowercase) = the ORIGINAL game DLL (link 2012-11-07,
  WS2_32 x23 imports = buddy chat networking, zero RiXGM strings).
**Answer given**: NO GM commands in FASE 1 — it is the FOUNDATION (chat
hook + logging + CNet capture + F7 announce hotkey). GM commands =
FASE 2 ("/rix ..." command parser on the working hook), FASE 3 (lobby
chat/frames), FASE 4 (creature spawn). Quick-win told to user: the
server already parses "/" chat commands with NO dll needed (/observer
/observador /spectator /avanzar /aviso /servidor /roominfo /addbot) —
requires DB user.Authority + server ini [GM] Enabled=1 (dict lines
77-82, 100-108).
**Pendiente**: FASE 1 in-game acceptance steps 2-4 (install: original ->
Buddy2_orig.dll + build Buddy2.dll + RiXGM.ini in Bin\; RiXGM.log
"fase1 ready"; in-match chat line logged; F7 announce visible). Then
FASE 2 command parser.
**Delivery**: RiXGames-GMDLL-BUILDOK-S83b.zip (memory only — no code,
no game files).

---

## S83c — 2026-12-07 — user fear "I lose the chat?" -> doc gap fixed (no code)
**User**: "espera!! pero si el buddy chat... eso es el chat del juego. Si eso
lo descompone no podre usar el chat no?" — fear that the Buddy2 proxy kills
the game chat. Answered NO with the S80 design facts; the doubt revealed a
documentation gap: LEEME-RiXGM-INSTALAR.txt explained the mechanics but not
the TWO-CHAT distinction upfront.
**Fix**: new section "NO PIERDES NINGUN CHAT - POR QUE" at the TOP of
LEEME-RiXGM-INSTALAR.txt (right after QUE ES ESTO): proxy vs destructive
replacement, jmp pass-through to Buddy2_orig.dll, the two chats (buddy
social -> Buddy2.dll proxy; MATCH chat -> CNet::SendChatDataInGame in
engine.dll, NOT Buddy2 at all — hook is pass-through observe+forward),
safety nets (missing orig => only buddy window dies, 10-s rollback,
zero disk modifications). No code changed.
**Lesson**: install docs for game-modding tools must preempt the #1 fear
("will this break my game?") BEFORE the steps; mechanics sections alone
do not reassure.
**Delivery**: RiXGames-GMDLL-CHAT-DOC-S83c.zip (LEEME-RiXGM-INSTALAR.txt +
memory). NO code, NO game files.

## S84 — FASE 1 CRASH SOLVED: rix.exe self-integrity exit-guard
**User report**: installed the compiled Buddy2.dll (+ original renamed to
Buddy2_orig.dll) -> "se cierra de una el juego" (instant close, no dialog).
Also asked whether GM commands live client-side with server validation.

**Root cause (100% static-RE verified, no Windows needed)**:
rix.exe has a live CMD5CheckSum self-integrity system: checker fn 0x43EA10
MD5s Bin\ DLLs + XFS files against a baked .rdata table (Bin\Buddy2.dll ->
expected MD5 A03A9A44...); six call sites (0x426A4D/0x4273E3/0x42A0EC/
0x42A6FF broker-login + 0x589866/0x59E8C3 startup-init) compare the result
and kill with SILENT MSVCR100!exit(1) (0x426A8B-91; second gate 0x426AA6 via
0x43F2B0). Replacing Buddy2.dll trips it. The "IAT Check - 0x00400000/1"
strings turned out to be save.dat/rakion.bin EXISTENCE checks (MessageBox +
exit), not anti-hook; NO anti-IAT-hook check exists (Raiber's .raib call
redirect survives). FASE-1 loader mechanics were perfect: rix.exe imports
CreateBuddy2 BY NAME (IAT 0x5FE010), original exports ordinal 1 by name,
call site 0x4907B9 is cdecl 1-arg (caller cleans at 0x4907D2), nobody else
imports Buddy2.dll, original has no self-load strings xrefs.

**Fix delivered (S84)**: integrity exit-guard in rixgm.cpp — installed in
DllMain (guaranteed before any check runs): rix.exe IAT slots 0x5FEE98
(exit) / 0x5FED04 (_exit) -> Guard_exit/Guard_uexit; non-zero code = log
caller VA + RETURN (the check's success path continues); zero = forward to
the real CRT (normal shutdown intact). Install is build-verified (slot must
equal GetProcAddress(crt,"exit")) and has an ini kill-switch
([integrity] exit_guard). RiXGM.ini gained the [integrity] section.
Verification: scripts/s84_verify.py 23/23 (guard + full S80-S83 regression
+ g++ -fsyntax-only; winstub extended with GetModuleHandleExA).
RE toolkit saved: scripts/s84_client_scan.py + s84b/c/d/e/f/g.py.
Memory: DICCIONARIO-CLIENTE-RIX.txt §12 (full integrity map), CACHE.md §15,
LEARNING.md S84.

**Also answered**: GM commands are SERVER-side (user.Authority in DB +
[GM] ini + GmOperationAllowedIps); like /observer, the client just sends
chat text. The DLL (FASE 2 /rix) will be a command launcher/QoL, not a
power source; server-side "/" commands work TODAY without any DLL.

**Next**: user rebuilds (build.bat), reinstalls, expects either a clean
start or RiXGM.log lines "integrity-guard: exit(1) intercepted, caller
0x...". If login is rejected by the fingerprint policy ->
.\servidor.ps1 approve-fingerprint <md5>. THEN FASE 1 acceptance steps
2-4 (chat log line + F7) -> FASE 2 (/rix parser on the existing hook).

## S85 — 2026-12-07 — "me saco apenas entre a la seleccion" SOLVED (3 root causes)
**User report**: S84 build installed, game reaches the server/character
selection and closes. RiXGM.log (uploaded) shows: FASE-1 init perfect in
every run, exit-guard ON, exit(1) intercepted at caller 0x426AAE (kill #2,
once, exactly at selection time), and — the smoking gun —
"buddy_orig MISSING / buddy_orig=0x00000000" in EVERY run.

**Root causes (all verified by fresh static RE, scripts s85*.py)**:
1. INTEGRITY KILL (real): the "second check" 0x43F2B0 (called at all 4
   broker-login connect sites 0x426A9D/0x42753C/0x42A24C/0x42A857; body
   spans 0x43F2B0..0x440B2C, plain ret, ecx=checker obj) builds 18
   {full-path, expected} pairs from the baked .rdata table
   (file 0x201274..0x201704) and hands them to verdict 0x43DF00.
   0x43DF00 walks the 0x38-byte pairs: 0x43DCD0 MD5s the file on disk
   (CreateFileA/GetFileSize/malloc/ReadFile; missing file -> empty string
   -> also fails) and compares via 0x440BE0 strncmp + length equality.
   ANY mismatch -> AL=0 -> caller does push 1; call [exit] (0x426AA8).
   THE OBFUSCATION (solved live): expected = swapTuples(baked) where
   swapTuples swaps s[i]<->s[i-2] for i=2,5,8..<32 (an INVOLUTION).
   PROOF: swapTuples("A03A9A44CC8623C57F9567435A0A4D5C") ==
   30AA9AC4468CC32F756593470A5D4A5C == MD5(user's original buddy2.dll).
   So the original always passed; our compiled DLL (7FE149CD...) never.
   (This also closes the S83b open question: the user's 2012 buddy2.dll
   IS the expected file — the table entry was simply obfuscated.)
2. S84 GUARD ABI BUG: the guards were __cdecl and RETURNED from a call
   site compiled as noreturn (`push 1; call [exit]`, caller never cleans)
   -> every swallow left ESP 4 bytes short for the rest of the connect
   function. Guards are now __stdcall (ret 4) -> swallowed kill returns
   with the stack exactly as the pass path expects.
3. BUDDY_ORIG NEVER LOADED: bare-name LoadLibraryA("Buddy2_orig.dll")
   searches the EXE dir/CWD, not necessarily our DLL's folder ->
   CreateBuddy2 fell back to the NULL stub -> buddy object NULL ->
   crash at the buddy UI init (selection/lobby). Now loaded by FULL PATH
   derived from our own module (GetModuleFileName + LoadLibraryExA +
   LOAD_WITH_ALTERED_SEARCH_PATH), with GetLastError logged, and the
   naked thunk logs when CreateBuddy2 is invoked without the orig.

**The S85 FIX (rixgm.cpp, version 1.1-fase1)**:
- PRIMARY — honest pass: at DllMain (before any check can run) rewrite
  the 32 baked chars at rix.exe VA 0x60136C with
  swapTuples(MD5(our own file on disk, uppercase hex)). The embedded
  RFC-1321 MD5 is compiled+verified against Python hashlib (44/44 checks
  in scripts/s85_verify.py, incl. padding edges 55..65/127/128 and a
  chunked file hash). Verified-then-written: retail baked value + the
  "Bin\Buddy2.dll" path string at 0x601390 are content-checked first;
  build mismatch -> SKIPPED + logged (guard still covers). Ini gate
  [integrity] patch_buddy2_hash=0. Rebuild-proof (self-hash at runtime).
  Memory-only: disk MD5s unchanged, huella unchanged (it hashes the 9
  name-only DLLs + XFS, not this 18-entry table) — no server approval.
- Guard ABI fix (above), orig path fix (above), NULL-stub logging thunk,
  version bump, winstub extended (CreateFileA/ReadFile/LoadLibraryExA/
  GetLastError), s85_integrity_deep/b/c/d/e/f/g/h/i.py RE toolkit saved.

**Corrected S84 map (the dictionary §12 had wrong function spans)**:
0x43EA10 = the FINGERPRINT/huella builder (9 name-only DLLs + XFS),
span ~0x43EA10..0x43F2AF; 0x43F2B0 = the file-hash check (18 entries,
span 0x43F2B0..0x440B2C, ends `ret`); 0x43DF00 = the verdict
(thiscall, ret 4, resets obj+0x54=0 on the pass path); 0x43DCD0 = the
per-file MD5; 0x43E4B0 = the swapTuples expected transform;
0x440BE0 = strncmp helper; 0x441D20 = pair-list push (0x38 stride).

**Next**: user rebuilds (build.bat), reinstalls (Buddy2_orig.dll next to
the new Buddy2.dll), expects in RiXGM.log: "integrity-hash: ... patched"
+ "buddy_orig loaded: CreateBuddy2=0x..." and NO exit(1) at selection.
Then FASE 1 acceptance (in-match chat line + F7 announce) -> FASE 2.
**Delivery**: RiXGames-GMDLL-SELECTIONFIX-S85.zip (rixgm.cpp + RiXGM.ini +
LEEME-S85-INSTALAR.txt + WORKLOG; memory updated in repo).

## S86 — 2026-12-07 — FASE 2: the /rix COMMAND CONSOLE (delivered, pending in-game test)
**User message**: "ok funciono la fase 1 podemos ir a la fase 2" (S85 build works:
no crash at selection, FASE 1 chat hook + F7 announce accepted).

**RE performed (server decomp, feeds the design + docs)**:
- Op_FieldChat (WorldHandlers.cs, opcode 71 = THE consumer of our hooked
  client path SendChatDataInGame): parses slash commands IN-MATCH:
  /observador|/observer|/spectator -> ToggleGmObserver (user.IsGm);
  /aviso -> notice as player (Authority>=2); /servidor -> notice as server
  (Authority>=3); /addbot <facil|...|count>; else IsSlashCommand(text)
  -> STARTS WITH '/' = SILENTLY DROPPED (return, no broadcast, no error).
  Guards: GameText.ByteCount>=129 -> Disconnect(128); user.Status must be
  2..3 else Disconnect(127); ModerateChat filter.
- Op_ChannelChat (opcode 34, lobby/channel): /roominfo, /avanzar, /aviso,
  /servidor, /addbot + same IsSlashCommand swallow.
- IsGm => Authority > 0 (DB user table); GmAuthorization.IsAllowed:
  auth>=1 read/query, >=2 notice+write, >=3 server-notice/lock; gated by
  worldserver.ini [GM] Enabled + GmOperationAllowedIps (WorldConfig.cs 296-300).
- KEY ARCHITECTURE FACT: client-swallowing "/rix ..." is EXACTLY what the
  server does with unknown "/" lines anyway -> zero interference, the /rix
  prefix can never collide (it is dropped server-side if it ever leaks).

**The FASE 2 build (rixgm.cpp 1.2-fase2)**:
- Parser: pure block RIX_CMD_PURE_BEGIN/END (RixCmdLine{cmd[24],rest[224]},
  RixLowerAscii, RixEqI, RixParseLine: case-insensitive prefix, whole-token
  boundary ("/rixfoo" is not ours), leading blanks tolerated, RAW rest
  bytes preserved) — extracted VERBATIM by scripts/s86_verify.py and unit
  tested on Linux (18 vectors: boundaries/case/tabs/overflow-23-cap/
  rest-223-cap/raw-rest).
- Dispatch RixTryCommand runs FIRST in the hook: consumed lines never call
  the original send (server never sees them); every command logged as
  "rix-cmd: ...". Commands: help|ayuda, ver|version, status|estado, echo,
  announce|anuncio, f7 <texto> (sets+persists announce_text via
  WritePrivateProfileStringA), repeat <1-5> <texto>, log on|off|si|no,
  reload|recargar, macros, m1-m5, unknown -> help hint. Bare "/rix" = help.
- Feedback: RixReply("[RiXGM] %s", ...) via the VERIFIED SendInGameChat
  path (same as F7; server echoes it back as room chat). body[112]+line[128]
  keeps every line <= 120 bytes (server Disconnect(128) at 129+; cap also
  enforced in SendInGameChat for announce/repeat/macros).
- Hardening: hook pass-through now falls back to g_pfnOrigIatChat if
  GetProcAddress failed (never a NULL call); CNet instance refreshed on
  every hook call (was capture-once); g_bHashPatched captured for status.
- ini: [commands] enabled/prefix (default /rix, case-insensitive, <=23
  chars) + [macros] m1..m5 (<=95 bytes each, sent raw by /rix mN). All
  rixgm.cpp literals + RiXGM.ini now pure ASCII (6 FASE-1-era em dashes
  in log literals replaced with '-'; em dash in MSVC-without-/utf-8
  sources = CP1252 mojibake).
- Scope documented: IN-MATCH chat only; lobby chat = FASE 3. /rix is a
  client-side QoL console, NOT a GM power source (server validates
  Authority/[GM]/AllowedIps; /observer /aviso /servidor /addbot work
  TODAY from a GM account with zero DLLs).

**Verification: scripts/s86_verify.py 40/40 ALL PASS** (structure, ASCII,
pure-block unit tests, MD5-vs-hashlib regression, S84/S85 structure
regression, g++ -fsyntax-only full file with winstub; winstub gained
WritePrivateProfileStringA).
NOTE (tooling): the sandbox Python changed since S85 (3.12.16) — the
s85-style f'{bal["("]}' lines broke (my own typo'd variant
f'{bal["("}' missing the ']' exposed how brittle those are; all such
checks rewritten as % formatting and moved to `src` — the S85 habit of
searching string content in the string-stripped `code` variable was a
latent bug class, now corrected).

**Delivery**: RiXGames-GMDLL-FASE2-S86.zip (rixgm.cpp + RiXGM.ini +
LEEME-S86-INSTALAR.txt + memory + s86_verify.py + winstub).
**Next**: user rebuilds (build.bat), in-match acceptance: /rix ver ->
"[RiXGM] 1.2-fase2 ..." line in chat; /rix echo hola; /rix m1; /rix
status; RiXGM.log "rix-cmd:" lines. Then FASE 3 (lobby SendChat hook ->
/rix works in channel too + gmkeys) or FASE 4 (creature spawn).

## S87 — 2026-12-07 — FASE 2 display bug SOLVED: SendChatDataInGame is TRANSMIT-ONLY (delivered 1.3-fase2b)
**User report**: "aparece en el log pero no en el juego" (RiXGM.log
attached: /rix ver|echo|help all ran, "send-chat ok" logged, nothing in the
chat window; F7 announce same).

**RE performed (engine.dll repo copy AE5791BC == user's live DLL, 6 scripts
s87_engine_chat_re / s87b_deep_branches / s87c_pcm_xrefs / s87d_pcm_
semantics / s87e_strings_refs / s87f_callers / s87g_shell_decl)**:
1. CNet::SendChatDataInGame (export RVA 0x117A30) FULLY disassembled:
   builds CNetMessage [mySlot(1, FieldInfo+0x75E6)][flag(1, arg2)]
   [len(1)][text]; branch A: if global 0x3630FEC0->[0x28]!=0 (server link
   present) -> fn 0x361D8560(this, 0x30E, msg) wraps [type:2][payload] and
   ships it through a VIRTUAL comm interface (broker relay, type 782); then
   fn 0x361D8670(slot) = FieldInfo->slots[slot].0x179 -> if !=0 RETURN
   (relay-only mode). Branch B: P2P loop over FieldInfo->slots
   (+0x142, stride 0x5D5, 20 slots) state==3 -> CNet::SendData_Unreliable
   per slot, EXPLICITLY SKIPPING MY OWN SLOT. => TRANSMIT-ONLY: never draws
   anything locally; your own typed line is drawn by the rix.exe chat box.
   THE root cause of the invisible replies (tested alone -> nobody drew them).
2. CSessionState::PrintChatMessage
   (export ?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z RVA
   0x122B50) FULLY decoded: void __thiscall (DWORD mask, CTString& sender,
   CTString& text) ret 0xC; 'this' NEVER read (no ecx save, no member
   access); mask==0 -> line=sender verbatim, mask!=0 -> append
   GetPlayerName of every player with bit i set (", " separated, global
   0x363316A8 +0x18 array, stride 0x100). Then: g 0x36331844
   (shell "user CTString cmd_strChatSender") = dup(line); g 0x36331848
   ("user CTString cmd_strChatMessage") = dup(text); if cmd_cmdOnChat
   (persistent shell CTString at 0x3633184C) != "" -> _pShell->Execute
   (it); if text != "" -> CPrintF("%s: ^o^cFFFFFF%s^r\n", sender, text);
   g 0x3633173C (line counter)++. Engine chat display = shell symbols +
   cmd_cmdOnChat + console line. Declared at engine init 0x36107B56
   ("persistent user CTString cmd_cmdOnChat;").
3. Server cross-check: Op_FieldChat BroadcastField(71, [seat][CString])
   has NO 'except' -> includes the sender (so echo-dedup theory is not
   needed: the missing display is fully explained by transmit-only).
4. No module imports PrintChatMessage (engine internal indirect or dead
   in retail; Rakion UI likely draws received opcode-71 frames itself via
   FieldInfo::GetCharacterName import 0x5FE084). CPrintF exported
   (?CPrintF@@YAXPBDZZ) and imported by rix.exe 0x5FE588 + entitiesmp +
   gamemp + gameguimp = the classic console path.

**The fix (rixgm.cpp 1.3-fase2b)**:
- NEW display half: RixPrintLocal(sender, text) -> builds the two CTStrings
  with the exported ctor (??0CTString@@QAE@PBD@Z, dtor ??1...), calls
  PrintChatMessage(cnet-as-dummy-this (unused by RE), mask=0, sender, text)
  under SEH, CPrintF fallback on SEH/missing. NOTHING transmitted: the
  line exists only on the GM's screen.
- RixReply -> RixPrintLocal("[RiXGM]", body): ALL console replies local.
- SendInGameChat: flag now g_dwChatFlag (mirrors the last REAL flag seen
  by the hook, default 1 - the value every observed real line uses; the
  flag travels inside the datagram). Announce/repeat/macros/F7 still
  transmit + echo locally ("anuncio"/"repeat"/"macro" sender, ini
  [commands] echo_local=1).
- /rix test NEW: one line per path (PrintChatMessage / CPrintF / field
  transmit) for field diagnostics.
- ini [commands] local_print=1 (kill switch -> CPrintF) + echo_local=1.
- API table now STORES CTString ctor/dtor (was NULL/NULL logged-only) +
  PrintChatMessage + CPrintF; ready log line prints localPrint state.

**Verification: scripts/s87_verify.py 45/45 ALL PASS** (structure, ASCII,
pure-block 17 vectors regression, S85 MD5 regression, S84/S85 structure,
g++ -fsyntax-only winstub). Winstub synced from the S86 delivery (repo copy
had missed WritePrivateProfileStringA).

**Delivery**: RiXGames-GMDLL-FASE2B-S87-DISPLAYFIX.zip (rixgm.cpp +
RiXGM.ini + LEEME-S87-INSTALAR.txt + s87 RE/verify scripts + winstub +
memory).
**Next**: user rebuilds (build.bat), in-match: /rix test (expect the 2
local lines IN THE CHAT WINDOW + TX in the log), /rix ver, /rix announce
with a 2nd account to confirm the broadcast, then FASE 3 (lobby SendChat)
or FASE 4.

---

## S88 — display round 2: measure the console, verify every print (2026-12-07)

**User feedback**: v1.3 log uploaded ("aqui esta"): 4x "local-print ok
(PrintChatMessage)" + zero visible effect. The PCM call runs, nothing
shows. Needed the REAL display source.

**RE (engine.dll + gamemp.dll + rix.exe, scripts s88a..s88i)**:
1. In-match chat box = ENGINE CONSOLE mirror. gamemp.dll's ChatWindow
   (RTTI .?AVChatWindow@@, csComponent/UIToolKit base — vtable 0x100452BC,
   COL 0x1004BAE4, VA-style RTTI) renders CON_GetLastLine(i) lines with
   CDrawPort::PutText (renderer 0x1000CAA0: state machine on
   [game+0x28], "ETRSsay: " input line + history loop; fader 0x1000D0A0
   uses CON_NumberOfLinesAfter; "Croteam Messenger" MP HUD 0x1001C440).
   Renderers are VIRTUAL (no direct callers) — called via the UIToolKit
   component tree.
2. CPrintF (engine+0x2DDC0): formats then _pConsole->AddString — with a
   HARD NULL GATE at engine+0x2DDE3: _pConsole==NULL -> silent no-op.
   All CON_* APIs null-guard too (CON_GetLastLine -> "", NumLinesAfter
   -> 0). => "runs fine + never shows" is the exact signature of a dead
   console. Engine init CREATES the console (mov [0x3631DC9C],eax at
   engine+0x920C; also Initialize call +0x2DE90; shutdown nulls it at
   engine+0xA2F8) — so the live value decides, not the statics.
3. CConsole::AddString (engine+0x2DC70): single-lock, log mirror at
   0x3631DCA0/0x3631DCA8, printf when dedicated, char-by-char copy into
   the line buffer with \r\n splitting (NewLine 0x3602DBF0), and an
   optional print CALLBACK at 0x3631DCA4.
4. gamemp shell commands: Say(CTString)@0x1000F4B0 = SayFromTo(-1,-1,
   text)@0x1000F4D0 -> both are _pNetwork->SendChat(from,to,text) thunks
   (IAT 0x1003F2E0) — TX, not display. GetLanguageStr imported from
   EntitiesMP (language table, "ETRS..." keys); rix.exe 0x4B17C0 uses
   GetLanguageStr(0x30E) — the "0x30E" there is a language ID, NOT the
   chat opcode (the real 0x30E is pushed by SendChatDataInGame at
   engine+0x36117AF9 only).
5. InfoMessage (engine+0x319D0): VPrintF -> CPrintF("%s\n") +
   MessageBoxA(NULL, text, Translate("ETRSInformation"), 0x12040) — a
   real windows popup + console line. WarningMessage@0x31920 similar.
6. CON_GetLastLine@0x2DAD0: cdecl, CTString by value (sret first), iLine
   0=newest; CConsole::GetLastLine@0x2D9A0 reads the ring buffer, returns
   StringDuplicate (caller owns -> CTString dtor).
7. Nobody imports/calls PrintChatMessage (engine+rix+entitiesmp+gamemp
   scanned: no IAT import, no E8, no GetProcAddress string) — the
   received-chat caller is presumably UIToolKit.dll (NOT in repo) which
   also owns csComponent. => requested the user's Bin\UIToolKit.dll for
   S89 if the console turns out dead.
8. rix.exe imports CPrintF@0x5FE588 (63 debug call sites), CTString::
   PrintF@0x5FE52C, WarningMessage@0x5FE31C, CreateMasterGolem,
   CSessionState::HandleMessage@0x5FE08C — game-mode glue lives in the
   exe; golem strategy notices are exe-initiated TX through the same
   SendChatDataInGame (that's the "Let's move to our territory..." line
   the hook sees — NOT an echo of anything).

**Fix (rixgm.cpp 1.4-fase2c)**:
- API table + _pConsole exported global read at init (LIVE value logged:
  "console ALIVE" / "NULL -> CPrintF no-op, display dead").
- RixConsoleGetLine/RixLogConsoleState/RixConsoleHasText: SEH-guarded
  console introspection (CON_GetLastLine 0..1, CON_NumberOfLinesAfter
  3600s/5s, cmd_cmdOnChat probe at engine+0x33184C — the PCM shell
  trigger; if the UIToolKit chat registered a feed we SEE the command
  string in the log).
- RixPrintLocal self-verifies: after PCM, re-reads the console and logs
  "local-print VERIFY: line IS/NOT in the engine console".
- /rix test battery T0..T3 (PCM, CPrintF direct, InfoMessage popup
  hammer, TX) with console dumps around it; /rix con dumps 6 lines;
  /rix status shows console health; help updated.
- Hook logs the caller return address per ingame-chat line (chat-box
  site vs golem sites); RIX_RETADDR macro moved to the top (was S84
  section), no duplicate defines.
- New ini comments only (no new keys).

**Verification: scripts/s88_verify.py 31/31 ALL PASS** (structure, new
symbols/table slots, live-read code, self-verify strings, T0..T3
battery, /rix con, caller logging, ASCII, pure-block S86 regression
vectors, S85 MD5 regression, g++ -fsyntax-only with winstub extended
with an SEH __try/__except shim — synced to both winstub copies).

**Delivery**: RiXGames-GMDLL-FASE2C-S88-DISPLAYDIAG.zip (rixgm.cpp +
RiXGM.ini + LEEME-S88-INSTALAR.txt + s88 RE/verify scripts + winstub +
memory).
**Next**: user runs /rix test (watch for the T2 popup) + /rix con, sends
RiXGM.log (and ideally Bin\UIToolKit.dll). Decision tree: console ALIVE
+ VERIFY=IS -> render-side fix (UIToolKit chatbox analysis); console
NULL -> create/console-alternative route via UIToolKit's own chat
component.

## S89 — FASE 3 COMPLETE: /rix in lobby+room, GM hotkeys (delivered 1.5-fase3)

**User message**: "Fue exitoso funciono aparece un mensaje emergente de
windows que sale lo de que esta funciono. podemos ir a la fase 3" — FASE 2
ACCEPTED (the T2 InfoMessage popup "el display del motor funciona" = the
display pipeline proof). User also uploaded Bin\UIToolKit.dll as requested
in S88 (analyzed this session, see RE note 7) + the 1.4 log (console ALIVE
in-game: _pConsole=0x053FA4E0; T1 CPrintF line " el display del motor
funciona" landed in the console; the T0/T3 PCM VERIFY "NOT in console"
lines were a false-negative of the S88 verify probe — the /rix con dump
showed PCM's own "[RiXGM]: ^o^cFFFFFF..." lines IN the console, so PCM
worked all along and the in-match chat box mirrors it).

**RE performed (rix.exe BAE5928C..., full lobby stack, ~19 scripts
s89a..s89q under work/s89/)**:
1. rix.exe does NOT import SendChat@CNetworkLibrary — the lobby/world
   protocol is INTERNAL to rix.exe. WS2_32 imports: send 0x5FF2A4, recv
   0x5FF2D4, connect 0x5FF2C8, socket 0x5FF2C4.
2. AES KEY FOUND IN THE CLIENT: built on the stack at 0x45F5A1 inside the
   net-init 0x45F570 — dwords 0x12a52a9f/0x2aebe6b/0x7ee8c1fc/0x7dd52476 =
   EXACTLY the v925 session key (9F 2A A5 12 ... 7D), IV push 0xC47F. A
   SECOND key 80 7B 0C DD C3 87 D2 57 1D 1F 1A D0 52 90 2E 99 (IV
   0x1A7C9) is set up into obj+0x22CEC but never referenced by .text
   (dead/alt path). World-net object: ptr 0x685320, SAME object stored at
   0x68B698 as the UI/net handler, vtable 0x600804 (ctor 0x426570 at
   rix.exe:0x59300C malloc chain). Fields: +0x22CF4 socket, +0x22CEA seq
   (u16), +0x22CF0 crypto ctx (enc AND dec), +0x22CEC ctx2, +0x22CF8 /
   +0x22D10 critical sections, +0xECE6 send ring (0xA000) with wIdx
   +0x22CE8 / rIdx +0x22CE6, +0xACDC/+0xACE0 RX frame queue.
3. THE LOBBY SENDER: 0x45F710 SendEncrypted(this, packet[u16 opcode
   first], plainLen, seqMode, logFlag) ret 0x10. Builds [op:2][seq:2]
   [data], seqMode==1 -> seq += 3 saturating at >0xFDE8->0 (EXACT server
   rule), AES chunk-encrypt (0x45DAD0), wire frame [u16 totalLen=
   cipherLen+3][u8 H3=logFlag byte][cipher], queued into the ring; the
   flusher 0x45F320 (send() via register EBX — why the FF15 scan missed
   it) ships it. 197+ call sites = one wrapper per lobby opcode.
4. OUR TWO SENDERS (both thiscall(this, const char* text) ret 4,
   IDENTICAL prologue 55 8B EC B8 04 20 00 00 + call __chkstk):
   - 0x460DF0 SendChannelChat — opcode 34 (mov ecx,0x22), the CHANNEL
     chat. Called by the UI wrapper 0x409080 (vtable slot 32) which
     copies the CTString, runs the EntitiesMP Filter_AbuseStr profanity
     filter (0x5FE62C/0x5FE628) and TrimRight(0x80).
   - 0x462090 SendFieldChatTCP — opcode 71 (mov ecx,0x47), the ROOM chat
     (pre-match; in-match uses the engine UDP path = our FASE 1 hook).
     UI wrapper 0x409130 (vtable slot 73), same filter+truncate.
5. RX PATH: recv thread 0x4686D0 (recv 0x5FF2D4 -> ring obj+0xACE4 wIdx
   +0xECE4) -> decrypt 0x45DB90 (ctx +0x22CF0) -> Huffman 0x45E640 (ctx
   global 0x6936D0) -> node {u16 code; u16 len; char data[0x2000]; node*
   next@+0x2004} (malloc 0x2008) -> queue obj+0xACDC/+0xACE0 under CS
   +0x22CF8. Main-thread pump 0x470EA0 dequeues (under the same CS) and
   calls 0x46F850 Dispatch(code, data, len) -> jump table 0x470930
   (codes 0xD..0x267; the weird 0x470C60-0x470E9C region = table data).
   Nodes are never freed by the pump (game-side leak, same for our
   injected nodes).
6. DISPLAY handlers (all methods of the SAME handler object [0x68B698]):
   - code 34 -> 0x46FA5C -> 0x463370 -> vt[+0x200]=0x40D500 thiscall
     (u8 channelSlot, u8 flag, char* text) ret 0xC. slot==0 = PLAIN line,
     NO name lookup (0x40D536 branch -> CTString -> chatbox add
     0x572470). State-gated: only draws on the channel screen (state
     check 0x4B0D30()==0x17; chatbox global *[0x6AA49C]+0x1B4).
   - code 71 -> 0x46FC62 -> 0x463A50 -> vt[+0x290]=0x4246B0 thiscall
     (u8 seat, char* text) ret 8. seat -> GetCharacterInfo name lookup
     (state 0x1F = room screen).
   - code 99 -> 0x46FD88 -> 0x463EA0 -> vt[+0x300]=0x40D590 thiscall
     (char* prefix, char* text) — server notices ("/aviso") render
     "[GM] text" (prefix string @0x60EDFC).
   All three self-no-op outside their screen -> inherently safe to call.
7. User's UIToolKit.dll (MD5 123C8807...) analyzed (s89a): 179 imports
   from rix.exe confirmed (csComponent/csScreen/csScrollBar skins etc.)
   — no chat display functions of its own needed for FASE 3 (the lobby
   chat boxes draw through the rix.exe handler object, not UIToolKit).
   Kept in work/s89 for future HUD work.
8. SERVER CROSS-CHECK (decomp): Op_ChannelChat(34) requires Status==2
   else SILENT return (op 34 is always safe to send);
   Op_FieldChat(71) requires InField && FieldSecondary else DISC 126
   (valid in-room — the room UI itself sends it). Channel chat lines
   travel WITH the display prefix "CharName: text" (the server's
   TryExtractCommand tries positions [0] AND [colon+1], IsSlashCommand
   treats "Name: /x" as a command); /roominfo is the ONE command parsed
   ONLY after the colon (bare "/roominfo" in channel is silently
   dropped). BroadcastChannelChat -> LobbyFrames.ChannelChat =
   [u16 34][slot][0][text][0]; Notice = [u16 99][text][0].

**The build (rixgm.cpp 1.5-fase3)**:
- INLINE DETOURS on the two senders (first .text detours of the project):
  8-byte prologue steal (the stolen bytes are position-independent;
  chkstk's E8 rel32 at +8 stays in place -> zero relocations), patch =
  E9 hook + 3x NOP, trampoline = verbatim 8 bytes + E9 back. Install
  gated: host base 0x400000 AND live prologue == kSigChatSender, else
  SKIPPED (chat untouched). Restored on DLL_PROCESS_DETACH (identity
  check: the jmp must still land on our hook).
- Hooks (RIX_HOOKCC fastcall = the S83 thiscall ABI trick; __fastcall
  ret 4 == the original thiscall ret 4, pass-through via __thiscall cast
  to the trampoline whose ret 4 cleans our pushed arg — stack balanced
  on both paths, full trace in the source comments): /rix lines
  swallowed (RixTryCommandRelay = raw line first, then the part after
  the first ':' for the "Name: /rix ..." channel format), everything
  else logged + passed intact.
- Context-aware display: g_eChatCtx set by whichever hook dispatches.
  Lobby: direct vt[128](0,0,text) (game thread, instant) with an RX-node
  fallback; Room: vt[164](mySeat, text) (seat from engine
  GetMySlotNumber(GetGlobalFieldInfo())); Match/default: S87 PCM. The
  HOTKEY thread NEVER direct-vt (UI race): RixEchoAsync injects a fake
  RX node {code 34 or 71, payload} into obj+0xACDC under the game's CS —
  the game thread pumps and draws it (thread-safe by design, identical
  to a real received line).
- Injection (announce/macros/repeat/F7/gmkeys): calls the ORIGINAL
  sender entries 0x460DF0/0x462090 (entry gated by the signature check
  + world obj + socket != 0 + SEH) — the game builds the packet, seq,
  crypto, H3 and flush itself: seq desync impossible by construction.
  Auto-routing: RixIsInMatch() (engine IsGamePlaying via
  GetGlobalFieldInfo) -> UDP path; else last chat context; per-key
  where= override ([gmkeys] key1..key6/cmd1..cmd6/where1..where6,
  defaults F8=/observer, F9=/avanzar — both work bare in every context).
- /rix announce|repeat|m<N>|f7 and the F7 hotkey now route by context;
  /rix test T3 transmits through the CURRENT context's wire + reports
  the context; /rix status shows detours/world/handler/socket/gmkeys;
  /rix help mentions the 3 contexts. New ini sections [lobby]
  (hook_channel/hook_room) + [gmkeys].

**Verification: scripts/s89_verify.py 128/128 ALL PASS** — structure
symbols; binary truth (both prologues+chkstk byte8, opcode immediates,
both call 0x45F710, vtable slots 32/73/128/164/192, globals zero in
image, net-init key dwords+IV, jump table entries 34/71/99, case-thunk
chains, ctor vtable install, pump queue refs, engine exports the 3 new
probes); detour math EMULATED and disassembled with capstone (patched
entry = jmp hook + 3 nops; trampoline = prologue + jmp fn+8; C-source
arithmetic matches byte-for-byte); ABI static checks; ASCII literals;
S86 pure-block parser regression (8 vectors, byte-exact extraction);
S84-S88 markers; g++ -fsyntax-only with winstub (extended with
VirtualAlloc/VirtualFree/MEM_*/PAGE_EXECUTE_READWRITE — synced to both
winstub copies).
NOTE (S86 lesson repeated): the pure-block test vectors must expect the
cmd RAW (case preserved — RixLowerAscii lowercases only the prefix
match); the extractor must also strip the '=' rules of the marker lines
and NOT re-declare RixCmdLine in the harness (the block owns it).

**Delivery**: RiXGames-GMDLL-FASE3-S89.zip (rixgm.cpp + RiXGM.ini +
LEEME-S89-INSTALAR.txt + s89 RE/verify scripts + winstub + memory).
**Acceptance**: /rix ver|echo|help IN THE CHANNEL CHAT (reply drawn in
the channel box), same in a ROOM, F8/F9 gmkeys (server-validated),
normal chat unaffected (log "lobby-chat (op34)"/"room-chat (op71)"),
in-match FASE 2 regression, log lines "fase3 sig OK OK" + "detour ...
OK". **Next**: FASE 4 (creatures: CreateEventCreature + ESpawn* +
ReportUseInvalidCreature xref 0x20070A neutralization) or FASE 3b
(RX opcode logger via the recv IAT / AES decrypt with the now-confirmed
client key).

---

## S90 (2026-12-07) — FASE 4: PANEL GM GRAFICO (v1.6-fase4)

USER MESSAGE: "okis la fase 3 funciona a la perfeccion. Ahora es momento
de los comandos de gm que te pedi al principio (lo que seria el o la fase
4 esta en el texto) tener criaturas activas en las rondas que no tienen
crias cambiar el limite a 3 y esas cosas cambiarme mi modo de modo basico
a normal etc mas bn una cosa mejor colocarme un menu GUI grafica (asi
como los tipo hack...) que me permitan colocar las mejoras y comando de
gm ejemplo el ban a usuarios especificos kick inmediato ponerle
prohibiciones restricciones ejemplo no puede lanzar criaturas etc y eso
me trae con una duda estos ultimos comandos de efectos negativos y eso
solo se puede si tiene el mismo dll que yo verdad?"

FASE 3 ACCEPTED (user-confirmed). Scope decision for FASE 4: the user
redirected the original creature plan to "one better thing: a GUI menu
with the GM commands and upgrades". Delivered the GUI this session; the
creature engine work stays the NEXT phase (needs its own RE session:
CreateEventCreature CSessionState instance + own CPlacement3D +
SendToOtherClientReliable broadcast + ReportUseInvalidCreature
neutralization).

ANSWER TO THE ARCHITECTURE DOUBT (recorded in the source header + LEEME
+ CACHE 22): NO — negative-effect commands (ban/kick/restrictions) are
executed by the SERVER against the target's connection; the target
needs NO DLL (doesn't even know a panel exists). The DLL is only the
remote control. The real gate = GM authority of the SENDER's account
(Authority + [GM] Enabled + AllowedIps). What would need code on the
other clients = purely local visual effects; what needs SERVER work =
restrictions that don't exist as commands today.

SERVER TRUTH re-verified against work/s17/decomp (HandleRoomKick
ClientSession.cs:7054, TryKickFieldMember WorldServer.cs:3146):
* Chat commands that EXIST in v925: /observer /observador /spectator,
  /avanzar, /aviso (>=2), /servidor (>=3), /roominfo <id>, /addbot.
* NO /kick /ban /mute /nocell by chat. Kick = room-master opcode 64
  (FieldKick, [seat byte], master-only, the room UI's own button).
  Ban = web panel / DB. "No puede lanzar criaturas" = no command, needs
  server code.
* "modo basico a normal" of the OWN character = /avanzar (class
  advance). Room basic/normal mode = room creation option (no chat
  command).

THE BUILD (rixgm.cpp v1.6-fase4, single file kept):
* Win32 trainer-style panel (always-on-top tool window, 352x420, dark
  theme), own GUI thread + message loop, started from InitThread AFTER
  the hooks. Toggle = INSERT ([panel] toggle_key, edge-latched in
  WM_TIMER) or /rix panel [on|off] (PostMessage WM_APP+1; the chat hook
  never ShowWindows cross-thread directly).
* 34-control table (kPanelCtrls): Jugador + Texto + Comando libre
  fields; GM section = the six REAL v925 commands; Moderacion section =
  kick/ban/silenciar/sin-criaturas/permitir-criaturas with EMPTY ini
  templates (%s = Jugador, manual splice, inert until the user fills
  the real server syntax — never a guessed command); Chat section =
  Anuncio + m1..m5; Recargar ini; Prueba popup (pure MessageBoxA —
  safe from any thread, zero engine calls); status + context lines
  (context refreshed every ~0.5s from RixIsInMatch/last-chat-ctx).
* Every send goes through RixSendTextWhere(line,"auto") = the FASE 3
  gmkey router (original sender entries, seq-safe by construction,
  120B cap kept). RixpTemplate does a manual strstr("%s") splice so
  ini data is never a printf format string.
* Thread discipline (the S89 lesson) mechanically enforced: the GUI
  implementation block contains ZERO game-UI painter calls (verify
  scans the block for RixPrintChannelLine/RixPrintRoomLine/RixPrintCtx/
  RixPrintLocal/RixQueueChatLine/RixReply); the free-command box
  REFUSES /rix-prefixed lines (the local console paints game UI and is
  chat-thread-only); WM_CLOSE hides (panel never dies); DLL_PROCESS_
  DETACH = PostThreadMessageA(WM_QUIT) + CloseHandle.
* Design choices: no BS_GROUPBOX (label bg comes from WM_CTLCOLORBTN,
  not colorable without owner-draw -> plain SS_LEFT section labels);
  WS_POPUP|WS_CAPTION|WS_SYSMENU (non-resizable) + AdjustWindowRect;
  top-right placement via SM_CXSCREEN; Tahoma -13/-16bold; WM_CTLCOLOR
  STATIC/EDIT for the dark theme. ASCII-only strings (CP1252-safe as
  always). INSERT=45 chosen (does not collide with gmkeys F8/F9 or
  game F-keys).
* Integration: /rix panel|gui in the dispatcher (+ help/status lines),
  [panel] section in RiXGM.ini (14 keys, all read by LoadConfig; the
  shipped ini documents the server truth inline so nobody fills kick=
  with an invented command), InitThread starts the panel, ready-log
  updated, version 1.6-fase4.

**Verification: scripts/s90_verify.py 162/162 ALL PASS** — structure
(52 symbols); ini<->code (14 keys read, 5 moderation templates EMPTY,
6 real commands shipped, toggle_key=45); GUI invariants (symbolic id
resolution from #defines, unique ids, every case<->table cross-check,
352x420 bounds, no GROUPBOX, style constants, edge-latch, WM_CLOSE
hides, MessageBoxA test, manual splice, 120B cap); thread discipline
(zero forbidden painters in the GUI block, PostMessage-only /rix
panel, sends via router only); ASCII literals; S86 pure-block
regression + new /rix panel vectors; S84-S89 markers (23); g++
-fsyntax-only whole file (winstub extended with the S90 GUI stubs:
types/WNDCLASSA/messages/styles/26 inline functions).

**Delivery**: RiXGames-GMDLL-FASE4-S90.zip (src/rixgm.cpp + RiXGM.ini
+ LEEME-S90-INSTALAR.txt + scripts/s90_verify.py + scripts/winstub/
windows.h + memory updates).
**Acceptance**: INSERT shows/hides the panel (log "panel: GUI listo"),
/rix panel on|off in any chat, Prueba popup = MessageBox, Aviso button
transmits "/aviso <texto>" from the GM account (visible to the channel,
log "panel-send aviso"), Kick with empty template reports "sin
plantilla" and sends nothing, FASE 1-3 regressions (gmkeys F8/F9,
/rix echo|help in all three contexts), log "panel: hilo GUI terminado"
at exit.
**Next**: FASE 5 — creatures (CreateEventCreature + broadcast +
invalid-creature check neutralization, driven from the panel) OR
server-side moderation commands (kick/ban/nocell as SERVER code; the
panel templates are already wired for them).

## S91 (2026-12-07) — FASE 5: CRIATURAS + ARREGLO DEL ANUNCIO (v1.7-fase5)

USER MESSAGE: "digamos que todo esta al 85% bn 1 el chat anuncio no esta
funconando ni los m1 2 3 4 pero los comandos gm funcionan bn el panel gm
tambien. pasemos a la fase 5"

**Announcement failure root-caused (in the USER's own server decomp):**
* Op_ChannelChat/Op_FieldChat run ChatModerationEngine over every
  NON-slash line (WorldConfig.ChatConfig defaults: Burst=5/5s,
  RepeatLimit=3/10s -> the 3rd identical line within 10s is DROPPED,
  AutoMute=30s; Enabled defaults false but their worldserver.ini may
  set it). Slash commands are intercepted BEFORE ModerateChat -> the
  GM buttons visibly worked while repeated macro tests vanished.
* In-match chat is TRANSMIT-ONLY for the sender (S87) + own-line display
  depends on the server echo -> testing alone = "nothing happens".
FIXES SHIPPED: Anuncio button = [panel] anuncio template (default
"/aviso %s" = the validated [GM] notice); every plain-text panel send
queues a code-99 RX notice node ("[GM] <line>") — vt192 0x40D590 is
STATE-GATE-FREE (only checks handler object != NULL; draws in channel+
room+match) => a universal thread-safe local echo; repeat warning in
the panel status when the same line re-sends within 10s; m4/m5 defaults
filled (they were EMPTY = "dead buttons"); LEEME documents the
worldserver.ini [Chat] knobs.

**FASE 5 creature engine — FULL RE (s91a..s91g scripts):**
* Retail summon render path = rix.exe fn1 0x4127D0 / fn2 0x412B10 (the
  vt[166]/vt[167] field-state handlers, called via vtable from
  0x469870): message → GetCreatureStr → CreateEventCreature.
* entitiesmp 0x3513032D..0x351303C5 = the MASTER-GOLEM SPAWNER, the
  exact recipe mirrored by RiXGM: CPlacement3D(v[edi+0xC],v[edi+0x18]) →
  GetCreatureStr([edi+8]) → CreateEventCreature(session, pl, cls) →
  ent->vt[1](&msg) (serialize) → SendToOtherClientReliable(CNet, 0x309,
  &msg).
* CSessionState = *(CNetworkLibrary + 0x24) (proven at rix 0x412A0C/
  0x412D75 and entitiesmp 0x35130365). CNet = pNet + 0x119C (S87).
* GetCreatureStr = entitiesmp export (cdecl sret, CTString by value);
  the id = creatures.dat SLOT (wire carries item id 0x1F40+slot; fn1
  does sub ecx,0x1F40 before the call). Registry = static map 0x358F25D0.
* SendToOtherClientReliable@CNet (engine 0x36117910, thiscall ret 8):
  dual transport — broker server-relay (global 0x3630FEC0+0x28) OR P2P
  UDP per slot (state==3, flag[+0x37]==0, connections at FieldInfo+
  0x772F+4*i); opcode set {0x306..0x309} ALWAYS delivered even without
  direct connections. SERVER (v925 decomp UdpGameplay.RelayToField):
  validates ONLY the source seat + rate limit — NO creature payload
  validation => client-forged spawns replicate to everyone.
* CNetMessage = 0x3F0 bytes; ctor only zeroes [this+0x3EA]; dtor = ret.
* RX pump 0x470EA0 = main-thread per-frame heartbeat (called from the
  main loop 0x59924B); 8-byte prologue A1 20 53 68 00 57 33 FF
  (mov eax,[0x685320]; push edi; xor edi,edi) — sig-gated detour #3,
  RixInstallDetour generalized to take the sig.
* vt[192] 0x40D590 notice line: (prefix "[GM]" 0x60EDFC, text); only
  gate = handler object != NULL -> code-99 fake RX node = universal
  display vehicle (channel+room+match), same CS-guarded queue.
* ReportUseInvalidCreature fn 0x423A60 = vt[519] of CRakionWorldNet:
  compares [edi+0x38ac] (slot) + level [edi+0x7c8] vs
  GetCharacterInfo(+0x59+slot56) entitlements, CPrintF + vt[349] report.
  NOT touched: RiXGM bypasses the summon key path entirely.

**The build (rixgm.cpp v1.7-fase5):**
* RixSpawnCreatureExecute(slot,count,broadcast) — game thread only:
  gates (api ready + IsGamePlaying), mySlot=[FI+0x75E6], me=GetPlayer,
  placement copied from GetPlacement(me) (+2.0f x-offset per index),
  cls=GetCreatureStr(slot), session=*(pNet+0x24),
  ent=CreateEventCreature(session,pl,cls) → if ent: CNetMessage
  (heap 0x400) → ent->vt[1](msg) → SendToOtherClientReliable(cnet,
  0x309,msg) → dtors. SEH everywhere; result published to a CS-guarded
  buffer the panel polls in WM_TIMER.
* 3 funnels, all game-thread: /rix spawn (chat detours), the panel
  button + F10 hotkey QUEUE (InterlockedExchange single-slot) drained by
  the pump detour each frame; hotkey feedback via code-99 notice.
* Panel: new "Criaturas" section (Slot/id edit + Invocar + Invocar x3),
  height 352x470, 39 controls; [creatures] ini (enabled/spawn_key=F10/
  default=156/count/max=3 = the user's "limite 3"); /rix criaturas cheat
  sheet; status/help/ready-log updated; detach removes the pump detour.
* Announce fix: RixpNotePlain (code-99 echo + 10s repeat warning) wired
  into RixpSendTemplate + macros + free command; Anuncio = template.

**Verification: scripts/s91_verify.py 186/186 ALL PASS** — structure;
ini<->code; GUI invariants (39 ctrls, unique ids, 352x470); thread
discipline (GUI block free of painters AND of the executor; executor
callers = RixHookRxPump + RixCmdSpawn only); **BINARY TRUTH**: kSigRxPump
== the live rix.exe bytes (this check CAUGHT a real typo: the sig was
first written as 20 85 68 00 -> 0x688520 instead of 20 53 68 00 ->
0x685320 — the detour would never have installed); the pump called from
the main loop 0x59924B; engine/entitiesmp exports exist with the exact
mangled names; the golem recipe disassembles as documented (CEC call,
vt+4 serialize, 0x309 push, 0x119C); CSessionState +0x24 at both call
sites; the notice handler state-gate-free; CNetMessage ctor +0x3EA only;
detour math emulated with capstone (patch = jmp+3nops, tramp = mov,push,
xor,jmp fn+8); S86 parser regression (incl. spawn/criaturas vectors);
S84-S90 markers; g++ -fsyntax-only.

**Delivery**: RiXGames-GMDLL-FASE5-S91.zip (src/rixgm.cpp + RiXGM.ini +
LEEME-S91-INSTALAR.txt + scripts/s91_verify.py + s91 RE scripts +
winstub + memory updates).
**Acceptance**: P1 anuncio [GM] visible to all; P2 m1 echo + repeat
warning + m4/m5 live; P3 /rix spawn 156 in a no-cell round creates the
AngelKnight + "TX 0x309" in the log; P4 a second client SEES the
creature; P5 panel Invocar/Invocar x3 + status "OK: N x slot";
P6 F10; P7 regressions; log shows "fase5 sig OK" + "creature api READY"
+ "detour rxpump OK".
**Next**: FASE 6 candidates — HUD (Raiber P925 UI patterns), a 3b RX
opcode logger (AES now confirmed), or server-side moderation commands
(/kick etc. in WorldServer + panel templates).
## S92 (2026-12-07) — FASE 6: INVOCAR "DENTRO DEL MOTOR" EN SALAS SIN CRIATURAS (v49 patch)

**User message**: "sin criaturas y permitir criaturas (sin plantilla de
rix gm y para invocar dice seh dentro del motor (spawn abortado.)" —
the game's own summon must work in no-creature rooms, WITHOUT the
RiXGM DLL; currently the spawn aborts.

**Full RE (scripts/s92a..s92ae, 15 passes; dictionary
memory/DICCIONARIO-SUMMON.txt)**:
* Summon button = CPlayerAction bit 0x100 -> ?ButtonsActions@CPlayer
  0x3527ED70 (entitiesmp export). Gates: animator states, timers
  (0x35029AF0 on +0x2C88/+0x2C90/+0x2A54), [player+0x2C74]==0,
  IsLocalEntity, animator[+0x144]==0, keycmd[+7]!=0x34,
  [player+0xB9C]==0, and ***GetGameType() != 9*** @0x3527EE7D.
  Pass -> SendEvent(EChangeStart 0x19A0002, 1) -> player FSM summon
  state -> anim (VFX 0x3501BC80 Summon00/01.mdl) -> ReduceCP -> spawn
  -> 0x309 broadcast.
* GAMETYPE = FieldInfo+0x131 (byte) = room record[253] = room MODE
  (server enum: Golem=1 Deathmatch=2 TeamDeath=3 Boss=4 ZOMBIE=9 = the
  "sin criaturas" mode). rix copy site 0x42C3EF; getter chain
  0x3526ED40 -> engine 0x36007C00 (movzx eax,[ecx+0x131]).
* Room "Forbid Creature" checkbox (record[262], handler+0x45A6) =
  UI-ONLY (4 readers, all room-creation UI; engine never reads it;
  RiX server ignores record[261..265] entirely).
* RiX server NEVER blocks creature traffic: RelayToField = source seat
  + rate; MapNpcCreateRequest (UDP 33552) = len+type parse only.
* 22 GetGameType()==9 gates censused (census byte pattern
  E8->0x3526ED40 + 83F809); owners: RenderRadar, WaitActionsZombieMode,
  StartRound, EndRound, RespawnPlayers, Death, IncreaseChaosPoint,
  RenderReadyMessage, Main speed-flag [player+0x3034] (a SPEED flag —
  GetMoveSpeed/GetAttackSpeed readers, NOT summon), animators, and THE
  summon gate in ButtonsActions.
* Dead ends proven: ReportUseInvalidCreature 0x423A60 still has ZERO
  callers; SummonCreature 0x35165C30's only internal caller is the
  Puppeteer 0x3520C2F0 (summons slot 125 at bone 'puppet_position');
  .data 0x35641500 is the net-event wrapper table, not the FSM states;
  the 274-byte field-info message (rix code 41/42 -> 0x469670 ->
  vt[151]=0x408470) is a LEGACY path the C# server never sends.

**The fix**: entitiesmp.dll v48 (aaae85aa...) @ file offset 0x27E285
(VA 0x3527EE85): `74 2D` (je skip-summon) -> `90 90`. Delivered as
**entitiesmp-v49-SUMMON.dll** (MD5 07bf7d87e003af5c8ec33c8e23b9b778).
Only the summon-dispatch gate is neutered; all 21 zombie-behavior
gates intact. Install = replace Bin\EntitiesMP.dll (client; same file
family as the server's, byte-identical v48). Revert = write 74 2D
back.

**Verification: scripts/s92_verify.py 53/53 ALL PASS** — patch
integrity (exactly 2 bytes, revert restores aaae85aa, PE/exports
identical 7053), 39 binary-truth offsets (gate bytes, button bit test,
GetGameType chain, GAMETYPE copy sites, code-42 message layout, room
record readers, spawn API exports, event table), the 22-site census
with "others untouched", and server decomp truth (Zombie=9, no
creature validation).

**Delivery**: RiXGames-SUMMON-S92.zip = entitiesmp-v49-SUMMON.dll +
LEEME-S92-INSTALAR.txt + scripts (s92_patch/s92_verify + RE passes) +
memory updates (CACHE §22, LEARNING S92, WORKLOG S92, DICCIONARIO-
SUMMON.txt NEW, DICCIONARIO-CLIENTE-RIX §16).
**Acceptance (in-game)**: P1 create a Zombie Hunt ("sin criaturas")
room, press the summon key as a HUMAN player -> creature spawns with
animation + CP cost; P2 a second client sees it; P3 normal modes
(Golem/Boss) unchanged; P4 zombie round flow (radar, respawn, round
end) unchanged; P5 revert path works.
**Next**: if the FSM has a residual ==9 check (open question), trace
Main 0x3529ACE0 routing of 0x19A0002; else FASE 6b candidates (HUD,
RX logger, server /kick).

## S93 (2026-12-07) — FASE 6b: STAGES YA NO BORRAN CRIATURAS + LIMITE 3 (v50/LIMITE3) [BACKFILL]

USER MESSAGE (from the earlier session): "los stages borran las criaturas,
ellos le cambiaron el limite a 3 criaturas por sala, local (del cliente),
y las criaturas reaparecen... se ejecutan al inicio de la sala?"

**Stage clear root-caused**: 64 stage scripts (ALL chaosdungeon XX,
eventstage archangel/desertvalley/puppeteer/snake/themepark, golemmode_stage,
049/051/066/067/069, tutorial_dualist) run at room start (ONCE, ~3 s in):
`Switch condition=[start] linktrigger=[Cell1..3_Clear] -> Trigger
execution=[set cell] target=[slot=0/1/2, class=none]`. "class=none" =
DELETE the creature of that slot. Executor: CQstTrigger case 'set cell'
(0x352E9339) -> 0x352E8B90, which VACATES the local player's 3 cell slots
(CellInfo @ player+0x27D4, stride 0x1C: class=none, empty name, level 0).
Answers the user's question: YES, stage scripts execute at room start.

**PATCH 1 (entitiesmp v49 -> v50)**: executor prologue 0x352E8B90
`55 8B EC` -> `C2 0C 00` (ret 0xC = its own epilogue contract). Stages can
NEVER clear/overwrite slots in the patched client. BoxItem creature-gifts
(0x35048C40) NOT touched. v50 = v49 + this (cumulative). MD5
4fd306a718ec183b2f4ad304d96fe059. Delivered entitiesmp-v50-STAGE.dll.
Side effect: the 2 gift stages (taurus 50, Archangel 30) no longer gift.

**PATCH 2 (rix.exe -> rix-v93-LIMITE3.exe)**: room-creation dialog default
"Creature Limit(0~3)" (room record [261] @ handler+0x45A9; reset code
0x55B823): 17-byte rewrite `8B 15 9C A4 6A 00 | 88 82 A9 45 00 00 | A1 9C
A4 6A 00` -> `8B 15 9C A4 6A 00 | C6 82 A9 45 00 00 03 | 8B C2 90 90`
(default 0 -> 3; eax=edx keeps the following [eax+0x45AA] store working).
Delivered rix-v93-LIMITE3.exe (MD5 99cd150fa0f03bf6665550ec0014e4f3).

**Delivery**: RiXGames-STAGES-S93.zip. Verify: byte-diff isolation proven
(2 bytes stock->v49; 3 bytes v49->v50; 6 bytes rix->LIMITE3 inside the 17).
[NOTE S94: S93 files work for ANYONE they are given to -> superseded by
S94 runtime patches; keep as rollback/reference only.]

## S94 (2026-12-07) — FASE 6c: PARCHES RUNTIME GM-ONLY (v1.9-fase6c)

USER MESSAGE: "si parcheamos esto no hara que la mrd esa funcione para
todos? para que diablos crees que se creo el RiXGM? para aplicar esas
funciones como si fuera un HACK pero para gm carajo!!!"

**The user's architecture call (correct)**: a patched FILE works for
ANYONE you give it to (portability answer: YES — and that is the problem).
RiXGM exists precisely to apply these functions "like a hack but for the
GM": the GM's client carries Buddy2.dll (RiXGM), everyone else runs the
STOCK client. S92/S93 file patches (v49/v50/LIMITE3) are therefore
SUPERSEDED for distribution.

**Implementation (rixgm.cpp v1.9-fase6c)**: the three proven byte patches
now applied IN MEMORY by RiXGM at init (step 5c, after the module wait):
* summon_gate (S92): EntitiesMP RVA 0x27EE85, sig 10B `74 2D 8D 4D E4 E8
  A1 23 FE FF`, write 2B `90 90` -> keys 1/2/3 summon in mode-9 rooms.
* stage_cellclear (S93): EntitiesMP RVA 0x2E8B90, sig 11B `55 8B EC 53 E8
  D7 EA FF FF 8B D8`, write 3B `C2 0C 00` -> stages can't clear slots.
* room_limit3 (S93): rix.exe RVA 0x15B823, sig 17B, write 17B (default
  creature limit 3). Host-base gated (absolute VA 0x6AA49C inside).
Discipline: SEH read -> ALREADY detection (file-patched v49/v50/LIMITE3
found -> reported, untouched) -> sig gate (mismatch = SKIP, nothing
touched) -> VirtualProtect + FlushInstructionCache -> state recorded ->
restore ONLY what we wrote, on DLL_PROCESS_DETACH, behind an identity
check ([runtime] restore_on_detach). RVA arithmetic = rebased-safe (no
absolute VAs in the two entitiesmp writes).
New surface: [runtime] ini (patch_summon_gate/patch_stage_cellclear/
patch_room_limit3/restore_on_detach, default 1); /rix parches (aliases
patches/runtime) shows the 3 states; /rix status line "runtime: N/3";
help line; ready log rt=N/3. Panel layout UNTOUCHED (39 controls).
**Verify: scripts/s94_verify.py 86/86 ALL PASS** — structure, safety
invariants (order-of-branches, restore-only-ours), BINARY TRUTH (stock
sigs at the exact RVAs; v49/v50/LIMITE3 contain EXACTLY our runtime bytes;
byte-diff isolation 2/3/6), ini keys, pure-python decision simulation
(stock->APPLY, v49/v50/LIMITE3->ALREADY, foreign->SIGSKIP), S84-S93
regression markers, g++ -fsyntax-only clean.
**Delivery**: RiXGames-RUNTIME-S94.zip (src/rixgm.cpp + RiXGM.ini +
LEEME-S94-INSTALAR.txt + scripts/s94_verify.py + memory updates).
**Acceptance**: P1 stock client + RiXGM: /rix parches shows 3x ACTIVO;
P2 keys 1/2/3 summon in a "sin criaturas" room; P3 creatures survive a
chaosdungeon stage past the 3-second mark (reappear all stage);
P4 room-creation dialog defaults to limit 3; P5 a second (stock) client
in the same room CANNOT summon with 1/2/3 (the function is GM-only);
P6 RiXGM.log shows "rt summon_gate OK ... SOLO en este cliente".
**Next**: in-game acceptance; optional FASE 7 (HUD, RX opcode logger).

## S95 (2026-12-07) — FASE 7a: PANEL LIVE OPTIONS + THE SPAWN-SEH FIX (v1.10-fase7a)

**User message (3 asks)**: (1) the GM-panel "Criaturas (FASE 5)" buttons
never spawn — the status reports "SEH dentro del motor (spawn abortado)";
give me OPTIONS, e.g. remove room restrictions vs remove effects
restrictions etc., all SEPARATE; (2) be able to set room mode
super/basic/normal; (3) rooms should always allow max 3 creatures —
change the restriction when someone set 0/1/2. (Next session: character
features.)

**Root cause of the SEH (FULLY REVERSED — the bug was OURS since S91)**:
`CreateEventCreature@CSessionState` (engine 0x36122180) takes the
CTString BY VALUE = its single char* member pushed as ONE dword.
PROOF: both retail call sites (entitiesmp 0x35130359, rix.exe 0x4129FE)
use the cdecl-sret idiom — push dummy / push slot / push &sret / call
GetCreatureStr / add esp,8 — leaving the 4-byte CTString temp ON THE
STACK as the 3rd argument; the callee feeds [ebp+0xc] straight into
StringDuplicate(const char*). RiXGM passed `cls` (the array = &cls[0])
instead of `cls[0]` → StringDuplicate duplicated the raw pointer bytes +
stack garbage as a "filename" → CStock_CEntityClass::Obtain_t threw on
the garbage .ecl name (a C++ throw = SEH 0xE06D7363) → our __except
reported "SEH dentro del motor". OWNERSHIP (engine 0x36122180..0x36122216):
the function StringDuplicate()s the name, then StringFree()s BOTH the
copy AND OUR [ebp+0xc] string — it CONSUMES the CTString (retail never
dtors after the call; StringFree 0x3602EE50 = refcount-free for the
static "" or dec-counter + strlen + free() otherwise; ??1CTString =
StringFree(*(this))). So the old code ALSO double-freed on the path
where the engine did free. FIX: pass cls[0], GetCreatureStr FRESH per
creature inside the loop, dtor only on the two pre-check paths, per-
action cap now cfg_creatureMax (default 3) instead of the pool's 9.

**Room-state RE (the modes + the limit)**:
* op-65 record (258B, server RoomRuleOptions925.cs = ground truth):
  [252] Rounds, [253:2] DurationSec, [255] FragLimit, [256] MODE
  (GAMETYPE), [257] KIND (1 basic, 2 super "Super Mode", 3 friendship;
  super needs event-or-PU server-side, SanitizeKind). Client parser
  rix.exe 0x417B60: record[0x100]→FI+0x131 (GAMETYPE), record[0xFF]→
  FI+0x135 (FragLimit, NOT a creature limit), record[0x101:4]→FI+0x139
  dword whose byte 0 = KIND. GAMETYPE enum: 1 Golem 2 DM 3 TDM 4 Boss
  **7 STAGE** (writer 0x42BD01 pairs [esi+0x131]=7 with [esi+0x138]=1;
  join case 0x42C819 same pair) 9 Zombie.
* The room-LIST record (266B) is a DIFFERENT layout (RoomCreation-
  Compatibility.TryParseV925: [251] MapId, [253] Mode, [254] Rounds,
  [255:2] Duration, [257] Frag, [258] MinLevel, [259] MaxLevel, [260]
  Kind) — this is what the old dictionary §4 described (offsets shifted
  vs the op-65 record). The create tail [261..265] (creature limit /
  forbid / potion) is NEVER parsed by the server.
* CREATURE-LIMIT CENSUS (fresh, byte-op scan of engine+entitiesmp+rix):
  FI+0x135/+0x136(ForbidCreature)/+0x137(UsePotion) have ZERO readers.
  The room "Creature Limit(0~3)" (lang 2039, room-UI dlg+0x45A9,
  rix.exe global object [0x6AA49C]) is COSMETIC end-to-end: server
  ignores it, engine never reads it. The REAL "always 3" = summon gate
  (mode 9) + stage-cellclear + this panel's capped spawns.

**The implementation (RiXGM v1.10-fase7a)**:
* Spawn executor fix (above) — panel Invocar / Invocar x3 / F10 /
  /rix spawn all work now, capped at [creatures] max (default 3).
* LIVE GM OPTIONS, every restriction its own switch — an op queue
  (g_lRtOpPending, InterlockedExchange like the spawn queue) drained
  INSIDE the pump hook = the game thread (no race with the engine
  executing the very bytes we rewrite): toggle summon_gate /
  stage_cellclear / room_limit3 on-off LIVE (apply = sig-gated
  RixRtApplyOne; off = identity-checked restore of stock bytes);
  RTOP_KIND(n) writes FI+0x139 (room kind 0 normal/1 basico/2 SUPER/
  3 amistad); RTOP_GAMETYPE(n) writes FI+0x131 + the +0x138=1 pair
  (golem/dm/tdm/boss/stage/zombie); RTOP_FORCEL3 writes room-UI
  dlg+0x45A9=3 (host-base gated, SEH). auto_limit3 ini (default 1):
  rising edge of IsInMatch (pump) re-queues FORCEL3 on every match
  enter.
* Panel v2.0: 57 controls (39 + 18 new), window 352x632: three toggle
  buttons with live captions (Salas/Efectos/Limite3: ON|OFF|ERR),
  "Forzar limite 3 en esta sala", 4 room-kind buttons (Normal/Basico/
  SUPER/Amistad), 6 game-type buttons (Golem/DM/x2/Boss/Stage/Zombie),
  and a live "sala: juego=X sala=Y | parches N/3" readout (RixpRefresh-
  Rt on the 0.5s timer, SEH-guarded probe reads). IDs 2170..2184
  (2150/2151 were taken by STATUS/CTX).
* /rix: `parches [salas|efectos|limite [on|off]]` (live toggle),
  `modo sala <normal|basico|super|amistad|0..3>`, `modo juego <golem|
  dm|tdm|boss|stage|zombie|1|2|3|4|7|9>`, `limite3`; help/status/
  ready-line updated; [runtime] auto_limit3 key.

**Verify: scripts/s95_verify.py 103/103 ALL PASS** — A: the convention
+ ownership binary truth (callee feeds [ebp+0xc] to StringDuplicate;
StringFree consumes it; both retail sites' sret idiom; IAT resolutions
entitiesmp 0x354BEA48 + rix 0x5FE4E8 → the engine export; StringFree +
CTString-dtor bodies; the fix/cap/dtor-count source checks). B: the
FieldInfo mapping (parser bytes 0x417BC9/0x417BD6/0x417C0F/0x417C15,
GAMETYPE=7 pair 0x42BD01/0x42BD11, join pair 0x42C819/0x42C82F, the
S92 gate still stock 74 2D) + server-decomp truth (offsets, kinds,
sanitize 1..4, TryParse stops at [260]). C: the zero-reader census for
FI+0x135/136/137 re-run live inside the verify. D: panel wiring (57
controls, unique IDs, every new case handled, op queue + pump drain +
auto-limit3 edge, ini keys, refresh). E: regressions (S94 sigs still
byte-true, all S84-S94 controls intact, TX block + SEH wrapper, g++
-fsyntax-only clean, version bump).

**Delivery**: RiXGames-PANEL-S95.zip (src/rixgm.cpp + RiXGM.ini +
LEEME-S95-INSTALAR.txt + scripts/s95_verify.py + the s95 RE scripts +
memory updates).
**Acceptance**: P1 panel Invocar in ANY room → "OK: N x slot (TX
0x309)" + the creature appears for a second client; P2 toggle Salas
OFF → keys 1/2/3 abort again in a mode-9 room (proves the live toggle);
P3 Stage button switches FI+0x131 to 7 (room-state line updates);
P4 SUPER kind button → /rix status shows sala=2; P5 enter a room
created with limit 0 → log "limite3: room-UI +0x45A9 0 -> 3"; P6
second stock client unaffected (GM-only as always).
**Next**: in-game acceptance; then the character features the user
deferred ("cosas del personaje").

## 28. S96 (2026-12-08) — FASE 7b: BULLBASE CRASH FIX + ROOM OPTIONS (v1.11)

**USER REPORT (the session driver)**: (1) summoning Alistar / "Black
Alistar" (Blackstar) via fase 5 CRASHES the game — user attached the
WER report: "modulo con errores: Engine.dll, desplazamiento 0x00145970,
excepcion 0xC0000005"; (2) "forzar limite de 3 no parece funcionar no
cambia lo de la sala"; (3) missing switches: random potion, level limit
(Beginner War 1-50 / Free War 1-99 / Advance Class), "no kuing summon"
(= No King Creature Summon, lang 2040), "no avanced weapons" (lang 2044).

**THE CRASH — root cause found in 11 RE passes (s96a..s96k)**:
* WER math: Engine.dll + 0x145970 (base 0x36000000) = VA 0x36145970 =
  the `cmp [ecx],edi` INSIDE ?ComponentForTypeAndID@CDLLEntityClass
  (export 0x36145950, the component lookup that walks class parent
  chains: array @+0x18, count @+0x1C, parent @+0x2C, 0x18-byte
  CEntityComponent entries {+0 type,+4 id,+8 file}).
* The walk: any request that misses the creature's own array climbs to
  the parent. CNpcAlistar (slot 142 = NpcAlistar.ecl = item 8142,
  creaturelist.txt line 143) has exactly ONE component (its model
  {5, 0x5340A, 'EFNMModelsSV\NPC\Alistar\Alistar.smc'}, node array in
  BSS 0x3565BB3C built at DLL load by per-node ctor thunks
  `push file; push 0; push id; push type; mov ecx,node; call
  [CEntityComponent-ctor IAT 0x354BE218]`).
* CNpcBullBase_DLLClass @0x35635AC0 (RVA 0x635AC0) — the parent of
  Alistar/Blackstar/Bull1-4 — is the ONLY broken class of all 419
  *_DLLClass exports: **components array +0x18 = NULL with count
  +0x1C = 2** (verified identical in the stock, v44/45/47 ROLLBACK
  dlls — a BUILD bug of the server's EntitiesMP, present since ever).
  The walk enters the loop on count=2, derefs NULL+4 -> 0xC0000005.
* Why only Alistar/Blackstar: BullBase's children are EXACTLY
  {Alistar, Blackstar, Bull1-4}; Taurus/IceWind/etc subclass other
  bases with intact arrays, so stage spawns of those never crash —
  but any stage spawning Alistar/Blackstar/Bull crashes the same way.
* The retail summon sites (fn1 0x4127D0/fn2 0x412B10) call
  Set_Gold_Master_Golem_Level + SetEventItem(1) after creation
  (event-item drop flag npc+0x810) — NOT the crash cause (only Die
  reads +0x810); our spawn recipe stays valid.
* FIX: write count 2 -> 0 at RVA 0x635AD8 (sig 8B = the NULL dword +
  the count dword together, so we only ever touch a class broken
  EXACTLY this way). The walk then skips BullBase and resolves in
  CNpcBase's 21-node array (NpcWatcher.ecl, Weakening.ecl,
  Summon.wav...) — the same resolution Taurus's chain performs.
  g_rtPatches[3] "bullbase_fix", default ON, live toggle.

**JOIN GATE (level limit) RE (s96s/s96t)**:
* rix.exe 0x574F58..0x574F6C: `mov al,[ebp-0x9B2D]` (my level) vs
  browser-room [edi+9] MinLevel / [edi+0xA] MaxLevel; jb -> block
  (lang 430); jbe 0x5753CE -> join. Bypass patch #5 "join_gate"
  (RVA 0x14F61, 11B): jb->nop nop, jbe(E9 63 04 00 00+90)->jmp.
* Companion gate 0x574F29: `cmp byte [eax+0x12FA],0` (advanced-char
  flag) + `je 0x574F58` (74 26); advanced chars fall into lang 1499
  "Advanced character can't enter the beginner's room". Patch #6
  "join_gate_adv" (RVA 0x14F29): je->jmp (EB 26). Default OFF both.

**ROOM RECORD — the REAL layout (corrects two S95 labels)**:
* The room record lives INSIDE the room-UI object [0x6AA49C]+0x44A4:
  the start-game path 0x42AB5F does `esi=[0x6AA49C]+0x44A4; mov
  ecx,0x41; rep movsd` -> FieldInfo+0x34 (260 bytes = records
  [0..259]) and the OK/apply handler 0x55A1A8 copies the same area
  into the CreateRoom packet. So FI+0x34+i = record[i] for i<=259:
  **FI+0x136 = record[258] MinLevel, FI+0x137 = record[259] MaxLevel**
  (the S95 census labels "ForbidCreature/UsePotion" for those two
  offsets were WRONG — they are the level limit).
* Tail: [260] Kind +0x45A8 (dword with [261..263]), [261] creature
  limit +0x45A9 (lang 2039), [262] "No Summon" +0x45AA, [263]
  "No Potion" +0x45AB (lang 1181), [264] "No Adv Weapons" +0x45AC
  (lang 2044), [265] "No Random Potion" +0x45AD (lang 1680). Dword
  copies to FI: 0x42AB81 [260..263]->FI+0x139..0x13C (so FI+0x13A=
  limit, +0x13B=NoSummon, +0x13C=NoPotion), 0x42AB8D
  [264..267]->FI+0x13D..0x140 (FI+0x13D=NoAdvW, +0x13E=NoRandom).
* Dialog widget wiring (creation fn 0x557F..): [dlg+0x7A4]=NoKingSummon
  (lang 2040), [dlg+0x7A8]=NoAdvWeapons (2044), [dlg+0x7B4]=
  NoRandomPotion (1680), [dlg+0x7B0]="No Potion" (1181); the OK
  handler reads widgets via IsChecked (0x44C730) into packed locals
  [ebp-0x234]/[ebp-0x230] then writes the record dwords.
* Server truth unchanged: TryParseV925 stops at [260]; only
  [251..259] (incl. MinLevel/MaxLevel!) are stored server-side.

**v1.11-fase7b implementation**:
* g_rtPatches 3 -> 6 (bullbase_fix / join_gate / join_gate_adv), all
  sig-gated, restore-on-detach, live-toggleable; kRtPatchCount.
* RTOP_ROOMBYTE(7) (which+val: writes record byte + FI mirror),
  RTOP_LEVELLIMIT(8) (min+max -> [258]/[259] + FI+0x136/0x137),
  RTOP_TOGGLE_BULL(9), RTOP_TOGGLE_JOIN(10) (patches 4+5 together).
* RTOP_KIND fix: BYTE write at FI+0x139 (the S95 dword write also
  zeroed the limit/nosummon/nopotion mirror bytes).
* Panel 352x796: 5 room-option toggles (live captions from the real
  record bytes), 3 level presets (1-50/1-99/51-99), "Entrar sin
  limite nivel", "FixBulls", and a live "sala-opts: nivel A-B |
  limite N | noS noP noW noR" readout; ids 2190..2200.
* /rix: sala [limite|nosummon|nopotion|noadvw|norandom <on|off|0..3>],
  nivel <min> <max>, entrar on|off, bulls on|off; parches now lists
  all 6; help/status/ready-line updated. Ini: fix_bullbase=1,
  join_gate=0, join_gate_adv=0.
* FALSE ALARM documented: "[h" appearing eaten in terminal output made
  g_rtPatches[hit] LOOK corrupted — hex proved the file was always
  fine (display artifact only; lesson: verify bytes, not renders).

**Verify: scripts/s96_verify.py 82/82 ALL PASS** — A: the crash chain
(export VA == WER offset; the cmp bytes; BullBase the ONLY NULL+count
class of 419; children exactly Alistar/Blackstar/Bull1-4; sig bytes at
RVA 0x635AD8; the class named 'NpcBullBase'; intact parent arrays). B:
join-gate stock bytes; capstone-emulated patches land on 0x5753CE/
0x574F58; the [edi+9]/[edi+0xA] reads. C: the 260-byte rep movsd, the
+0x44A4 base, all OK-handler writes (0x45A8/0x45AC/0x45B0 with correct
opcodes 89 88/89 90/88 88, MinLevel/MaxLevel 88 81/88 82), the record
arithmetic and the FI mirror math. D: source (version, all 6 patch
entries with RVAs, RTOPs + drain, constants, 15 new control ids
unique, every WM_COMMAND case, /rix commands, ini keys, panel 796,
S95 regressions: 3 old sigs still byte-true in the binaries + the
spawn convention + cap-3 + pump drain). g++ -fsyntax-only: 0 errors.

**Delivery**: RiXGames-SALA-S96.zip (src/rixgm.cpp + RiXGM.ini +
LEEME-S96-INSTALAR.txt + scripts/s96a..u + s96_verify + memory).
**Acceptance**: P1 summon Alistar 142 / Blackstar 143 / Bull — no
crash, spawns + TX 0x309; P2 FixBulls OFF -> crash returns (proves
causality), ON again; P3 the room-option toggles reflect live in the
sala-opts line and the reopened dialog; P4 /rix nivel 1 50 then CREATE
the room -> the list shows 1-50 for everyone; P5 /rix entrar on ->
enter low-level rooms; P6 stock client unaffected.
**Next**: in-game acceptance; the character features the user deferred.

## 29. S97 (2026-12-08) — FASE 8: PANEL v2 + THE ALISTAR FILE PATCH (v51 / 2.0-fase8)

**USER MESSAGE (the driver)**: "se sigue crasheando y nesesito un rework a
la ventana de obciones ordenalo mejor no lo coloques de forma simplona..
quier que se vea bonita ordenada de ultima generacion.. el menu... y lo
del alistar aun se sigue crasheando eso debe ser un patch directo al
entities entiendes? eso es una de las cosas que el gm este no puede
resolver." — Two asks: (1) the panel was a 352x796 single column of 70+
controls ("simplona") -> a REAL modern menu; (2) the Alistar crash
persists and the user (correctly) called that RiXGM cannot solve it ->
direct EntitiesMP patch.

**WHY THE USER IS RIGHT (the architectural insight of this session)**:
the BullBase crash happens in EVERY client that SEES the creature - the
0x309 spawn broadcast creates the NPC locally on each machine, and each
one walks CNpcAlistar -> CNpcBullBase (broken) -> 0xC0000005. RiXGM's
runtime bullbase_fix only protects the GM's own client. A crash fix is
not a GM "cheat function" - it is a factory defect repair - so the FILE
patch for everyone is the correct vehicle. (S94's "no file patches" rule
was about FEATURES; this is a CRASH FIX, and the user explicitly ordered
the file route.)

**THE v51 FILE PATCH (s97a/s97b/s97c)**:
* The stock v48 was LOST in the sandbox reset - derived it back from the
  delivered v49 by reverting the 2 summon-gate bytes at file offset
  0x27E285 (90 90 -> 74 2D): MD5 == aaae85aa3b820bea6f2dee361bf915b5
  EXACT (the S92 lineage math is a bijection).
* Re-ran the S96 research on the true stock: CNpcBullBase_DLLClass @ VA
  0x35635AC0 (file offset 0x6344C0 via .data delta +0x1600) is the ONLY
  broken class of 419 (array +0x18 = NULL, count +0x1C = 2).
* ORPHAN SCAN (s96n logic re-run): 15 orphan nodes exist but NONE belong
  to BullBase (wrong BSS region 0x35665B38+, scattered singles) - the 2
  "lost" components were NEVER EMITTED by the compiler; count 2->0 is
  the only faithful repair. TAURUS PROOF: CNpcTaurusBase_DLLClass ships
  count=0 from the factory and Taurus works - count=0 is the pattern the
  engine fully supports (children resolve through CNpcBase's 21 nodes).
* **entitiesmp-v51-BULLFIX.dll = stock + EXACTLY 1 byte** (file offset
  0x6344DC: 02 -> 00; the other 3 count bytes were already zero - the
  first s97c assertion expected 4 diff bytes and caught itself).
  MD5 49568ebd67e675062e48d792a1e2702d. v51 census: ZERO broken classes.
  GM sigs still stock on v51 (summon gate 0x27E285 = 74 2D, stage clear
  file 0x2E7F90 = 55 8B EC) -> RiXGM runtime patches keep working on a
  v51 client, and fix_bullbase reports RT_ALREADY (cur == to bytes).

**THE PANEL v2 REWORK (rixgm.cpp 1.11-fase7b -> 2.0-fase8, +474 lines)**:
* Client 660x600. Painted chrome (WM_PAINT): header band (#0D1017 + gold
  underline, "RiXGM" 24pt gold + subtitle + page name right-aligned +
  INSERT hint), nav rail (#10131A, 132px), status band (deep, 4 live
  lines), sticky-bar divider, flat 1px frames around borderless edits.
* 5 PAGES via ShowWindow switching (RixpSetPage; no comctl dependency):
  1 Comandos (GM cmds, moderacion DANGER-red, comando libre, mantenimiento),
  2 Criaturas (spawn + 4 ini-configurable quick favorites [creatures]
  fav1..fav4 = Alistar 142 / Blackstar 143 / Taurus 7 / Golem 4, help),
  3 Sala (kind x4, gametype x6, room-option toggles x5, Forzar limite 3,
  NEW "Sala libre" one-click = RTOP_FREEROOM(limit3 + 4x restrictions off
  + level 1-99), level presets 1-50/1-99/51-99/NEW 99-99 Solo GM),
  4 Parches (6 runtime toggles with one-line descriptions + v51 note),
  5 Chat (avisos, anuncio, m1-m5, templates help).
* Page 0 (always visible): sticky JUGADOR/TEXTO bar (the fields every
  template uses) + the 4 status lines + the nav rail.
* OWNER-DRAW BUTTONS (BS_OWNERDRAW + WM_DRAWITEM): flat RoundRect(7),
  category colors (primary gold / danger red / toggle green-gray-red from
  the live caption via RixCaptionState / nav rail items), pressed =
  RixDarken 26, focus dots, and the LIVE kind/gametype gets a gold ring
  (g_iLiveGt/g_iLiveKind fed by RixpRefreshRt, repaint only on change).
* Fonts: 5 Segoe UI faces (body 14 / title 16 bold / big 24 bold / small
  12 / section 12 bold) with stock-font fallbacks.
* RixpCtrl grew {page, kind}; table = 95 entries, all ids unique, every
  button wired to a WM_COMMAND case (5 nav + 4 fav by range). The old
  struct+table block was dropped; the new core sits BEFORE RixpOnButton
  (RixpDoSpawn extracted = the shared spawn executor for SPAWN/SPAWN3/FAV).
* New ids: FREEROOM 2205, LVL9999 2206, NAV 2210..2214, FAV 2220..2223.
  First draft CLASHED (FORCEL3+1 == 2174 == KIND0, LVL5199+1 == 2198 ==
  JOIN) - caught in design, never shipped.

**THE S96 TYPO BUG (found + fixed this session)**: the v1.11 patch table
shipped join_gate RVA 0x14F61 / join_gate_adv 0x14F29 - a dropped "7";
the gates live at VA 0x574F61/0x574F29 = RVA **0x174F61/0x174F29**. The
sig probe read 0x30000 too low -> RT_SIGSKIP forever -> "Entrar sin
limite nivel" NEVER worked in v1.11 (invisible: default OFF). Fixed in
the table + comments, and s97_verify now cross-checks every host-patch
RVA == documented VA - 0x400000 (B4) so the class of bug is unshippable.
Root cause of the miss: s96_verify checked the SOURCE for "0x14F61" and
the BINARY at 0x574F61 in two separate checks that never met.

**Verify: scripts/s97_verify.py 90/90 ALL PASS** — A: v51 (stock MD5, v51
MD5, 1-byte isolation, PE/exports identity, census 1->0 broken classes,
BullBase children, Taurus proof, GM sigs still stock); B: rix join-gate
stock bytes at the TRUE VAs + the B4 RVA<->VA cross-check; C: source
(version, ids, RTOP_FREEROOM wiring, 95-row table parse, 0 dups, all
buttons cased, RixpDoSpawn shared, theming WM_PAINT/DRAWITEM/palette,
GuiThread v2, LoadConfig favs, v51 texts, S94-S96 regressions incl. the
S95 spawn convention + cap-3 + the 4 binary sigs); D: g++ -fsyntax-only
0 errors (winstub REBUILT from scratch this session - the old copies
were lost in the reset; SEH shim __try->if(1)/__except(x)->else if(0),
__stdcall/__declspec no-ops, PE structs, ~90 API decls); E: ini fav keys.

**Delivery**: RiXGames-PANELV2-S97.zip (entitiesmp-v51-BULLFIX.dll +
src/rixgm.cpp + RiXGM.ini + LEEME-S97-INSTALAR.txt + scripts + memory).
**Acceptance**: P1 v51 on ALL clients -> Alistar 142 / Blackstar 143
summon + stage Bull spawns with ZERO crashes anywhere; P2 panel: 5 pages,
sticky bar, status band, flat buttons, gold live highlight; P3 one-click
favorites spawn; P4 "Sala libre" sets limit3+no-restrictions+1-99; P5
PARCHES page shows FixBulls OK (file-level with v51); P6 "Entrar" NOW
actually applies (watch the log line "rt join_gate OK"); P7 all S84-S96
regressions (chat/rix/F-keys/summon paths).
**Next**: in-game acceptance; the character features the user deferred.

## 30. S98 (2026-12-08) — FASE 9: ETERNAL-LIFE FIX + CRÍA BASE-8000 + STAGE SOLO (v2.1-fase9)

**USER MESSAGE (3 items)**: (1) "al invocar con el gm la criatura nace
pero al rato se bug y se sale"; (2) "cuando debe lanzarse una cría se usa
una base de 8000, es decir 8001 8002 etc"; (3) "añade una opción que me
permita iniciar un stage aun si es de obligación 1 2 3 4 personas".

**THE DESPAWN — root cause (fully reversed, bug #1)**:
* The stock rix.exe was re-derived from rix-v93-LIMITE3.exe by reverting
  the S93 17B room_limit3 write at file 0x15B823: MD5 bae5928c657cc4bc2a
  41e88ffc85c94f EXACT (bijective, same trick as s97a for entitiesmp).
* EVERY CNpcBase carries a LIFETIME: owner-side NPC tick (fn @
  0x35259600): now = [[0x354BE280]]->obj+0xC; second timer pair
  (+0x5B0/+0x5B4 -> 0x3515E7F0 = a buff-state clear); then
  **IsLocalEntity(npc) && ((now - [npc+0x39B4]) >= [npc+0x7E0]) ->
  ENpcDisappear ctor 0x3515DCF0 (event id 0x044D000E) -> SendEvent** (the
  event propagates: the creature leaves for EVERYONE).
* +0x7E0 (float seconds) is loaded from the creature's class stats at
  init — the `fld [stat+0x4C]; fstp [esi+0x7E0]` idiom appears in 32
  class functions (verify A7). CELL creatures (Golem/Taurus/Nak/Panzer =
  the shop summons) ship SHORT retail lifetimes — that is why a
  GM-spawned Golem vanished "al rato" exactly like a shop summon.
  Stage NPCs (MasterGolem etc.) ship huge ones (why the master golem
  never leaves). NOT the pool, NOT 0x306/0x308 (no senders exist —
  census), NOT the cría message.
* FIX (in RiXGM, GM-only, no file patch): after CreateEventCreature and
  BEFORE serialize/0x309: [ent+0x39B4]=0.0f, [ent+0x7E0]=100000.0f
  (~27.7h). Receiver copies never run the check (not IsLocalEntity
  there). Kill-switch [creatures] eternal=1 (default ON).

**THE CRÍA BASE-8000 (item #2 — confirmed, made visible)**:
* The 0x1F40 census (only 3+3 sites): entitiesmp SpawnNPC_n
  0x3527ECFC (mov ecx,0x1F40; add cx,[cell+4]), the validators
  0x3533B670/0x3533B75F (item flag check via GetItemSetupData/
  GetItemInfo->[+0x53]); rix fn1 0x4129ED / fn2 0x412D56 (sub 0x1F40),
  0x423AC9 (dead ReportUseInvalidCreature), 0x4AE681 (creature-stat
  lookup slot*0x3710 + level*0x84).
* items.dat ground truth (verify C): 8001=Panzer 8002=Crossbow 8004=
  Golem 8007=Taurus 8142=Alistar 8143=Blackstar — item id = slot+8000
  EXACTLY. The panel/F10//rix spawn already normalized (S95
  RixCreatureSlotFromId, id>=0x1F40 -> id-0x1F40) — the feature existed
  but was INVISIBLE. S98 makes it visible: report "slot N [item M]",
  panel help table, /rix criaturas line, ini comment.
* Retail cría chain (side-mapped for the memory): CPlayer::SpawnNPC_n
  (export 0x3527EC80, vtable slot .rdata 0x3550D258) spawns count
  creatures (loop body 0x351677B0 = SummonCreature variant: pool
  sess+0x294C count / +0x294D array[9] >=9 full, GetCreatureStr
  (cell.[4]), CreateNpc_t(world,pl,cls,1,-1), ESpawnNpc ctor 0x3515DAE0
  ([evt+0xC]=cellslot), **0x307** broadcast) then sends the 5-byte cría
  msg {u16 item=0x1F40+slot, u8 lvl, u8 x, u8 0xA} via vt[0x334] of
  [0x356B0964] = the EntitiesMPData global = rix [0x685320]
  CRakionWorldNet (set by rix 0x593066/0x594F8C through the exported
  ?SE_SetEntitiesMPData@0x3533BB20).
* CRakionWorldNet vt[205] = rix 0x464310: **if GetGameType()==7 (STAGE)
  -> NOT sent**; else wire op 167 (0xA7) via the S89 lobby sender
  0x45F710 (plainLen 0x213). Server relays; receivers: Dispatch(167) ->
  vt[167] = fn2 0x412B10: cell-state fields, ResetPlayerCell when
  kind==1, and **if msg[8]>0 && IsMasterSlot**: placement from
  GetEntityWithName(msg[9]) -> GetCreatureStr(msg[0xA]-0x1F40) ->
  CreateEventCreature -> Set_Gold_Master_Golem_Level ->
  SetEventItem(1) ([npc+0x810]) -> re-broadcast 0x309. So the retail
  cría ALSO materializes as an event creature on receivers.
* The Puppeteer (slot 124) launches its cría (Puppet slot 125) with the
  SLOT directly (push 0x7D @0x3520C48D/0x3520C473) via SummonCreature/
  SummonMapCreature (0x35165C30/0x3515EDE0 — its attack step 0x3520C2F0
  is their ONLY caller); [npc+0x39A0]=puppet, SetSummoner=[npc+0x39A4].
  ENpcDisappear senders censused: the lifetime tick (ours), 0x352587B3
  ((now-[npc+0x668]) vs const + state==2 + IsLocalEntity — a second
  expiry), 0x3516EED2 (puppet recall), 0x35172902, 0x35176054, others.
* Validator cluster 0x3533B640/0x3533B6C0/0x3533B7C0: **FieldInfo+0x13A
  = the REAL creature limit byte** (mirror of room record[261]) — the
  S95 "cosmetic" census checked the wrong offsets; the summon validators
  compare the player's creature count against FI+0x13A (gated by
  FI+0x140==1), plus item flag [GetItemInfo(0x1F40+slot)+0x53], plus
  slot==0xA1 forbidden, plus CP float compare. (RiXGM's panel bypasses
  validators entirely; a FUTURE "real limit" could write FI+0x13A.)

**THE STAGE MIN-PLAYER GATE (feature #3)**:
* rix.exe START-button handler: block @0x578DDE gated by [roomUI+0xC48];
  ebx = ?GetSelectLevelInfo@@YAPAU_s_stage@@XZ (entitiesmp 0x353AD410:
  stage-table lookup keyed by FieldInfo+0x12F = MapId); al =
  ?GetClientCount@FieldInfo; **cmp byte [ebx+0x116], al; jbe 0x578E3B**
  (0x578E02: `38 83 16 01 00 00 76 31`) — else popup lang 1756 "Not
  enough party members." and BLOCK. +0x116 = the stage's required
  players (1/2/3/4). Gate sig byte-UNIQUE in rix.exe. GetClientCount has
  only 2 callers (ours + the all-ready flow 0x4160BC). The sibling gate
  0x578E51 = battle-map round-state (lang 630), NOT stage players. The
  "Cannot start the game alone" dialog builder 0x5399C0 has ONE caller
  (0x53AAFB, the tutorial/stage-select flow) — not the room START.
* Servidor.exe is only a .NET launcher — the world server is not in the
  sandbox, so a server-side re-validation cannot be excluded (LEEME
  documents it; RiX pattern so far = client-side gates).
* PATCH #7 "stage_solo": rix.exe RVA 0x178E02 (VA-0x400000 cross-checked
  per the S97 B4 rule), sig/to 8B with EXACTLY one differing byte
  (offset 6: 76->EB, jbe->jmp = always start), default ON, ini
  [runtime] patch_stage_solo=1, live toggle RTOP_TOGGLE_STAGE=12 (pump
  -> RixRtToggleLive(6)), buttons on BOTH pages (SALA "Iniciar stage
  solo: ?" id 2230 + PARCHES "Stage: ?" id 2231), /rix stage on|off
  (RixCmdTogglePair generalized to idx 6), /rix parches 6th tag.

**The build (rixgm.cpp 2.0-fase8 -> 2.1-fase9)**: kRtPatchCount 7;
cfg_creatureEternal + cfg_rtStageSolo; the eternal write sits between
++made and the broadcast block (BEFORE serialize so a carrying
serializer would propagate it); spawn report "OK: N x slot S [item I]
vida perpetua (TX 0x309)"; CRIATURAS help rewritten (both ID formats,
eternal note); SALA page gains the STAGES section (note compressed);
PARCHES gains row 7; help/status/criaturas/ready lines updated
("fase9 ready ... eternal=%d"); ini gains eternal + patch_stage_solo
(dedup'd after a replace() hit two count=1 anchors).

**Verify: scripts/s98_verify.py 79/79 ALL PASS** — A: the lifetime
system binary truth (fsub/fld/IsLocalEntity/ENpcDisappear ctor+eventid/
SendEvent, 32 lifetime writers, Puppeteer 0x7D, the 0x307 broadcast,
both stock MD5s). B: the stage gate (bytes, unique, jbe target, both
IAT calls + names, lang 1756/659 in language.txt, the start-path call,
both sub-0x1F40 sites) + the full cría chain side-map (SpawnNPC_n
export+vt slot, 0x1F40 msg, [0x685320]->SE_Set, vt[205]=0x464310, the
==7 gate, op 0xA7). C: items.dat 5 mappings + creaturelist 7 slots. D:
source (version, 7 patches, B4 cross-checks incl. join gates, sig/to
single-byte diff, RTOP wiring both buttons, eternal-before-broadcast,
offsets/value, ini keys, panel ids unique 2230/2231, /rix wiring, S94-
S97 regressions: table/convention/cap-3/favorites). E: g++
-fsyntax-only 0 errors (winstub from S97). F: ini keys + comments.
Verify-bug lessons (again): encode EXACT bytes (fsub rm=esi is /r A6
not 86; 0x307 pushes 07 03 00 00); compute call targets in code, never
hand-hex E8 rel32; bytes_of needs a hex-digit lookahead so `0x116` in
comments does not inject 0x11; table-id regexes must accept wrapped
rows (`,\n` separators) — re.S alone is not enough.

**Delivery**: RiXGames-FASE9-S98.zip (src/rixgm.cpp + RiXGM.ini +
LEEME-S98-INSTALAR.txt + scripts s98* + winstub + memory).
**Acceptance**: P1 Golem/8004 summoned -> still there after 5+ min;
P2 second client keeps seeing it; P3 field 8001 == slot 1 == Panzer
(report shows both); P4 SOLO in a 2+-player stage room -> EMPEZAR
arranca (no "Not enough party members"); P5 /rix stage off/on (causal
proof); P6 both toggle buttons reflect state; P7 full regression.
**Next**: in-game acceptance; the deferred character features; open
lead: a "real" creature limit could write FI+0x13A (found this session).

=== S99 (2026-12-08): THE TEAM SELECTOR - aliado / salvaje / enemigo ===
User ask: "que podamos elegir si es del equipo aliado o salvaje (crias de
stage) o crias enemigas" (choose the summoned creature's team), tied to
the standing "crash al golpear la criatura" report.

**THE TEAM SYSTEM (complete binary map, engine+entitiesmp, all verified
by scripts/s99a..s99al + s99_verify section A)**:
* CMovableEntity **+0x26C = TEAM/SEAT byte**, +0x26D = sub-index.
  0x00..0x09 RED seats, 0x0A..0x13 BLUE seats, **0x14 (20) = GRAY =
  wild/stage/map-npc**; ctor default word[+0x26C]=0 (0x361C8ED2).
* Predicates (entitiesmp): ?IsRedTeam(ent) 0x3533D950 ([ent+0x26C]<=9),
  ?IsRedTeam(uint) 0x3533D970, ?IsBlueTeam(ent) 0x3533D980 (0xA..0x13),
  ?IsBlueTeam(uint) 0x3533D9A0, ?IsGrayTeam(ent) 0x3533D9C0 (=!red&&!blue),
  ?IsZombieTeam(ent) 0x343CA0 (+0x100==1 && +0x254 / fn 0x35029AF0).
* **?IsEnemy(a,b) 0x3533D9F0**: [a+0x26C] != [b+0x26C] (zombie mode
  special: both kind-1 -> compare +0x254). Different byte = enemy.
* **?SetEntityIdIndex@CMovableEntity(uchar a, uchar b) engine
  0x361C02E0**: [+0x26C]=a, [+0x26D]=b. THE canonical team writer.
* Entity kind **+0x100**: 1 player, 2 cell npc, 3 map npc, 4 master
  golem. CreateMapNpc@CWorld 0x360D8C80 writes 3 and, when H!=0 (5th
  arg), finds a free slot in sess+0x2048[0x41] and calls
  SetEntityIdIndex(**0x14**, slot) = GRAY + registry. CreateNpc (cell
  variant) is the kind-2 sibling.
* **CreateEventCreature@CSessionState 0x36122180 = CreateMapNpc_t(world,
  pl, cls, -1, 1)** - H=1 -> every GM/event creature is born GRAY 0x14
  with +0x26D = map-registry slot. (Retail cell summons instead:
  SummonCreature@CNpcBase 0x35165C30 -> CreateNpc_t(1,-1) -> ESpawnNpc
  {CEntityID summoner@+8, long@+0xC} -> SetSpawnVariable@CNpcBase
  0x35166D70 stores summoner at [npc+0x628], long at [npc+0x640]; team
  comes from the 0x307 RX, not from the event.)
* WIRE: 0x307 (cell) / 0x309 (map npc) senders SendInfoCreateNpcTo/
  SendInfoCreateMapNpcTo 0x36121FC0/0x361220A0 loop the session
  registries and call SendPacket_Reliable@CNet (0x36117BA0 ->
  SendData_Reliable 0x361176B0; codes 0x306..0x309 special-routed via
  relay/UDP in SendData 0x361173A0). RX dispatcher =
  **HandleMessage@CSessionState 0x361260F0**: jump table 0x36126D5C for
  codes 0x307..0x312. Case 0x307: reads [byteA ownerSeat][byteB subIdx]
  [ushort classid][placement 6x4][inner] -> GetGeneralNpcSlotIndex
  (0x36121BC0: pool2d sess+0x1D70[9*seat+sub], inc per-seat count
  sess+0x294D[seat]) -> AddRemoteGeneralNpc -> CreateNpc_t(entityId,0)
  + **SetEntityIdIndex(byteA, byteB)** (team = owner seat!). Case 0x309:
  same reads -> GetMapNpcSlotIndex(0x36121A20: registry sess+0x2048
  [byteB], class match via [ent+0x78]->class+0x28) -> AddRemoteMapNpc
  0x36121C90 -> **CreateMapNpc_t(entityId, H=0)** (NO team set -> ctor
  0) + `mov [ent+0x26D], bl` ONLY, then entity->ApplyInitData(inner).
* SERIALIZATION: GetCreateInfo@CNpcBase (vt+4, 0x35164F90) writes
  byte1 = (+0x100==3/4) ? GetBossSlotNumber(FieldInfo) : +0x26C; byte2
  = +0x26D (kinds 2/3/4); ushort classid ([class+0x20]+0x28); placement
  24B; then the INNER message via **GetInitData@CNpcBase (vt+0x134,
  0x351651C0)**: floats +0x270/+0x3970, byte +0x7C8, len+string +0x37C,
  **byte +0x26C (kind==3!)**, prior-target 3B (+0x7F8), flag bytes,
  +0x3908, +0x7D4, +0x640. **ApplyInitData@CNpcBase (vt+0x138,
  0x35168DD0) reads them back - INCLUDING +0x26C for kind 3.** => the
  team byte travels INSIDE the 0x309 inner payload; our existing
  broadcast already replicates any team we set before serialize.
* SAFETY CENSUS (why a kind-3 creature with ANY team 0..0x14 is safe):
  ClearNpcID@CNpcBase 0x3515EB20 is kind-gated (kind2: pool DEREG
  dec[sess+0x294D+team] + pool2d[9*team+sub]=-1 - the OOB-looking
  pool[0x14] path NEVER runs for kind 3; kind3: only [sess+0x214C]-- +
  registry[+0x26D]=-1). GetEntity@CSessionState 0x361217D0 is fully
  bounds-checked (kind1 seat<0x14 @+0x1D20; kind2 seat<0x14 & sub<9 @
  pool2d; kind3 b<0x41 @+0x2048; kind4 b<2 @+0x2040). The hit handler
  SetEAttackHitEvent@CNpcBase 0x35169730 = GetEntity(attacker kind,+26C,
  +26D) -> IsValidForEnemy 0x35166B20 (gated by +0x7E8, IsDead,
  summoner check, IsEnemy, class filters) -> SetTarget 0x35166CA0 -
  all NULL-safe, kind-3 lookups use +0x26D only. TestSkaModel@CCastRay
  0x360EE520 (hit ray): same-side protection (both <=9 or both 0xA..
  0x13 -> skip); the fi[team*0x5D5+0x149] read is gated by
  IsDerivedFromClass(entity,"Player") so creatures never index it.
  HandleMsgEvent@CSessionState 0x36125C90 = id-matching loop (safe).
  Note for the record: the pool-DEREG dec[sess+0x294D+team] CAN go OOB
  for a kind-2 cell creature with team >= 0x15 - not our path (kind 3),
  but the reason ally/enemy use REAL seat values 0..0x13.
* MasterGolem RX 0x36121D20: CreateMasterGolem_t + SetEntityIdIndex(
  byteA!=0 ? 10 : 0, byteB) - gold golems are hardcoded red/blue by
  byteA, NOT gray.

**The build (rixgm.cpp 2.1-fase9 -> 2.2-fase9)**: cfg_creatureTeam
([creatures] team 0|1|2, default 0 = salvaje = unchanged behavior);
kNpcOff_TeamSlot 0x26C / kNpcOff_TeamSub 0x26D / kRixTeamWild 0x14;
RixTeamName(). In RixSpawnCreatureExecute, right after the eternal
write and BEFORE the broadcast: team 0 -> [+0x26C]=0x14 (explicit);
team 1 -> mySlot (FI+0x75E6; falls back to 0x14 if slot>19); team 2 ->
mirror seat (mySeat<0xA ? +0xA : -0xA; slot>19 treated as 0). SEH-
guarded, logs the byte, +0x26D NEVER touched. Report: "OK: N x slot S
[item I] [aliado|salvaje|enemigo] ...". Panel page CRIATURAS: new
EQUIPO section (3 buttons RIXP_BTN_TEAM 2240..2242, active one gets
the gold ring like the SALA gametypes; layout compacted so nothing
crosses y=510). /rix equipo [salvaje|aliado|enemigo] (+ aliases
wild/gray/stage, ally/aliadas, enemy/enemigas; "team" alias command);
help/status/criaturas lines show the team. Ini: team=0 + S99 doc block.

**Verify: scripts/s99_verify.py 47/47 ALL PASS** - A: the whole team
system binary truth above as byte-exact checks (predicates,
SetEntityIdIndex, ctor default, CreateMapNpc 0x14, CreateEventCreature
H=1, GetInitData/ApplyInitData +0x26C, case table, AddRemoteMapNpc
only +0x26D, ClearNpcID kind-3, TestSkaModel Player gate, GetEntity
bounds). B: source (version 2.2-fase9, constants, the write block
between eternal and broadcast, SEH, only-+0x26C, 3 buttons + 3 cases +
gold ring, /rix equipo wiring, LoadConfig clamp, S97/S98 regressions,
0 dup ids, layout < 516). C: 15-case derivation emulation + mirror-
involution proof. D: g++ -fsyntax-only 0 errors. E: ini.
Verify-bug lessons: hand-hexing expected bytes from a disassembly LIST
is error-prone - dump the real bytes with a helper FIRST, then paste
(A1/A2/A11/A12 all failed on typo'd hex until re-dumped); MultiEdit
applies edits SEQUENTIALLY and a failed batch can leave EARLIER edits
applied - re-read the file after any failure; control-id 3026 was
already taken (page 3) - always census ids before adding.

**Delivery**: RiXGames-FASE9-EQUIPO-S99.zip (src/rixgm.cpp + RiXGM.ini
+ LEEME-S99-INSTALAR.txt + scripts s99* + winstub + memory).
**Acceptance**: P1 spawn with equipo=salvaje -> attacks everyone, same
as before (regression); P2 equipo=aliado -> YOUR TEAM cannot damage it
(enemy team can), it fights FOR you; P3 equipo=enemigo -> it attacks
you, you can hit it; P4 second client sees the same behavior (team
traveled in the 0x309); P5 kill/despawn a creature in each mode -> no
crash, no lingering state; P6 the 3 panel buttons + /rix equipo
reflect and change live; P7 the OLD hit-crash report retest - with a
real team byte on every creature.
**Next**: the in-game acceptance of the crash report (if a hit-crash
survives the team fix, capture the WER module+offset - the component-
table crash is already excluded for the other 418 classes); the
deferred character features.

=== S100 (2026-12-08): THE STREAM GUARD - the "crash despues de invocar" fix ===
User evidence: MonitorRix informe INFORME_20261207_202141 (uploaded in
commit 4d75eea0): rix.exe died 70.6s after launch, Event 1000 @20:21:36
Engine.dll 0xC0000005 offset 0x0004CA13 right after a summon; second
event @20:19:43 KERNELBASE 0x00119632 0xC0000005. Engine.dll MD5
AE5791BCEB213C43CBDE13D3D3DD5261 == the repo copy (byte-identical
analysis target).

**THE CRASH SITE (scripts/s100a/s100b/s100u)**: 0x4CA13 =
CTStream::ExpectID_t+0x53 - `mov ecx,[eax]` with eax=[stream+0x14] =
the READ CURSOR. Broken stream (unopened/failed/freed/past-end) ->
4-byte chunk-ID read faults. The whole family reads [this+0x14]
directly with NO bounds check and no AV handler (their SEH frames are
unwind scopes, not AV catchers). Second event = the Read_t memcpy twin
(KERNELBASE class).

**CTStream layout** (GetPos_t 0x4C2F0 probe): +0x00 vtable | +0x0C
buffer base | +0x14 read cursor | +0x1C max | +0x20 CTString
description (the FILENAME - what we log per deflection). Full map in
memory/DICCIONARIO-STREAMS.txt (new file, rule 10).

**The loader family**: 177 direct E8 callers of ExpectID_t + 13 of
GetID_t = the entire model/anim/mesh/skeleton/texture pipeline
(ADAT/ANOB/MTEX/BRSI/MESH/SKEL/ATCH/MICB/AFBB/MSHI/MITS/TITX/MIOF/
SKMI/MIAQ/AQAL/ALPA/PASP/MI3A/MI03/MISF/DICT/DEND). The summon path:
CEntityComponent::ObtainWithCheck 0x361492AA -> ReadModelInstance_t
0x36042B90 -> ExpectID_t. Exactly what runs when the AngelKnight boss
starts the sword-rain and lazily loads the hand-edited (v25) sword
files.

**The fix (rixgm.cpp 2.2-fase9 -> 2.3-fase10)**: runtime detours on
the FOUR chunk functions in Engine.dll (ExpectID_t 0x4C9C0, GetID_t
0x4C8E0, ReadFullChunk_t 0x4CC60, Read_t 0x2F20) - zero files
patched on disk. Each hook SEH-validates the cursor; if broken it
points it at a 16B dummy "RiX!" - a chunk ID that matches NOTHING
(verified against every real ID) - so the ORIGINAL code runs its own
ThrowF_t("Chunk ID validation failed") and the engine unwinds the
load cleanly (like any corrupt file: the model just does not appear,
the game keeps running). Read_t additionally zero-fills the dst
(<=0x1000 cap) and SKIPS the original call (no memcpy on garbage).
Every deflection logs the stream's FILENAME (+0x20) - the next run
names the exact broken asset. Counters in /rix status; /rix guard
on|off|log on|off; /rix diag checks the whole AngelKnight + sword
chain ON DISK (exists/size/first-chunk + TFNM refs + the v25 COLISION
box) without loading anything.

**Steal lengths**: ExpectID 5B (55 8B EC 6A FF) / GetID **6B** (55 8B
EC 83 EC 0C - the sub esp,0xC is a 3-byte instruction ENDING at fn+5:
a 5-byte steal would SPLIT it and desync the trampoline - the C3
boundary check caught this before delivery) / ReadFull 5B / Read_t 5B.
Patch = E9 rel32 (+1 NOP pad for the 6B), trampoline = stolen bytes +
E9 to fn+stealLen, orig[8] buffer, per-detour len field. Install on
the GAME THREAD (RixSgPumpTick from the pump hook, ~1 Hz, idempotent)
gated by: Engine.dll loaded + PE TimeDateStamp 0x57733B19 + live
prologue == signature. DLL_PROCESS_DETACH restores with the E9-landing
identity check.

**Verify: scripts/s100_verify.py 83/83 ALL PASS** - A: binary truth
(build stamp, the 4 prologues, the crash instruction bytes 0x4CA0D
8B 46 14 / 0x4CA13 8B 08, mismatch+throw path, GetID_t sret ABI +
twin deref, ReadFullChunk->ExpectID call, GetPos_t layout, Read_t
cursor advance, 177+13 xref census, 'RiX!' collides with no real ID).
B: source 2.3-fase10 (constants == binary, per-length sigs 5/6/5/5,
NOP pad, orig[8], hooks, install gates, pump-thread install, detach,
commands, ini, S99 regression intact). C: detour math emulated +
disassembled (patch = jmp hook + nops; trampoline = stolen bytes +
jmp fn+len; every fn+len IS an instruction boundary; steals are
position-independent). D: g++ -fsyntax-only 0 errors (winstub
extended with WIN32_FILE_ATTRIBUTE_DATA/GetFileAttributesExA/
GetFileAttributesA/FILETIME - sync rule). E: ini ships [guard]
enabled=1 log=1 + doc block.
RE passes: s100a..s100u in scripts/ (crash site, function RE, callees,
caller map, boundaries, chunk IDs, team cross-checks, 0x309 chain,
dictionary, GetInitData, statusbar, cursor readers, xrefs, dispatch).

**Verify-bug lessons**: capstone op_str is lowercase ("0x3604c9c5" -
compare lowercase or case-fold); a slice like data[a:a+5] ending
mid-instruction (GetID_t ret 4 cut at 0x4C923) breaks tail checks -
widen the window; MultiEdit sequential-application lesson bit AGAIN
(edit 6 failed, edits 1-5 applied - re-read after EVERY batch).

**Delivery**: RiXGames-FASE10-GUARD-S100.zip (src/rixgm.cpp +
RiXGM.ini + LEEME-S100-INSTALAR.txt + scripts s100* + winstub +
memory incl. the new DICCIONARIO-STREAMS.txt).
**Acceptance**: A1 summon the AngelKnight boss and let it do the
sword-rain: NO crash (the broken asset, if any, just fails to load -
watch RiXGM.log "stream-guard: ... cursor invalido ... \"%s\"" lines
naming the file); A2 /rix status shows "stream-guard=ON 4/4 hooks";
A3 /rix diag from the channel screen - send me its lines; A4
regression: F10/team selector/S89 chat/S97 panel all intact; A5 if a
deflection fired, fix or delete the named file (that is the TRUE root
asset repair).
**Next**: in-game acceptance; if a deflection names the sword file,
repair that .smc (the v25 COLISION edit) or re-extract it retail.

## S104 — 2026-12-09 — MONITORRIX v5: THE AUTO-MD5 SEARCHER (stale tables die here)
**User request**: "Necesito que arregles una cosa. MonitorRix-v2. MD5:
27523ec4810f743f141c77c640eedd2a esta es la version dll del entities.
y colocale un auto buscador de md5 para que no se quede desactualizado
la proxima vez."

**Work performed**:
1. Fresh repo fetch (Golden Rule #1). Diagnosed the rot: MonitorRix-v2's
   hardcoded `$mapa` was frozen in the v21/S41b era — informe
   INFORME_20261208_170302 proves the client loaded 5B557860 (v54
   DEMON-AMELIA) while the table only knew up to v21, so valid builds
   got flagged as "not in the table". Root cause: identity data living
   INSIDE code instead of in data files.
2. Recovered the COMPLETE MD5 lineage from TABLA-MD5-versiones.txt +
   all MANIFEST/MANIFIESTO files + CACHE/WORKLOG digests: entitiesmp
   v1-era..v54 (angel/swords chain, IMPARABLE chain, ANIM/BOSS chain,
   SUMMON/BULLBASE/AMELIA chain), the user-confirmed ACTUAL
   27523EC4810F743F141C77C640EEDD2A, the 1085 retail donor, the
   motor/Game DLLs, creatures.dat/items.dat/creaturelist.txt versions.
3. NEW `MonitorRix-v2/md5-diccionario.txt` (60+ curated entries, pipe
   format `MD5 | file | version | note`, auto-extensible).
4. MonitorRix.ps1 v4 -> v5 (S104): five new functions —
   Read-Md5EntriesFromFile (parses ALL 4 manifest line formats:
   hash-first, hash-last, "<name> MD5 <hash>" suffix, 2+-spaces),
   Get-Md5Dictionary (4-source merge, priority: kit-folder manifests <
   md5-aprendidos.txt < md5-diccionario.txt < built-in fallback),
   Resolve-Md5 (tolerates dashes/case/garbage, null on unknown),
   Register-UnknownMd5 (auto-queue to md5-desconocidos.txt: no unknown
   is ever lost again), Update-Md5Dictionary (menu option 8: scans any
   folder — client/server Bin — hashes DLLs+data, resolves versions,
   HARVESTS manifests found in the scanned folder with PERSISTENT
   learning to md5-aprendidos.txt, registers unknowns interactively or
   silent `-silencioso` mode). Versions now resolved at 3 points:
   watchdog startup log lines, module-snapshot block, and post-mortem
   informe (bracketed [version] next to every critical DLL MD5, unknown
   ones auto-queued). Menu header S26 -> v5/S104. v4 behaviors kept
   byte-identical (watchdog, WER, dialogs, ProcMon, cdb, history).
5. LEEME.txt of the kit updated (v5 sections: sources list, ACTUAL
   table, option 8, auto-created files, history). TABLA-MD5-versiones.txt
   extended with the missing v33..v55 chain + motor/datos + ACTUAL;
   stale "(ACTUAL)" flags on v23/creatures-v12 fixed.
6. VERIFICATION (Golden Rule #6): pwsh 7.4.6 linux-x64 tarball installed
   in sandbox. (a) Parser: 0 syntax errors on the full 1068-line script.
   (b) Functional: 37/37 tests PASS via AST-extracted shipped functions
   (harness in scripts/s104_functional_test.ps1 — tests the EXACT
   shipped code): dictionary build, curate-over-learn priority, all 4
   manifest formats parsed from REAL repo manifests, dash/case
   normalization, unknown-queue no-dupes/no-garbage, informe block
   formatting, option-8 full loop (scan -> harvest manifest from Bin ->
   persist to md5-aprendidos.txt -> register unknown -> re-scan
   recognizes -> no duplicates). THE TEST CAUGHT A REAL PRODUCTION BUG:
   Read-Md5EntriesFromFile's new return value polluted
   Get-Md5Dictionary's pipeline (callers received Object[] instead of
   Hashtable) — fixed by `$null =` suppression at void call sites.
   (c) git diff audit: changes are additive (5 functions + 3 small
   blocks + menu lines), nothing else touched.
7. Memory-gap repair (Golden Rule #4/#9): S101-S103 (v53-v55 Amelia
   chain) shipped memory updates that never landed in git —
   MANIFEST-MD5-v55.txt lists memory/* hashes that do NOT match the
   repo copies. S104 appends to BOTH lineages (root + memory/) and
   this entry records the gap.

**Backfill note (from LEEME-S101/S103 + MANIFEST-MD5-v53/v55, the full
session logs were never committed)**: v53 (S101) = Demon Amelia beta
(NpcDaemonAmelia.ecl 8158, cells UI tex, creaturelist, items v1);
v54 (S102) = AMELIA final dll 5B557860; v55 (S103) = items.dat rebuilt
with record 8158 INSERTED IN ORDER (retail parser stops at the 42501
cap — S101 had appended 8158 after it, so the client's item tree never
saw it -> 0xC0000005 inventory crash; fixed by ordered insert, dll
unchanged). creatures.dat c259b97e + creaturelist b0660e73 are the
S103 pair.

**Deliverable**: RiXGames-MONITORRIX-v5-AUTOMD5-S104.zip (modified/
created only): MonitorRix.ps1 + LEEME.txt + md5-diccionario.txt (kit),
TABLA-MD5-versiones.txt, LEEME-S104-INSTALAR.txt, and the updated
memory sets (CACHE/LEARNING/WORKLOG at root AND memory/).

**Acceptance (user)**: run MONITOR_RIX.bat option 1 -> the "DLL EN
JUEGO" lines must show the resolved version and EntitiesMP.dll must
print "[EntitiesMP.dll ACTUAL ...]" for 27523ec4...; the next INFORME
must carry bracketed versions in "DLL en juego al morir"; option 8
pointed at the Bin should identify every DLL; any brand-new dll build
shows "version NO REGISTRADA (auto-anotada)" instead of a dead table.

**Open threads**: the ACTUAL entities build (27523ec4) has no build
record in this repo (presumably produced in an uncommitted session
after S103) — label is "ACTUAL (post-v54)" until the user names it;
option 8 re-scan on the user's Bin should confirm what else differs
(md5-desconocidos.txt tells us).
