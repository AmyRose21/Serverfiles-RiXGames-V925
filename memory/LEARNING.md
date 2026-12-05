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
