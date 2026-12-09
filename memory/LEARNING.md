# LEARNING — HITS & MISSES MEMORY (Rakion mod)
> Golden Rule #6: record every lesson so quality keeps improving. Read before designing any new patch.
> English on purpose (user request). Update after every session.

## A. HARD-WON LESSONS (ordered by impact)

1. **Damage delivery must use the retail chain, not invented calls.** v31 tried direct ReceiveDamage with attacker=sword → rejected in-vivo by the receiver (attacker validation/team-check). The retail ALWAYS passes a real combatant NPC as attacker. Fix pattern: spawn the retail child entity (CIceWind 0x56a01) with a properly built EIceWind event and let the retail chain deliver. → v32 works.
2. **Without physics+collision flags the engine treats an entity as decoration.** Swords had no `SetPhysicsFlags(0xa0000204)` + `SetCollisionFlags(0xa3ac08)` → engine never generated touch events → "sword passes through the dragon" was a motor-level symptom, not a damage-filter symptom.
3. **Damage is applied AFTER the stagger dispatch in NPC ReceiveDamage** (tail: vt slot 0x258 + damage math) → skipping the stagger for "unstoppable" mode does NOT change damage. This is why the v33 anti-stagger is safe.
4. **The retail unstoppable pattern already exists**: golems are exempted by class NAME (`IsOfClass` "NpcMasterGolem"/"NpcGoldGolem") in every effect branch. Cloning the pattern (gate by slot instead of name) is the house style: 5-byte hook + stub in .exp2.
5. **User's client is Rakion v925**; openrakion docs are v258. Skeleton/class names/pipeline carry over (~85-95% concept coverage), but addresses/offsets NEVER transfer — re-locate per binary. Proven in practice: SE1-knowledge-based patch worked on the 925 DLL.
6. **Decompiled native C++ cannot be recompiled** (no .NET): use SE1 public sources + openrakion docs as dictionary, patch bytes surgically. Never attempt full rebuild of Rakion's EntitiesMP.
7. **Patch geometry house style**: hook at a call site (5 bytes, E8 rel32) + stub in .exp2 free zone + gate by boss slot (156) → minimal blast radius; all other entities run original bytes.
8. **Data file edits are REBUILDS not patches** when strings are variable-length (items.dat name): shift the file, fix offsets. Always verify lineage (MD5/expected structure) before touching bytes; abort on mismatch.
9. **Emulation before delivery**: unicorn battery with the REAL stub + REAL ctors + thunks, mocks ONLY in the IAT (like the loader does). 17/17 (v32) and 5/5 (v33) batteries caught: missing memset mock, cdecl cleanup double-wipe (stack shift), float typo 0x42420000 vs 0x42480000.
10. **Never pipe long scripts through `head`** — SIGPIPE killed a builder mid-write leaving a stale DLL (fixed by re-running). Always write scripts to files and let them finish.
11. **Static verification batteries can have bad EXPECTATIONS, not bad DLLs**: e.g., hook E8 byte doesn't change (only rel32 differs), and stub zeros matching pre-existing zeros — count only real differences (8 calls + final jmp, not 9).
12. **Unicorn 32-bit**: no FS_BASE; memset mock must return with `ret 0xc` semantics ONLY if the callee cleans — memset is cdecl so the CALLER cleans; double-cleaning shifted the stack and zeroed ebx/esi.

## B. RE FACTS THAT PAID OFF

- The class-name string table inside EntitiesMP is the fastest locator (Ghidra search "Dragon"/"Nak"/"Blazer"); ECC registration strings expose every class.
- The `[name*, binder 0x352B42D5, class_id, parent_def*, factory*]` descriptor layout dumps the whole class census.
- Projectile impact → children + area dealer (variant 04, id 0x1f504) means damage chains are DEEP state machines (Jump/Return CRationalEntity FSM); follow event registrations instead of guessing call graphs.
- Poison tick pattern (0x35214d60) was the correct "attacker semantics" reference for any direct-damage design.
- IAT 0x354be000-0x354bf030 (Engine.dll, 1036 imports) — resolve every slot BEFORE interpreting any call in that range; a broken VA→offset bug in read_cstr produced phantom `None` names (pass VA not offset!).

## C. SESSION LOG OF LESSONS

### S59 (v32 session)
- HIT: reverse the WORKING damage path (Nak bombs, Blazer fire) and copy its recipe — "don't guess, transplant".
- HIT: single-caller tracing (Dragon FireBall loader 0x350171e0 ← 0x3501e70f) collapses call-graph complexity fast.
- MISS: initial design assumed the projectile itself delivered damage; actually children/dealer do. Follow event registrations (0x25b family) to the end.
- MISS: v31's attacker choice (sword) — validated attacker semantics against retail BEFORE delivering next time.

### S60 (v33 session)
- HIT: the "unstoppable" secret was already in the binary (golem exemptions) — search retail for the feature you want before inventing it.
- HIT: stats panel mapping from creature book (s4/s7/s9/s10/s11/s16) — calibrate with the in-game panel values.
- MISS: sandbox recycled → data trees lost; only the DLL line survived. LESSON: ask user to re-upload DATA files EARLY; DLLs alone are not enough for stats/rename tasks.

### S61 (this session, 2026-12-05 — context recovery)
- HIT: shared-chat link content is recoverable with agent-browser headless (JS app; direct API GET 403s "Not authenticated" even with X-Device-ID/X-FE-Version headers). Extract `document.body.innerText` after ~8s wait.
- MISS: sandbox was recycled — everything under rakion/ had to be rebuilt from the recovered chat. LESSON: keep memory files INSIDE the project (they survive), re-create scripts as needed, and ALWAYS push the memory zip to the user so a fresh sandbox can be re-seeded from the download folder.
- NOTE: fetch of support repos done at session start (Golden Rule #1): openrakion master fetched (structure + key audit docs), Croteam SE1 sources structure confirmed.
- HIT (user correction, now Golden Rule #12): always COPY the input files on arrival and work on the copy, never modify the user's uploaded original in place, and start executing the ordered task immediately on the copy.

### S62 — 2026-12-05 — v34 IMPARABLE-FIX (root cause del fallo v33 en juego)
1. **MISS CRÍTICO (v33): el gate leía un campo FANTASMA.** [this+0x38ac] no existe en el layout del NPC: CERO escrituras en todo el DLL (census modrm mod=10 lo demuestra). El gate comparaba basura ≠ 156 → caía SIEMPRE al stagger retail → el boss seguía con animación de dolor. Regla eterna: **antes de gatear por un campo, CENSAR sus writes/reads en el binario completo; un campo sin writers no existe.**
2. **HIT: la identidad REAL de un entity es su PUNTERO DE VTABLE.** El ctor del clon NpcAngelKnight1Exp (RVA 0x9a9420, .exp2) ejecuta `mov [esi], 0x359a9000` — instala SU vtable propia (copia con slot[68]=0x35176b10). En runtime, TODO entity del boss tiene [this]==VA(0x359a9000). El gate v34 compara [ecx] contra ese VA: identidad exacta, cero falsos positivos (ninguna otra clase apunta ahí).
3. **HIT: imm VA absoluto = RELOC HIGHLOW obligatorio.** El stub v34 usa `cmp [ecx], 0x359a9000` (imm32 VA). Sin un fixup nuevo en .reloc (page 0x9a9000, offset 0xa62) el imm quedaría estático bajo ASLR. Se añadió la entry al bloque existente (block_size 372→374, entry 0x3a62, sin duplicados tipo3, pefile parse OK). Mismo patrón que ya usaba el ctor del clon (reloc @0x9a948e).
4. **HIT: `IsOfClass` decodificado** (engine.dll RVA 0x139890): compara `entity->[0x78]->[0x20]->[0x20]` contra la string — es el nombre de clase del CEntityClass HEAP. Así es como el retail exime a NpcMasterGolem/NpcGoldGolem del stagger. El clon 'NpcAngelKnight1Exp' también podría eximirse por nombre vía IsOfClass, pero el puntero de vtable es más barato (sin import ni string) y exactamente igual de robusto.
5. **GOTCHA: las entries tipo 0 (padding) del .reloc son legales y pueden "desordenar" el bloque** — el chequeo de orden debe filtrar tipo==0. Windows loader itera todas; lo único prohibido es duplicar un mismo fixup tipo3.
6. **GOTCHA: dumps dword-interleaved mienten.** La string 'NpcAngelKnight1Exp' vista como dwords parecía ruido binario; leída como bytes es la string del nombre del clon (rva 0x9a9500). Siempre ver ambos BEFORE de descartar un dato.
7. **HIT: verificación 13/13** (9 estática + 4 unicorn en 2 bases: boss→RET sin stagger con stack/eax intactos; NPC normal→jmp al stagger). El diff v33→v34 quedó confinado a 20 bytes (stub 14 + padding 4 + block_size 2 + entry nueva 2). Blast radius mínimo.

### S63 (2026-12-05 — Diablo deep-RE + v35 IMPARABLE real)
1. **HIT: el "modo imparable" del Diablo es AUSENCIA total de stagger.** CNpcDiablo::ReceiveDamage (0x1a31d0) es un override PROPIO de 608 instrs que aplica daño/knockback/sonido/VFX pero NUNCA crea pain-children. No hay flag mágico: la inmunidad es "no llamar al stagger". El_override del angel (0x176b10, compartido por 135 NPCs) SÍ llama a 5 funciones de dolor.
2. **MISS CRÍTICO (v34): el stagger del angel tiene 5 RUTAS, no 1.** El ReceiveDamage del angel despacha por damage-kind [edi+0x50]: 0x72→0x175690, 0x7f→0x167f80, 0x70→0x168220, 0x81→0x1680c0, 0x83→0x175410. El hook v34 cubría solo 0x72. Regla eterna: **antes de gatear UNA ruta, enumerar TODAS las rutas de la feature en la función completa (census de call-sites de las 5 funciones de dolor y sus guards).**
3. **MISS (bug latente v34): 'je +6' caía 1 byte MÁS ALLÁ del ret.** Layout del stub: cmp(6)+je(2)+jmp(5)+ret(1)=14B; el je está en +6, su next-instr es +8, target correcto = +13 (el ret) => rel8 = +5. Con +6 caía en el padding tras el stub (00 00 = add [eax],al...). El v34 falló en juego por las DOS causas a la vez. LECCIÓN: emular SIEMPRE la rama de RET del stub, no solo verificar el jmp (la estática 13/13 del v34 no ejecutó el je).
4. **HIT: unicorn debe cargar las secciones POR RVA, no el file lineal** (fileoff != RVA: .rdata RVA 0x4be000 @fileoff 0x4bce00). Y el mapa debe cubrir el VA VIRTUAL del .exp2 (0x9a9000+0x12400=0x9bb400 > tamaño del archivo físico).
5. **GOTCHA: nunca desplazar el tail del .reloc completo para hacer crecer un block** — el tail incluye el terminator + 9.6KB de padding y el fin del .reloc linda con el .exp2: el shift pisó 6B de la vtable del clon. El block crece IN SITU y solo se mueve el terminator dentro del padding.
6. **HIT: stagger A (0x175690) y stagger B (0x175410) tienen guards y pain-children distintos** (0x3920/0x391c/0x44d09 vs 0x3948/0x3944/0x44d0e). Cada damage-kind tiene SU estado de dolor. El stagger no es una función: son 12+ funciones de dolor censusadas por pain-child id.
7. **HIT (data): "reacción" = s10 (recovery time) de creatures.dat.** Diablo retail = 5.0 curva; angel v33 = 1.5 flat; v35 = 0.5 flat (99 niveles). El único valor 1.5 del bloque 156 era s10: interpretación sin ambigüedad.
8. **GOTCHA: la 'entitiesmp_retail_pristine' del work dir NO era retail** (MD5 ddcc30a9 = v33 con hook+stub ya instalados). El retail real se recuperó del zip v23 FUSION (31afe1ec). Para diff contra retail: verificar MD5 contra el histórico del repo, no confiar en el nombre del archivo.

### S64 (2026-12-05 — el veneno murió por CONVENCIÓN DE LLAMADAS)
1. **MISS CRÍTICO (v35): reemplazar `call` por `jmp` rompe el callee-cleanup.** Las funciones de stagger del RD del angel son callee-cleanup: `ret 4`, `ret 0x7c`, `ret`. Con jmp no hay retaddr nuevo: el `ret N` del callee consume el PRIMER ARG como dirección de retorno => stack corruption en TODA NPC dañada por esas ramas (mató la cadena de ticks del veneno del usuario). REGLA ETERNA: **un hook sobre un `call` a un callee-cleanup debe seguir siendo `call`, y el stub debe replicar el cleanup exacto (`ret N`) en su rama de escape.** Extraer el ret N del callee ANTES de diseñar el stub.
2. **El veneno no estaba roto: estaba intacto.** Diff byte a byte contra el zip v23 del usuario (referencia de oro): ficha ECC (0x9a94c0: array 0x359a9b00, count 3) y thunks .text (0x49a669/70/89/c0, 0x4b8f66) idénticos en el linaje v34. El fallo fue secundario (stack), no directo.
3. **Los nodos del veneno NO viven en el file .exp2** (0x9a9b00 en ceros en TODAS las versiones, incluida la que funciona): los thunks XCU los CONSTRUYEN al cargar la DLL. Verificar "presencia" con la ficha+thunks, no buscando bytes en .exp2.
4. **Batería que no ejercita la VUELTA del callee no detecta bugs de convención.** La 20/20 del v35 era cierta para lo que medía (llegar al stagger/volver del stub), pero nunca dejó que un callee real hiciera `ret N`. La batería v36 mide PC==retaddr y ESP restaurado +4+N, y para npc: [esp]==retaddr del call y args intactos al ENTRAR al stagger (layout retail).
5. **Expectativas del test ≠ DLL rota** (otra vez, lección #11 de S60): el caso npc fallaba 10/10 por un stack manual desplazado en el PROPIO test (escribí retaddr manual + el call empujó otro). El layout retail del caller: args en [esp], el call empuja retaddr ENCIMA.
6. **Censo de rets por función = firma de convención**: stagger A 7 rets (c3/c204/c208 mixtos pero el flujo lineal de entrada usa UNO: c3), 0x7f: ret 4, 0x70: ret 0x7c (empuja 0x78+4), 0x81: ret 4, B: c3. El cleanup es CONSISTENTE por call site (si no, el retail estaría roto): usar el ret del flujo lineal de entrada, no cualquier ret del cuerpo.

### S65 (2026-12-05 — Diablo full breakdown: stats, damage table, attack FSM, content audit)
1. **HIT: clonar con `--depth 1` puede entregar un estado VIEJO del repo.** El checkout inicial era bac3f138 (v33 DLL) pero origin/main ya tenía 2 commits más (S62-S64: v34-v36). Toda la primera pasada corrió contra el DLL v33 y hubo que re-verificar TODO contra el v36 real. REGLA: tras `git clone`, `git fetch --deepen` y comparar `HEAD` vs `origin/main` ANTES de analizar; re-ejecutar la batería contra el HEAD real. (La batería 24/24 dio resultados distintos en v33 vs v36: el control positivo del dispatch compartido cambia porque v36 hookea las 5 llamadas a efectos → el check debe mapear los stubs 0x9a9a60/80/98/c0/e0.)
2. **HIT: la region secundaria de creatures.dat NO está en cero para los Diablos** (la nota S18 "los Diablos van en CERO" era incorrecta o mal aplicada): 363 B = 11 skills x 33 B con los hit1..hit4 y 6 floats de geometría por skill. Ahí vive la TABLA DE DAÑO del cliente (hitN x STR x 0.01). Corrección registrada en DICCIONARIO-DIABLO + CACHE.
3. **HIT: el número de sesión no se elige: se CALCULA del WORKLOG + git log del repo.** La primera numeración (S61) colisionaba con sesiones ya registradas. Verificar SIEMPRE el WORKLOG.md + los últimos commits antes de numerar la sesión propia.
4. **HIT (formato EID resuelto): entidad = (classId<<8)|serial, evento de clase = (classId<<16)|código.** Verificado con CNpcWatcher 0x44d01 (clase 1101), FreeFall 0x45f01 (1119), CIceWind 0x56a01 (1386), proyectil fuego diablo 0x56502 (1381 serial 2), eventos diablo 0x5650026/29/2c. NOTA: los NOMBRES de clase en los registros DLLClass pueden estar REUTILIZADOS/engañosos (clase id 1386 se llama "NpcArchangelBase" pero su vtable/código es el CIceWind de S59; clase 1101 se llama "NpcBase"): la identidad REAL es el New()/vtable/código, no el string.
5. **GOTCHA: mis propios checks pueden pasar por la razón equivocada.** El primer run de la batería dio "Diablo RD no llama stagger = OK" con el escaneo de calls usando base RVA (targets desplazados 0x35000000): los 5 OK eran falsos positivos de "no match". Detectado porque el CONTROL POSITIVO falló → regla: todo check negativo necesita su control positivo en la MISMA unidad de medida (si el positivo falla, el negativo no vale).
6. **HIT (palancas para criaturas "caster"):** los stats ofensivos de un NPC no viven solo en el bloque primario: STR(s2) escala TODOS los golpes (hit x STR x 0.01) y la secundaria lleva el daño base por skill. Buffear un Diablo = tocar s2 (todo escala) o un solo skill en la secundaria (quirúrgico).
7. **GOTCHA: línea ≠ slot en creaturelist.txt** (hay líneas de comentario/cabecera): sed -n '53p' entregó el slot 48. Parsear por el PRIMER campo numérico de la línea, no por número de línea.

### S66 (2026-12-05 — v37 IMPARABLE NATIVO: the Diablo pattern applied to the Grand Paladin Angel)
1. **HIT: the cleanest possible patch is a vtable slot pointing at RETAIL code.** The whole v37 = ONE dword (clone vtable slot[68] -> the Diablo family's own ReceiveDamage 0x351a31d0) + restoring the previous session's 25 hook bytes to retail. 21 bytes total, zero new code, ASLR-safe for free (the slot's reloc entry already existed — CHECK the reloc before adding: if the dword already held a VA, its fixup exists).
2. **HIT: hook removal is a FEATURE, not a regression.** Replacing the shared-dispatch hooks (v33-v36) with the native override restores the shared ReceiveDamage to byte-identical retail — the poison-chain risk class (S64's incident) is eliminated for every NPC. The old stubs stay as documented dead bytes (their relocs are harmless on non-executed code).
3. **HIT (census method): enumerate ALL callers of the target functions before claiming a feature is covered.** 46 direct callers of the 5 pain functions = 13 family-RD copies + 2 dead branches in the CNpcBase FSM dispatcher (states 0x19A502E/0x19A502F -> Tried/Weakening have ZERO senders in entitiesmp+engine+gamemp). Only the RECEIVER's own family RD runs on it, so a vt[68] override covers 100% of the live CC paths.
4. **CONFIRMED (RD signature): ReceiveDamage is thiscall, arg1=[ebp+8]=ATTACKER, arg2=[ebp+0xc]=DamageInfo*, `ret 8`.** Never before executed in emulation; now proven by running the full retail RD from entry to ret.
5. **GOTCHA (unicorn): `emu_start(uc, begin, until=X)` STOPS BEFORE EXECUTING X — code hooks do NOT fire at the stop address.** Reaching the UNTIL without error IS the proof of arrival; do not also require a hook hit there.
6. **GOTCHA (x86): `loop` with ECX=0 wraps to 2^32 iterations** — my byte-loop memmove mock marched into unmapped memory. Use `rep movsb`/`rep stosb` (n=0-safe AND fast in unicorn).
7. **HIT (Xenesis anti-cheat decoded): CNpcBase numeric fields are HOPPING properties {u32 enc_value, u32 key}** read/written via getter 0x29af0 / setter 0x158f40 / dispatcher 0x4aa00 -> xHoppingMemory::get/set ([0x354be584]/[0x354be700]), with KEY ROTATION on every access (obfuscated walkers 0x15d560/0x15d5a0/0x15d5c0, PRNG 0xb08c0, lazy 4.4MB static table). Emulation recipe: implement get/set as PYTHON hooks with state (immune to rotation) and assert on the recorded setter ARGS, not on re-reading the field (the retail code RESETS [0x278] to 0 after the death check anyway!).
8. **MISS almost-shipped: my first battery mock emulated `ret N` cleanup as esp+=N, forgetting the RETADDR slot.** Correct: esp += 4 + N when intercepting a stub called via `call`. Symptom: the next `ret` popped a stale arg and jumped into entity data. The v66 battery's get/set hooks now encode the +4 explicitly.
9. **HIT (test-authoring): assert on the RECORDED call arguments, not on post-state.** The HP setter receiving exactly 900.0f (1000-100) and the secondary setter receiving exactly -50.0f (0-50) prove the retail damage math end-to-end; the later retail [0x278]=0 reset is not a bug and would have produced a false failure.
10. **GOTCHA (deep-CRT in emulation): C++ exception machinery (new-with-EH wrappers, __EH_prolog3, std::vector growth) cannot run under unicorn.** Intercept the top of the offending helper with a canned return; prefer intercepting the OUTERmost helper that is common-skeleton (identical in both RDs) so the coverage loss is provably irrelevant to the delta being tested.
11. **HIT (battery library): the IAT mock table + TEB/page-0 SEH chain + scratch layout + python get/set hooks in scripts/v37_unicorn_battery.py are REUSABLE for any future full-RD / damage-pipeline emulation.** The Xenesis lazy static init allocates ~4.4MB on first hopping-access — give the scratch at least 8MB and place the stack ABOVE the heap zone.
12. **PROCESS: when the user asks for a feature that a previous session already delivered via a hack, don't just answer "it's done" — check whether the NATIVE retail mechanism (this session's RE product) is strictly more robust, and offer/apply it.** The user's phrasing "añadir el anti stagger" after reading the S65 research was implicitly "do it the Diablo way".

### S67 (2026-12-06 — v37 VERIFIED IN-GAME: the native pattern is the proven one)
1. **HIT (final confirmation): the vtable-slot transplant is the house pattern for NPC behavior changes.** v37 = ONE dword pointing the boss clone's vt[68] at the retail Diablo ReceiveDamage; it passed the in-game test on the FIRST try. The 5 hook-based iterations before it (v33 broken gate, v34 one route, v35 broken poison, v36 working-but-fragile) never got a first-try pass. RULE for future features: **prefer "point the entity's vtable at retail code that already does what you want" over any hook farm** — census the retail first (S65-style); the feature usually already exists in some NPC family.
2. **HIT (verification chain): prove TESTED == DELIVERED before recording a user confirmation.** On confirmation, re-fetch the repo and byte-compare the binary the user runs against the delivered build. v37: repo HEAD be15a53e entitiesmp.dll == delivered (cmp OK, d87e9d97...). A confirmation without identity proof could validate the wrong build.
3. **PROCESS: user confirmations are DATA — record them with exact scope.** They now go to memory/DATOS-ENCONTRADOS-VERIFICADOS.txt with date + what was confirmed AND what was NOT explicitly tested (normal-NPC stagger / poison / swords under v37: no failure report, but not formally confirmed). Future sessions must know the difference between "verified" and "no failure reported".

### S68 (2026-12-06 — v38 BERSERKER: panel labels, runtime vtables, decoys)
1. **HIT (calibration): the Fandom wiki panel values CALIBRATE the creatures.dat series perfectly.** Dragon (Original) wiki stats (Attack 90, Energy 260, Speed 3.0, Attack Speed 8.0, Vision 100, Speed (distance) 6.0, Attack Speed (d.) 6.0, Recovery 0.15) matched the dragon dump (slot 9) exactly on s2/s4/s8/s9/s10/s12 — giving the DEFINITIVE panel label map: Attack=s2, Energy=s4, Attack Speed=s8, Vision=s9, Speed (distance)=s10, Attack Speed (d.)=s12, Recovery Time=s15, Speed=s20. The user's 5 cited current berserker values then matched block 106 100% — zero-guess mapping. RULE: when the user names stats, match THEM (their numbers are the panel's), not our old labels.
2. **MISS (historical, now corrected): s10 is Speed (distance), NOT recovery; Recovery Time = s15.** S60/S63 mapped "recovery/reacción" to s10 based on "the only 1.5 in the block" — the angel's v35 "reacción 0.5" actually edited Speed (distance). The angel is in-game-verified working, so NO retroactive action was taken; only the map was corrected (CACHE §6d, PROJECT_MEMORY §12). LESSON: a unique-value match is a HYPOTHESIS; label calibration needs a cross-check (wiki dump) or explicit user confirmation.
3. **HIT (critical method): the RUNTIME vtable is the one the New/factory INSTALLS (`mov [esi], imm32`), never the ECC-ficha mirror.** The berserker's ECC mirror (0x4e694c) had a plausible 49-instr "ReceiveDamage stub" at offset 0x110 — a DECOY: the real vtable is 0x4e6b2c (installed by New 0x3517c560 + in-place ctor 0x3517c6d0). Always: locate exports → find the ficha → THEN chase the installer before patching any slot.
4. **GOTCHA: a decoy stub lived at "slot 106" of the real vtables — the SAME NUMBER as the berserker's creatures.dat slot. Pure coincidence that nearly produced a wrong-patch narrative.** Numbers that "line up" are not causality; verify the slot SEMANTICS (the RD export name at slot 68) before trusting geometry.
5. **EXPECTATION FIX (lesson 11 again): a 1-dword VA→VA patch diffs 3 bytes, not 4** — both VAs share the high byte 0x35. The static check must assert "diff confinado al dword del slot", not "exactly 4 bytes".
6. **HIT (data-edit policy): "de 220 a 385" on a leveled stat = SHIFT THE WHOLE CURVE, not a flat write.** Flat 385 would make nv99 WEAKER than retail (1298). Energy/Attack/SpeedDist got whole-curve shifts (+165/+20/-1.0); the two attack-speed curves were rebuilt linearly to the retail floor (1.2→0.5, 1.5→0.5) honoring the user's "escalable por nivel".
7. **HIT (verification reuse): the v37 unicorn battery framework ports to ANY vt[68] transplant in ~30 lines of diffs** (swap VT68_RVA + add relocated-image slot checks for sibling classes). The golden/white/base-wolf retail checks in the judge are what prove the blast radius is exactly one creature.
8. **PROCESS: when the user distinguishes creatures by name ("a diferencia de golden wolf y white wolf"), VERIFY the class tree.** The wolves really are separate ECC branches (Berserker 0x52d→BerserkerBase 0x52c vs Golden/White→WolfBase 0x525) — the user's taxonomy matched the binary's.

### S69 (2026-12-06 — v39: recovery time reverted; a data stat that is NOT free)
1. **HIT (verified in-game by the user): Recovery Time (s15) is NOT a free stat — it is coupled to the NPC attack-chain FSM.** Berserker at recovery 1.9 (v38; retail 2.5) animated the attack but the 2nd combo hit NEVER came out. Fix v39 = copy the retail 99-dword series back BYTE A BYTE. RULE: stats that gate state-machine TIMING (recovery) must not be lowered below retail without auditing the FSM; magnitude stats (Energy, Attack, Speeds) buff linearly and safely.
2. **PROCESS: a negative user report is ALSO a verified finding — record it.** The recovery bug went into DATOS-ENCONTRADOS-VERIFICADOS entry #3 with exact identity (which dat/DLL was tested) and the technical lesson. User-reported BUGS calibrate the RE model as much as user-reported successes.
3. **HIT (data-fix hygiene): when reverting a series, COPY the retail bytes verbatim instead of re-deriving "2.5 flat" by hand.** Byte-identity vs retail then becomes a free PASS in the verification (proves BOTH value and encoding). The static battery asserted: diff v39-vs-v38 == EXACTLY the 99 s15 dwords of block 106 and nothing else (21/21).
4. **PROCESS (golden rule #2 applied to revisions): a fix delivery ships ONLY the changed file.** v39 changed creatures.dat only; the DLL (v38) stays out of the zip and the LEEME says "keep your installed v38 DLL". Shipping unchanged binaries re-opens rollback ambiguity about which pair is coherent.
5. **EXPECTATION FIX: docs written from a build table can carry typos — recompute panel values from the data when quoting them.** v38's LEEME said s12 nv50=1.1 but the actual built value is 1.0 (linear 1.5→0.5: 1.5-1.0*49/98). v39 docs quote recomputed values. When precision rules (#9/#10) meet prose, recompute, don't copy.

### S70 (2026-12-06 — animation speed research: the player's secret is per-item LUA, the creature's is a hardcoded 1.0)
1. **HIT (answer quality): the user's "stat didn't work" instinct was HALF right — the stat works, the MECHANISM is just different.** creatures.dat Attack Speed (s8->+[0x588], s12->[0x58c]) scales ONLY the next-hit delay in FireOrHit; the animation speed is a SEPARATE entity field [npc+0x814] (a DIVISOR: engine stores 1/speed) hardcoded to 1.0 for ALL creatures in CNpcBase::SetDefaultProperties. Before answering "it's by design", PROVE both halves: where the stat goes AND where the anim speed comes from.
2. **HIT (method): the Deathblow ring was found through the DATA side, not the binary.** "Deathblow" as ASCII existed in items.dat (descriptions) but the item NAMES were in services/Panel/item_names.tsv and the EFFECT in scripts/item/7009.lua (per-item LUA tables named "Deathblow<itemid>"). LESSON: item EFFECTS live in scripts/item/<id>.lua keyed by table "<EffectName><itemid>"; grep those first for future item-effect questions.
3. **HIT (key export): CPlayer::SwingShotTimeResetRing** (0x3528b360, called from CPlayer::Main) is the accumulator: loops the 17 equipment slots (stride 0x38, cap 0x3b8), sprintf("Deathblow%d", itemid), LUA read, accumulates into hopping props [player+0x2f14]/[player+0x2f1c]; the per-class ANIMATORS (CSwordManAnimator::UpdateAttackStateChangeAnimationChild etc., 28+40 field accesses) consume with t*(1+speed). The exported mangled name "SwingShotTimeResetRing" was the semantic giveaway.
4. **GOTCHA (scan completeness): a byte-pattern scan with an opcode filter missed the key writer.** My first [0x814] writer scan only looked for mov/fld forms and missed `fstp [esi+0x814]` in SetDefaultProperties (the ONLY real NPC writer). The second scan (any mnemonic) found it at 0x35167eeb. RULE: when hunting field writers, scan ALL opcodes and classify, never pre-filter by mnemonic.
5. **HIT (cheap in-memory map validation): the NpcData column formula col = 0x10 + 4*series_index** (validated: s9 vision ->[0x584] via +0x34, s13 cone ->+0x44, s15 recovery ->[0x7e0] via +0x4c, s8 ->+0x30 ->[0x588], s12 ->+0x40 ->[0x58c]). This closes the file-series -> memory-column gap for any future stat question.
6. **REFACT (SE1 engine): ?AddAnimation@CEntity(animID, flags, 1.0, 1, modelIdx, speed, 0.05, 41) -> sub_36174940 does time_scale = 1.0/speed.** The anim "speed" argument is a DURATION DIVISOR, not a multiplier — 1.5 means 50% faster. Don't assume multiplier semantics; read the engine math.

## S71 — v40 berserker attack-anim x1.5 (applied) + slow/status architecture
1. **Hand-assembled x86/x87 code is NEVER "obviously right" — the battery caught 3 opcode bugs
   that all survived visual inspection**: (a) FMUL [esp] is D8 0C 24 (ModRM /1), D8 04 24 is FADD;
   (b) FST [esp] is D9 14 24 (/2, no pop), D9 1C 24 is FSTP — using FSTP where the callee later
   needs st0 silently corrupts an arg AND unbalances x87; (c) 0.05f = 0x3D4CCCCD, but 0x3DCCCCCD
   (one hex digit transposed) = 0.1f. The fix pattern that found all three: emulate the clone with
   unicorn + capture the callee's stack args + compare floats BIT-EXACTLY (f2i), never visually.
2. **x87 balance across a cloned function can be proven**: read FPSW TOP bits (11-13) before/after
   (unicorn reg UC_X86_REG_FPSW); plus 16 back-to-back runs. Also proves no FPU stack leak.
3. **ASLR-safe cave rules for this DLL** (DYNAMIC_BASE=ON, .reloc does NOT cover .exp2): constants
   via `push imm32; fld [esp]; add esp,4`; imports via the EXISTING `jmp [IAT]` thunks in .text
   (call rel32 to thunk); internal calls rel32; NEVER absolute addresses in cave code.
4. **The engine has a full import-thunk table in .text** (0x353fd2xx-0x353fdaxx etc.) — any import
   is callable position-independently. Found by scanning FF 25 <IAT slot> patterns.
5. **.exp2 alignment holes are real free space**: the 0x512B zero hole at VA 0x359a9aee-0x359aa000
   ends exactly on a page boundary (alignment padding between blocks) — 0 relocs point into it.
   Verify hole emptiness + reloc-free + boundaries before use.
6. **Cloning a function beats set/restore around a call** when the value must not be clobbered:
   cloning ChangeAnimation with `speed=[0x814]*1.5` reads the property WITHOUT ever writing it —
   so the slow-status override system stays intact and COMBINES (0.5*1.5=0.75). Set/restore would
   have fought the hopping-override recompute.
7. **By-value C++ struct args (CTString = 8 bytes) pass as 2 stack dwords; the callee-side
   copy-ctor writes OVER the caller's placeholder pushes** (the "K" we recorded in S70 was the
   string's high dword). Callee (ret 0xc/0x14) cleans them; the CALLEE also destroys the by-value
   arg (dtor gets &arg1). Replicate the whole dance exactly.
8. **Dropping an SEH frame in a clone is safe if you never touch the FS:[0] chain** (exceptions
   unwind via the chain, not the raw stack; callers have their own handlers).
9. **Status/slow architecture (answers the user's "why slow works on NPCs but no haste exists")**:
   statuses attach to a HOST ([status+0x540]) and register overrides on host properties
   (xHoppingMemory@Xenesis; priority at [override+0x548]); properties hold effective values in the
   raw field (+0x814 etc.) so every reader sees the slowed value. Player haste is a DIFFERENT,
   item-lua-driven system ([player+0x2f14]/[0x2f1c]) — never built for NPCs. Building the missing
   NPC haste path = clone the readers with a multiplier (v40), not a new writer.
10. **Unicorn battery trick**: mock callees by overwriting THEIR entry bytes in the EMULATED image
    (or pointing IAT slots at mock stubs) — never the file. `mov eax,1; ret` for getters,
    `ret N` with an entry-hook that dumps [esp+4..] for arg-capturing recorders.

## S72 — the v40 crash: the free zone was a runtime pool (and other lessons)
1. **A "free zone" of zeros in a RWX section can be a RUNTIME ARENA in repose.** The .exp2 padding at
   0x9A9B00 was all zeros IN THE FILE (the builder verified "0x300 zeros + no references") — but it is
   the game's runtime NODE POOL: .text code carries the absolute constants 0x359A9B00, 0x359A9B18,
   0x359A9B30 (node slots, stride 0x18). The game writes nodes there at runtime, straight over any
   code we parked there. v40's clones died this way: "verified zero padding" != "unused at runtime".
   **How to vet a free zone from now on: scan the WHOLE binary for dwords pointing INTO the zone
   (code + data); a zero region with .text references is a pool/arena, NOT a cave.**
2. **READ YOUR OWN MEMORY BEFORE CHOOSING PATCH GEOMETRY.** CACHE.md §2.1 had said since the v32 era:
   ".exp2 free zone for stubs (runtime node zone starts 0x9a9b00)" — the v40 builder picked exactly
   0x359A9B00 anyway. The knowledge existed; the build didn't consume it. New rule: before placing
   ANY code in .exp2, re-read CACHE §2.1 + §6 patches geometry.
3. **A check that errors and then "passes" is a VACUOUS PASS.** v40's verify #6 printed "reloc parse:
   'Structure' object has no attribute 'PageRVA'" and then "[PASS] sin relocs — 0 hits". The parser
   died BEFORE the last block (the .exp2 page — the most important one!) and the battery treated the
   empty result as success. New rule: a parse error in a check = HARD FAIL, never a vacuous pass.
4. **The last .reloc block of this DLL covers the .exp2 page (PageRVA 0x9A9000, 185 entries) and
   extends 4-8 bytes past the directory's declared Size — a retail quirk.** Parse .reloc to the END OF
   THE SECTION, not the directory size. (v37 added its stub relocs by growing that last block:
   BlockSize 0x174→0x17C — entries 0xA62/0xA82/0xA9A/0xAC2/0xAE2 — proving last-block edits load fine.)
5. **When no proven hole fits, EXTEND the last section instead of gambling on unproven zeros.**
   .exp2 is the last section and its raw data ends exactly at EOF: append 0x200 bytes, grow
   VirtualSize+SizeOfRawData 0x12400→0x12600 (2 dwords in the section header @file 0x290/0x298),
   and you get virgin RWX space at VA 0x359BB400+ inside the already-reserved SizeOfImage — zero
   references, zero relocs, zero runtime use. This is the v41 cave location, verified by battery.
6. **Static + unicorn batteries validate the FILE, not the RUNTIME.** v40 passed 60/60 + 21/21 and
   crashed: batteries map the file and mock callees; they cannot see runtime arenas, loader
   quirks or engine interactions. The differential ladder (identical architecture with multiplier
   1.0 as a CONTROL build + a rollback) is the only way to isolate architecture vs value in-game.
7. **Recovery kit that saved this session: every deliverable zip carries memory/ + scripts/ +
   work/ evidence, and the repo has git** (retail cac239b4 → v37 be15a53e). When the sandbox gets
   recycled, the full project state is reconstructible from download/ + git. Keep doing this.

### S73 (2026-12-06 — v42 angel anim-ataque x1.35 boss-only; v41 verified in-game)
1. **HIT: [npc+0x38ac] = SLOT DE CRIATURA (escrito, no "nunca escrito").** Censo de 167
   instrucciones con disp 0x38ac: cada Initialize escribe el slot hardcodeado
   (AngelKnight1 0x67@0x35156284; boss clone 0x9C@0x359A9274 — el clone vt130 del
   boss es EXACTAMENTE el retail re-gateado 0x67→0x9C). El clone Main y el fn
   sword-rain gatean ==0x9C desde v32 in-game. La conclusion S62 "[0x38ac] nunca se
   escribe" era un mal diagnostico del bug je off-by-one de v34. LECCION: antes de
   declarar "campo sin writers", censar el patron de disp32 por BYTES crudos
   (el disasm lineal de .text entero se detiene en bytes invalidos y miente).
2. **HIT: gate barato para sites COMPARTIDOS.** Cuando los call-sites de la feature
   viven en funciones compartidas por varias criaturas (familia AngelKnight:
   AngelKnight1/2 + boss comparten tabla A de estados), NO hace falta vtable-identity:
   `cmp [esi+0x38ac], <slot>` es una constante inmediata = position-independent,
   cero relocs, cero absolutos, y es el mismo gate que el juego ya corre en el clone
   Main del boss. Clave para clonar variantes compartidas sin tocar retail.
3. **HIT: formato de las tablas de estado NPC.** Entries 16B {fn, tag 0x354C0EA0,
   evento (baseClass<<16)|code, next} en .data; la tabla que sirve a una familia es
   la de la CLASE BASE (wolf 0x52c, angelknight 0x45f, archangel 0x56A). El registro
   vive justo despues de la tabla {head, 2, table, count} y el walker referencia
   el head (0x3565BBF0 @0x354987A9). Buscar la tabla por dwords apuntando a la
   region de codigo de la familia, no por formato asumido.
4. **MISS (repetido del v41, ahora a mano): fmul dword [esp] = D8 0C 24 = 3 BYTES,
   no 2.** El salto del gate que salta push(5)+fmul(3)+add(3) = 11 bytes. Los checks
   escritos a mano con "10" fallaban; el mini-ensamblador por labels da el valor
   correcto siempre. LECCION: nunca hardcodear distancias de salto en checks;
   derivarlas de labels o de decodificacion real.
5. **HIT: identificadores de anim por NOMBRE + censo.** En la familia angel el
   animID llega por GetAnimID(CTString) — los sites se clasifican leyendo la string
   que construyen ('Attack_01' 0x354C6E90, 'Attack_02' 0x354E4FF4, Idle/Walk/Run/
   Rise_Front...). El censo completo de sites (variante A + wrapper por nombre
   0x35172220 + variantes B/C/D) en la region de la familia identifica TODAS las
   rutas de anim; solo 2 son de ataque para el boss.

## S74 — TimerSync (v44): the state timer, the FSUB trap, thiscall accounting

1. **HIT: attack states are timer-driven, not anim-driven.** `SetTimerAfter(GetAnimLength(anim))`
   (IAT 0x354be278; wrapper 0x3515f8b0) schedules the END of every NPC attack state; the
   visual anim speed never feeds it. Speeding only the anim (v41/v42) leaves the model frozen
   at the last frame for len×(1−1/MULT). The one-cave fix: divide the duration by the SAME
   MULT dword the anim cave reads → single tuning point controls both, cadence becomes truly
   ×MULT. Recipe recorded in CACHE §6g.
2. **MISS (4th x87 trap of the saga): `D8 24 24` is FSUB [esp], not FDIV.** x87 D8 group:
   /0 FADD, /1 FMUL, /4 FSUB, /5 FSUBR, /6 FDIV, /7 FDIVR. With [esp] (SIB) addressing,
   FDIV = reg 110 → ModRM `0x34` → `D8 34 24`. My battery's expected-sequence check caught
   it ('fsub' decoded where 'fdiv' was expected) BEFORE delivery — the cave would have
   SUBTRACTED the multiplier instead of dividing. Every previous build had an x87
   mis-encoding caught the same way. RULE: the opcode-sequence check is not optional.
3. **HIT: hooking an IAT import call in 6 bytes.** Replace `FF 15 <IAT>` (6B) with
   `E8 rel32 + 90` (call cave + nop): the cave tail-jumps to a .text thunk
   (`jmp [IAT]`, e.g. SetTimerAfter 0x353FD4FA), which returns straight to site+5 (the
   nop) — the original caller contract is preserved exactly, zero relocs.
4. **MISS: thiscall emulation accounting.** SetTimerAfter is callee-clean (`ret 4`). In
   from-site emulation, after the sentinel's ret 4, esp must equal TOP (the caller's arg
   slot is CONSUMED) — I first asserted TOP−4 and failed. Model the ABI on paper before
   writing the assertion, then let a failing assertion prove you wrong.
5. **HIT: reading a shared constant reloc-free (the EIP trick).** `call $+5; pop eax`
   gives the absolute VA; `mov eax,[eax+delta]` with delta = target−label reads any
   in-image dword without relocations — perfect for sharing ONE tuning dword between an
   anim cave and a timer cave (negative deltas are fine, it's just a disp32). The retune
   test (patch the dword at runtime, verify the division follows) proves the read is live.
6. **HIT: classify state handlers by their ANIM STRING, not by fn shape.** The push feeding
   `call [0x354be074]` before GetAnimID carries the CTString name ('Attack_01', 'Rise_Front'...)
   — that string identifies the state unambiguously even when fn shapes look identical
   (Attack_01 vs Attack_02 handlers are byte-similar). Census → classify → hook only Attack.
7. **NOTE: chat-delivered work can be lost.** v43 existed only in a chat zip, never pushed
   to the repo; the repo ended at v42. Reconstructing from the documented recipe worked
   (emulation reproduced the v43-documented result 2.0→1.4815 exactly). ALWAYS push/commit
   delivered DLLs to the repo (golden rule #11), or the next session rebuilds from prose.

## S75 — Ghost attack: the dedup bail, the tail-jmp stack, the mock overlaps

1. **HIT: the ghost-attack root cause was a DEDUP, not a timer.** Variant C (the
   by-NAME ChangeAnimation) skips the whole play when `IsAnimationPlaying(animID)`
   says the same anim is already in the set. Strike blocks request the attack anim
   BY NAME and run their SOUND + hit timers unconditionally → sound-without-anim.
   Fix = clone C without the dedup for the attack paths only. The freeze/stun
   locks (hopping props) stay: statuses must still block anims.
2. **MISS: a tail-jmp must restore your own prologue first.** CAVE_D_ANGEL's
   gate-fail branch jumped to the retail wrapper with my ebp+esi still pushed →
   the retail's `ret 0xc` popped garbage. Rule: before delegating via tail-jmp,
   undo every push your cave made (pop esi; pop ebp; jmp target).
3. **MISS: patching a bytes object through a throwaway copy.** `resolve_eip_delta(
   bytearray(blob2), ...)` patched the COPY and the file got the placeholder —
   the static battery caught it (disp32=0). Rule: mutate the real object
   (`blob2 = bytearray(blob2); patch; blob2 = bytes(blob2)`).
4. **MISS (battery infra): mock placement must respect mock SIZE.** IAT mocks at
   0x10 spacing overlapped twice (ISANIM 23B overwrote GETA; CTDTOR overwrote
   CTCOPY's last byte turning `ret 4` into `ret 0xFF04` — the stack exploded by
   +0x100 mid-flow and the failure only surfaced 3 layers deeper as zeroed frame
   args). Rule: 0x20 spacing for hand-written mocks, and hexdump the mock page
   after setup in a debug run.
5. **HIT: mock the IAT convention exactly (callee-clean counts!).**
   xHoppingMemory::get(xIndexer&) is thiscall 1 arg → mock must `ret 4`; a plain
   ret left the arg on the stack and hopGet's own ret returned INTO the property
   object. Get the cleanup right from the mangled import name before writing any
   mock.
6. **NOTE: unicorn 2.1 has no working FS_BASE.** `mov eax, fs:[0]` reads linear
   address 0 — map a null page with a 0xFFFFFFFF SEH-chain terminator and retail
   SEH frames run unmodified.
7. **NOTE: linear capstone sweeps over mixed code/data desync.** A
   [reg+0x39d0] census by linear disasm found NOTHING; a raw disp32 byte scan
   found 6 refs in seconds. Use byte-pattern scans for field censuses, then
   disasm around each hit.

## S76 — A negative test result is still a result; page-aligned mem_map; slot hygiene

1. **HIT: the v45 in-game test narrowed the ghost.** The no-dedup clone did not
   cure it — so the sound likely comes from other sites or the hopping locks
   [0x3920]/[0x3948] engage mid-combat. Write the negative result DOWN (WORKLOG
   + CACHE lineage) — it steers the next experiment instead of re-proving the
   same hypothesis.
2. **HIT: build the user's hypothesis as a TUNABLE, not a constant.** The beta
   clock = len/(MULT×BETA) with BETA as a live-editable dword (1.0 = previous
   behavior = the regression anchor). One build serves the whole experiment
   range; the user tunes with a hex editor.
3. **MISS (infra): unicorn mem_map requires page alignment.** mem_map(0x359BBC00,
   0x400) → UC_ERR_ARG. Map the containing page (0x359BB000, 0x1000) once.
4. **MISS (infra): reset ALL setup state between battery cases.** The wolf
   timer test inherited slot 0x67 from the previous case and the gate failed →
   "regression broken" false alarm. Each case must set its own slot/gate/mock
   values explicitly.

## S77 — One confirmed in-game datum can explain the whole bug; margins must exceed frame quantization

1. **HIT: the user's half-cut observation was the datum.** "El ataque termina
   a mitad" with BETA=2.0 = experimental proof that the ETimer (not the anim)
   governs the attack state end. From that single observation: (a) the clock
   is the state governor, (b) clock==anim (v44/v45) invites a frame-
   quantization race where the timer outlives the anim by 1-3 frames = the
   dead window the user perceives as "traba". Their fix direction (clock
   strictly < anim) is now the design.
2. **HIT: choose margins > 1 frame.** A 2% margin ≈ 1 frame at 30fps — jitter
   eats it. 5-10% (2-3 frames) is the minimum robust "un poquitín antes";
   v47 default = 10% (BETA=1.10), tunable down to 1.05.
3. **HIT: answer stat-scaling questions with what the code already does.**
   The clock already scales with each swing's length + the anim MULT; only a
   constant margin was missing. Before proposing new dynamic machinery,
   check what's already proportional.
4. **MISS (infra): compact batteries drop pages that full batteries mapped.**
   The compact v47 unicorn battery omitted hopGet/GetAnimID/retail-C pages
   and crashed FETCH_UNMAPPED on the ghostfix regression. When trimming a
   battery, keep ALL mapped pages of the paths under test.

## S78 — The arc closed: hypothesis → probe → mechanism → margin → confirmed; replicate per creature

1. **HIT: the full diagnostic arc worked and is now the template.** Ghost
   (v45 negative test) → tunable probe (v46-beta BETA=2.0: state died exactly
   at half = the ETimer governs) → mechanism (frame-quantization dead window
   when clock==anim) → minimal margin (v47 BETA=1.10) → user CONFIRMED.
   When a mysterious behavior resists fixing, build the user's hypothesis as
   a TUNABLE probe first — its failure mode is itself the datum.
2. **HIT: replicate a confirmed recipe per creature with per-creature dwords.**
   v48 = the wolf's timer cave with the identical 63B recipe but its own
   MULT (shared animA+timer) and its OWN BETA dword — margins stay
   independently tunable per creature (paladin 0x6EF450, wolf 0x6EF650).
3. Note: the wolf's attack-state anims go through variant A (family FSM) with
   the animA+timer MULT (1.25) — so clock==anim had the same race there;
   the same 9% margin applies. The wolf's strike D-plays use a separate
   animD MULT and are NOT touched by the clock margin.

---

## S79 — version.dll/Raiber: the unicorn UPX unpack, the proxy architecture, and the GM bridge

1. **A UPX-packed DLL can be fully unpacked with unicorn without any upx binary.** The recipe: (a) map the image at ImageBase, write UPX1/.rsrc raw data at their VAs; (b) build a REAL DllMain stack frame ([esp]=ret sentinel, [esp+4]=hinst, [esp+8]=reason=1, [esp+12]=reserved) — the stub checks `cmp byte ptr [esp+8], 1` and SKIPS decompression if not DLL_PROCESS_ATTACH; (c) fake the stub's 5 runtime imports by pre-filling its IAT slots with sentinel addresses; (d) OEP = first executed block inside the UPX0 destination range (UC_HOOK_BLOCK).
2. **Unicorn quirk that cost one debugging round: sentinel APIs must be int3 pages + UC_HOOK_INTR, never unmapped fetch targets while UC_HOOK_CODE is registered** — with a code hook installed, an unmapped fetch surfaces as UC_ERR_MAP during block translation and the UC_HOOK_MEM_FETCH_UNMAPPED handler never fires. (First attempt died at 4 instructions for this + the missing stack reason.)
3. **The API fake is also an import-recovery instrument**: logging the stub's LoadLibraryA/GetProcAddress calls recovers the ORIGINAL import list of the packed DLL (144 functions, MSVC CRT + GDI32 TextOutW family + USER32 window family).
4. **version.dll in the user's client is not a plain proxy — it's "Raiber", RiXGames's own platform** (graphics INIs, D3D9 post-process shaders, sharp upscale, borderless, language, P925 UI expansion, multi-client). The GM DLL must NOT replace it — version.dll slot is taken; the integration must be a chain-load or a different import slot.
5. **Raiber's init pattern is the injection blueprint**: DllMain -> CreateThread -> poll GetModuleHandleW until Engine.dll/EntitiesMP.dll are up -> VirtualProtect -> write -> FlushInstructionCache -> VirtualProtect restore. Byte target proven in-binary: KeyHook.dll+0x1090 := 0xEB.
6. **The GM system is protocol-documented in our own decompiled server** (commands, permissions, opcodes) and the opcodes MATCH openrakion's v258 Ghidra addresses (0x4283A0 GmOperation) — v925 RiX server is the openrakion lineage; every openrakion protocol doc applies (op names may differ).
7. **"GM mode" DLL = three layers, not one**: local client patches (entitiesmp recipes already proven in-game), lobby-frame injection (hotkeys for /avanzar /observer /addbot GmQueryEntry...), and in-room P2P client-authoritative datagrams (movement 0x030A / combat 0x0311 — the cheat-grade layer). The user owns the server, so rule relaxation complements it.
8. **Client fingerprint (Rakion.xfs MD5) does not detect injected DLLs** — it hashes FILES. A memory-only GM DLL keeps the fingerprint clean; only file patches (v32-v48 style) would change it (and the panel can approve them anyway via GmSetClientMd5/0x41F480).

## S80 — FASE 0 lands: verify the binary family before borrowing RVAs; name-exports beat addresses; the fingerprint hashes what the CLIENT decides
1. **HIT: "one repo, one binary set" — verify before designing.** The user's
   client Bin\ DLLs are byte-identical to the repo's (entitiesmp = v48).
   Hours of RE "for the server" became instantly valid "for the client".
   Always MD5-cross-check shared-named binaries across server/client before
   assuming they differ.
2. **HIT: disassemble the documented anchor before trusting it.** openrakion
   documents rakion.bin:0x4124A0 as the RecvData pump; rix.exe at that VA
   is unrelated code. One 30-instruction check prevented a whole session of
   wrong-offset porting. Lineage claims (renamed rakion.bin) do NOT imply
   address compatibility across eras (v258 vs v925).
3. **HIT: prefer exported NAMES over RVAs for client hooks.** engine.dll
   exports the singletons as DATA symbols (?_pNetwork@@3...A), chat
   senders, and even CreateEventCreature. GetProcAddress-by-mangled-name
   survives rebuilds; only the IAT VAs are build-locked, and those get a
   runtime gate (slot must point into engine.dll) before any write.
4. **HIT: read the CLIENT's own checksum code before fearing it.** The
   fingerprint is computed by rix.exe over XFS files (MD5.ini), not by the
   server over Bin\ — so a Bin\-resident proxy DLL changes nothing the
   server can see. Knowing WHO computes the hash settles the risk in one
   step (server policy just string-matches the report).
5. **HIT: choose the second proxy slot by what the FIRST payload ignores.**
   Raiber touches KeyHook/EntitiesMP/d3d9/Engine/EngineGUI/GameMP/UIToolKit;
   Buddy2.dll is the only game-DLL import outside that blast radius, with a
   single 1-arg export — minimal forwarding surface.
6. **MISS (infra): sandbox has no Windows compiler.** mingw/wine absent,
   apt needs sudo. Deliver Windows payloads as reviewed SOURCE + build
   scripts until a compiler is available; state it plainly in the report
   instead of shipping an untested binary (golden rule: no untested code).

## S81 — wrap delivered payloads in the user's ACTUAL toolchain; decomp wire-crypto is a goldmine for client-side tools
1. **HIT: ask which compiler the user owns before shipping build scripts.**
   S80 shipped .bat files for a generic MSVC; the user actually owns
   Visual Studio 2026 (v145, sln "Version 18"). A minimal .sln + .vcxproj
   (Win32-only, static CRT, def-file export) converted a command-line
   chore into a 3-click build. Deliver the project file the user's IDE
   natively opens, not instructions to open a prompt.
2. **HIT: the decompiled SERVER is the protocol spec for client tools.**
   Every wire detail the GM DLL needs (AES key + 12B->16B block layout,
   seq rule, opcode table, GM authority gates, UDP seal + CRC, NPC-create
   datagram layouts) sat in work/s17/decomp as plain C#. Read the server's
   frame loop before designing any client-side packet layer.
3. **HIT: sequence-numbered streams make naive injection self-destructive.**
   The +3-saturating seq rule means an injected frame desyncs the game's
   own frames -> server DISC 2. Any injector must rewrite the game's next
   frames' seq inside its send hook (mirror _clientSeq). Design the fix
   before the feature.
4. **MISS: protocol dumps should land in memory dictionaries immediately.**
   The S81 protocol extraction was half-forgotten minutes after reading;
   writing DICCIONARIO-PROTOCOLO-V925.txt while reading the decomp cost
   ~nothing and preserves it for FASE 3/4. Capture findings to memory in
   the same session they are found, not "later".
5. **HIT: vcxproj portability = the 6 knobs that matter.** Win32-only
   configs, PlatformToolset (v145; older toolsets also compile the code),
   TargetName=Buddy2 (the file name the game imports), ModuleDefinitionFile,
   static RuntimeLibrary (no VCRedist next to the game), and
   WindowsTargetPlatformVersion=10.0 (auto-latest SDK). Everything else is
   default-safe. 19-point static checklist caught GUID/config mismatches
   without a Windows compiler.
6. **HIT: author .bat files like code — lint them.** The failure modes a
   10-line lint catches (bare-LF endings, non-ASCII em-dashes garbling in
   cp850 consoles, goto/call targets without labels) are exactly what
   "works on my machine" hides. ASCII + CRLF + label resolution is now a
   delivery gate for every .bat (s82_verify.py pattern).
7. **HIT: build automation = chaining documented interfaces, not guessing.**
   vswhere (component ID Microsoft.VisualStudio.Component.VC.Tools.x86.x64)
   -> vcvarsall x86 -> msbuild ON THE .SLN (so $(SolutionDir) resolves and
   OutDir lands in build\<cfg>\) with /p: overrides. Key trap: run msbuild
   on the vcxproj alone and $(SolutionDir) misbehaves. Second key:
   PlatformToolset is a GLOBAL property overridable from the command line,
   so "project says v145, machine has v143" is fixed WITHOUT touching the
   vcxproj (/p:PlatformToolset=v143), gated on findstr of the build log.
8. **HIT: cmd paren blocks are a footgun; linear goto style is the fix.**
   %VAR% set inside an if/for block reads stale at parse time; `if a==b
   cmd1 & cmd2` runs cmd2 unconditionally; echo parens need carets inside
   blocks. One-statement-per-line + goto labels removes the whole bug class
   at zero cost; `if defined` and `if errorlevel` evaluate live and are the
   safe in-block primitives.
9. **HIT: double-click UX for .bat = pause only when launched by Explorer.**
   `echo %cmdcmdline% | find /i "/c"` detects the `cmd /c` invocation
   Explorer uses; interactive shells don't match. One line, no extra
   keypresses for terminal users, no vanishing window for double-clickers.
10. **HIT: sandbox recycles wipe staging dirs; delivered zips are the
   memory-of-record.** The S82 session found work/ gone but download/
   *.zip intact: the newest memory lived INSIDE the S81 zip. Rebuild
   staging by overlaying zips in DELIVERY ORDER (S80 then S81 memory/),
   else older memory clobbers newer. Extract-order discipline = data
   integrity for free.

## S83 — MSVC calling-convention legality is context-dependent; a real compiler in the loop changes the QA game
1. **MISS (S80): __thiscall legality depends on WHERE it appears.** MSVC
   allows it on native member functions and — since VS2015 — on function
   POINTER types, but NEVER on free function definitions (error C3865:
   "can only be used on native member functions"). S80 used ONE macro
   (RIX_THISCALL) for both contexts; the typedef compiled clean while the
   hook definition failed. Rule: every calling-convention macro must
   document its LEGAL contexts, and hooks (free functions by nature)
   need their own convention macro (RIX_HOOKCC now).
2. **HIT: the __fastcall trampoline is the canonical thiscall-hook fix.**
   `__fastcall void Hook(void* self, void* /*edx*/, args...)` receives a
   thiscall call site EXACTLY: ECX=self (fastcall arg 1), EDX=scratch
   (arg 2 — thiscall callers never set it), stack args at identical
   offsets, and BOTH conventions are callee-cleanup of stack args (same
   "ret 8" epilogue). MSVC and MinGW GCC both accept __fastcall on free
   functions. This is now the house pattern for EVERY future RiXGM hook
   (FASE 3 RecvData, FASE 4 CreateEventCreature wrappers).
3. **HIT: the user's compiler is a working oracle — treat its output as a
   test result.** S80-S82 shipped static-verification only; the first
   real MSVC run (S83) caught in one shot what 3 sessions of static
   checks missed. From now on: end every source delivery asking for the
   build log line, and turn every error the user reports into a NEW rule
   in the static checker so it can never pass again (C3865 rule added:
   "no __thiscall on free function definitions").
4. **HIT: g++ -fsyntax-only + stub Windows headers = real-compiler parse
   in the Linux sandbox.** scripts/winstub/windows.h + a sed transform
   (__try/__except -> if/else) parses the whole Windows C++ file with
   -Wall -Wextra at ZERO errors/warnings (only x86-attribute-ignored
   notes on x64, expected). Not a substitute for MSVC (SEH, naked+__asm,
   real attribute codegen untestable) but it catches brace/typo-level
   breakage no regex checker can. Use it for every future .cpp delivery.
5. **NOTE (S80 latent debt, now registered): MinGW cannot build rixgm.cpp
   as-is.** GCC has no __try/__except (MS SEH) and SendInGameChat's SEH
   guard is not _MSC_VER-wrapped. User compiles on VS 2026 v145, so
   build-mingw.bat stays a dormant fallback. Before ANY session relies on
   the MinGW path, wrap the SEH block in #if defined(_MSC_VER).

## S83b — identify uploaded binaries before answering; record user-built MD5s in the lineage
1. **HIT: link timestamp + import DLL set + baked strings identifies ANY
   binary's origin in seconds.** The user's two same-name DLLs were
   resolved instantly: 2026 link time + kernel32/user32-only + RiXGM
   strings = their fresh RiXGM build; 2012 link time + WS2_32 = the
   original game DLL. pefile (scripts/s83b_identify.py) is now the house
   tool for every future "which file is this?" question. Always answer
   identity questions with EVIDENCE (dates/sizes/MD5), never guesses.
2. **HIT: record the MD5 of every binary the user builds.** Their compiled
   Buddy2.dll (7fe149cd17a3a4f7b03294d22cd5b251) is now in the lineage —
   if the game ever behaves oddly, we can tell a stale build from a fresh
   one by hash. Also: a user build appearing 1 minute after delivery
   means acceptance tests land FAST — keep the zip + LEEME self-contained
   so the user never has to ask "what do I do with this".

## S83c — preempt the #1 fear in install docs, not just the mechanics
1. **HIT: user fear = documentation gap.** The user froze mid-install
   ("espera!! perderé el chat?") even though the proxy design was safe and
   documented in pieces. Install docs for anything that touches a game must
   open with a plain-language "will this break my game? NO, because..."
   section BEFORE any step: what is preserved (original renamed, not
   deleted), what is forwarded (every call, byte-for-byte), what happens on
   failure (game lives, 10-second rollback). Mechanics sections don't
   reassure; guarantees do. Added to LEEME-RiXGM-INSTALAR.txt S83c.
2. **HIT: distinguish the game's subsystems explicitly when hijacking one.**
   "Buddy2.dll = the chat" was the user's mental model; the truth (buddy
   SOCIAL chat only; match chat = engine.dll CNet) killed the fear
   instantly. Always name WHICH subsystem the vehicle DLL actually serves
   and which ones it does NOT touch.

## S84 (2026-12-07) — the client was killing itself (FASE-1 crash)
- HIT (process): "game closes instantly + no dialog + our DLL verified
  loader-perfect" -> STOP guessing at our own code; suspect the host's
  self-defense. Disassemble the host's exit paths FIRST.
- HIT (tooling): the rix.exe RE recipe that cracked it: (1) scan .rdata
  for "<path>+<32-hex>" pairs = hardcoded hash tables; (2) map every IAT
  slot the suspicious code calls to (dll!func) with pefile; (3) find the
  MessageBox/exit imports = the kill switch; (4) xref the strings, find
  the callers, check the branches. capstone + pefile in sandbox = full
  static RE of a 3.7MB exe without Windows.
- MISS (S80, now corrected): "self-integrity strings exist, inert" was
  WRONG — the CMD5CheckSum system is live and kills via silent exit(1).
  LESSON: never judge a protection "inert" without decoding its callers
  and branches; 'IAT Check' labels can be misleading (they were file
  existence checks!). Verify what each check DOES, not what it's called.
- HIT (fix pattern): intercept the KILL, not the CHECK. Patching
  exit/_exit IAT slots (build-verified GetProcAddress equality) is 20
  lines, zero risk to the game's own logic, and turns every future
  integrity check into a log line. Swallow only abnormal codes; forward
  exit(0) so shutdown still works.
- RULE (proxy DLLs): before picking a replacement slot, enumerate the
  host's file-verification table. Any DLL with a baked-in expected hash
  is a BAD proxy candidate unless you also neutralize the check. (We got
  lucky: Buddy2 was still the best slot and the guard covers it.)
- MISS (S83b): I identified the user's uploaded "original" buddy2.dll by
  markers but never diffed it against the client's hash table — its MD5
  (30AA9AC) doesn't match the table entry (A03A9A44) either. Keep the
  possibility open that their live Bin\Buddy2.dll is a third file. The
  exit-guard makes the question moot for FASE 1, but for FASE 4+
  (fingerprint stability) remember the huella may include actual MD5s.
- TIMING RULE: protections that run from the exe entry point can be
  pre-empted from ANY statically-imported DLL's DllMain (loader runs all
  DllMains before the entry point). That's the guaranteed-first window —
  use it for guards, not for heavy work (loader lock).

## S85 — lessons
- HIT (the big one): "obfuscated table hash != file MD5" was NOT proof of
  a mismatch — the baked values are TRANSFORMED. Before concluding a file
  fails a check, DECODE the expected side (here: swapTuples, an
  involution: swap s[i]<->s[i-2], i=2,5,8...; swap(baked) == real MD5).
  Proof beats theory: matching swap(baked) against the actual MD5 of the
  user's original file closed the case in one line of Python.
- HIT (fix philosophy upgrade): make the CHECK pass honestly instead of
  swallowing the KILL. Runtime self-hash + rewriting the expected value
  in memory is rebuild-proof, leaves the huella untouched (server never
  notices), and eliminates the exit path entirely. Guards are the safety
  net, not the fix.
- MISS (S84, now fixed): our guard's CALLING CONVENTION was wrong. A hook
  that RETURNS from a noreturn call site must clean the caller's pushed
  args itself (__stdcall/ret 4 on x86). __cdecl + return = permanent
  4-byte stack shift = "game still closes after the swallow". Lesson:
  when you swallow a noreturn call, audit the stack, not just the flow.
- MISS (S80..S84, now fixed): bare-name LoadLibraryA for the orig DLL
  searches EXE-dir/CWD, NOT the proxy DLL's own folder. Every proxy-DLL
  design must derive sibling paths from GetModuleFileName(SELF), and log
  GetLastError on failure — "MISSING" hid three different causes across
  sessions.
- RULE: a NULL-stub fallback for a factory export is a delayed crash —
  the host stores the NULL and derefs it later. Always log from the stub
  when it fires (naked asm: pushad/call C logger/popad keeps the stack).
- RULE: linear-sweep disassembly lies across function boundaries (a huge
  inline checker swallowed the next function's prologue). Anchor on E8/E9
  call targets + epilogue patterns + int3 padding to get real spans
  before trusting any "function" analysis.

## S86 — lessons
- HIT (design): before building a client-side command console, READ the
  server's chat handler first. Op_FieldChat (opcode 71) ALREADY silently
  drops every unknown "/" line (IsSlashCommand) — so a client-side
  "/rix" swallow is behaviour-identical to the server's own path, the
  prefix can never collide with anything, and the "does the room see my
  commands?" question answers itself. The server decomp is the spec.
- HIT (safety): the same handler gave the hard limits for free —
  ByteCount>=129 -> Disconnect(128), Status must be 2..3 -> the 120-byte
  cap in SendInGameChat and the "in-match only" scope note are not
  guesses, they are decoded server rules. Synthesized sends bypass the
  client chat box, so the DLL must enforce the wire limits itself.
- HIT (testability): marking a pure block in the production source
  (RIX_CMD_PURE_BEGIN/END) and extracting it VERBATIM into a g++ unit
  test gives real coverage of the shipped bytes — no duplicate code, no
  drift. 18 parser vectors (token boundary, case, tabs, 23-char cmd cap,
  223-char rest cap, raw-byte rest) all pass on the exact code the user
  will compile.
- HIT (i18n discipline): every chat-visible literal is pure ASCII. The
  2012 client + MSVC-without-/utf-8 pipeline means a UTF-8 em dash in a
  string literal becomes CP1252 mojibake (S80-S85 log lines had 6; now
  fixed). Rule: non-ASCII belongs in user-editable DATA (ini macros,
  CP1252/ANSI) never in compiled literals.
- MISS (tooling, self-inflicted): my verify script searched string
  content inside the string-STRIPPED 'code' variable (an S85 habit) —
  5 checks failed for that reason, not because the C++ was wrong. And a
  typo'd f'{bal["("}' (missing ']') produced a confusing far-away
  SyntaxError. LESSON: verification scripts need the same care as the
  code they verify; check WHERE a needle can exist (src vs stripped
  code) and prefer % formatting over clever f-strings in check lines.
- RULE: a swallowed hook path must still log the swallowed input —
  "rix-cmd: ..." in RiXGM.log is the remote-debug channel when the user
  reports "nothing happens in chat".

## S87 lessons (chat display vs transmit)
1. **"Logged OK" is not "displayed": verify the full semantics of a hooked
   API before reusing it as a display path.** FASE 2 called
   CNet::SendChatDataInGame for console replies assuming a server echo
   would show them. Full disassembly proved the function is TRANSMIT-ONLY
   and its P2P loop explicitly SKIPS THE SENDER'S OWN SLOT (the rix.exe
   chat box draws your own typed lines). Alone in a room, our replies were
   literally on the air with no receiver. The log said "ok" because the
   transmit itself succeeded.
2. **In this engine, DISPLAY functions live beside SEND functions.**
   CSessionState::PrintChatMessage (shell symbols cmd_strChatSender /
   cmd_strChatMessage + persistent cmd_cmdOnChat + CPrintF) is the chat
   printer; SendChatDataInGame is the wire. 'this' being unread in
   PrintChatMessage (verified: no ecx save, no member access) made the
   local call possible WITHOUT capturing any CSessionState instance - a
   full function read turned a "need instance capture" problem into a
   "just call it" one.
3. **Match parameters of synthesized traffic to observed traffic, not to
   guesses.** flag=0 was invented; every real line observed (player chat,
   golem system notice) uses flag=1 and the flag travels inside the
   datagram. Now mirrored from the hook (g_dwChatFlag, default 1).
4. **msvc __thiscall-on-pointer + void* array as CTString**: a
   `void* s[1]` array decays and converts to void* implicitly, making the
   4-byte CTString constructible without any struct decl; ctor/dtor pair
   exported by engine.dll keeps buffer ownership engine-side.

## S88 lessons (measure, don't assume; null-gated APIs)
1. **A silently null-gated API produces exactly "no crash + no effect".**
   CPrintF checks _pConsole and returns silently when NULL; every CON_*
   helper null-guards the same way. The S87 symptom ("local-print ok" 4x,
   nothing on screen) was fully compatible with a dead console — the log
   line only proved the CALL returned, never that the OUTPUT pipeline
   lived. RULE: before reusing an engine API as a display path, find its
   NULL gates and read the gate's global live.
2. **Make every synthesized output self-verifying.** Reading the console
   back after each local print (CON_GetLastLine + substring match) turns
   "the user says nothing shows" into a log fact — the field loop shrinks
   from "rebuild + eyeball" to "read the log". Cheap readback > more
   guesses.
3. **UI toolkits hide behind RTTI + imports.** ChatWindow had no direct
   callers: it is a csComponent (UIToolKit.dll) subclass invoked through
   the component tree (vtable 0x100452BC via VA-style COL 0x1004BAE4 —
   VC7-era x86 RTTI uses full VAs, NOT RVAs: COL {sig,off,cd,TD-VA,
   BCA-VA}). When a renderer is virtual-only, find the vtable through
   the type descriptor, not call-site scans.
4. **The same numeric constant can mean different things per module.**
   rix.exe pushes 0x30E as a LANGUAGE-TABLE id (GetLanguageStr from
   EntitiesMP), while engine.dll pushes 0x30E as the chat datagram
   opcode. Confirm each constant against its consumer before wiring
   anything to it.
5. **A modal hammer beats an invisible channel for field tests.** The
   engine's own InfoMessage (CPrintF + MessageBoxA) is intrusive, but as
   a one-shot diagnostic it proves the pipeline unconditionally — popups
   cannot hide behind a DirectX renderer.

## S89 lessons (FASE 3: the lobby stack; detours from a DLL)

1. **The highest-value API is sometimes inside the EXE, not the DLLs.**
   rix.exe does not even import SendChat@CNetworkLibrary — the whole
   lobby/world protocol (crypto, seq, opcode wrappers, RX queue, display
   dispatch) is internal. "Which module exports the function I need" is
   the wrong first question; "who calls send()" is. And send() itself
   was called THROUGH A REGISTER (mov ebx,[IAT]; call ebx) — FF15 IAT
   scans miss register-indirect calls; always ALSO scan for the raw IAT
   pointer bytes (A1/mov reg,[addr]) in .text.
2. **The hardcoded crypto key is findable without touching crypto.**
   We never broke AES: we searched .text for the IV immediate 0xC47F
   (from OUR OWN server decomp) and the key dwords were being built on
   the stack right beside it. Cross-referencing the client against the
   server's own constants turns "RE the cipher" into "grep the constant".
3. **Inject at the highest layer the game already owns.** FASE 3 sends
   GM text by CALLING the game's own opcode-sender functions (0x460DF0/
   0x462090) instead of crafting wire frames: the game then computes
   seq, AES, H3, framing and flushing itself. Result: the sequence-
   desync hazard documented in the protocol dictionary is IMPOSSIBLE by
   construction. Same principle for display: fake RX nodes into the
   game's own queue instead of painting anything.
4. **State-gated display methods are free safety.** The lobby/room chat
   line functions no-op outside their screen (state checks 0x17/0x1F
   inside the game). Calling the wrong one is silent, never a crash —
   verify the state gate exists, then call freely (still SEH-wrap).
5. **Thread discipline for UI calls: only the game thread paints.** A
   detour hook runs on the caller's (game/UI) thread -> direct vt calls
   are fine. Our hotkey polling thread must NEVER touch the chat box
   directly -> queue a fake RX node instead (the game's pump owns the
   draw). Two display paths chosen by "which thread am I on", not by
   convenience.
6. **Inline detour hygiene on MSVC thiscall functions.** Steal only
   whole position-independent instructions (55 8B EC B8 imm32 = 8
   bytes), leave the E8-relative __chkstk call in the original body (no
   relocations), pad with NOPs, verify the LIVE prologue equals the
   expected bytes before patching (build gate), and restore on detach
   after proving the jmp still lands on OUR hook. The __fastcall
   S83 trick models thiscall hooks exactly (ret 4 both ways); the
   pass-through call to the trampoline must go through a __thiscall
   typedef so ITS ret 4 cleans our pushed arg while OUR ret 4 cleans
   the original caller's.
7. **Server source settles wire-format folklore.** The channel chat
   carries "CharName: text" (display prefix on the wire) and the GM
   command parser accepts both bare and prefixed forms — except
   /roominfo, which is only parsed after the colon. Two minutes in the
   server decomp beat an hour of client-side guessing; mirror the
   server's exact acceptance logic in the client hook (RixTryCommand-
   Relay tries the raw line, then the part after ':').
8. **Unit-test harnesses must match the block's own declarations.**
   The S89 pure-block regression failed twice for harness reasons (the
   '=' rule lines of the markers must be stripped; the block already
   declares RixCmdLine — do not re-declare it in the harness; the cmd
   is copied RAW, only the prefix match is case-insensitive). Extract
   verbatim, strip markers, trust the block's own declarations.

## S90 lessons (FASE 4: the GM panel)
1. **Answer the architecture doubt before building the feature.** The
   user assumed negative-effect commands need the DLL on the TARGET
   ("verdad?"). Wrong in a way that changes design: moderation is a
   SERVER action — the target never needs anything, the sender needs
   ACCOUNT authority. Writing this into the source header + LEEME +
   CACHE means the next session can never re-derive it wrong.
2. **Ship empty, not invented.** The v925 server has no /kick //ban by
   chat. Shipping the moderation buttons with made-up syntax would LOOK
   functional and silently do nothing (the exact "log says ok, game
   silent" trap of S87). Empty templates + a clear "sin plantilla"
   status + the server-truth table in the ini = honest UI: the panel is
   ready for commands that do not exist yet, and never lies about them.
3. **An external Win32 trainer window beats an in-game overlay when the
   renderer is unreversed.** ImGui-style overlays need a DX hook on a
   surface we never RE'd; a WS_EX_TOPMOST window on our own thread
   works identically in lobby/room/match, touches zero game code paths,
   and fails soft (RegisterClass/CreateWindow FAIL -> panel off, game
   unaffected). Trade-off to document: exclusive fullscreen = focus
   loss (device-lost); windowed/borderless is fine.
4. **The thread rules from S89 scale to GUI threads unchanged.** The
   panel thread obeys the hotkey-thread discipline: never paint game
   UI, cross-thread window control goes through the message queue
   (PostMessage WM_APP+n), sends ride the proven router. New rule
   discovered while wiring /rix panel: the free-command EDIT must
   REFUSE /rix-prefixed lines — the local console's replies paint game
   UI and are chat-thread-only, so "convenience routing" there would
   reintroduce the exact race the discipline exists to prevent.
5. **BS_GROUPBOX is the dark-theme trap.** Group-box label backgrounds
   are drawn with WM_CTLCOLORBTN (not colorable without owner-draw):
   on a dark panel they show white corners. Plain SS_LEFT section
   labels give the same structure with full WM_CTLCOLORSTATIC control.
   Also: control tables + symbolic #define ids + a verify-script
   cross-check (every case has a table row; ids unique; bounds fit)
   turn layout bugs into compile-adjacent failures.
6. **Test buttons should prove the WIRING, not the engine.** The panel
   test button uses pure MessageBoxA (thread-safe by Win32 contract)
   instead of the engine's InfoMessage: from the GUI thread we want to
   prove the button dispatch works, not re-test engine display (that
   is /rix test T2, which already runs on the game thread where it
   belongs).
## S92 lessons (2026-12-07) — FASE 6 summon engine patch
1. **The fastest way to find a gameplay gate: follow the INPUT, not the
   spawn.** Three dead ends this session: vtable xrefs of
   ReportUseInvalidCreature (zero callers — dead code), SummonCreature
   internal callers (only the Puppeteer), and ESpawnNpc ctor callers
   (DLL wrappers). The winning path was the exported input handler
   ButtonsActions@CPlayer -> button bit test -> GetGameType. Lesson:
   enumerate the EXPORTED entity methods that receive CPlayerAction and
   read the action-bit tests; the gates sit right before the dispatch.
2. **GAMETYPE lives at FieldInfo+0x131, NOT +0x138.** The ctor writes
   word[+0x138]=1 and the code-42 handler writes msg[3]->+0x138, which
   misled the first pass. Always disassemble the actual GETTER
   (GetGameType@FieldInfo = movzx eax,[ecx+0x131]) before trusting
   constructor writes as the canonical field.
3. **Event id 0x19A0002 (EChangeStart) is BOTH an event and a state
   id.** Serious Engine FSM: SendEvent(EChangeStart,1) transitions the
   player into the ChangeStart state. The .data table at 0x35641500
   (id -> ctor wrapper) is the NETWORK-SERIALIZATION table, not the
   state-handler table — do not confuse them.
4. **[player+0x3034] is a SPEED-BOOST flag** (read by GetMoveSpeed/
   GetAttackSpeed), not a summon flag. A gate writing it in Main
   looked summon-related; the readers disproved it. ALWAYS check the
   readers of a flag before deciding its meaning.
5. **The "Forbid Creature" room checkbox is UI-only on RiX**: room
   record[262], read by exactly 4 movzx sites (all MakingRoom/
   ChangeRule UI), never by the engine; the C# server ignores
   record[261..265] (they are stored and echoed raw). The REAL no-
   creature enforcement is GAMETYPE 9 (Zombie Hunt mode = the mode the
   client calls "sin criaturas").
6. **The RiX C# server never sends client RX codes 41/42** (its opcode
   set is 2,3,4,14,38,55,56,62,65,66,84,132,161,164,303,336,354,65534)
   — the 274-byte field-info message is a legacy v925 path. On RiX the
   GAMETYPE reaches the engine via the op-65 room record + the
   0x42C3EF copy family. When a client handler exists for a code the
   server never sends, check the alternate data path before assuming
   the flow is dead.
7. **Patch discipline that paid off**: sig-verify the ORIGINAL bytes at
   the patch site before writing (the s92_patch.py gate sig), compute
   the expected call rel32 instead of hand-copying hex (two verify
   asserts failed on hand-written hex — the machine-computed value was
   right), and assert the FULL diff surface (exactly 2 bytes) plus
   revert-to-original-MD5. The 22-site census + "others untouched"
   check guarantees the patch did not nick a zombie-behavior gate.
8. **Patcher bug pattern**: slicing a signature with the wrong start
   offset (GATE_OFF-10 vs GATE_OFF-8) fails the sig check even when
   the bytes are present — align the slice to the instruction you
   documented (call starts 8 bytes before the je: 5 call + 3 cmp).

## S93 lessons (FASE 6b — backfill)
1. **Stage scripts run at room start**: the Switch[condition=start]
   fires once ~3 s in and its Cell1..3_Clear linktriggers execute
   'set cell slot=N class=none' which DELETES the local player's
   creature slots. That is why creatures "disappear" in basic stage
   mode and easy/normal chaos, while battle rooms never clear them.
2. **class=none is the delete primitive**: the 'set cell' executor
   (0x352E8B90) vacates CellInfo (player+0x27D4, stride 0x1C) — name
   emptied, level 0, class none. Neutralizing the executor (ret 0xC
   = its own epilogue) keeps the equipped slots alive all stage; the
   cost is that gift triggers can't gift either (accepted).
3. **The room-creation dialog default is CODE, not data**: the reset
   writes al(=0) to handler+0x45A9 (record[261]); changing the default
   to 3 is a 17-byte code rewrite, not an ini/registry value.

## S94 lessons (FASE 6c — runtime GM-only patches)
1. **A patched FILE is a public hack**: anything baked into
   entitiesmp.dll / rix.exe works for ANYONE the file is given to.
   The GM-only vehicle is the DLL only the GM carries (RiXGM in the
   Buddy2.dll slot). Same bytes, radically different distribution
   semantics — the user was right to stop the file-patch line.
2. **The cleanest "hack for GM" = runtime byte patches from the GM
   DLL**: sig-gate (stock bytes expected), ALREADY-detection (report
   file-level patches and leave them), VirtualProtect+FlushInstruction
   Cache write, identity-checked restore on detach. All discipline
   already existed for detours — the runtime patcher is just a
   detour that writes bytes instead of a jmp.
3. **RVA vs absolute**: entitiesmp writes carry no absolute VAs, so
   they are rebased-safe; the rix.exe 17-byte rewrite embeds
   0x6AA49C, so it must be host-base gated (mapped 0x400000) exactly
   like the detours.
4. **Memory updates are part of the deliverable**: S93 shipped files
   but never updated WORKLOG/CACHE/LEARNING — found and backfilled in
   S94. The memory files are the project's continuity; a session that
   skips them loses its own record.

## S95 lessons (FASE 7a — the spawn SEH + live options)

1. THE BIGGEST TRAP OF THE WHOLE PROJECT: a "by value" class parameter
   in a thiscall we call through a typedef. CTString is ONE char*
   wide — MSVC pushes it as a single dword. When our source declares
   `void* cls[1]` and passes `cls`, C decays the array to &cls[0] and
   the compiler happily converts void**→void*: the engine then treated
   a STACK ADDRESS as a char* filename. Lesson: for every engine call,
   verify the convention against the RETAIL CALL SITE, not the
   prototype alone — and assert the exact expression (`cls[0]`, never
   `cls`) in the verify script (A10 checks do exactly this).
2. CONSUME semantics exist: CreateEventCreature StringFree()s the
   caller's CTString (both retail sites leave the sret temp on the
   stack and never dtor). Read the WHOLE callee body before deciding
   ownership — the StringFree at 0x36122206 on [ebp+0xc] (the arg!)
   was visible in the first disassembly pass and would have prevented
   the (latent) double-free too.
3. cdecl-sret idiom for CTString returns: push dummy; mov eax,esp;
   push args; push eax; call; add esp,8 — the 4-byte temp stays on the
   stack and becomes the next call's by-value argument. Recognize
   `51 / 8B C4 / 51 / 50 / E8 / 83 C4 08` on sight.
4. The "_t" suffix in Serious Engine = THROWING function (C++ throw =
   SEH 0xE06D7363 — our __except catches it like any fault). Any
   failure inside Obtain_t surfaces as our generic "SEH dentro del
   motor": log the slot/cls string BEFORE the call so the log shows
   what name was attempted.
5. One op queue, one runner: patching code bytes or FieldInfo from the
   GUI thread races the game thread executing those bytes. The pump
   detour IS the game thread — drain every mutation through it
   (InterlockedExchange-packed ops, one per frame). The same pattern
   now serves spawns, toggles, mode writes and the forced limit.
6. FieldInfo has TWO record layouts: the op-65 in-room record (258B:
   Mode@256, Kind@257) and the room-LIST record (266B: Mode@253,
   Kind@260, cosmetic tail@261..265). The old §4 mapping mixed them.
   Server C# decomp (RoomRuleOptions925) is the ground truth for the
   wire; the client parser (0x417B60) is the ground truth for FI.
7. Cosmetic vs functional: a UI field with ZERO engine readers and no
   server modeling (creature limit, ForbidCreature, UsePotion at
   FI+0x135/136/137) is a DISPLAY value. The census (byte-op scan for
   [reg+disp] readers) is cheap and settles it — run it before
   promising behavior changes.
8. GAMETYPE is a local byte with LOCAL effects (22 gate sites): writing
   FI+0x131 (+0x138=1) switches THIS client's behavior instantly
   (radar, summon gates, round flow) without any server round-trip —
   the exact "hack pero para GM" shape the user wants. The server
   keeps its own copy for scoring; a mismatch is display-only.

## S96 — lessons (2026-12-08)
1. A crash report from the USER is gold: the WER offset (Engine.dll
   +0x145970) pinned the faulting instruction exactly; from there the
   containing export + the walk logic gave the root cause in one pass.
   Always ask the user for the crash dialog details.
2. The Rakion entity-class component system: every *_DLLClass carries
   {array of 0x18B CEntityComponent, count, parent}; nodes are built at
   DLL load by per-node static-init thunks; lookups walk the PARENT
   chain (ComponentForTypeAndID). A broken (NULL,count>0) class kills
   the whole subtree on any component miss. Scan ALL classes for the
   pattern to prove uniqueness before patching.
3. A "count=0" fix is the minimal safe repair when the missing
   components are unrecoverable: the walk skips the class and resolves
   in the grandparent — behavior equals any working sibling chain
   (Taurus proof).
4. Record buffers live INSIDE UI singletons (room record at room-UI
   +0x44A4); find the rep movsd / memcpy to learn both the source
   layout and the destination mirror in one shot. The op-65 wire
   record and the room-UI record are DIFFERENT layouts — never
   cross-label them.
5. Terminal renders can eat "[x" sequences; hex-verify before
   "repairing" source. Do RVA arithmetic in the patch table, not in
   comments (0x635AC0+0x18 = 0x635AD8 — the first draft shipped
   0x635AB8 and the verify gate caught it: ALWAYS run the verify).

## S97 — lessons (2026-12-08)
1. "The GM tool cannot solve this" can be ARCHITECTURALLY true: when the
   defect fires in every client that merely WITNESSES an entity (the 0x309
   broadcast creates NPCs locally everywhere), a GM-only runtime patch
   protects one machine. Crash fixes are not cheat features - they belong
   in the FILE everyone runs. Ask "who executes the broken code?" before
   choosing runtime-vs-file.
2. Verify the fix vehicle matches the blast radius: features = RiXGM
   runtime (GM-only), factory defects = file patch (everyone). The S94
   rule was about FEATURES, not defects.
3. A "count 2 -> 0" repair is only faithful if the lost entries are
   UNRECOVERABLE - prove it: scan for orphan ctor-thunk nodes (built but
   unreferenced) and check they are not the missing ones; then show a
   sibling class that ships count=0 from the factory and works (Taurus
   proof) so the repair equals a working pattern, not a new invention.
4. A byte-patch assertion must expect the ACTUAL diff, not the diff you
   imagine: writing 00 00 00 00 over 02 00 00 00 changes exactly ONE
   byte. The first assert (4 bytes) failed on a correct patch.
5. RVA/VA typos are invisible to split verification: s96_verify checked
   the source string "0x14F61" AND the binary at 0x574F61 in separate
   checks - both passed while the shipped patch pointed 0x30000 too low
   and silently SKIPped forever (default OFF hid it). ALWAYS add a
   cross-check that table RVA == documented VA - image base, per entry.
6. When a sandbox reset loses your tooling, rebuild the tools FIRST and
   re-derive the baseline: the stock v48 was recoverable from the shipped
   v49 because the S92 patch was a documented 2-byte bijection; the
   winstub was rebuilt from the source's own API usage (grep the API
   names, declare them, iterate until -fsyntax-only exits 0).
7. Panel "menus" in pure Win32 without new dependencies: nav rail =
   owner-draw buttons + ShowWindow page switching (no WC_TABCONTROL, no
   comctl6 manifest), flat inputs = borderless EDIT + parent-painted
   FrameRect, modern dark theme = WM_PAINT bands + WM_CTLCOLORSTATIC
   per-id colors + WM_DRAWITEM category colors. Zero new imports.
8. Control-id arithmetic (BASE+n) is how range cases work, but it
   silently CLASHES with other defines (FORCEL3+1 == KIND0). Enumerate
   the whole id space before adding buttons; the verify's uniqueness
   check must resolve symbols AND ranges.
9. Segoe UI renders on modern Windows and the font mapper falls back on
   old ones - safe modern look with zero shipping cost.

## S98 lessons (2026-12-08)
1. "SE BUG Y SE SALE" was a FEATURE, not a bug: every NPC has a class
   lifetime; cell (shop) creatures ship short ones. When a user reports
   "the creature leaves after a while", grep for the disappear EVENT
   first (ENpcDisappear) and xref its senders — that found the lifetime
   tick in one pass after the pool/opcode theories died (0x306/0x308
   have NO senders — never assume an opcode family without a sender
   census).
2. The user's "base 8000" hint was literal protocol knowledge: item id
   = slot + 0x1F40. When the user gives you an ID convention, census
   the constant (0x1F40 had only 6 sites in 2 binaries) — it maps the
   whole subsystem in minutes.
3. A feature that exists but is invisible (the S95 slot<->item
   normalization) still generates bug reports. Ship the VISIBILITY:
   echo both formats in every report/help/ini comment.
4. Verify-script hygiene (repeat offenders): hand-typed E8 rel32 hex
   is always wrong — compute targets in code; modrm /r bytes must be
   derived from the operands (fsub [esi] = D8 /6 A6, not 86); regex
   byte extraction needs a lookahead so "0x116" does not inject 0x11;
   control-table regexes must accept wrapped rows (`,\n` separators).
5. The vtable numbering of CRakionWorldNet mirrors the wire opcodes
   (vt[166]/vt[167] handle ops 166/167) — a free Rosetta stone for any
   unknown op: read the vt slot.
6. IsLocalEntity gates owner-side lifecycle: fixing state on the OWNER
   (creator) client is enough to change behavior for everyone (events
   propagate) — the core architectural fact that keeps all RiXGM fixes
   GM-only.

### Session S99 — the team selector (2026-12-08)

1. **The team byte is a SEAT, not an enum.** +0x26C stores the owner's
   SEAT number (0-9 red, 10-19 blue) and "gray" is simply the first
   value outside both ranges (0x14, assigned by CreateMapNpc H!=0).
   This is why IsEnemy is a single byte compare and why team
   protection falls out of range checks — and why any invented value
   >= 0x15 would corrupt the kind-2 pool DEREG
   (dec[sess+0x294D+team] on a 20-byte array). Always derive team
   values from REAL seat numbers, never invent them.
2. **The 0x309 inner payload already carries the team** (GetInitData
   writes +0x26C for kind-3 npcs; ApplyInitData reads it back). The
   cheapest replication mechanism is the one the game already ships:
   set the state locally BEFORE serialize and the peers follow. The
   same principle the S98 eternal-life fix used — and the reason both
   fixes needed zero wire-protocol changes.
3. **Outer vs inner serialization matters**: GetCreateInfo's FIRST
   byte is NOT the team for map npcs (it is GetBossSlotNumber; the RX
   ignores it) — the authoritative copy is the inner one. Read the
   consumer (ApplyInitData) before believing the producer's layout.
4. **A crash hunt without a WER is a census job**: with no module
  +offset, walk every reader of the suspect field and prove each one
   safe/unsafe on paper (ClearNpcID, GetEntity, SetEAttackHitEvent,
   TestSkaModel, HandleMsgEvent — all verified). If everything is
   safe for the values you write, ship the feature and ask for the
   WER if the crash survives. Do not guess a patch for an unlocated
   crash.
5. Verify-script hygiene (S99 additions): never hand-type expected
   bytes from a disassembly LISTING — dump the real bytes with a
   helper and paste them (4 of 16 binary checks were typo'd until I
   re-dumped); MultiEdit batches are NOT atomic in practice — a
   failed batch can leave earlier edits applied, so re-read the file
   after every failure; census control IDs before adding one (3026
   was already taken by page 3 — use 3027+).
6. Panel layout invariant (S97/S99): the status band starts at
   y=516; every page must keep its controls at y+h <= 510. The
   layout is hand-maintained — add a layout check to the verify
   suite (B25) so future sessions cannot silently overlap it.

--- S100 (stream guard) lessons ---
7. Detour steal lengths are PER FUNCTION, never a constant: verify
   with capstone that fn+stealLen IS an instruction boundary before
   writing the signature. GetID_t's `sub esp,0xC` (83 EC 0C) is a
   3-byte instruction ending at fn+5 - the natural "5-byte steal"
   SPLITS it, the trampoline would execute `sub esp,<E9>` and
   desync the entire stack. The C3 boundary check in s100_verify
   caught it pre-delivery; make it a permanent template check for
   every future .text detour (S89's 8-byte chat steals passed it,
   but that was luck of the prologues, not a rule).
8. A verify script must derive its EXPECTED bytes from the binary
   with a dump helper first (s100u), never from reading a disasm
   listing; and capstone's op_str is lowercase - fold case in
   comparisons. Slices ending mid-instruction (GetID_t's ret 4 cut
   by a 1-byte-short window) silently break tail checks - always
   widen the window past the ret.
9. Windows Event 1000 "offset" = the faulting module's RVA. To
   weaponize it: confirm the module MD5 matches the copy you can
   analyze (MonitorRix captures the Bin MD5s), then RVA->section->
   function via the PE map, then disassemble a window. 0x4CA13 took
   3 scripts (a: section+window, b: function start scan, c: callees)
   and the ENTIRE crash class fell out of one instruction.
10. The cleanest "fix a crash in code you cannot recompile" is not
    to patch the crash site - it is to make the crashing path
    reachable-but-safe: pre-validate the pointer and feed the
    original code an input that takes its OWN error path (here: a
    chunk ID that matches nothing -> the stock ThrowF_t). The
    engine's exception machinery then does the unwinding for you,
    exactly as designed for corrupt files. Zero files touched, MD5s
    intact, and the log names the true broken asset for the real
    repair afterwards.

## S104 lessons (2026-12-09) — MonitorRix v5: identity tables must live in DATA, not code
1. **Hardcoded identity tables rot at shipping speed.** The MonitorRix kit's
   embedded MD5 map was frozen at v21 while the project shipped v48, v54...
   so the diagnostic tool itself became a false-alarm generator ("MD5 no esta
   en la tabla" for perfectly valid builds). Fix pattern: curated dictionary
   file + persistent auto-learned file + drop-in manifest harvest + unknown
   queue. NEVER hardcode a version->hash table in a tool that outlives builds.
2. **PowerShell pipeline pollution (the S104 bug the test caught):** making a
   previously-void helper return a value silently changes every
   statement-position caller into an output emitter — Get-Md5Dictionary
   returned Object[] (dict + sub-hashtables) instead of the Hashtable, and
   .ContainsKey "worked weird" downstream. Rule: void call sites of a
   value-returning helper MUST use `$null = Helper ...`; always assert the
   RETURN TYPE of getters in tests.
3. **AST-extracted harness = tested code is shipped code.** Extract function
   definitions from the real script via
   [System.Management.Automation.Language.Parser]::ParseFile + FindAll and
   Invoke-Expression them into the harness — no drift between test and ship.
4. **Windows PS 5.1 code is testable in this sandbox:** download the pwsh
   7.4.6 linux-x64 tar.gz, `chmod +x pwsh`. Keep the code 5.1-safe (no
   ternary/??/&&, no PS7-only cmdlets); parser + functional tests transfer.
5. **The repo's manifest ecosystem has FOUR line formats** (hash-first;
   name-then-hash with 2+ spaces; "... MD5 <hash>" suffix; dictionary pipe
   format). A parser that only knows one loses lineage entries SILENTLY —
   all four shipped in Read-Md5EntriesFromFile and covered by tests.
6. **User-authoritative hashes beat repo history:** the user's live Bin can
   be AHEAD of the last committed build (ACTUAL 27523ec4 vs last known v54
   5B557860). Register user-reported hashes as ACTUAL immediately with the
   report date; do not assume the last known build is current.
7. **Memory lineage divergence is real:** root CACHE/LEARNING/WORKLOG vs
   memory/* are parallel copies; sessions have been updating only one set
   (S101-S103's memory updates never reached git — v55 manifest hashes
   mismatch the repo files). When ANY session updates memory, update BOTH
   sets, and when loading a repo, cross-check manifest-listed hashes vs
   actual files to detect lost updates.
8. **Registry of the ACTUAL entities dll:** 27523EC4810F743F141C77C640EEDD2A
   = EntitiesMP.dll ACTUAL (post-v54), user-confirmed 2026-12-09. No build
   record in-repo (likely an uncommitted session after S103) — its feature
   set is whatever the user last installed; treat the user's word as the
   ground truth for "what should be in the Bin".
9. **NEVER `cp` across the two memory lineages (S104 near-miss):** root
   CACHE/LEARNING/WORKLOG and memory/* are DIFFERENT histories, not
   duplicates (memory/* carries the full S90-S100-FASE10 line that root
   lacks; root carries S100-1085 that memory/* lacks). Syncing with cp
   DELETED a lineage until git restore saved it. Sync = append the new
   session block to EACH set separately, keep each file's own numbering.
