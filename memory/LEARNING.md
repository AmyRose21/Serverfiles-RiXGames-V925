## Session 2026-12-05 (S60) — v33 GRAND PALADIN ANGEL: el modo imparable (el stagger retail y la exención golem)

## S61 — 2026-12-05 — v33 executed on the user's repo (stats + rename complete)

1. **HIT: ask for the repo, get everything.** The S60 blocker ("user must upload data files") dissolved when the user pushed the whole server repo — the S60 zip's PENDIENTE files were all inside it (plus the v33 DLL already installed). First action on any new session: look for a repo/link BEFORE declaring missing inputs.
2. **HIT (rule #12 executed)**: pristine copies of ALL 8 target files to work-orig/ BEFORE any edit (creatures x4 + items x2 + creaturebook + creaturelist), MD5s logged; every verification below compares v33 vs ITS pristine.
3. **HIT: 4 different lineages hiding in 4 trees of the same filename.** root=v12, client-data=v9, datos-de-rakion=retail, DataSetup=pre-v9-boss-tune. The fix script's lineage gates (designed for the v12 live file) PASSED only on root — exactly as rule #17 predicted ("build from the INTENDED LIVE state"). Propagated the canonical v33 to all trees so no stale copy can overwrite it later (the S30 multi-tree-overwrite regression can never recur from these trees).
4. **HIT: creaturebook.xml carries NO display names** (only <Creature ItemID=.../> entries) — the rename only touches items.dat (client parser replica) + the DB row. Do not "fix" files that don't carry the data.
5. **MISS (mine, rule #89 again): expected the v32 stub to open with a 'push ebp; mov ebp,esp' prologue — it opens with its GATE (cmp [ecx+0x7c4],1 / jne). Expectations must come from the documented design of THIS stub, never from generic boilerplate.**
6. **GOTCHA: file-offset math needs the PE optsize.** First section parse ignored OptionalHeader size and produced garbage sections (compressed section names are NOT utf-8 either — decode latin-1). Always: optsize = pe+20..22, first header at pe+24+optsize; .text VA 0x1000 raw 0x400 => hook RVA 0x176c10 lives at FILE 0x177010 (0x176c10-0x1000+0x400).
7. **GOTCHA: 'EOF exact' expectations.** items.dat parse ends with a closing sentinel record at 1,533,434 of 1,533,611 total — a 177-byte tail region follows (identical in pristine/v33). Not a parse failure.
8. **Verification craft**: for a +5B insertion, compare record CONTENT with shift, not absolute offsets (records after the insertion are byte-identical but shifted); count old-name occurrences (0 in v33, 1 in pristine) as a cheap exactness proof.


### USER REQUEST
"cambiemos el nombre del angelkinghexp a no se Grand Paladin Angel y colocale el modo imparable. tu sabes que el musketer king y diablo tienen una facultad... que aunque reciban daño ellos no entran en animacion de dolor... su energia sera aumentada de 1050 a 3000. Su daño aumentara 65% mas y su recovery time sera de 1.5 y su speed distanse base aumentara 100% mas y su atack speed distanse tambien. su rango de vision sera de 40% mas. Ojo su velocidad de movimiento seguira siendo igual."

### WHAT THE RE PROVED (deep8_imparable.py)
1. **El vt[68] (ReceiveDamage) del boss NO es exclusivo**: la vtable copy del Exp (@0x9a9000) tiene slot[68]=0x35176b10, que es el MISMO override que usan el angel retail y el musk-king (@0x354fe8ec). La diferencia de "no dolor" del king/diablo NO está en el vtable slot.
2. **0x35176b10 = dispatch de EFECTOS por [DamageInfo+0x50]** con un patrón de EXENCIÓN en CADA rama: `IsOfClass(this, "NpcMasterGolem") || IsOfClass(this, "NpcGoldGolem")` (IAT [0x354be07c], los nombres viven en .rdata 0x354e570c/0x354e56fc como STRINGS) → si es golem, SALTA el efecto. Ramas: 0x72→stagger 0x175690 (el call @0x35176c10, tras guardar el daño en [this+0x390c]), 0x7f→0x167f80, 0x70→AcidPoison 0x168220, 0x81→0x1680c0, 0x83→0x175410. El stagger 0x175690 = knockdown 0x170230 + estado (0x125ed0, this+0x3920) + entidad de efecto visual (CreateEntity clase 0x44d09). 13 call-sites al stagger en todo .text.
3. **LA COLA (0x35176d30+) aplica el daño DESPUÉS del dispatch**: virtual slot 0x258 del vtable del entity + bookkeeping del atacante ([ebx+0xb8]) + factores por clase (NpcDragon2/NpcPanzer4 en tipos 6/0xa/0xb/0xe, IAT [0x354be6a0]). CONSECUENCIA: saltarse el stagger NO afecta el daño — es exactamente el tratamiento retail de los golems.
4. **v33 = hook E8 5B @0x176c10 → stub 18B @.exp2 0x9a9a60**: `cmp [ecx+0x38ac],0x9c / jne retail / ret / retail: jmp 0x35175690` (patrón v10, ecx=this viene del `mov ecx,ebx` del call-site). rel32 → 0 relocs, ASLR-inmune. MD5 ddcc30a9af14907940673877a930c5bb. verifica_v33 18/18 + emu_v33 5/5 (boss canary=0, angel/king/otros canary=1, pila balanceada, convergencia 0x176d30, bases 0x606b0000 y 0x70000000).

### PENDIENTE (requiere archivos del usuario — no estaban en el sandbox)
creatures.dat bloque 156 (fix_v33_creatures.py, con auto-detección del header H por firma s6-v12 3.5/8.4/13.2 en bloques 103+156 + compuertas de linaje): s4 x3000/1050, s16 x1.65, s10 flat 1.5, s9 x1.4, s7 x2, s11 x2; s6/s20 intactos. items.dat 8156 + creaturebook.xml (fix_v33_nombre.py: parser cliente completo, rebuild +5B del nombre). El .ecl NO se toca (nombre interno invisible).

### NEW RULES
- **Rule #88 (the imparable rule)**: la inmunidad a flinch retail de los golems = exención `IsOfClass(this,"nombre")` en CADA rama de efectos del ReceiveDamage compartido. NUNCA renombres tu clase a un nombre exento (cruza a TODOS los IsOfClass del juego con side-effects impredecibles); la forma limpia para un slot = hook del CALL al stagger con gate `[this+0x38ac]`, dejando intactos angel retail, king y el resto (comparten esa función).
- **Rule #89 (byte-diff expectations)**: cuando el byte de opcode del hook no cambia (E8→E8, solo rel32), el byte-diff real del .text es 4, no 5; y un stub con 0x00 dentro de sus inmediatos "no difiere" en esos bytes. Escribe las expectativas de la batería DESDE el diff computado, no desde el tamaño nominal del parche — y compara offsets ABSOLUTOS consistentemente (el bug de esta sesión: mezclar offsets de sección con absolutos dio 2 FAILs falsos).
- **Rule #90 (signature-located data editors)**: para editar archivos de datos que NO están en el sandbox, construye editores que AUTO-DETECTEN el layout (firma de valores conocidos + verificación de stride entre dos hits) con COMPUERTAS de linaje que abortan si los valores actuales no son los esperados — nunca offsets hardcodeados de una sesión anterior sin re-verificar contra el archivo real.

## Session 2026-12-05 (S59) — v32: Plan B (learn from the projectiles that DO damage) — the delivery-chain lesson

### USER FEEDBACK
"ne... es inutil.... maldita sea... la espada solo traspasa al dragon!!!! Ok plan B >:l puedes tomar de referencia el ataque de la Nak o bombas del blazer. para saber que es lo que debe tener el proyectil para que haga daño" — v31 also failed live (swords pass through, zero damage). The user prescribed the right methodology: STOP inventing deliveries, REVERSE-ENGINEER a projectile that damages and copy its recipe.

### WHAT THE RE PROVED (the architecture lesson)
1. **The ranged NPC attacks (Blazer/Dragon/Crossbow/Golem/Yeti...) ALL spawn "NpcProjectile" entities** (class 0x1f5). Their per-type init sets **SetPhysicsFlags(0xa0000204) + SetCollisionFlags(0xa3ac08)** — THOSE flags are what make the ENGINE deliver touch events to them. The sword has none, so it can NEVER receive engine touches — it passes through everything.
2. **The projectile itself NEVER delivers vt[68] damage.** On impact it spawns children (explosion + a pure-logic area "dealer" entity). The final damage goes through the chain, and the chain's touch filter is **TeamCheck(toucher, OWNER)** — owner=the shooter, which is why the retail fire damages the dragon.
3. **The direct vt[68] delivery (the "poison tick" recipe) passes THIS=the poison-OWNING NPC as the attacker** — a real combatant with a team. v31 passed the SWORD (visual entity, no team) — the receiving side discards it. Rule #83.
4. The CORRECT approach for a visual entity that must deal damage: **don't deliver anything yourself — trigger the RETAIL chain** (build the exact retail event + spawn the retail child entity that carries the damage). That is v32: on touch, the sword executes the retail Fire's exact recipe (real EIceWind event ctor + real DI + CreateEntity(0x56a01) + Initialize via real import thunks), so the retail CIceWind→IceBall→touch→area-damage chain is born right on the dragon. Zero invented damage logic.

### NEW RULES
- **Rule #83 (the attacker-identity rule)**: a vt[68] ReceiveDamage delivery carries the ATTACKER as an argument. Retail callers pass a real combatant NPC (with team/stats). Passing a visual entity (the sword) gets the delivery silently discarded by the receiver. If you must deliver damage from a visual entity, DON'T deliver directly — trigger a retail damage chain whose OWNER is your visual entity (the chain's own team filter compares toucher vs owner, and the DI is built by the retail FillDamageInfoParam from whatever entity you pass).
- **Rule #84 (the cdecl-mock rule)**: when mocking CRT imports for unicorn, check the calling convention with the CALLER's cleanup: memset is CDECL (the DI ctor cleans with `add esp,0xc` after the call) — a mock with `ret 0xc` double-pops, shifts the stack, and the caller's `pop esi/pop ebx` read zeros. Symptom: callee-saved regs become 0 AFTER the call, esp still "balanced" because of the callee's frame restore. Check every mock's ret-N against the caller's cleanup.
- **Rule #85 (the SIGPIPE-truncation rule)**: piping a build script through `head -N` can SIGPIPE-kill it AFTER the prints but BEFORE writing the deliverable — the downstream test then runs the STALE artifact and you chase ghosts (the "48.5 range" that was already fixed). Always let build scripts run to completion and CHECK THE FINAL MD5 LINE before testing.
- **Rule #86 (unicorn 32-bit FS)**: UC_X86_REG_FS_BASE is a NO-OP in unicorn 32-bit (warning id 250). Real retail ctors with SEH prologues read/write fs:[0] — map page 0 (mem_map(0, 0x1000)) and the default FS base 0 makes fs:[0]=[0]=0 readable/writable. Verify with a `mov eax, fs:[0]` self-test.
- **Rule #87 (immediates by hand)**: never hand-hex float immediates into the mini-assembler ("00004242" vs "00004842" = 48.5 vs 50.0). Always `struct.pack('<I', BITS)` from a named constant.


## Session 2026-12-05 (S58) — v31: the v30 shipped and the LIVE game said NO (the mock-callee trap, the FPU leak, the sentinel)

### USER FEEDBACK (the video)
"coloque el entitiesmp pero no veo que la espada le haga daño al dragon... se nota que algunas espadas más bien traspasan al dragon... no era convertir esa espada en un ataque? que pueda golpear de forma independiente al fire... y claro que no se destruya como si fuera un proyectil... el cuerpo de la espada debía ser dañina obviamente que no solamente la explosion." — the user installed v30, recorded the golden dragon in stage 7-4 Super: the swords VISIBLY PASS THROUGH the dragon, zero damage, and the game stays perfectly stable (the dragon keeps flying/smooth). The stability was the key diagnostic clue: a stub that reaches its FPU code every tick with a leak would have NaN-flooded the whole engine within seconds — the game did NOT break => the stub was exiting through a gate BEFORE any FPU work.

### ROOT CAUSE (proven by re-running the emu against the v30 DLL with the REAL callees)
The v30 stub called IsValidForEnemy(0x35166b20) with THIS=THE SWORD. The real function (fully decoded this session):
```
IsValidForEnemy(this=ecx, candidate=[ebp+8]) ret4:
  [this+0x7e8] != 0            -> return 0
  [IAT ?IsDead@CEntity](cand)  -> must be 0 (alive)     <- this one PASSED
  candidate == [this+0x628]     -> return 0
  0x3533d9f0(candidate, this)  -> TEAM CHECK: compares byte [ent+0x26c] of BOTH;
                                   equal -> "same side" -> return 0
  IsOfClass "MapItem"/"BoxItem"-> return 0 ; "Player" with [ent+0xb9c]!=0 -> 0
  return 1
```
The rain spawner (0x158775..0x158ad8) writes ONLY owner[0x364], target[0x368], DI[0x4e4]/[0x4e8], delay[0x380] — NEVER the team byte [0x26c]. So the sword (a visual FreeFall effect) carries the DEFAULT team => same side as the NPC dragon => the team check fails => IsValidForEnemy returns 0 EVERY TICK => zero deliveries, zero errors, retail continues (exactly the video). The retail caller inside the family is ShouldHit (vt[104]) with THIS=THE FIRE (CIceWind) — a real combatant with an inherited team. A sword is not a fire; #77's latch and #76's delivery were right, but the VALIDATION callee belonged to a different this-class.

Why the emu didn't catch it: the callee was MOCKED (mov eax, <test-controlled value>). The stub's LOGIC was correct; the LIVE DATA semantics were not. This session's emu runs the REAL IsValidForEnemy from the mapped image (only IsDead is mocked, injected into the real IAT slot like the loader) — and the same battery against the v30 DLL reproduces the video exactly (all 5 hit scenarios deliver 0). Fidelity of mocks > number of scenarios.

### TWO LATENT BUGS FOUND BY STUB AUDIT (never went live — IsValidForEnemy cut first)
1. **The FPU leak**: after CollisionDist (st0=dist) + fld 4.0 (st0=4.0, st1=dist) + fcom, both paths had ONE fstp — which pops the 4.0 and LEAVES THE dist on the x87 stack. One register per check; after 8 checks the stack is full and every fld in the whole engine returns QNaN indefinite (masked IE). v31: two fstp on the compare paths, one on the sentinel path — and a dedicated FPU probe in EVERY emu scenario.
2. **The −1.0 sentinel**: CollisionDist returns −1.0 when the target's GetRenderType ∉ {9,0xA}; "−1.0 <= 4.0" counts as CONTACT => a hit from ANY distance. v31 guards with ftst (C0 = dist<0 => nohit).

### THE v31 EDIT (fix_v31_swordhit.py; same slot, stub 237 B)
Same gates as v30 (state==1 / retail latch==0 / target!=0 / owner-slot==156) + NEW gate [sword+0x39b8]==0 (our one-shot). Validation: target->?IsDead()==0 via the import THUNK 0x353fd980 (jmp [0x354be59c], bytes FF 25 9C E5 4B 35 — .text original, reloc-covered; OUR call is rel32 => ASLR-safe) — IsValidForEnemy REMOVED. Touch: CollisionDist in [0,4.0] with the sentinel guard. Delivery: the exact Fire recipe (DI ctor 0x78 B — the ctor writes to +0x74, verified — + Fill(sword,&DI,1) + 0x72 + victim->vt[68](sword,&DI)). One-shot: [sword+0x39b8]=1 — a DEAD FIELD (in the whole family only the sword-state init 0x15b2e0 — event {0x15b2e0, 0x354ce0a0, 0x56a0008, -1} at 0x35633c98 — writes it =0, nobody reads it; and [0x7c4]=1 is set ONLY by that same init => every sword is born with the latch clean). THE TARGET IS NOT NILLED: the sword that hits mid-air KEEPS its stored target => its ground fire STILL spawns (the user's explicit ask: the sword body hits AND the explosion keeps working). The sword is never destroyed: it keeps falling with its retail cycle.

### RULES BORN
#80 NEVER let a stub call a retail function with a `this` of a different class than the original retail caller (ShouldHit calls IsValidForEnemy with this=FIRE, a combatant): this-based checks (team byte [0x26c], [0x7e8], [0x628]) silently fail for an effect entity. If the validation must run against a non-combatant, do the minimal checks INLINE (IAT ?IsDead on the target is class-agnostic) — the stored target was already validated by the spawner's real combatant.
#81 A mocked callee only validates YOUR assumptions, not the game's data: for any callee whose behavior depends on the `this`-fields of a live entity, run the REAL function from the mapped image (mock only imports via their real IAT slots, like the loader). A battery that passes with mocks is a logic test, not a live test — always add the negative control: run the SAME battery against the previous broken build and confirm it reproduces the reported failure.
#82 x87 discipline for stubs: count pushes/pops on EVERY path. CollisionDist returns st0 (+1); a fld-based compare adds +1; the idiom needs as many fstp st(0) as pushes BEFORE the delivery — and remember `fstp st(0)` pops the LAST pushed (the 4.0), NOT the function result. Test with a behavioral probe (8×fld1 + fcom st(7) + fnstsw: clean <=> (FSW-hi & 0x44)==0x40 — unicorn does NOT model the fnstenv tag word, it returns 0x0000 constant) and a 12-iteration loop (a leak kills iterations 9+: the NaN unordered compare turns hits into no-hits).

### NEXT IF THE TEST FALLS SHORT
- If the dragon takes hits but TOO FEW: raise the contact radius (one immediate: 0x40800000 → 6.0f=0x40C00000 / 8.0f=0x41000000).
- If the user wants ANY enemy in the fall path (not just the stored target): the AABB enemy-enumeration recipe (the poison tick's container + the 0x354be4b8 enumerator + team filter on the OWNER's team) — a bigger stub, same pattern.
- If NOTHING hits in game again: the first suspect is now the [0x368] target at volley time (a log stub writing to [0x39b8]=2 at gate-exit would prove the path without a debugger).



## Session 2026-12-05 (S57) — v30: the sword finally hits mid-air (the Main-wrapper pattern on the FreeFall family)

### USER FEEDBACK
"ehhhhhh pero olvidamos lo principal. buscaba era colocarle hitbox a la espada del ataque 2 del angelknight_sword q es tecnicamente el modelo de la espada del angel no modificar el michael o como diablos se diga." — the user rejects the michael (v29 fire-box) route and re-asks for THE SWORD's own hitbox. This closes the S55 verdict ("a sword hitbox mid-air = new DLL code = the forbidden stub zone"): the code was the only way, and the SAFE pattern existed all along (v11's Main wrapper).

### WHAT THE RE FOUND (read-only, the full sword map)
1. **Model naming truth**: the falling sword's model IS AngelKnight_Sword_Fire.SMC (the "fire" in the name is historical); michael.smc = the ground fire's body; angelknight_sword.smc = the melee sword. The rain (0x158670) spawns 10 swords per volley (cmp eax,0xa @0x158ad5 in the LIVE v24) — each with owner[+0x364]=angel, target[+0x368]=[angel+0x628], a pre-built DI at [+0x494], delay i*0.75 at [+0x380].
2. **Main 0x15b1c0 = base 0x176780 + two FIRE_Flag polls.** Poll #2 (0x15b24b..0x15b2c3) is the fire trigger: state[+0x7c4]==1 && latch[+0x7d0]==0 && target[+0x368]!=0 → Fire(this,&target,&bonePos("R Hand"),50.0,state) + latch=1. Poll #1 (inverted) resets the latch + calls vt[157] when FIRE_Flag goes off.
3. **Fire 0x15c1e0 aims DOWN in practice**: it creates the CIceWind (Michael.smc) at the sword's "R Hand" bone aimed at the stored target ONLY if a 20° cone check passes (cos const 0x354c1a08 = 20.0, 134 xrefs = SHARED, untouchable) — a flying dragon beside/above the falling sword always fails the cone → the fire spawns aimed straight down. That's why the ground fire NEVER reaches the flyers.
4. **The retail damage-delivery recipe** (poison tick 0x214d60): DamageInfo ctor 0x35004c90 (thiscall) + FillDamageInfoParam(0x168980, thiscall, ret 8) + DI+0x50=type + victim->vt[+0x110](attacker,&DI) (ret 8). IsValidForEnemy 0x166b20 (ret 4) validates the target. CollisionDist 0x16a2f0 (ret 4) = center distance − 0.5×Zlen(enemy box) − 0.5×Zlen(OWN box) — the OWN .smc box feeds the distance!; GetRenderType(target) ∉ {9,0xA} → −1.0 sentinel.
5. **The vtable 0x354e5034 (~320+ entries) is shared by FreeFall (swords) + CIceWind (fires/bullets)** — only 2 persisting stamps (0x158fab FreeFall ctor, 0x15c820 CIceWind New); two other stamps re-stamp 0x354e52b4 (a different family). vt[73]=Main @+0x124; the slot 0x354e5158 is HIGHLOW reloc-COVERED.

### THE EDIT (v30 — the first DLL change since v24; ONE change)
vt[73] slot 0x354e5158: 0x3515b1c0 → 0x359a9900 (our stub, .exp2, the old v14 zero zone) + a 208-byte reloc-free stub (all rel32 / vtable-indirect / immediates):
gates (state==1 sword && latch==0 && target!=0 && owner-slot==156) → IsValidForEnemy → CollisionDist<=4.0f (retail fcom/fnstsw/test-ah idiom — capstone AND unicorn both reject FCOMIP!) → build DI (ctor + Fill(this=SWORD, field 1) + 0x72) → victim->vt[68](sword,&DI) → one-shot latch = NULL the stored target [+0x368] (the retail polls skip on target==0 → zero side effects; using [+0x7d0] instead would fire poll #1 = glitch) → tail-jmp retail Main with ecx=this.
ASLR: the slot's EXISTING HIGHLOW reloc applies delta to the new value — zero .reloc edits. .text/.reloc/headers byte-identical.

### THE CONFOUND CAUGHT (why v30 also restores 3 .smc boxes)
CollisionDist subtracts 0.5×Zlen of the SWORD'S OWN box → the installed v27 box (Z 50.25) would turn the 4.0 contact threshold into a ~32-unit bubble. v30 ships: michael.smc pristine (undo v29) + angelknight_sword_fire{,_b}.smc retail (undo v25-27; exactly 2 lines each, diff-verified against the v27 zip).

### VERIFICATION (regla #6)
- fix_v30_swordhit.py: instruction-by-instruction re-disassembly (62 instrs), diff containment (only the slot + the stub zone), .text/.reloc/headers identical, deterministic rebuild (round-trip byte-exact). entitiesmp.dll v30 MD5 52729380ea250dfc6a57d942b6018e0e; stub 208 B MD5 24c1ed5a1086adc2defed7f07a4ff83c.
- emu_v30_sword.py 12/12 ALL PASS: the gates (fire-visual state, retail latch, no target, retail-angel owner, no owner, invalid target, far 9.0), contacts (0.5/3.9/4.0 hit), delivery args (attacker=sword, &DI on the stack, DI+0x50=0x72), the one-shot latch on the second tick, stack+sentinel balance, ecx=this on arrival at retail Main, and the full ASLR rebase at 0x60000000 with the loader relocs applied.

### RULES BORN
#75 the v11 Main-wrapper pattern (vtable[73] slot swap + gated stub + tail-jmp retail) is THE safe way to add per-tick logic to a game entity family: the slot's existing HIGHLOW reloc makes the swap ASLR-safe with ZERO .reloc edits; keep the stub free of absolute refs (rel32 calls, vtable-indirect dispatch, immediates).
#76 the direct damage-delivery recipe (no projectile needed): DI ctor 0x35004c90 + FillDamageInfoParam(attacker-entity, &DI, field) + DI+0x50 = type + victim->vt[68](attacker, &DI) — the exact poison-tick idiom; the damage source is the ATTACKER entity's own NpcData.
#77 the cleanest one-shot latch for a spawned effect = NULL the stored target [+0x368]: the retail polls already skip on target==0, so there are zero side effects; NEVER use the retail latch [+0x7d0] for a custom hit (poll #1 fires on it).
#78 CollisionDist (0x16a2f0) subtracts 0.5×Zlen of BOTH boxes (enemy AND own): the attacker's .smc box inflates/deflates any distance threshold — pin the box state (retail) before shipping a distance-based hit, and beware the −1.0 sentinel for GetRenderType ∉ {9,0xA}.
#79 neither capstone 32-bit nor unicorn decodes FCOMIP (df f9): hand-built float compares must use the retail idiom (fcom st(1) + fnstsw ax + test ah,imm8) — fully emulable and Pentium-safe.

### NEXT IF THE TEST FALLS SHORT
- Higher contact radius: one immediate in the stub (0x40800000 = 4.0f → 6.0/8.0), nothing else.
- Hit ANY enemy in the sword's path (not just the stored target): needs the AABB enemy-enumeration recipe (poison tick's container + 0x354be4b8 enumerator + team filter 0x33d9f0) — a bigger stub, same pattern.
- If NO hit ever registers in game: check the sword's [0x7c4]==1 assumption at runtime (a log stub writing to a spare field would prove the gate path).

---

## Session 2026-12-05 (S56) — v29: the wrong-file mistake (class NAME ≠ model FILE)

### USER FEEDBACK
"No no podemos mejorar el ice no? xq eso afectaria a las icewind y las haria mas fuertes en ese caso no?. Y el codigo es lo unico que puede resolverlo verdad?" — the user vetoed the IceWind files (shared with the IceWind creatures) and asked whether the DLL was now the only way.

### THE MISTAKE (and how the user's instinct caught it)
v28 edited IceWind.smc + redIceWind.smc because S55 claimed "the fire's model = IceWind.smc". That claim was INFERRED from the class-manifest component name ({3, 0x56a01} = "EFNMClasses\IceWind.ecl" — the fire IS class CIceWind) and was never verified against the id→file mapping. Both halves of the user's instinct were right: (a) IceWind.smc/redIceWind.smc are the retail IceWind CREATURES' bodies (NpcIceWind2/NpcIceWind4 — verified in the binary), so touching them changes the IceWind cells; (b) the fix never needed the DLL.

### LESSON 1 — rule #71: NEVER infer a model FILE from a class/.ecl NAME
Trace the full chain: SetSkaModel(id) → the id's ONLY registration (the AddComponent cluster, proj 0x4987xx-0x49axx: `push <"EFNM...path">; push 0; push <id>; push <type>; mov ecx,<record/node>; call [0x354be218]`) → the filename string. Here: fire = class CIceWind ("IceWind.ecl") wearing **Michael.smc** ("EFNMModelsSV\NPC\Michael\Michael.smc" — the archangel spirit; its state effects are Michael\Attack_02/03/04\rebirth.mdl). A class named X does NOT wear X's model. Then CENSUS before calling the edit surgical: the id (0x56b0a = exactly 2 occurrences: definition + consumer) and the string (pushed once; no michael.ecl; no CNpcMichael export). That census is what makes the v29 edit provably surgical.

### LESSON 2 — rule #72: the model lives in the RECORD's init THUNK, not the virtual SetDefaultProperties
The exported ?SetDefaultProperties@CIceWind@@ (0x110080) is a FIELD-RESET (releases owner/target, zeroes positions). The model assignment lives in the class RECORD's init thunk 0x158bd0 (the 7-thunk trailer pattern of S28: SetPhysicsFlags/SetCollisionFlags/SetAlive/InitAsSkaModel/SetSkaModel/Jump). CBlackIceWind's exported SetDefaultProperties is just `jmp 0x110080`. When asking "what model does entity X wear", follow the record's thunks, not the C++ virtual names.

### LESSON 3 — a DWORD-safe float is still a GLOBAL edit
The "range 50.0" float @0x354c2580 (S55's "next lever") has 80+ .text references engine-wide: it is a SHARED constant. Editing it would silently change dozens of unrelated behaviors. ALWAYS count the xrefs of a .rdata constant before treating it as a per-feature knob. (This also retired that lever permanently.)

### THE FIX (v29 — still 0 DLL bytes)
michael.smc (the fire's REAL, exclusive model; original "Default" {-0.5,0,-0.5,0.5,2.7,0.5} = a matchstick): "Default" + ALLFRAMESBBOX → {-8.0,-23.5,-23.5, 8.0,23.5,23.5}. 2 lines, 0 DLL bytes, 0 IceWind collateral. verifica_v29.py ALL PASS (19 checks).

---

## Session 2026-12-05 (S55) — v28: the fire's hitbox + why the sword was never the weapon

### USER FEEDBACK
"Al parecer sigue igual... hagamos algo distinto: podemos colocar que la espada pueda golpear tambien? sabes que esta el fire que es el que sale cuando golpea el suelo pero se le puede colocar a la espada una hitbox?" — v27 (47-unit column) changed nothing. The user proposed the right experiment: make the SWORD itself hit.

### WHAT THE RE FOUND (read-only, the big correction)
1. **The falling sword is 100% cosmetic.** FreeFall::Main (0x15b1c0) disassembled end to end: CNpcBase::Update
   (physics/FSM/timers) + the FIRE_Flag/HIT_Flag marker-bone polls + one Fire() call at the FIRE_Flag
   frame. ZERO enemy-overlap, zero damage delivery while falling. A sword hitbox mid-air = new DLL
   code = the forbidden stub zone (v14-v22). Answer to the user: NO, not without code.
2. **Fire (0x15c1e0) doesn't damage either.** It assembles EIceWind{owner, target=the STORED dragon
   [0x368], range=50.0 (float @0x354c2580), DamageInfo 0x72} and CreateEntity(0x56a01) — the CIceWind,
   the "fire" — at the "R Hand" bone, oriented toward the target (or straight down if the 20-degree
   CanAttackEnemy cone check fails).
3. **The CIceWind is the only damager.** Its SetDefaultProperties (0x158bd0): SetSkaModel(0x56b0a) =>
   IceWind.smc; the COLISION "Stand" box (1x2x1) is "the damaging projectile body".
4. **Why v25/v26/v27 changed nothing:** the sword's box only feeds ShouldHit's sector-sample distance
   (eye+dir*L). It was never a damage volume. Not the wrong SIZE — the wrong MODEL.
5. **ShouldHit fully decoded (corrects S53):** no parameters — it tests ONLY the stored target;
   birth-sector == sample-sector => SUCCESS (the NORMAL case in open arenas — the sector-crossing
   branch of S53 is the fallback path B, not the main gate); s14==1 skips the range window (rule #63
   confirmed); blocked while Attack_02/03/04 are playing.
6. **Bone flags = the animation boolean trick:** IsBoneFlagOn (0x166e10) = "marker bone's relative
   Y > 0"; GetBoneID (0x15f7c0) on a missing bone = FatalError. Hence this family's entities can
   only wear models with FIRE_Flag/HIT_Flag/R Hand bones (angelknight.bs, icewind.bs have them;
   the sword's .bs has only Blade_Start/End).
7. FreeFall and CIceWind share the class code (vtable 0x354e5034); state [0x7c4]: 1=sword,
   2/3/4=fire visual states (stage-effect events 0x1f40/0xbb8/ESpawnEffect via the owner slot).

### THE EDIT (v28 — still 0 DLL bytes)
IceWind.smc + redIceWind.smc (both fire variants), TWO lines each:

    ALLFRAMESBBOX -0.5,0,-0.5,0.5,2,0.5;  ->  -8.0,-23.5,-23.5,8.0,23.5,23.5;
    "Stand"      {-0.5,0,-0.5,0.5,2,0.5;} ->  {-8.0,-23.5,-23.5,8.0,23.5,23.5;}

X 16 wide, Y 47 tall (the column up from the ground fire), Z 47 long (reach toward the target —
the fire spawns oriented at it). MD5: 7996c3049dacd9b55372009b02e672f8 / 1f04f2e53dc8002a3272701f74bf0981.
Tool gained the `set-fire` preset. DLL untouched (v24, c486cc10...).

### VERIFICATION (regla #6)
scripts/verifica_v28.py — ALL PASS (same 20-check battery pattern: exact values in both lines,
only those 2 lines differ from git HEAD, ASCII+LF, DLL MD5 unchanged, memory clean, tool round-trip).

### RULES BORN
#68 the falling sword is COSMETIC — all rain damage flows through the CIceWind fire entity; never
    tune the sword's box for damage.
#69 bone flags = marker bones with relative Y>0; GetBoneID on a missing bone = FatalError, so this
    entity family's models must carry FIRE_Flag/HIT_Flag/R Hand bones.
#70 trace the damage volume before tuning boxes: follow Fire/CreateEntity + the spawned entity's
    SetDefaultProperties SetSkaModel — edit the DAMAGER's model, not the launcher's.

### NEXT IF THE TEST STILL MISSES
- If ALL fire damage stops: the sector sample broke with L=47 → step the box down (-16, then -12).
- If only the highest dragons still miss: next levers = the range-50.0 float @0x354c2580
  (DWORD-safe, no relocs — the rain-const technique) or the FIRE_Flag marker timing in the
  angel's Attack_02 animation.

## Session 2026-12-05 (S54) — v27: the column to the user's number (47)

### USER FEEDBACK
"aun no puede golpearlo, 20 no es suficiente, colocale 47" — v26 (20 units up) still
missed the flying dragons. The user set the target: 47.

### WHAT WAS DONE
No new RE — the mechanism was fully mapped in S52/S53 and proven in-game (the box IS
read, hits DO register, only the reach fell short). v27 = the same two text lines,
column raised from 20 to 47: {-1.5,-0.75,-47.0, 1.5,0.75,3.25} in COLISION and
ALLFRAMESBBOX of both variants; X/Y kept at the v26 values (3.0 / 1.5); maxZ 3.25
untouched (ground impact unchanged). Z length 23.25 -> 50.25. The tool's DEFAULT_MIN
was updated to -47.0 so `set-default` writes the current box.

### VERIFICATION (regla #6)
scripts/verifica_v27.py — ALL PASS (same battery as v26: exact values in BOTH lines,
only those 2 lines differ from git HEAD, ASCII+LF, DLL MD5 c486cc10 unchanged,
memory clean, tool round-trip).

### RULES BORN
#67 the escalation ladder of the column (8 -> 20 -> 47) doubles as the step-down map:
    if the sector-sample coupling (rule #65) breaks at L=50.25 (ALL sword hits stop),
    come DOWN through -38 / -32 / -26 — each step is two text lines per file, never
    the DLL.

### NEXT IF THE TEST STILL MISSES
- If ALL sword hits stop: the sample left the arena sector — step down -38/-32/-26.
- If only the highest dragons still miss: the box is no longer the blocker; the
  remaining levers are the rain spawn height (float const @0x354cf180, DWORD-safe)
  or the CIceWind projectile's own box (IceWind.smc "Stand").

## Session 2026-12-05 (S53) — v26: taller sword column + WHY v25 fell short

### USER FEEDBACK
"noto la mejora parece... las espadas aun no alcanzan a los dragones. puedes aumentar su
hitbox de fire" — v25 (8 units up) helped a bit but the flying dragons are still out of
reach. One change at a time, so v26 = the same text-file lever, pushed much further.

### WHAT THE RE FOUND (read-only, corrects S49)
1. The ShouldHit "hitdex" read at NpcData+level*0x84+0x48 is series **s14**, not s18
   (S49 mislabeled it). s14 is 1 for slots 0/9/103/156 at every level, and s14==1 makes
   the whole range window SKIP (edi stays 1 -> SUCCESS). So the sword has NO distance
   restriction — the range check was never the blocker.
2. The sector trio in ShouldHit (0x15c520): [sword+0x3790] is the sword's OWN sector,
   stored by the small fn at 0x165180 (GetEyeVectorInAbsSpace -> GetSectorFromPoint
   IAT 0x354beb1c). The hit requires: sector(eye+dir*L) == sector(sword eye now) AND
   [0x3790] != that sector AND [0x3790] == sector(enemy eye). Translation: the sword
   must have LEFT the sector it remembered (the sky sector where it spawned, where the
   dragon is) and entered a new one (the arena floor). This is WHY the user always saw
   "the hitbox only exists when the sword impacts the ground" — it is a sector
   condition, not a box condition.
3. COUPLING (the risk of v26): L = GetCollisionZLength = maxZ - minZ is ALSO the
   horizontal sector-sample distance. A taller box pushes the sample point farther; if
   it leaves the sword's current sector, ShouldHit fails for EVERYTHING (all sword
   hits stop). That is the failure mode to watch in the in-game test; the fix is to
   step the box down, not to touch the DLL.
4. FreeFall New thunk 0x157fe0 (alloc 0x39b0, ctor 0x1777a0, vtable stamp 0x354e450c)
   and SetStateData 0x16ef90 (fills [0x38d0]=s22 flying, [0x804]=s23, [0x808]=s24,
   HP via vtable calls; does NOT fill [0x57c..0x584]) — both mapped for the record.

### THE EDIT (v26 — still 0 DLL bytes)
Both variants (`angelknight_sword_fire.smc` and `_b.smc`), TWO lines each:

    ALLFRAMESBBOX  -0.5,0,-0.5,0.5,2,0.5;          ->  -1.5,-0.75,-20.0,1.5,0.75,3.25;
    "Collision"    {-0.5,-0.15,0.0500001,...;}    ->  {-1.5,-0.75,-20.0,1.5,0.75,3.25;}

Z length 3.2 -> 23.25: 20 units ABOVE the hilt + the original 3.25 below (ground impact
unchanged). X 1.0 -> 3.0, Y 0.3 -> 1.5 for the 4.0-unit dispersion. ALLFRAMESBBOX widened
to the same values so the model bounding volume never culls the gameplay box
(broad-phase safety). MD5: 60366971e4573c0914247603864ebb21 / b6d1d3e34c051fc5968b932d65796033.
DLL untouched (v24, c486cc10...).

### VERIFICATION (regla #6)
scripts/verifica_v26.py — ALL PASS: 6 floats, min<max, exact values in BOTH lines, the
files differ from git HEAD ONLY in those 2 lines, ASCII+LF+no BOM, DLL MD5 unchanged,
memory clean, tool round-trip.

### RULES BORN
#63 the ShouldHit range selector is s14 (row+0x48), NOT s18; s14==1 skips the range
    window entirely (the sword has no distance restriction).
#64 a falling effect only hits after it CROSSES sectors (the [0x3790] logic):
    "the hitbox appears at impact" is a sector condition, not a box size.
#65 GetCollisionZLength couples the box Z extent to the sector-sample distance: if a
    taller box stops ALL hits, the sample point left the sector — step the box down.
#66 widen ALLFRAMESBBOX together with COLISION so the bounding volume never culls
    the gameplay box.

### NEXT IF THE TEST STILL MISSES
- Raise the rain spawn height (Y+7.5 float const @0x354cf180) — DWORD-safe, no relocs.
- Enlarge the CIceWind projectile's own box (IceWind.smc "Stand").
- Watch the failure mode: ALL sword hits stopping = sector sample broke -> step down.

## Session 2026-12-05 (S52) — the hitbox is IN THE MODEL (v25, text-only edit)

### USER ASK
"Ibamos por la parte de las hitbox... los modelos tenian las hitbox como tal" — continue
the hitbox work from the last chat, where the conclusion was that the models carry the
hitboxes.

### WHAT WAS VERIFIED (read-only, capstone on entitiesmp.dll v24)
The rain fn 0x158670 copies the CTString at [angel+0x39ac] ("Angelknight_Sword_Fire.SMC"
or the _B variant) into [FreeFall+0x378] at 0x1588f2 (CTString assign, IAT 0x354be590).
FreeFall ShouldHit (0x15c520) calls **CNpcBase::GetCollisionZLength (0x166680)** — this
CORRECTS S49, which said GetCurrentColisionBox directly. 0x166680 calls IAT 0x354beb9c
(CModelInstance::GetCurrentColisionBox), reads the 6 floats {min[3], max[3], CTString,
0x1c} and returns maxZ - minZ. ShouldHit then builds the reach sample point
eye + dir*L, dir = (sin(pitch+90), 0, -cos(pitch+90)) (sin IAT 0x354be74c, cos
0x354be750), asks the sector of that point (IAT 0x354beb1c), compares it with the
enemy's sector, and only then applies the s18 bracket (0/1/2 at NpcData+level*0x84+0x48)
and the range triple [0x57c..0x584] vs [0x5a8]. So the reach of the falling sword is
literally the Z length of a line of text inside the .smc.

### MODEL SPACE / AXIS (the part that decides which number to edit)
Model space is Y-up: 147 of 178 NPC ALLFRAMESBBOX have Y as the dominant axis; the dragon
COLISION "Stand" is Y 0..2.5 (height) and Z -2.75..2.75 (length). The sword COLISION is
{-0.5,-0.15,0.05, 0.5,0.15,3.25}: long along +Z, thin in X/Y. The rain spawns the sword
with pitch 90 and it falls tip-first, so +Z points DOWN in the world; therefore **minZ is
the upward reach** and maxZ is the downward blade. ALLFRAMESBBOX (Y 0..2, Z +-0.5) does
not match the COLISION long axis — it is the mesh/anim bbox, not the gameplay box; do
not use it to infer the blade.

### THE EDIT (v25 — 0 DLL bytes)
Both variants (`angelknight_sword_fire.smc` and `angelknight_sword_fire_b.smc`) get the
same COLISION line:

    {-0.5,-0.15,0.0500001,0.5,0.15,3.25;}   ->   {-1.0,-0.5,-8.0,1.0,0.5,3.25;}

Z length 3.2 -> 11.25: 8.0 units ABOVE the hilt + the original 3.25 below (ground impact
unchanged). X 0.5 -> 1.0 and Y 0.15 -> 0.5 give horizontal forgiveness for the 4.0-unit
dispersion. MD5: 51d955c73bf3c122f3fab558d64b202a (normal), 725b95bfe5061959177478ea3fe33ccf
(_B). The DLL is untouched (v24, c486cc10f7a403cc7cb1515fece09308).

### VERIFICATION (regla #6)
scripts/verifica_v25.py — ALL PASS: 6 floats, min < max per axis, exact v25 values, the
file is byte-identical to git HEAD once the collision tuple is masked (ONLY that line
changed), ASCII + LF + no BOM, DLL MD5 unchanged, memory pack free of conflict markers,
and the editor tool round-trips the file.

### RULES BORN
#59 hitbox size is a MODEL ASSET — edit the SMC COLISION line, never the DLL.
#60 GetCollisionZLength = maxZ - minZ of the model box, so the Z extent is the reach
    knob; the entry name ("Collision"/"Stand"/"Default") is only a label.
#61 model space is Y-up; the sword's +Z is DOWN at pitch 90, so minZ is the upward
    reach. Keep maxZ to preserve the ground-impact behaviour.
#62 widen X/Y for horizontal forgiveness, but keep the long axis as the main lever.

### GOTCHAS / NEXT
- Two SMC variants exist; edit BOTH or the black/red angel keeps the old box.
- The SMC is a CLIENT asset: install it in the client's ModelsSV tree (the DLL is not
  enough). If the server also loads ModelsSV, copy it there too.
- The sign of +Z was inferred from the falling visual (tip-first). If the in-game test
  shows no reach gain, flip the edit to maxZ 8.0 / minZ 0.05 (one line) and retest.
- If the hitbox still does not activate high, the next candidate is ALLFRAMESBBOX
  (the broad-phase bbox), not the DLL.

## Session 2026-12-04 (S51) — the sword COUNT question (read-only RE #3)

### USER ASK
"15 espadas y +1 cada 3 niveles?" — one change at a time, fear of another crash chain.

### THE COUNT MECHANISM (fully decoded, zero DLL bytes touched)
The "7" is an IMMEDIATE: `cmp eax,7` at 0x35158ad5, bytes `83 f8 07` inside the
event handler 0x35158670 (event 0x45f000c of the angel class). There is NO .rdata
count constant (the float 7.0 @ 0x354c38a8 has 73 unrelated refs — measurement noise).
All 7 swords spawn in ONE call (loop 0x158775..0x158ad8); the skill fn does NOT read
the angel's level anywhere (the only [esi+0x39ac] read = the CTString of the target).

### THE VOLLEY RE-ARM CHAIN (why the rain "keeps falling" while the angel lives)
0x158670 tail: SetTimerAfter([0x354be278]) → timer fires → event 0x45f000b →
handler 0x35157950 does Return(event 0x45f000a) → event 0x45f000c (the rain) fires →
its handler ends with Jump(0x45f000b, 0x45f000c, 0) via [0x354be050 =
CRationalEntity::Jump] = SELF-CHAINING FSM by timer (not re-entrancy: one volley at
a time, each scheduled by the previous one's timer).

### THE ANGEL'S EVENT TABLE (new, complete)
22 entries {handler, global, event-id, param} at 0x356339c8..0x35633b28; owner =
class record 'NpcAngelKnight1' ID 1120 @ 0x356338a8 (the Exp clone runs the SAME
retail code — a count change hits BOTH classes; no [slot]-gate exists in this path).

### ROUTES RANKED
A) imm 7→15: ONE byte (83 f8 07 → 83 f8 0f), no stub, no reloc, ASLR-immune,
   same-shape instruction. Fails "level scaling" (count fixed) and hits retail
   AngelKnight1 too (shared code — acceptable? the Exp is the boss summon).
B) 15 + level/3: requires reading the level + arithmetic = hand-built stub =
   THE FORBIDDEN PATH (exactly the v18-v22 family).
C) No data-driven hybrid exists: NO creatures.dat series feeds the count.

### RULES BORN
#56 a "how many X does Y spawn" question is an imm-count question: find the
    `cmp reg,N` of the spawn loop and check whether ANY .rdata const or series
    feeds it BEFORE proposing data edits — here neither does.
#57 the FSM's Jump/Return/SetTimerAfter IAT trio (0x354be050/0x354be288/
    0x354be278) is the re-arm idiom: skills that "repeat forever" chain themselves
    by timer; changing CADENCE = SetTimerAfter argument, changing AMOUNT = the imm.
#58 shared retail event tables (no slot-gate in the path) mean class-wide changes:
    retail + clone change TOGETHER — state it to the user before they pick.

## Session 2026-12-04 (S50) — skill state per-instance (read-only RE #2)

### USER QUESTIONS
1. "La skill del angel es individual por angel o todos comparten el mismo buff?" (they plan
   per-angel tuning). 2. Context recap: dragons/sky-blazers fly too high for the swords to
   hit (the 13-version crash history).

### VERDICT (disasm-proven, read-only)
PER-INSTANCE EVERYTHING: (a) v11 poison wrapper 0x9a9700 touches only [esi+0x3bbc..0x3bcc]
inside the angel's own alloc, gated by its OWN stats slot [esi+0x38ac]==156; (b) sword-rain
0x158670 uses [esi+0x7d0]/[esi+0x7c4] and spawns 7 FreeFall entities (loop 0x158775..0x158ad8,
cmp eax,7), each with own owner/target/pos/spawn-point fields; (c) AcidPoison 0x168220 keeps
per-VICTIM latch [victim+0x396c] and cloud ptr [victim+0x3968] — the cloud is one entity per
victim (ESpawnPoison ctor 0x162a0, vtable 0x354c4140). NO per-class/global mutable state in any
skill path; the only absolute addresses are .rdata consts + IAT + security cookie.

### GRANULARITY TABLE (what tuning level each lever has)
- creatures.dat series: per-SLOT (all AngelKnightExp share stats; two angels same slot = same
  damage curve). NO per-individual stat exists in data.
- entity fields ([0x3bbc] etc.): per-ANGEL-INSTANCE (written at runtime by the wrapper).
- spawned sword/cloud entities: per-SUMMON (each sword/cloud independent, own timers).
=> "shared buff" would only be possible by writing a GLOBAL — none exists today (and creating
one = the forbidden DLL-code path that crashed v18-v22).

### THE DRAGON REACH QUESTION (data, not code)
s22 flying: dragon family 9/39/40/41, BlackDragons 42-45, Blazer3 22, IceWinds 8/36/37,
firebirds 80/81/82/88/89, twinheads 92/93, gargoyle 113 all =1; angel 103/156 =0. s18 hitdex
nv1: angelExp 2880 / dragon 3000 / blazer 1200 / IceWind 1500. The swords' problem vs flyers
is GEOMETRY (fall trajectory Y+7.5, model-frame-sized collision box, dragon above the arc) +
the v13 melee cone (widened to cos 0 = 90 deg) still bound by 3D range [this+0x580] — not a
stat deficit. Lessons #54/#55: #54 a "is X shared?" question is answered by WHERE the state
lives (fields vs globals) — enumerate both before answering; #55 creatures.dat granularity =
per-SLOT; per-angel individuality only exists as runtime entity fields.

## Session 2026-12-04 (S49) — The sword-rain hitbox map (read-only RE: "su dex y todo")

### GOAL
User: "averigua su dex y todo si queremos modificarla ESTA VEZ sin que el juego
explode, ni lleguemos a un callejon sin salida". Read-only investigation of how the
angel's sword-rain hitboxes work, BEFORE touching anything.

### THE CHAIN (fully decoded, 33/33 static checks in verifica_hitbox_espadas.py)
skill 0x158670 (7x FreeFall 0x45f01, shape consts 4.0/1.5/7.5/90/360/0.75, damage
field 1) -> FreeFall 0x45f (vtable 0x4e5034: Main 0x15b1c0 = base 0x176780 state
machines + FIRE_Flag/'R Hand' bones + 50.0 range; ShouldHit vt[104] 0x15c520 reads
GetCurrentColisionBox = the animated model's box + series s18 per level + range
triple; Fire vt+0x278 0x15c1e0 = FillDamageInfoParam(1) + DamageInfo type 0x72 +
CreateEntity 0x56a01) -> CIceWind 0x56a (IceWind.ecl, alloc 0x39c8, SAME vtable
family; FIRE 0x15bc30/0x15b100 sends event 8000 timer*0.3 to the owner slot).
Damage math: stat u16 * 0.01 [0x354c0ed8] then *0.65 [0x354e5f38] inside
FillDamageInfoParam 0x168980. Victim side vt[68] 0x15c840 dispatches by
DamageInfo+0x50 {0x72 sword-stagger 0x175690, 0x70 AcidPoison 0x168220, 0x7f,
0x81, 0x83} with golem exemptions.

### THE ANSWER to "where is the hitbox"
NOT in the DLL as data: ShouldHit reads GetCurrentColisionBox (0x166680 ->
CModelInstance::GetCurrentColisionBox IAT) — the collision box of the CURRENT
ANIMATION FRAME of the model (IceWind .mdl / AngelKnight_Sword_Free_Fire.SMC).
Plus per-level hitdex u16 = series s18 (nivel*0x84+0x48 of creatures.dat) and the
entity range triple [ent+0x57c..0x584] vs [ent+0x5a8].

### SAFE LEVERS (ranked, no hand-assembly anywhere)
1. DAMAGE: creatures.dat series (s14 mult already boss-tuned 3.0, s18 2880->5760)
   — the fully-proven path (12 sessions of stat edits never crashed).
2. RAIN SHAPE: .rdata float consts (7-count 0x354cab68, dispersion 0x354c5f10,
   lateral 0x354c8600, height 0x354cf180) — floats need NO relocations: a const
   edit is DWORD-safe (re-verify with the XCU-load emulation anyway).
3. HITBOX SIZE: edit the .mdl/.SMC collision-box ASSET — zero DLL bytes touched.
4. FORBIDDEN: redirecting call sites / stub code (the v14 sword stub = the exact
   v18-v22 crash chain the user just escaped).

### WHAT WORKED
1. Followed the DATA, not the names: vtable-slot archaeology (find fn ref -> find
   vtable start -> find the CTClass record via the ctor's vtable stamp) identified
   FreeFall 0x45f and CIceWind 0x56a in minutes.
2. The '(class_id<<8)|kind' id rule decoded every CreateEntity on sight.
3. Read-only battery (verifica_hitbox_espadas.py) pins every offset/const so a
   future edit session can diff against a verified baseline.

### GOTCHAS
1. FreeFall and CIceWind SHARE vtable 0x4e5034 — same code family, different
   alloc size (0x39b0 vs 0x39c8) and .ecl; don't assume one vtable = one class.
2. The angle const 0x354c5f20 is +90 (pitch), NOT -90 — sign matters for the spawn
   orientation; verify float vs double reads (fld reads 4 bytes, fcomp 8).
3. CEntityProperty thunks (0x48ee40+) are PER-CLASS field-offset maps: class 0x46b
   (CBasicEffect) fields 0x46b00-0x46b15 -> offsets 0x364-0x3c0 — the pattern to
   dump ANY entity class layout in seconds.
## Session 2026-12-04 (S48) — THE FUSION v23: swords from v13 + poison from v17, user-directed merge

### GOAL
User rolled back to v13 and gave the definitive diagnosis with BOTH zips uploaded:
"v17 tiene el bug de veneno resuelto pero las espadas bug; la v13 tiene las espadas
buenas pero el veneno bug... haz una sola version que tenga las espadas buenas y el
veneno bueno". Mission: v13 (swords retail-clean) + v17's poison-node fix = v23.

### THE METHOD (diff-driven merge — no re-derivation)
1. Byte-diff v13 vs v17 = exactly 10 regions, 317 bytes. Five regions = the poison fix
   (XCU thunk re-id 0x4c001->0x45f01 + node relocation BSS 0x3565d4xx -> .exp2
   0x359a9b00/18/30, third-node thunk for the cloud {3,0x4ab04}, array-dtor 2->3 nodes,
   record +0x18/+0x1c count 3, reloc edits: 2 stale entries removed, 1 new, slot[181]
   dummy type-11). Five regions = the v14 sword stub (call site 0xfa6e8 -> 0x9a9900,
   314B stub, relocs slots 177/180) = the crash chain v18-v22 the user is escaping.
2. Fusion = copy v17's 5 poison regions onto v13, leave the sword regions at v13 values.
   Auto-checked both directions: fusion differs from v17 ONLY in stub regions, differs
   from v13 ONLY in poison regions. 49 bytes changed, MD5 31afe1ecb394ec2183a225e6965332b1.

### VERIFICATION (regla #6 — all green)
- Structural battery (verifica_v23.py): 24/24 PASS — PE/sections, 7053 exports, Exp
  export present, diff containment both ways, stub area 314B zeros, call 0xfa6e8 ->
  retail 0xfa2e0 (NOT the stub), reloc slots 177/180 = 0 (v14 gone), S27 relocs
  (0x9a9426/0x9a948e) intact, record decode (array 0x359a9b00, count 3, class-id 1216),
  thunk disasm exact, v11 wrapper + v13 melee stub byte-identical.
- unicorn emulation at REBASED base 0x606b0000 (emu_v23_xcu.py): full image mapped,
  295,387 HIGHLOW relocs applied, IAT slot for the CEntityComponent ctor stubbed, the
  3 XCU thunks executed in real order; the NEIGHBOR ctor (the v15 killer) simulated
  writing 0x18 bytes over 0x3565d450-rebased; nodes land in .exp2 with {type,id,file}
  all correct and the engine-style ComponentForTypeAndID walk FINDS (3,0x45f01),
  (5,0x4600a), (3,0x4ab04) and correctly NULLs the old 0x4c001.

### WHAT WORKED (keep doing this)
1. **User-directed merge with both zips in hand = the cleanest possible input**: the
   two binary states themselves are the spec; diff them, attribute each region to a
   feature, take the union by feature. No RE re-derivation needed — the golden rule
   're-analyze only what changed' applies to merges too.
2. **Two-directional diff containment** is the strongest static guarantee for a merge:
   fusion-vs-A must differ only in B's regions and vice versa. It catches missed
   regions AND accidental over-copies at once.
3. The XCU-load emulation (3 thunks + killer neighbor + engine walk) is now a reusable
   one-file battery for ANY future component-record change.

### GOTCHAS (banked while building the emulation)
1. unicorn 32-bit: `mem_map(BASE, 16MB)` then writing a RELOCATED image requires the
   image built at RVA offsets (sections placed at their VAs), NOT raw-concatenated;
   relocs must be applied at RVA offsets too (raw-file offsets gave 0 applied).
2. DataDirectory offset = optional_header+0x60+index*8 (I read +0x90+... and got 0 relocs).
3. CEntityComponent ctor is thiscall with 4 args (type,id,0,file): file = arg4 = [esp+0x10]
   — the literal 0 pushed third is arg3. `ret 16` = C2 10 00 (C2 04 00 = ret 4!).
4. Emulating retail thunks: skip the SEH prologue by starting after it (0x49a662) and
   give EBP a mapped address; the epilogue's CRT atexit call (0x3fea8e) needs full CRT —
   stop the emulation before it (it only registers the unload dtor, checked statically).
5. My own python one-liner `a if x == [] and ...` chained-comparison bug produced a
   silent '0 bytes changed' PASS — always re-print the computed diff count from the
   real arrays in a second pass.
6. Emulator stub-code assembled in THREE overlapping code-block edits — the one that
   ACTUALLY ran was the LAST assignment; when hand-building stubs in python, build ONE
   clean block (isolated-test it first) — the inline-isolated-stub test (synthetic
   stack + fake node) caught the arg4/ret16 bugs in 2 minutes.

### DELIVERED (v23 zip = ONLY modified files + memory, regla #2)
- entitiesmp.dll v23 (MD5 31afe1ecb394ec2183a225e6965332b1) — the ONLY binary changed;
  creatures.dat v12 (e8540aa8) rides along unchanged for convenience.
- LEEME v23 + MANIFIESTO-MD5-v23 + memory pack (LEARNING/WORKLOG/CACHE + dictionaries)
  + scripts (fix_v23_fusion.py, verifica_v23.py, emu_v23_xcu.py).

## Session 2026-12-04 (S34) — v13: the sword's hitbox reaches AIR enemies

### GOAL
User: "mejorar la hitbox del ataque del angel xq la hitbox solo esta cuando la espada impacta al
suelo... no puede golpear a los del aire... aunque pueda atacar no le hace dano a menos que esten
lo suficientemente en tierra."

### ROOT CAUSE (disasm of the melee hit chain)
CNpcBase::FireOrHit_01 (0x172ee0) and FireOrHit_13 (0x1730b0):
  CollisionDist(this,enemy) <= [this+0x580]   <- 3D incl. height (was fine: 18)
  && CanAttackEnemy(this,enemy,Cos(30)) (0x170300) -> IsInPlaneFrustum (0x16f800)
     = a 30-degree CONE around the angel's heading. Flying enemies overhead sit at 60-90 from
     the facing axis -> OUTSIDE the cone -> hit never lands. Also: the "cosf" argument is
     PRE-COMPUTED by the caller (fld 30.0 -> Engine!Cos via IAT 0x354be74c), 5.0 for _13.
     CollisionDist (0x16a2f0): 3D dist minus half of both bounding boxes (factor 0.5),
     includes Y. IsInPlaneFrustum works in the NPC's local frame (rot by [this+0x184] matrix).

### FIX (v13, DLL only; creatures v12 unchanged)
Slot-gated stub CanAttackEnemyWide at .exp2 0x9a9800 (67B, previously zeros):
  [this+0x38ac]!=156 -> tail-jmp retail 0x170300 (ret 8 compatible stack)
  ==156 -> IsInPlaneFrustum(enemy, 0.0) (cos 0 = accepts up to 90 deg of the frontal axis)
           && IsVisibleCheckAll -> eax
Two call sites redirected (call rel32 -> 0x9a9800): FireOrHit_01 0x172f7b, _13 0x173114.

### VERIFICATION (all PASS)
- unicorn emulation at rebased 0x606b0000, 4 scenarios (air-hit=1, frustum-fail=0,
  other-creature takes retail path (marker 0x5A), visible-fail=0); stack balanced; ASLR-immune.
- Diff vs v12: 59 bytes (67B stub area + 2x5B calls), nothing else; .reloc identical;
  7053 exports; headers identical; v11 wrapper + vtable[73] + class record intact.
- TWO hand-assembly bugs caught before shipping: jne/je rel32 disp written at +0 instead of
  +2 (six-byte 0f85/0f84 forms), and 'mov ecx,esi' encoded as 8b cd (=mov ecx,ebp) instead of
  8b ce. Both caught by RE-DISASSEMBLING the stub with capstone and by the esp hand-simulation.

### WHAT WORKED / RULES
1. The melee hit chain map: FireOrHit_01..13 (event ids 0x44d004f..0x44d005b) ->
   CollisionDist(3D) <= [0x580] + CanAttackEnemy(cos 30/5) -> damage. Attack cone is
   HARD-CODED per FireOrHit step (30.0/5.0 consts at [0x354c1a4c]/[0x354c0ea4]); no
   creatures.dat field feeds it -> DLL stub is the only way to widen it.
2. Rule #28: after writing any hand-assembled stub, ALWAYS re-disassemble it (capstone) AND
   hand-simulate esp before applying — this session's two bugs were both visible in the
   re-disassembly (garbage at 0x9a980d / 'mov ecx,ebp').
3. Rule #29: slot-gate at [this+0x38ac] (the stats slot S22 found) generalizes: it is THE
   identity test for 'is this entity our angel Exp' in any CNpcBase shared-code hook.


## Session 2026-12-03 (S33) — v12: the Speed fix (panel stat s6 -> retail 3.5)

### GOAL
User sent an in-game stats-panel screenshot: "no cambiaste nada aqui la speed sigue enorme
cuando deberia ser de 3.5".

### ROOT CAUSE (tracked from the S32 panel values + git history)
The panel "Speed" = series s6 of block 156 (row+0x28, entity stat [0x56c]). The v9 +100% pass
(BOOST_X2 list) doubled it on top of the boss baseline: 6.3 -> 12.6 nv1, 47.5 nv99. v10/v11 never
touched it — that's why the user saw "no cambiaste nada". Retail angel (block 103) s6: 3.5 nv1,
+0.1/lvl, 13.2 nv99.

### FIX (v12, creatures.dat only — DLL v11 unchanged)
scripts/fix_v12_creatures.py: copy block 103's s6 curve (99 floats, byte-exact) into block 156,
in all 3 repo copies. Result: Speed 3.5 / 8.4 / 13.2 (nv1/50/99). MD5 e8540aa8fb5fd5bb1ed2a5b5874d82ec.

### VERIFICATION (all PASS)
- Loader-replica readout of the final file: s6 = 3.5/8.4/13.2.
- Byte diff vs v10: 379 changed bytes, ALL inside the s6 area of block 156
  (0x13d286..0x13d411); 0 diffs outside block 156; block 103 byte-identical.
- 379 != 396 because 17 bytes coincide between old/new floats (per-byte coincidences,
  verified: no LEVEL is byte-identical).

### WHAT WORKED / RULES
1. The panel maps: Speed = s6 [0x56c]; HP = s4; STR = s2; range = s5 (18.0 — from the same
   screenshot, ranges stay boosted as the user asked +100%). Keep the panel-series table handy:
   it is the fastest way to route "stat X is wrong" complaints to the exact series.
2. When a user says "no cambiaste nada", diff THEIR live file series first — do not assume the
   last session was the culprit; here the culprit was TWO sessions back (v9's x2 pass).


## Session 2026-12-03 (S32) — v11: the CORRECT poison (expansive skill), after the user's correction

### GOAL
User: "No... mira el veneno es su ataque expansivo. No has visto como el lo hace para duplicar su
poder? que es que el hace como una especie que sale una calavera (el efecto visual) y envenena a los
que estan en rango? el nunca ha envenenado con ataques basicos."

v10 was WRONG (poison on basic attacks). v11 = the real thing: the EXPANSIVE poison attack.

### WHAT I FOUND (deep RE of the king's poison machinery)
1. The king's poison is NOT a stat nor a damage type on basics: its THINK (musk2 vtable[73] =
   0x215070) implements a periodic bomb: container of enemies at entity+0x3bcc (ctor 0x15af0),
   accumulator +0x3bb8, next-tick +0x3bbc, sub-tick count +0x3bc0, damage +0x3bc4 (17.0), and
   the generic CNpcBase-family poison tick 0x214d60: refills the container (AABB enumerator via
   engine thunk [0x354be4b8] with the 0x15af0 container + enemy filter 0x33d9f0 comparing team byte
   +0x26c), builds DamageInfo with FillDamageInfoParam(field 1) + stamps DamageInfo+0x50 = 0x70
   (poison) at 0x214e05, applies distance falloff and FireOrHit per enemy => ESpawnPoison (ctor
   0x162a0) -> CNpcBase::AcidPoison 0x168220 (thiscall: this, DamageInfo 0x78 BY VALUE, victim
   ptr; proven by the ArchangelBase caller 0x15c9d4) = the skull-cloud entity (CAcidPoison,
   acid.ecl/AcidPoison.ecl) + the poison DOT.
2. The musketeer entity is BIGGER (alloc 0x3be0) than the angel's (0x39b0): the bomb fields
   +0x3bb8..+0x3bd8 don't fit the retail angel. BUT the whole tick machinery is generic CNpcBase
   code taking fields by OFFSET — enlarging the angel allocation makes every needed offset valid.
3. Engine time without absolute refs: vtable[76] call (the king's think idiom
   'mov edx,[vtable+0x130]; lea ecx,[esi+0x66c]; push ecx; mov ecx,esi; call edx' -> st0 float
   time; callee cleans the arg). ASLR-safe through the already-relocated vtable.

### WHAT I SHIPPED (v11, base = the user's LIVE v7 c0ae0311, MD5 1379fdfa85f8e36dbf715ecbd39ad3cd)
1. REVERTED the v10 hook: 0x158493 = retail 'mov eax,1'; .text byte-identical to live v7 again.
2. Angel alloc 0x39b0 -> 0x3c00 in our .exp2 New thunk ('push 0x39b0' at 0x9a9444 -> '0x3c00').
3. .exp2 Main-wrapper @0x9a9700 (168B), installed in the .exp2 vtable copy slot[73]
   (2 new HIGHLOW relocs: slot[73] dword + the fld [const6] operand — S27/S29 technique):
   call original Main 0x158520 -> slot gate ([esi+0x38ac]==156 else plain exit) -> container ctor
   once (+0x3bcc, check marker [+0x3bd8]==0x10) -> engine time (vtable[76]) -> if due
   (time > [+0x3bbc]): re-arm (next = time + 6.0f const at 0x9a97a4, count=3, damage=17.0f,
   accumulator=time) -> call the poison tick 0x214d60(entity). Two exits: the gate exit never
   pushed the time slot so it skips the 'add esp,4'.

### VERIFICATION (regla #6 — ALL PASS)
- verifica_v11.py: 10/10 structural (hook reverted, alloc, vtable slot, .text == v7 byte-exact,
  .exp2 diffs only in expected regions, both relocs present, const = 6.0f).
- emu_v11_wrapper.py: unicorn FULL emulation at rebased base 0x606b0000 with relocs applied
  in-memory and functional stubs (Main = ret, TICK = ret, CTRC = real reimplementation writing
  the 0x10 marker, vtable[76] = stub returning a float):
  A) slot156 due: Main called, container ctor executed, re-arm EXACT (next=106.0 for time=100,
     count=3, damage=17.0, acc=100.0), tick called, ESP balanced.
  B) slot156 next=999: waits, no tick, ESP balanced.
  C) slot103: ONLY Main, nothing else, ESP balanced.
  EMULATION ALL PASS.

### WHAT WORKED (keep doing this)
1. USER CORRECTIONS ARE GOLD: v10 shipped the wrong mechanic from a 1-line reading; the user's
   description ("calavera + envenena en rango, nunca en basicos") was the precise spec.
2. Reuse retail machinery by OFFSET when the class is bigger: enlarging the allocation makes
   foreign-family field offsets valid — no copy of the function, no new relocs for it.
3. Emulation BEFORE shipping: the unicorn 3-scenario harness caught FIVE bugs in my hand-assembly
   (jcc operand at p+2, TEST AH encoding = f6 c4 41, jmp5 vs jcc6 fixup kinds, branch polarity
   INVERTED twice — 'test ah,0x41; jne' is taken when time<next empirically —, and the two-exit
   epilogue for stack balance). None of those would have been visible in static review.
4. vtable[76] for time: no absolute refs, no new relocs.

### WHAT FAILED / GOTCHAS (never do this again)
1. Hand-assembly of x87 compares is a minefield: FCOM/FCOMP modrm (/2 = 96, /3 = 9E with esi),
   FNSTSW+TEST AH masks (0x41) and the JNE polarity have bitten twice — ALWAYS verify with
   emulation, not by reading the Intel tables.
2. TEST AH, imm8 must be 'F6 C4 ib' (the 84 E4 ib form decodes differently in capstone).
3. Multi-exit wrappers must account pushes per exit path (the gate exit must not free a slot it
   never pushed).
4. When the PE is loaded at a rebased base for emulation, apply OUR OWN new relocs manually to
   the memory copy or absolute operands read unmapped addresses.
5. str/bytes concat in bytes.fromhex(...) — again. Keep hex and pack() as separate operands.

### DELIVERED (v11 zip = ONLY modified files + memory)
- entitiesmp.dll v11 (MD5 1379fdfa85f8e36dbf715ecbd39ad3cd) — the ONLY binary that changed.
- creatures.dat v10 unchanged (MD5 ac90e1f41340f746ed3b1310d698964b), included for convenience.
- LEEME v11 + MANIFIESTO-MD5-v11 + memory pack (CACHE/LEARNING/WORKLOG/DICCIONARIOs) +
  scripts (fix_v11_dll_poison_skill.py, verifica_v11.py, emu_v11_wrapper.py).

## Session 2026-12-03 (S31) — v10: speed nerf + recovery-time buff + POISON as the angel's 3rd skill (the musketeer-king 8052 pattern, decoded)

### GOAL
User (after reverting the v8 DLL to v7 themselves): "nerf su velocidad.. es demasiada alta... la velocidad de movimiento debe ser nerf dejala como estaba antes. lo que si me interesa... buff su tiempo de recuperacion (recovery Time) ya que el del musqueter en si es de 1.0. Puedes colocarle una 3 habilidad al angel? el veneno que tiene el musketer (no el de diablo xq el de diablo pega mucho). solo debes buscar los datos del musketer king 8052."

### WHAT I FOUND (the RE that unlocked all three)
1. **REAL movement speed = series s20** (row+0x6c -> [NpcData+0xf0] -> entity+0x38b4, read by the 54 family
   SetDefaultProperties via a family helper like 0x165130; angel = 100.0 const). **v9 did NOT touch s20** — the
   "too fast" the user felt = the ACTION timers s8 (2.0->0.556) and s12 (3.0->0.833) that v9 divided by 2 ON TOP
   of the boss tune (net x0.28 vs retail = frantically active angel). Fix: restore both to the BOSS-V2 recipe
   (retail / 1.8): s8 = 1.111 const, s12 = 1.667 -> 0.556 curve (nv1->nv99).
2. **Recovery Time (UI label 474) = series s10** (row+0x38 -> [0x570]; the creature-book stat list
   Attack/Armor/Energy/Speed/AttackSpeed/VisionRange/SpeedDist/AttackSpeedD/RecoveryTime/CellPoint maps to the
   series). Angel retail 4.0->13.7; **musketeer king (slot 52, item 8052) = 1.0 nv1, +0.1/level, 5.9 nv50,
   10.8 nv99** — exactly the "1.0" the user quoted. Fix: copy the king's whole 99-value curve onto block 156.
3. **The musketeer-king poison is NOT a stat** — it's code: the king's think (musk2 vtable[73] = 0x215070)
   calls 0x214d60 every tick, which builds a DamageInfo and stamps **DamageInfo+0x50 = 0x70 (POISON damage
   type)** (0x214e05), then applies it in a radius with distance falloff. CPlayer::ReceiveDamage dispatches on
   that type value (range 0x70..0x82): 0x70 -> ESpawnPoison -> CNpcBase::AcidPoison = the poison DOT.
   The ANGEL family's attack (0x1581e0, reached via angel vtable[73] = 0x158520) stamps **type = 1** at
   0x158493 (`mov eax, 1` -> [ebp-0x68] = DamageInfo+0x50) with esi = the entity and [esi+0x38ac] = slot.
4. items.dat confirms: MusketeerKing = item 0x1f74 = **8052** (model ZombiD.SMC). creatures.dat field
   records: only type 0x01 exists in data (the poison 0x70 is hardcoded in the DLL, not data).

### WHAT I SHIPPED (v10, both artifacts on top of the USER'S LIVE state = v7 DLL + v9 creatures)
- **creatures.dat v10** (3 copies, MD5 ac90e1f41340f746ed3b1310d698964b): block 156 only — s8/s12 reverted
  to boss-v2 (/1.8 of retail), s10 = musketeer-king recovery curve (1.0/5.9/10.8). Block 103 byte-intact;
  every other series still holds v9 values; only 645 bytes changed vs v9 (all in block 156).
- **entitiesmp.dll v10** (MD5 aeeac4c1932e1847c02ad7de37ea906f, built on the live v7 c0ae0311):
  5-byte hook at 0x158493 (`mov eax,1` -> `e9 rel32`) -> .exp2 stub @0x9a9620:
  `cmp [esi+0x38ac],156 / jne / mov eax,0x70 / jmp / mov eax,1 / nop / jmp 0x158498`.
  Slot 156 (our King-Exp angel) -> every attack carries poison type 0x70 -> victim gets the poison DOT.
  Any other creature using that shared code (original angel 103 etc.) -> type stays 1, ZERO behavior change.
  rel32 both ways = position-independent = immune to ASLR/DYNAMICBASE; **no new .reloc entries needed**
  (.reloc byte-identical to v7 — the S27 lesson applied by construction).

### VERIFICATION (regla de oro #6 — all green)
- verifica_v10.py: hook/target/stub disasm, code-after-hook byte-identical to v7, .reloc byte-identical to
  v7, .text diff vs v7 = exactly the hook bytes, .exp2 diff = inside the 31-byte stub range, section count,
  loader-replica values (s8 1.111 const; s12 1.667/0.889/0.556; s10 1.0/5.9/10.8), block 103 intact,
  only-block-156-changed vs v9, 3 copies identical.
- ASLR rebased math at the S27 dump base 0x606b0000: forward jmp lands on rebased stub, back-jmp on rebased
  resume.
- unicorn emulation (installed for this): stub alone AND the full hook chain at a REBASED base —
  slot 156 -> eax=0x70, slots 103/52/0 -> eax=1. ALL PASS.

### WHAT WORKED (keep doing this)
1. Answering "which stat is X" by walking the CONSUMER disasm (SetDefaultProperties -> SetSpeedsToDesiredPosition;
   GetFieldInfo math; ReceiveDamage type dispatch) instead of guessing from names.
2. The 5-byte-inline-hook pattern for shared code: patch exactly one instruction that is already a 5-byte
   `mov eax, imm` -> rel32 trampoline; no relocs needed (relative jumps rebase for free).
3. Slot-gated patches: `cmp [esi+0x38ac], 0x9c` in the stub keeps the ORIGINAL angel (and every other family
   user) byte-compatible — the user gets to keep both creatures.
4. Building v10 on the USER'S LIVE DLL (origin/main v7) — not on our older v8 working copy. Fetch first, build
   on the live state (rule #1/#17 applied to DLLs too).

### WHAT FAILED / GOTCHAS (never do this again)
1. Python str/bytes concat in bytes.fromhex('...' + struct.pack(...)) — TypeError; write hex prefix and
   packed ints as separate `+=` operands.
2. My own verification assertion expected "5 differing bytes" for the hook, but `b8 01 00 00 00` ->
   `e9 88 11 85 00` shares a trailing 0x00: only 4 bytes differ. The patch was CORRECT; the assertion was
   wrong — make byte-diff assertions tolerate coincidental equal bytes (check the RANGE, not the exact count).
3. unicorn mem_write to esi+0x38ac failed with a 0x1000-sized map (offset 0x38ac > page size): when faking
   an entity at an arbitrary address, map enough memory to cover the largest field offset you touch.

### DELIVERED (v10 zip = ONLY modified files + memory)
- creatures.dat v10 (one copy in zip; install to BOTH client DataSetup dirs) — MD5 ac90e1f41340f746ed3b1310d698964b
- entitiesmp.dll v10 — MD5 aeeac4c1932e1847c02ad7de37ea906f
- LEEME v10 + MANIFIESTO-MD5-v10 + CACHE/LEARNING/WORKLOG/DICCIONARIO updates + scripts
  (fix_v10_creatures.py, fix_v10_dll_poison.py, verifica_v10.py, emu_v10_stub.py)

# LEARNING.md — Session Memory (what worked, what failed, what I now know)

> **Purpose**: my long-term memory across sessions. Every session must APPEND
> what it learned (successes AND mistakes) so I never repeat a failure and I
> keep building on what works. This file MUST always ship in the zip.

---

## Session 2026-12-03 (S30) — the v8 regression: multi-tree overwrite + the WRONG series model, both fixed by v9

**User report**: "queria que arreglaras los stats — al aumentar el ataque hizo que el resto de stats bajaran del king exp; necesito que aumenten 100% mas".

**1) THE REGRESSION ROOT-CAUSED (two stacked failures)**:
- (a) MULTI-TREE OVERWRITE: creatures.dat exists in THREE trees (root DataSetup, client-data, datos de rakion/datasetup). The root DataSetup copy carried the BOSS-TUNED block 156 (HP x2.1, stats x1.8 — the v2 tune the user PLAYED and liked); the other two copies were plain retail. The v8 script built its patched creatures.dat from the CLIENT-DATA copy => the shipped zip OVERWROTE the user's boss-tuned file with retail values. The "attack up, everything else down" report = exactly this. The v8 F2 x1.5 edit never even reached the user's game (it was applied on top of retail, shipped, and replaced the boss file).
- (b) THE SERIES MODEL WAS WRONG: the documented layout "21 series x u32 (396 B each)" was FALSE. The real loader (0x3a9482..0x3a9974) reads 25 series of MIXED width per level: 17 x 4B + 8 x 2B = 84 B/level (84*99 = 8316 — the old model summed right BY COINCIDENCE, which is why nobody caught it). The old "F-series" offsets were misaligned; only STR (old F2) and the old F14 happened to land on real series.

**2) THE REAL LAYOUT DECODED (disasm, not arithmetic)**: series table in CACHE §14e. Key identifications that the old model got WRONG: HP is a 2-BYTE u16 series (s4, row+0x1c) — the old model read a (250,260) "u16 pair" and thought nv51+ "16544" was a half-float cap zone; it was just the HP u16 continuing to 750..1230. The "F5-F12 half-stat pairs" of the old model were MISALIGNED SPANS of mixed-width data. The damage multiplier (s16, row+0x50, 1.5→4.93→10) is 4B. The flying flag = s22 (2B, row+0x78). Sky/ground attack = s24/s23.

**3) THE v9 FIX (+100% over the boss baseline)**: from the boss-tuned DataSetup base: s2 STR x2 (55→110 nv1), s4 HP x2 (525→1050 nv1 = 4.2x retail), s5/s6/s7/s9/s10/s11 x2 (ranges, base stat, big stats), s16 dmg-mult x2 (1.5→3.0), s17/s18 x2, s8/s12 ÷2 (timers — same direction as the boss tune, which ÷1.8'd them). s9/s12/s13 have LEVEL TRANSITIONS (not constants!) — expected-value checks must derive from the data, not from 'constant' assumptions. Applied to ALL THREE copies; all identical MD5 89d579a97c2867686ccdfbbdba64ac58; block 103 byte-intact; u16 saturation safe (max 39628 < 65535).

**4) LESSONS**:
1. **RULE #17 — multi-tree files**: when the same file exists in several trees, DIFF ALL COPIES FIRST; build patches from the tree carrying the INTENDED LIVE STATE (the one the user actually plays), and ship the file for every tree it lives in.
2. **RULE #18 — decode layouts from the loader DISASM**: arithmetic that sums right (21x396=8316) can still be structurally wrong (25 mixed-width series also = 8316). Mixed widths hide behind byte arithmetic. Only the reader loop disassembly is ground truth.
3. **RULE #19 — expected values must come from the data**: my first verifier marked 5 correct values as FALLO because I assumed series were constant (s9: 60→100 at nv40; s12 declines per level; s13: 180→200 at nv40). Derive expectations by round-tripping the transformation, not by hand-remembered constants.
4. **A tolerance of 0 breaks exact equality** (abs(x-x) < 0 is False) — use <= for integer comparisons.
5. **Saturation checks before u16 math**: max-after-multiply must be computed BEFORE writing (HP nv99 5166, s18 nv99 39628 — both < 65535, safe).
6. **The 'mystery' values in old dumps often mean MISALIGNMENT, not encoding**: "16544" looked like a half-float; it was an HP u16. When a value makes no sense in your model, suspect the MODEL, not the data.

## Session 2026-12-03 (S29) — v8: the 4 balance/AI features (lifesteal/fear/stats/anti-swarm) + the reloc-encoding lesson

User asks (in-game confirmed v7): (1) basic attacks steal life, (2) strength 55 -> +50% (it "improves with level as always"), (3) better AI: if a GROUP is too close -> sword-rain with priority, (4) fear 35% chance.

**1) The stat "55" found (series F2)**: creatures.dat layout is serie-major (21 series x 396 B/slot; the loader transposes to nivel-major 0x84 in memory). F1 = EXP curve; **F2 = the (STR, STR+2) u16 pair per level** (55/57 nv1, +2/nv, 251 nv50); F13 = watcher speed; F14 = the damage-per-level multiplier (1.5->5.0). Damage = stat * 0.65 (const @0x354e5f38 double in FillDamageInfoParam 0x168980). THE FIX: F2 x1.5 + F14 x1.5 on block 156 ONLY (both copies; 103 untouched = the original angel is safe).

**2) LIFESTEAL for an NPC (new engine capability, hand-built)**: the engine has NO NPC lifesteal (EFear/EFearEffect are player-side). Design: hook FireOrHit@CNpcBase (RVA 0x172ee0, the point where an NPC applies its hit) with e9->stub in .exp2; the stub FILTERS by [this+0x38ac]==156 (only our boss; every other NPC takes the passthrough = 5 saved bytes + jmp back, byte-identical). Exp path: call trampoline (retail body) -> GetHP(0x16ae70) -> heal=0.3*[0x56c] -> SetHP(0x16aeb0) (engine clamps). **Lifeteal verified in emulation: HP 500->530.0 exact with dmg 100.**

**3) FEAR 35% (reused engine event)**: same stub: LCG (seed .exp2) -> r%100<35 -> ctor EFearEffect(0x262830) on stack local + victim->SendEvent(ev&,1) via IAT 0x4be2a0 + dtor via IAT 0x4be05c — the EXACT pattern of CPlayer::UseFearType1 (0x26df10). Verified: SendEvent(victim, &ev-in-frame, 1) fires with the triggering seed; the non-triggering seed skips it.

**4) ANTI-SWARM (honest partial)**: NO entity-count API exists in 7053 exports (FindClosestInSector_FirstNpc takes an index but iterates internally). Implemented indirect: in our OWN init-stats thunk tail (0x9a9412 'pop esi; ret' -> jmp AI stub that ends 'pop esi; ret'): [0x580] melee range x0.6 + [0x584] detect range x1.4 => the boss opens distance vs groups and uses its distance attack (the "sword rain") as groups enter detection. A true count-based priority would need an Active_01 FSM dispatcher patch (bigger).

**5) LESSON #16 (the encoding trap)**: a stub in a RELOCATABLE DLL has TWO kinds of references, and they are encoded DIFFERENTLY: (a) intra-module calls/jmps: **rel32 with RVA targets** (base-independent, no reloc); (b) absolute memory derefs (fmul [const], call [IAT], mov [seed]): **imm32 = BASE+RVA (0x35xxxxxx) + a HIGHLOW reloc entry** — the loader adds the delta. I first wrote RVA-crude dwords + relocs: the loader-sim rebased them to RVA+delta = WRONG absolute (emulation caught it at fmul [0x2bb739a8]); and first wrote BASE+RVA with rel32 computed to absolute targets: also wrong. The RULE: same-delta module => rel32 to RVA; absolute dword => BASE+RVA + reloc. Also: relocation block 'page' field = the 4K-aligned RVA (v & ~0xFFF), NOT rva>>12; and page-0 hits = PE-header dword false positives (filter v < 0x1000).

**6) Stack-discipline bugs found by emulation (each caught before shipping)**: (a) callee-cleaned thiscall: never 'add esp' after 'call FireOrHit/SetHP' (ret 4 in the callee); (b) 'push esp' passes the WRONG pointer after prior pushes — hold &ev in [ebp-4] instead (frame-stable); (c) the passthrough must re-execute the SAVED prologue bytes and jmp +5 (the emulator fake at +5 must 'pop eax; pop eax; ret 4' to undo them — emulation-only note); (d) hook entry 'ret 4' is correct for a thiscall 1-arg.

**7) .reloc rewrite caution**: re-serializing the whole .reloc (sorted blocks, dedup) is semantically identical (verified: set-diff lost 0, gained exactly the 7 new) but byte-differs by ~585KB — acceptable for DataDirectory Size, but for MINIMAL patches prefer appending entries to the existing page block (S27 style) when the page block exists.

## Session 2026-12-03 (S28) — the SECOND crash: shared retail code asks for RETAIL component ids (custom ids are half-plumbed)

**User input**: MonitorRix INFORME_20261203_152542 + two Event-1000 entries
(Engine.dll offset **0x1421ea**, c0000005, 88.4 s = the summon; the dump
itself failed to analyze — cdb couldn't open the copied .dmp, but the WER
offsets + module list CSV were enough). NOTE: the v6 crash (0x145587,
dead vtable) DID NOT happen — v6 worked; this is one link FURTHER.

**1) The crash decoded end-to-end** (all names resolved from the
user-uploaded engine.dll export table): faulting RVA 0x1421d0 =
`?SetSkaModel@CEntity@@QAEXJ@Z`:
```
mov esi, ecx               ; this = entity
mov ecx, [esi+0x78]        ; entity's class record (set by CEntityClass::New)
push eax(arg id); push 5   ; type 5 = MODEL
call ?ComponentForTypeAndID@CEntityClass (0x146080)
  -> jmp ?ComponentForTypeAndID@CDLLEntityClass (0x145950)
     walk [desc+0x18 array, +0x1c count] matching (type,id)
  -> returns NULL
cmp [esi+0x7c], 0
mov ecx, [eax+0x14]        ; <<< CRASH: deref of NULL+0x14
```
The entity Exp runs the RETAIL Initialize (RVA 0x156430: SetPhysicsFlags /
SetCollisionFlags / SetAlive / InitAsSkaModel / **SetSkaModel(0x4600a)** /
Jump) — shared code through the record's 7-thunk trailer. It asks for the
model component id **0x4600a** (retail Knight1's id). Our donor-registered
node said 0x4c00a (v5's "class-encoded" custom id) and the record exposed
count=1 anyway → NULL → crash.

**2) The component system decoded** (completes S25's §15 map):
- XCU thunks build `CEntityComponent` nodes **in BSS, 0x18 bytes each**:
  `{+0 type, +4 id, +8 file, +0xc string-ctor, +0x10 0, +0x14 next}` —
  the ctor is engine export `??0CEntityComponent@@QAE@W4EntityComponentType@@KKPAD@Z`
  (0x7d30), called with ecx = BSS destination.
- The FILE record's +0x18 = **array of nodes**, +0x1c = **count**, +0x2c =
  next class in the inheritance chain (AngelKnightBase — whose own XCU
  registers {3, 0x45f01, FreeFall.ecl} + {5, 0x45f0a, SMC} at 0x3565bc30).
- The HEAP CEntityClass (ctor 0x145ef0: {+0x00 vtable, +0x14 str, +0x18
  NULL, +0x1c 0, +0x20 NULL}) gets +0x20 = the FILE record itself via
  `CEntityClass::Read_t` (0x146190) → GetProcAddress("<name>_DLLClass");
  then ObtainComponents_t (0x1455a0) walks it and Read_t calls the desc's
  vtable slot +0x34.
- `ComponentForTypeAndID(type, id)` semantics (0x145950): loop
  `nodo[i].id == id`, then re-verify `nodo[i].type == type`, then
  ObtainWithCheck, return &nodo[i]; miss → follow +0x2c chain; miss → NULL.

**3) The v7 fix (2 bytes)**: XCU donor's `push 0x4c00a` → `push 0x4600a`
(the id the shared Initialize actually asks for) + record Exp +0x1c 1→2
(the array already holds BOTH nodes contiguously: {3,0x4c001,FreeFall.ecl}
@0x3565d414 and {5,id,SMC} @0x3565d42c). Diff v6→v7 = exactly
{0x499a84, 0x6dd0dc}. MD5 c0ae03116a316cc176f69da301dfc6e7.

**4) LESSONS (RULE #15)**: when you clone a class and share its retail
code (the 7-thunk trailer / Initialize), every id that retail code
HARD-CODES must exist in YOUR component array. "Class-encoded custom ids"
(0x4c00a = (class 0x4c0 << 8)|kind) are meaningless if nobody queries
them — the query side is compiled retail code asking 0x4600a. Cloning a
class = cloning the ids its own shared code asks for. Also: ComponentForType
walks the FILE record's own array per class — ids may repeat across classes
(0x4600a exists in Knight1 AND Exp now) with no collision, because the
lookup is per-class-record.

**5) Verification methodology notes** (for the next crash):
- WER offset alone + engine.dll disasm = full crash decode (no .dmp needed).
- Emulation with the FULL engine mapped + IAT resolved against real
  exports + stack args laid out as [retaddr, arg1..] (my first attempts
  mis-set the stack: args must sit at [esp+4..] with a fake retaddr at
  [esp]); fs:[0] prologues neutralized in the emulated copy only.
- The engine's deep string-ctor (0x2eef0) needs CRT internals — emulate
  the ctor only up to the fields you assert, or verify the walk
  semantically (pure Python from the disasm) once node bytes are proven.
- modulos_pid9528.csv only captured 6 modules (boot-time snapshot);
  entitiesmp loads later — don't conclude "DLL not loaded" from its absence.

---

**6) IN-GAME CONFIRMATION (user, same day, after v7)**: "Check 100%
confirmado. Ya funciona" — the AngelKnightExp-BOSS entity **summons and
works in the real game**. First version ever to run end-to-end (S22-S28).
RULE #15 validated in production: sharing retail code requires supplying
the exact ids that code hard-codes. Lesson-set distilled into the
reusable skill `skills/clonar-clase-entity-dll/SKILL.md`, plus CACHE
§12-13/§14c/§15 and rules #1-#15 here, so future entity-clone work
does not re-step on any of these mines.

## Session 2026-12-03 (S27) — the dump arrived and CLOSED the case: un-relocated immediates, ASLR, and the verification blind spot

**User input**: the three MonitorRix captures (INFORME.txt + eventos-aplicacion.txt
+ analisis-dump.txt from INFORME_20261203_141109) and "I uploaded the engine dll
too" (it was in repo commit "que"). The user's own golden rules from S26 applied
throughout: fetch ALWAYS, zip = only modified files, cache/LEARNING in English,
100% verify before shipping.

**1) THE CRASH, decoded end-to-end with the REAL engine.dll.** The WER report:
faulting module Engine.dll at offset 0x145587, exception c0000005 reading
0x359a9028, 87.9 s after launch — the exact moment of the summon. Disassembly
of engine.dll RVA 0x145570 (`CEntityClass::New`, recovered from the user's
commit; timestamp 0x57733B19 = the dump's module, verified):
```
0x145585  mov edx, [esi]        ; edx = entity's vtable
0x145587  mov eax, [edx+0x28]   ; <- CRASH: reads vtable[0xA]
```
dump CONTEXT: `esi = 2afd5000` (the fresh entity), `edx = 359a9000`. So the
entity was born with **vtable = 0x359a9000 — the PREFERRED-VA of our .exp2,
not the runtime one** (DLL loaded rebased at 0x606b0000 → runtime .exp2 =
0x61059000). Dead pointer → access violation at the FIRST virtual call the
engine makes. The whole crash chain, stack and registers, reproduced exactly.

**2) WHY v5 shipped broken and every test said PASS.** Our New thunk
(RVA 0x9a9420) installs the vtable with a raw immediate:
`0x9a948c: c7 06 00 90 9a 35   mov [esi], 0x359a9000`. That immediate lives at
page-0x9a9000 offset 0x48e — **not covered by any .reloc entry**. Windows'
loader only rebases what .reloc lists. The retail thunk's own immediate
(0x156532: `mov [esi], 0x354e450c`) DOES have a HIGHLOW entry — verified. We
cloned the pattern and not the reloc. And the S23 unicorn verification ran at
the PREFERRED base (0x35000000), where 0x359a9000 is perfectly mapped — the
emulator literally cannot see ASLR bugs unless you rebase. **LESSON (RULE #12):
every DLL-patch verification must run the emulation at a REBASED address
(delta ≠ 0). ASLR is not optional — DYNAMICBASE is set on this PE.**

**3) The false-positive trap, caught 6 bytes before shipping a corruption.**
The sliding-window dword scan found THREE candidates: 0x426, 0x45b, 0x48e.
Capstone on the real instruction stream proved 0x45b is `3b f0` (`cmp esi,eax`)
+ `74 35` (`je +0x35`) — two instructions whose bytes form a fake pointer.
Adding a reloc there would have corrupted the thunk. **LESSON: a dword-scan is
a HYPOTHESIS engine; capstone disassembly of the actual decoded stream is the
TRUTH. Confirm every reloc target is a real instruction operand.**

**4) The fix v6 (surgical: 6 bytes total, nothing moves).** The page-0x9a9000
reloc block is the LAST one in .reloc and ends exactly at the directory end,
with 9,632 bytes of section slack after it. So: append 2 HIGHLOW entries
(offsets 0x426 SEH-handler push + 0x48e the vtable), block 364→368 B, dir
size 0x93860→0x93864. File diff v5→v6 = exactly 6 bytes (2 entries + block
size + dir size). Exports 7053, record class-id 1216, .exp2 code — untouched.

**5) The verification that actually discriminates** (`scripts/
verifica_v6_aslr.py`): simulate the Windows loader myself — map all sections,
apply every HIGHLOW fixup with the dump's real base 0x606b0000 (delta
0x2b6b0000), then emulate the thunk tail with `esi = fake entity`:
- v5: entity gets vtable 0x359a9000 — **the crash reproduced**;
- v6: entity gets v0x61059000 = base+0x9a9000 — **fixed**; SEH handler
  rebased too. (Emulation notes: neutralize fs:[0] prologues in the emulated
  copy only; `call 0x3fe9c0` is the deep retail operator-new — emulate the
  thunk TAIL, not the prologue; unicorn 2.x register constants are
  `UC_X86_REG_*`, not `UC_REG_*`; write into already-mapped image fails, so
  guard the SEH write.)

**6) What the zip upload taught (S26-era confusion resolved)**: the zip the
user sent contained the v2-era DLL (60898ad4) — NOT v5 — but the dump's
EntitiesMP stack offsets match the family layout; the crash mechanism is
identical in v2..v5 (the immediate never had a reloc in any version). The
`engine.dll` the user pushed to the repo came in commit "que" (3,323,392 B,
MD5 ae5791bc…); commit "ajam" accidentally zeroed it — recovered via
`git show 2a7d497:engine.dll`. **RULE: verify binary blobs from git history,
not just working tree; users' "casual" commits (ajam/que/ah) carry the
evidence.**

**7) The engine.dll facts banked (DICCIONARIO-HEX updated)**: base 0x36000000
preferred, 6 sections (.text/.rdata/.data/.tls/.data1/.reloc), export dir RVA
0x2c4a40, `CEntityClass::New` = RVA 0x145570 (its +0x17 fault site = 0x145587),
`CWorld::CreateNpc_t` calls it with ecx=class-record; the engine's entity
vtable layout: slot +0x28 = the post-alloc constructor the engine invokes —
this is what our New-thunk-installed vtable must expose correctly at runtime.

**8) Process wins**: capstone+unicorn pip-installable in this sandbox (no
system packages needed); objdump section dump gives VMA/rawoff for free; the
"compare retail vs clone" technique (does RETAIL have a reloc for the same
pattern?) is the fastest discriminator for "is my clone missing engine
plumbing" — answer: if retail needs it, the clone needs it too.

---

## Session 2026-12-03 (S25) — the REAL root cause of the summon crash: the record's METADATA pointers were a clone too

**User report**: with the v4 DLL installed, summoning the 8156 STILL closes
the client — but now the client log says `Exception!!` (the server's
world.log only shows ConnectionReset ~6 s into the round, as before).

### The hunt
1. `Exception!!` is NOT a string in any binary we have (server,
   entitiesmp, rix.exe, gamemp, gameguimp — scanned ANSI+UTF-16). It is
   Engine.dll's SEH exception report (client-side, that DLL isn't in the
   repo). The world.log in the repo covers up to 06:47 and has no
   "Exception" line — the string the user sees is from the CLIENT.
2. Re-verified the v4 DLL byte-by-byte: record layout identical to retail,
   ID 1216 correct, vtable diff = only [130]. So v4 wasn't broken — it was
   INCOMPLETE.
3. New structural question: what do record +0x00/+0x08/+0x18 point at?
   **Census: 418 unique triples for 419 classes — the ONLY duplicate in
   the entire DLL was our clone** (Exp == AngelKnight1's triple). That's
   the smoking gun.
4. Decoded the pointer targets: BSS objects (CTFileName, CEntityProperty,
   CEntityComponent) constructed by CRT XCU ctor-thunks at DLL load. Each
   retail class has its own objects even when the CONTENT is identical
   (AngelKnightBase and AngelKnight1 both register the same
   `AngelKnight.SMC` string under separate component objects). The
   engine links each registered class to its own metadata; two classes
   claiming the same objects = double-linked metadata = delayed heap
   corruption = exception at FIRST entity creation. That is exactly the
   observed "loads fine, crashes at summon".
5. Component ids encode the class: `(class_id << 8) | kind`
   (0x4600a = class 0x460, kind 0x0a = model; 0x46001 = kind 1). Our
   class 1216 (0x4c0) needs 0x4c001/0x4c00a. The CEntityProperty
   registration maps entity field offsets (0x39a8/0x39ac = the two
   CTStrings the New thunk constructs).

### The fix (v5, entitiesmp.dll MD5 9b20bc25a930f6f6542e401ab4c4b446)
No recompile is possible, so: **donor repurpose**. CNpcBullBase (id 1187)
has NO .ecl anywhere => never registered => its metadata zone + XCU thunks
are live-but-unclaimed. 11 dwords changed:
- the bull's XCU thunks now construct ANGEL content (FreeFallModel.ecl
  nested class + AngelKnight.SMC model) with OUR class-encoded ids
  (0x4c001/0x4c00a);
- our .exp2 record points at the donor's objects
  (+0x00->0x3565d3f0, +0x08->0x3565d3f4, +0x18->0x3565d414);
- the bull's own record's a-fields zeroed (de-fanged; it's dead anyway).
Verified: capstone disasm of both patched thunks; unicorn emulation
(fault-free, ctor calls land on the right objects with the right args —
the three fs:[0] SEH sites in the components thunk needed nop-ing in the
emulated copy per the S23 lesson); v6 battery ALL PASS; triple census now
419/419 unique; diff v4->v5 = exactly the 11 dwords, 0 stray bytes.

### Lessons (the big one first)
1. **Byte-cloning a class record clones its IDENTITY, not just its
   shape.** The ID field (+0x28) was fixed in S22/S23, but the record
   ALSO carries three metadata self-pointers (+0x00/+0x08/+0x18) that
   the engine uses to bind the class to its CEntityProperty/
   CEntityComponent objects. A clone that doesn't repoint them SHARED the
   original's objects — the crash persisted through THREE "fixes"
   (ID-dup, ID-range, ID-in-cluster) because the real defect was the
   sharing. When cloning an engine object, enumerate EVERY pointer in
   the clone and ask "who else points here?" — uniqueness must be
   proven for EVERY field, not just the obvious id.
2. **A unique-in-file triple scan is a cheap invariant check**: after
   this fix the census (all records' (a0,a8,a18) triples) reads 419
   distinct/419. This is now part of the verification battery for any
   record patch.
3. **Engine metadata formats decode from the XCU thunks**: the ctor
   call args give the layout (CEntityComponent(id, type, 0, 'EFNM
   <file>')). The component type id = (class_id << 8)|kind. The
   CEntityProperty ctor registers entity field offsets for network
   sync. This decodes any class's metadata WITHOUT the engine DLL.
4. **Dead classes are donor organs**: 7 classes have no .ecl anywhere
   (CNpcBullBase, CNpcWolfBase + 5 others) — never registered, their
   XCU-constructed metadata is unclaimed. Repurposing a dead class's
   zone+thunks (change the ctor args: strings + ids) is the only way to
   give a hand-built class VALID runtime metadata without a compiler.
   The donor's own record must be de-fanged afterward.
5. **unicorn traps again**: (a) 32-bit FS_BASE write is a silent NO-OP in
   this build — the "readback" printed 0x0; the S23 approach (nop the
   fs:[0] sites in the emulated copy) is the only reliable one, and there
   can be MULTIPLE fs sites per function (read at prologue, WRITE mid,
   write at epilogue) — scan the whole window, not just the prologue;
   (b) stop emulation AT the thunk's own `ret` — XCU thunks are
   caller-cleans-stack, so returning through the args pops garbage
   (eip=0x8 was 'push 8' being popped as a return address).
6. **The section table's virtual size != raw size**: .data is 0x2ed5c4
   virtual but only 0x23400 raw — everything past rva 0x648400 is BSS
   (zeroes at load). Reading "zone content" from the file below that
   boundary was reading .reloc bytes through a wrong mapping — the
   BSS metadata zones have NO file bytes, they are built at runtime.
   Always reread the PE section table from the header instead of
   trusting a session-old constant map.

---

## Session 2026-12-03 (S24) — RULE #10 born: the machine-extracted dictionaries

**User ask (new golden rule)**: "crear Archivos TXT con los nombre de todo lo
descompilado identificado… los Hex y todo lo referente clave para poder tenerlo
como un diccionario 100% preciso para llevar el control" — i.e. turn the
scattered knowledge (CACHE prose, session notes) into a PRECISE, greppable
control dictionary.

### What was built
`scripts/generar_diccionarios.py` — one script that re-extracts EVERYTHING from
the real artifacts and writes 4 TXT dictionaries at the repo root (1,378
lines total):
- `DICCIONARIO-CLASES-DLL.txt` — all **419 `*_DLLClass`** class records:
  ID (the +0x28 dword), export name, class-name string, record RVA, New-thunk
  RVA, vtable VA, duplicate-ID census (345/1205/3531), range 0..21174.
- `DICCIONARIO-ECL.txt` — all **491 .ecl manifests**: file, Package, Class,
  the creaturelist slot(s) that use it, the resolved class ID; flags 77
  engine-code classes (no .ecl-slot), and 6 slots whose creaturelist .ecl file
  is MISSING from the client tree (42-45 BlackDragons, 79, 83).
- `DICCIONARIO-ENTIDADES.txt` — the **124 creature items 8xxx** end-to-end:
  item id, name, slot, .ecl, class, class ID. The full summon chain per row.
- `DICCIONARIO-HEX.txt` — the hex almanac: section map, CTClass record
  layout (+0x00..+0x3c and the −0x10 tail), entity field offsets (vtable,
  0x100, 0x170, 0x38ac slot, 0x56c..0x7e0 stats, 0x640 levels), key
  function RVAs, the .exp2 file-offset map, wire formats (33543 NPC-creation
  / 0x830c events), the per-slot checklist for new creatures.

### Lessons (3 matching bugs found while building it — all classic Linux-trap material)
1. **`os.path.basename('Classes\\NpcX.ecl')` does NOT split on backslashes
   on Linux** — it returned the whole path, so every creaturelist slot
   matched NOTHING (all SLOTS '-'). Windows-path data on a Linux sandbox
   must be split manually: `p.replace('\\','/').split('/')[-1]`.
2. **Class names have THREE spellings**: the .ecl line says `CNpcNak1`, the
   record's +0x20 string says `NpcNak` (no C, no digit), and the canonical
   form is the EXPORT name minus `_DLLClass` (`CNpcNak1`). Resolution must
   index all three — keying on only one yields false "SIN CLASE" rows.
3. **File-existence checks must be case-insensitive**: the creaturelist
   says `Classes\NpcNak.ecl`, the disk file is `npcnak.ecl` — 150 slots
   looked "missing" until compared lowercase. (On the user's Windows box
   case never matters; here it produced garbage.)
4. The dictionaries found REAL data facts worth keeping: slot 116
   (WhiteDestroyer 8116) has NO creaturelist line at all, and 6 creaturelist
   slots point at .ecl files that don't exist in the tree (engine-code-only
   classes never crash from being "unregistered" unless a slot points at
   them — the earlier "crash seguro" wording was wrong, fixed).
5. Machine-extracted beats hand-curated for CONTROL data: the first
   hand-draft would have had typos; regenerating from the binaries after
   every change (rule #10) means the dictionary can never drift from
   reality. This is now the canonical workflow: edit → regenerar → zip.

---

## Session 2026-12-03 (S23) — the SILENT crash after the ID fix: pick IDs INSIDE the retail range

**User report**: after installing the S22 DLL (id 32011), the class-ID warning
was GONE but summoning the 8156 angel now closes the client with NO message,
"only an exception" — and the server log shows a plain `ConnectionReset` ~6 s
after the round starts (the client died mid-summon; the server never logged an
error of its own).

### What the forensics ruled out (all verified, byte by byte)
1. **The .exp2 patch itself is sound.** Full disassembly of BOTH copied
   methods (not just SetDefaultProperties): the New thunk is
   instruction-identical to the original 0x351564e0 (the 42 byte diffs are
   exactly: 2 re-based rel32 calls, the vtable immediate, and post-ret
   padding); both call targets resolve (0x353fe9c0 operator new,
   0x351777a0 ctor); the record's −0x10 zone (the list-node tail:
   `01 ff ff ff ff / 0x35156430 / 0x354c0ea0`) matches the original's — my
   first read of "zeros there" was a misread (I had disassembled AT the +0x10
   target as if it were code). vtable diff vs original = exactly 1 entry
   ([130], intended). Section flags .exp2 = EXEC|READ|WRITE. Record +0x34/
   +0x38/+0x3c are plain `ret` stubs in every retail class.
2. **The server is a pure relay for the summon**: `UdpGameplay.ProcessDatagram`
   → `RelayToField` → `RelayToUdpPeers` (plus the AmyRoseEnhancer rewrites,
   which only touch 0x830c entity events 0x191000b/0x19a0019/0x19a001a — none
   is the NPC-creation 33543 path). The server never fabricates the summon;
   the CLIENT creates the entity locally.
3. **All per-slot client data is present and correct in BOTH trees**:
   creaturebook.xml has 8156, npceffect/156.xml, charged/uncharged_156.tex,
   items.dat 8156 record = byte-identical to 8103 except the id (name
   normalized → only +0/+6 differ), creatures.dat block 156 == block 103,
   creaturelist slot 156 → the .ecl, and both .ecl copies say
   `Class: CNpcAngelKnight1Exp` (an earlier scare — "Exp1" — was a shell
   `head`/`wc` concatenation artifact, the file has no trailing newline).
4. **Full unicorn emulation of the summon path**: mapped the whole image,
   stubbed ALL 1214 IAT slots (the ctor chain imports 1036 Engine.dll
   functions!), neutralized the fs:[0] SEH reads in the emulated copy, and
   ran the New thunk: OUR .exp2 bytes executed 100 % fault-free; the
   emulation can only be driven until the deep ctor needs real Engine.dll
   return values (garbage-pointer call — emulation artifact, not our code).

### The diagnosis that survived everything
The ONLY property that separates our class from all 419 retail classes:
the S22 id **32011 (0x7D0B) is ABOVE the retail maximum 21174** (census of
all 419 *_DLLClass records: ids 0..21174; NPC family cluster 1001..1363, e.g.
KnightBase=1119, Knight1=1120, Knight2=1363). Engine.dll sizes its class
registry after the retail ids it enumerates at load; an out-of-range id
overflows/corrupts silently at registration → the crash surfaces LATER, at
first use = the summon, with no message. Fits the symptom exactly.
(Footnote: retail itself has 3 duplicate ids — 345, 1205, 3531 — so the
engine tolerates dupes among non-.ecl classes; the S22 warning fired because
BOTH .ecl-loaded NPC classes collided.)

### The fix
`scripts/fix_angel_exp_id_1216.py`: id **32011 → 1216 (0x4C0)** — free
(verified against all 419 records), inside the retail range, right inside the
retail NPC cluster. One dword at .exp2 record +0x28. The v6 verifier battery
re-run: **ALL PASS** (PE, exports 7053, record, both methods' rel32 targets,
vtable, unicorn SDP emulation). New DLL MD5 9d29238984a36d5d62888aae39f4046c.

### Lessons
1. **When inventing an ID for an existing engine, stay INSIDE the observed
   range of the family you're joining** — an id far above every retail id is
   a silent overflow bomb even when it's "unique". Uniqueness is necessary,
   NOT sufficient: match the neighborhood (ours: NPC cluster 1001..1363).
2. **"The file loads" ≠ "the registration is safe"**: S22 proved a DLL can
   load, export, emulate fine and still carry a registration-time bomb.
   Registration side effects (arrays/lists sized at load) are invisible to
   every static check — the ONLY defense is picking conservative values.
3. **Disassemble the +0x10-style POINTER targets as DATA, not code** — I
   mis-read the Exp record's list-node zone as "pure zeros → suspicious"
   because I disassembled it; it was a data tail identical to retail's.
4. **Unicorn FS:[0]: 32-bit unicorn can't set an FS base** (GDTR tuple is
   writable but FS selector load faults). Workaround: neutralize the
   `64 a1/a3 00000000` / `64 8b/89 0d 00000000` SEH prologues in the
   EMULATED copy only (29,924 sites in .text + 3 in .exp2) — the disk file
   stays untouched.
5. **Stub ALL IAT slots when emulating a deep ctor** (parse the import
   directory: 1214 slots, 1036 from Engine.dll). Hand-picking "the ones the
   code uses" fails at the 3rd nested call (0x354be934 was the killer).
6. **Re-check shell "weirdness" with od/python before believing it**: the
   "Exp1" .ecl scare was `head`+`wc -l` output concatenation (no trailing
   newline). One `repr()` of the bytes settled it.

---

## Session 2026-12-03 (S22) — the AngelKnightExp CRASH: two latent bugs in hand-copied native classes

**User report**: launching the 8156 angel closed the client with
`WARNING: two entity classes share the same class ID! ID is: 1120 /
Class 1: Classes\NpcAngelKnight1.ecl / Class 2: Classes\NpcAngelKnight1Exp.ecl`.

### What the crash actually was
The previous session's DLL patch (S21-era "BOSS v2") had built a genuine new
export class in an appended `.exp2` section — but with TWO defects neither
test had caught:
1. The CTClass registration record (at the export address, +0x28) was a
   byte-copy of CNpcAngelKnight1's, so the **class ID stayed 0x460 (1120)**.
   The engine registers every class by that ID at load; the second class
   with the same ID → warning → client closes. (The class ID is NOT the
   export ordinal — it is a dword in the record: field +0x28, retail
   KnightBase=1119, Knight1=1120, Knight2=1363… max retail id below 0x8000
   is 0x6c63.)
2. **24 rel32 CALL/JMP targets in the two copied methods** (SetDefaultProperties
   + the New thunk) were encoded WITHOUT the image base: `call 0x15e980`
   instead of `0x3515e980` (exactly 0x35000000 short). Even without bug 1,
   the first summon would have jumped to unmapped memory → crash. This is
   why "the DLL loads fine" was never enough evidence.
3. (bonus) The `datos de rakion/classes/npcangelknight1exp.ecl` copy still
   pointed at `CNpcAngelKnight1` — the WRONG class (only the repo-root
   classes/ copy was updated in the BOSS session).

### The fix
`scripts/fix_angel_exp_classid.py`: new unique class ID **0x7D0B (32011)**
(verified absent from all 7052 original records) written at record +0x28, and
all 24 base-less rel32 targets re-encoded with the 0x35000000 base.
`scripts/verificar_angel_exp_v6.py`: full battery — PE/sections, export
table (7053 unique names, ordinals 1:1, addrs resolvable), record decode,
**and a unicorn EMULATION of the patched SetDefaultProperties** against a
fake entity + fake NpcData with distinctive floats: runs to `ret` with ZERO
faults, writes stats-slot 156 and every entity field correctly.

### Lessons
1. **Copying a native class record? The class ID is a DATA FIELD, not
   automatic.** Byte-cloning a CTClass record clones its identity; a new
   class needs a NEW unique +0x28 dword. Check what IDs exist before picking
   one (scan all records, not a sample).
2. **rel32 = target − (address of next instruction) − nothing else.** When
   hand-assembling or copying code into a new section, every branch/call
   target must be recomputed with the REAL image base. "Same bytes + moved"
   ≠ "same behavior". A load-time-valid DLL can still be a runtime bomb.
3. **Disassembly IS the test for native patches.** The bug-2 calls were
   visible in one `capstone` pass (`call 0x15e980` — a VA below the image
   base is always wrong). Every future DLL edit must ship with: disasm
   scan of every copied instruction + an emulation (unicorn) that runs the
   method with stubbed engine calls and asserts the entity fields.
4. **unicorn needs a STACK (ESP) and mapped targets.** emu_start without a
   mapped ESP region faults on the first `push`; deep engine calls
   (GetFieldInfo chains) must be stubbed with `mov eax,imm; ret` bodies to
   keep the emulation deterministic.
5. **Verify BOTH copies of every shipped text file.** The .ecl existed in
   two trees; only one was updated. For every future edit: grep ALL copies
   (repo root, client-data, datos de rakion) before declaring done.


---

## Session 2026-12-03 (S21) — the user's architecture hint: listen, verify BOTH sides, and ship the discriminator

**User ask**: calm after frustration, they explained their mental model of the
game: "the problem is CLIENT-side — the client is what allows/blocks equipping,
the server only checks things like +15; I'd bet it's the item.dat, not the
database". Not a bug report — a DIRECTION.

### What the hint was worth
The user was HALF right and the half was decisive: the client DOES own an equip
gate (rix.exe 0x17a8c0 → 0xe200: class/level/link/expiry → the 0x31 move) — but
the DATA was provably fine. The S17 clone had only ever been verified against
the SERVER's parser; S21 built the CLIENT's parser replica (from the
disassembly) and it turned out the client has THREE rules the server lacks: a
sentinel STOP id (u16@0 = 42501 = the last record), creature-id field
sanitization (8 u16s clamped), and a level-requirement byte (run25[15]) the
server never reads. Any of those could have silently broken a custom item —
none did for the 8156.

### Lessons
1. **A user's architecture theory is a SEARCH SPACE, not an answer.** "It's the
   item.dat" translated to: decode the client parser + the client gates. The
   DATA being clean then converted their bet into the remaining hypothesis
   (THEIR game folder's copy) — which is exactly what the shipped diagnostic
   tests.
2. **Every custom .dat edit must be verified against BOTH parsers** — the
   server's walker AND the client's reader. They agree byte-count-wise (114 B +
   5 strings) but disagree on field MEANING (client level req = run25[15],
   server level = bC) and the client has the sentinel rule. The replica
   (scripts/replica_parser_cliente.py) is now part of the workflow.
3. **When both sides verify clean and the user still sees the failure, ship the
   DISCRIMINATOR, not another guess**: a script that runs where only the user
   can run it (their game folder) and answers in one shot which file is stale —
   with the exact copy command. Same pattern as S19's boot-fingerprint and
   S20's dump analyzer: turn "I think X" into "run this and we'll know".
4. The disassembly toolchain is cheap to rebuild (capstone+pefile, ~150 lines)
   — don't mourn recycled tooling, rebuild it and bank the knowledge in CACHE.

---

## Session 2026-12-03 (S20) — the user's REAL DB dump: the fix CONFIRMED, and "not yet tested" is a real verdict

**User ask**: sent their live DB export ("Error mi db ya esta aca" → first
attempt was structure-only; "me equivoque esta es.." → the re-export didn't
land on disk; "n-n.." + a RAR → got it, 868 KB with data). No new bug report —
the task was: verify the state after S19's restart fix.

### THE VERDICT (and the lesson)
The DB proved S19's prediction END-TO-END: iteminfo = 4,946 rows including
the 8156 (identical shape to the 8103), useriteminfo id 2921 = the 8156 in
the bag, character healthy. **AND the user's last login (00:35–00:42)
PREDATES the 8156 entering the inventory (03:29) — they never actually saw
the final state.** Twice in a row now (S19: the .tex landed after the last
login too) the "bug" was actually "never tested post-fix". Lesson: before
hunting a NEW root cause, reconstruct what the user could POSSIBLY have seen
(file times vs session times vs panel-op times) — from the DB alone if the
log isn't here: loguserconnect + stage_result_settlement_ledger +
logbuycashitem + admin_audit give the full timeline.

### WHAT I NOW KNOW (add to the permanent toolkit)
1. **A DB dump is a second catalog-fingerprint source**: `COUNT(iteminfo)`
   = 4946 (post-import) vs 4945 (pre-restart) + the 8156 row present ⇒ the
   World restarted, no world.log needed. Cheap and conclusive.
2. **useriteminfo semantics (from live data, complements S15)**:
   characterid=0 = the account bag (cells 0..119); characterid≠0 = ON the
   character, where `slot` = the equipment cell: 0-5 gear, 6 necklace, 7-9
   rings, 10-13 types 17/19/20/21, 14-16 pets, 17-22 potions STACKED (many
   rows per slot; the 2,328 "equipped" rows on one char are mostly potion
   piles). sn_type: 1=gold item, 2=cash purchase, 3=panel add.
3. **The 0x31 handler SWAPS cells** (reads both, writes dest→src and
   src→dest, persists, rolls back on persist failure). So occupied pet
   cells NEVER block equipping — the old creature lands in the bag cell.
   Failure statuses: 2 persist-failed, 3 empty-source, 4 incompatible,
   62 malformed.
4. **Upload delivery traps**: a HeidiSQL structure-only export is 7 KB of
   comments (check for INSERT INTO before analyzing); a re-upload with the
   SAME filename may not replace the file on disk (md5 the upload before
   trusting it); RAR v5 extracts fine with unrar-free 0.3.1.

### WHAT WORKED (keep doing)
- Parse the dump with Python regex over the INSERT blocks (rows_of/as_dict
  pattern) — 30 lines, no SQL server needed, read-only by construction.
- Ship the analyzer as a user-side tool with a SPANISH VERDICT
  (scripts/analiza_db.py): catalog + 8156 row + char layout + timeline +
  "just log in and test" conclusion. The user can re-run it on any future
  export.
- Verify the server files INDEPENDENTLY even when the DB looks right:
  re-ran replica_catalogo925.py on both items.dat (server + client) and
  md5-checked the charged/uncharged_156.tex — the whole chain green.

### MISTAKES / TRAPS
- My first quick script misread the characterinfo column order (the header
  has 40 columns; hand-counting misaligns — ALWAYS zip(headers, values)
  from the INSERT statement, never count by eye). The same bug class bit
  the admin_audit print (entry_hash vs created_at) — caught by re-running.
- characterinfo nolevellimit/bonuspack/creatureexppack hold float bits
  (≈1.088) — semantics UNVERIFIED; noted in CACHE §6.15 as observed-only.
  Do not "fix" or zero them without reading the writer code first.

---

## Session 2026-12-03 (S19) — the 8156 "still can't equip / no image": the STALE-BOOT trap

**User report**: "the duplicated angel (AngelKnightExp 8156) has no inventory
image and can't be equipped — the game says it can be equipped, but equipping
says it can't." (Reported AFTER v1+v2 were committed.)

### THE ROOT CAUSE (and the #1 lesson of this session)

**The running World server had NEVER loaded the new items.dat.** Timeline
reconstructed from world.log + git (all times America/Caracas):
- 21:35:33 Dec 2 — LAST boot of the World (catalog: "adaptados 4574, importados
  0, 4945 definiciones" = the PRE-v1 catalog: 4574 = the file without 8156);
- 23:21:56 Dec 2 — v1 files applied + committed (items.dat now has 4575 records
  incl. 8156) — but the server process from 21:35 kept running;
- 23:44 / 00:31 — the user's equip attempts REJECTED ("0x31 objeto incompatible
  con slot activo") because the IN-MEMORY catalog predates the file;
- 00:44:43 Dec 3 — v2 files committed (.tex portraits etc.); estado.runtime.json
  still shows the 21:35-boot server online — **no restart ever happened**;
- The user's last login (00:42) also PREDATES v2, so the missing portrait was
  never re-tested with the .tex files in place.

=> Both symptoms (equip reject + no image) were runtime-state problems, not
file problems: the files were already correct (verificar_8156_v2.py = 25/25 OK
on the exact repo state the user pushed).

### WHAT I NOW KNOW (add to the permanent toolkit)

1. **world.log's 3 catalog lines are a FINGERPRINT of what the server actually
   loaded** — read them BEFORE blaming any data file:
   - "adaptados para N objetos; M importados del catálogo"
   - "iteminfo: catálogo v925 sincronizado (K operaciones)"
   - "catálogo de objetos cargado: N+M(+db-only) definiciones"
   For this repo: 4574/0/4945 = pre-v1 items.dat; 4575-adapted or 1-imported =
   the 8156 is in. Compare the LAST boot's numbers against a fresh parse of
   items.dat (scripts/replica_catalogo925.py = the exact Catalog925.Parse in
   Python) and you instantly know if the running process is stale.
2. **The item catalog pipeline (correcting the S18 note)**: ItemDef comes from
   the DB *and* items.dat — LoadItemDefsCacheAsync: DB rows → Catalog925.Apply
   overlays items.dat (adapting existing, IMPORTING new) → EnsureItemCatalogAsync
   = `INSERT ... ON DUPLICATE KEY UPDATE` (batches of 200) over the WHOLE map ⇒
   **items.dat is authoritative at boot and the iteminfo row is auto-created.**
   The manual INSERT from the v1/v2 LEEMEs is a fallback, NOT a requirement.
3. **The equip gate chain (fully re-verified)**: 0x31 → CanPlaceInActiveZone →
   FindItemDef(8156) — null ⇒ "objeto incompatible"; with the def:
   EquipmentRules.CanPlace: class bitmask (63 & 1<<4 ✓), ComposeGroup ≤ Advance,
   level 1 ≤ 30, Type 8 → slots 14-16. Nothing else gates the move.
4. **A restart is part of the fix, not an afterthought**: any change under
   client-data/ (items.dat, creatures.dat) needs a World restart to take effect
   server-side; changes under "datos de rakion/" need a client re-login (and a
   fingerprint approval if the login warns). The v2 LEEME listed the restart as
   step 3 — the user skipped it; the next LEEME must make the restart THE
   headline, with a way to VERIFY it happened (the 3 catalog lines).
5. Portrait evidence recap (S18, still valid): cells/ has 124 charged+124
   uncharged pairs for 0..156 (sparse); entitiesmp.dll references
   `TexturesSV\ui\cells\Summon_1/2/3.tex` + CellNumber.tex; UIToolKit.dll (not
   in repo) builds charged_/uncharged_ names at runtime.

### WHAT WORKED (keep doing)

- **Reconstruct the timeline FIRST**: git commit times vs boot times vs session
  times in world.log vs estado.runtime.json's updatedAtUtc. 10 minutes of
  reading the log proved the "bug" was a stale process.
- **Live proof in-sandbox**: portable MariaDB (debs unpacked under work/mdb,
  no root needed: mariadb-server+core+client-core+common, liburing2, libaio1t64,
  libncurses6; basedir needs bin/ sbin/ share/ symlink farms; ncurses symlink
  trap: use the real libncurses6 deb, NOT a symlink to the system's libncursesw
  — the version symbols differ) + dotnet SDK 9 (~/.dotnet) + the REAL
  RakionWorldServer.dll booted with the REAL items.dat: the boot printed
  "76 importados; 4946 definiciones" and the 8156 row was AUTO-INSERTED into
  iteminfo (type 8, Class 63, level 1). The restart fix is PROVEN with the
  actual binaries, not just by reading code.
- One Bash call for the whole live test (sandbox kills background processes
  between calls): start mariadbd → seed → delete the 8156 row (worst case) →
  boot World → grep the 3 lines → SELECT the row → kill everything.
- The user-side verifier (scripts/verificar_reinicio_8156.py) decodes the same
  3 lines and gives a Spanish verdict; tested against BOTH states (stale= MAL,
  imported= BIEN) before shipping.

### MISTAKES / TRAPS

- **S18's LEEME under-communicated the restart**: it was step 3 of 5 and the
  user read "verify the DB row FIRST" as the main action. Lesson: when a fix
  REQUIRES a process restart, put it in the title, explain WHY (in-memory
  catalog), and give a concrete post-restart check.
- S18's CACHE note "ItemDef comes from the iteminfo DB TABLE (not items.dat!)"
  was half-true and nearly sent me down the wrong path (manual SQL focus).
  Corollary: when a cached conclusion contradicts the code, re-read the code —
  LoadItemDefsCacheAsync was one grep away.
- The sandbox recycles: dotnet/MariaDB installs from CACHE §7 do NOT survive;
  everything must be re-downloadable (they were, quickly — keep the recipes in
  §7/§6.14 current).
- Background daemons die between Bash calls (see above) — never assume a
  process started in call N is alive in call N+1.

---

## Session 2026-12-03 (S17) — creature-AI semantics + the 8156 experimental clone

**User ask**: "registrar que cosa hace cada cosa (cuál es la de patrulla y
etc), lo que me interesa son los tipos de objetivos (aire/tierra)" + "crear
otra versión del AngelKnight 8103, copia exacta para experimentar".

### WHAT I NOW KNOW (the discoveries)
1. **"Target in the air" is a CLASS FLAG, not a height**: the flying bit
   `creatures.dat NpcData[+0x78]` → field `[ent+0x38d0]==1`; the attack
   dispatcher `H0x044d007b_Active_01` then routes flying-enemy+sky-attack
   (dat +0x80 → `[0x808]`) to `AttackSkyEnemy`, ground to `AttackEnemy`.
   `CheckEnemyInTheAir()` itself is a 7-class IsDerivedFrom chain
   (Dragon/FireBirdHuman/IceWind/FireBird/Gargoyle/FallinCupid/LoversCupid
   bases) with NO callers inside the DLL.
2. **The watcher's search strategy is per-FAMILY** (`CNpcWatcher::Watch()`,
   disassembled): LongBowBase = flying-NPC FIRST; IceWind/BombNak = NPC-first
   (BombNak NEVER targets players); everyone else (AngelKnight included) =
   `FindClosestPlayerInSector(0)` where "Player" means players AND NPC
   creatures (RenderType 9/0xA + Player-or-NPC-class) — the name misleads.
3. **creatures.dat real layout** (both readers reconciled): 160 slots × 8316 B
   primary blocks + 160 × 363 B secondary tail = 1,388,640 B exactly; the
   CLIENT reads sequentially column-wise (per-slot: per-field 99 values;
   in-memory stride 0x3710, level stride 0x84); the SERVER (CreatureCurve925)
   reads exp at slot*8316+396. Slots 156-159 ship an identical template block
   with a zero exp column — the "free" slots for new creatures.
4. **The creature's stats slot is HARD-CODED per class**
   (`[this+0x38ac]`, set in each `SetDefaultProperties@CNpcXxx`: 0x67=103
   for AngelKnight1) — a new creaturelist slot pointing at the SAME .ecl
   class inherits the class's stats slot; a byte-copy of the source slot's
   block to the new slot keeps both readers consistent.
5. **items.dat record grammar** (from the .NET Catalog925 parser, replicated
   in Python): 2-byte file header, then records = [u16 id][12 B misc][name\0]
   [4 B skip][model\0][str\0][114 B stats][5 × str\0]; ids also duplicated at
   +6; VARIABLE length; insertion inside the 8xxx block is safe for both
   parsers (verified: 4575 records, zero gaps, full-file coverage).
6. **Patrol is CEnemyBase-only** (stage enemies: DoPatrolling/
   MoveToRandomPatrolPosition/MoveThroughMarkers + tactics 1/2/3); summoned
   creatures (CNpcBase) never patrol — BeIdle/ReturnToStartPosition.

### WHAT WORKED
- **Parallel RE delegation**: two opus subagents (CNpcBase targeting +
  CEnemyBase patrol) each returned a complete, evidence-backed report from
  the SAME batch-disassembly dumps; I verified their load-bearing claims
  against the raw dumps myself. One subagent (watcher) timed out twice → I
  disassembled the 7 Find* + Watch() myself — the targeted-function read was
  ~20 minutes of work. Lesson: prepare the annotated dumps FIRST, then
  delegate; if a subagent stalls, the dump is already there for a manual read.
- **IAT annotation in the disassembler** (batch_dis.py: resolve
  `call dword ptr [0x354bexxx]` → Engine.dll!symbol) turned unreadable FSM
  code into near-source-level listings — the single highest-value tool of
  the session.
- **Python replicas of the .NET parsers as the edit validators**: ported
  Catalog925.Parse and CreatureCurve925.Parse (incl. their exception
  assertions) to Python; ran them on the edited .dat files — byte-level
  guarantee the server will parse the new creature.
- **Idempotent creator script with .orig backups + abort-on-second-run**
  (scripts/crear_angelknight_exp.py) — the v1.4 diablo_attacks pattern,
  now covering 5 files atomically.

### MISTAKES / TRAPS
- The first subagent prompt for CNpcWatcher hit "context deadline exceeded"
  TWICE (the agent over-read). The fix was a tighter scope (7 functions
  instead of 31) — or doing it myself. Budget subagent scope to ~1.5 K lines
  of dump per task.
- The `task depends on work/` trap AGAIN: work/s16 (S16's exports dumps) was
  sandbox-recycled. Rebuilt as work/s17 + the scripts that generate it are
  now in scripts/ (pe_exports.py, batch_dis.py, disfn.py) — regenerable in
  ~2 minutes. Every durable artifact still must go in the repo or the zip.
- `pefile` symbols with `e.address` are RVAs; the disassembly strings'
  addresses are VAs (base 0x35000000) — mixing them gives "None" lookups
  (my string-resolver failed silently until I subtracted the image base).

### NOT RUN (honesty)
- No live server boot with the edited files (the portable MariaDB root was
  recycled with work/; rebuilding it was out of scope). The Python replicas
  of both server parsers PASSED, which is the same logic the server runs.
  In-game summon test of 8156 = the user's next step (see CACHE §8).

---

## Session 2026-12-03 (S16) — the .ecl redirector: how creature behavior is actually wired

**User ask**: "hay datos nuevos los ecl y otras cosas… ¿cómo modificar su
comportamiento (de las criaturas)?" + the golden-rules reminder (fetch always,
zip = changed-files only, re-analyze only what changed, keep the memory files
current).

### WHAT I NOW KNOW (the discovery)
1. **The .ecl files are 47-byte TEXT redirectors, not compiled DLLs**: every
   `classes/*.ecl` = `Package: TFNM Bin\Entities.dll` + `Class: CNpcXxx`.
   The engine resolves the class INSIDE entitiesmp.dll's TFNM package. This
   turns "swap a creature's whole behavior class" into a one-line text edit
   (with visuals following the class; per-level stats still come from
   creatures.dat by creaturelist slot).
2. **Export-table dump = the fastest AI census**: one pefile pass over
   entitiesmp.dll (7052 symbols) named the whole AI — CNpcBase (364 methods,
   H0x044d00XX state steps), CNpcWatcher (the targeting brain), CEnemyBase
   (tactics/patrol), ~418 *_DLLClass registrations. No need to guess which
   file "handles AI" — in Serious-Sam-engine games it's the entities DLL,
   always.
3. **47/251 .ecl classes are dead in this build** (LeopardSoccer ×39 by
   country, bare SnowMan/Spider/Knight, dummy variants) — check the target
   class exists in the export dump BEFORE any redirect, or the engine errors.
4. The AI itself is compiled x86 (no lua/ini knob for behavior); the
   editable surfaces ranked: creatures.dat series (proven) → .ecl redirect
   (new) → entitiesmp.dll binary patch (SetDefaultProperties@CNpcX /
   state handlers) → leveldata NpcSpawn (what spawns, not how it fights).

### WHAT WORKED (keep doing)
1. **Fetch FIRST, then ask what changed** (`git fetch && git log
   HEAD..origin/main --name-status`): the "nuevos datos" were 643 added
   files; analyzing only those honored the golden rule and surfaced the
   classes/ folder immediately.
2. **Verify a redirector's targets against the binary**: cat'ing the .ecl
   gave the class list; cross-checking against the export dump found the 47
   dead classes in seconds — the exact trap a blind swap would hit.
3. **Stash-pull-reapply instead of force-anything**: local WIP (my §6.7) +
   the user's 5-commit push touched the same files; `git stash push -u` →
   pull → re-apply my section onto HIS CACHE.md version kept both histories
   intact. Never overwrite a pushed checkpoint.

### WHAT FAILED / WATCH OUT
1. `rg -h` printed ripgrep's help (it means help in rg, not "no filename" as
   in grep) — use `-I`/`--no-filename` when concatenating cat output. My first
   "variety of Package:" pass was garbage output.
2. Mangled-name checks must match the REAL pattern (`CName@@` in method
   symbols / `CName_DLLClass` for registrations); my first probe with a
   triple-`@` reported everything "missing" — a wrong test can look like a
   discovery. Always sanity-check ONE known-good case first (CNpcNak1).

---

## Session 2026-12-01 — AmyRose puppet-grip buff (v1 shipped)

### GOAL
Give the character "AmyRose" a grip (hold attack) buff: +50% range, wider fan
cone, vertical grip (grabbing a jumping target from below), applied through the
server relay so it works even when attacker/victim simulations disagree.

### WHAT WORKED (keep doing this)

1. **Read the wire protocol before writing any patcher code.** Decompile
   `GameplayPeerDatagramCodec` (ilspycmd) and `EntitiesMP.dll` (capstone) gave
   the EXACT byte offsets. The grip range travels INSIDE the request packet
   (`MaximumDistance`), and the VICTIM validates against the value FROM THE
   PACKET — that's why rewriting it in the relay is enough. No client patch
   needed.

2. **Helper-as-normal-C# + dnlib type fusion.** Writing IL by hand for complex
   logic = disaster (first patcher attempt was unfixable). Instead: compile the
   logic with Roslyn (valid IL guaranteed), then CLONE the type into the target
   DLL with dnlib: clone methods, remap branch targets BY INDEX, rebind
   self-references by name. Worked first try after the null-sig guards.

3. **Tiny 4-instruction hooks.** `ldloc sender; ldloc arr; call Apply; stloc arr`
   right after the byte[] materializes. In `RelayToField` the packet was a
   PARAMETER (ldarg.2), so the hook rewrote the param with `starg.s` BEFORE the
   two `op_Implicit` span conversions — both consumers then see the new array.

4. **Test ladder**: (a) unit tests against the real assembly via reflection,
   (b) joint load test, (c) smoke test with real MariaDB + full schema import,
   (d) E2E synthetic datagram to the LIVE server port. The E2E step is what
   caught the assembly-load failure that (a)+(b) missed. ALWAYS run all four.

5. **Full-stack local test env**: `mariadb-install-db` + `mariadbd --skip-grant-tables`
   on port 3307, import `database/rixgames-base.sql` (127 tables), point
   worldserver.ini `[DB]` at it, `export RAKION_ITEMS925=.../client-data/items.dat`
   → the World boots 100% ("World listo", 4945 items, 300 quests).

### WHAT FAILED (never do this again)

1. **Recompiling the decompiled project.** ilspycmd output has 722 errors
   (CS0737 state-machine private MoveNext, CS8050 property initializers, static
   `Nullable` types, ConfiguredTaskAwaiter CS0246...). Decompilation is for
   READING ONLY. Patch the original DLL.

2. **External satellite DLL for the hook target.** Injected MemberRef to a
   `RakionGripHelper.dll` next to the exe: unit tests passed, joint load
   passed, but the LIVE server threw `Could not load file or assembly
   'RakionGripHelper'` when the JIT first needed it (lazy resolution at first
   call, and the host ignores the deps.json runtime entry for lazily-loaded
   satellites in this shape). FIX: fuse the type into the main assembly. This
   is now a HARD RULE: **injected hooks must call types that live inside the
   patched assembly.**

3. **Roslyn references from the shared framework** (`shared/Microsoft.NETCore.
   App/...`) → `error CS0518: Predefined type 'System.Object' is not defined`.
   Those are facades. Use the REF PACK: `packs/Microsoft.NETCore.App.Ref/
   9.0.23/ref/net9.0/`.

4. **Trusting my own hex↔decimal conversions.** I wrote "0x82CC (33548)" —
   wrong: 33548 = 0x830C and 0x82CC = 33484. The tests wrote the hex, the
   helper used the decimal, nothing matched, and the rewriter silently passed
   packets through. RULE: **constants in tests and code must come from ONE
   source** (the decompiled codec: `EntityEventType = 33548`), and when a test
   fails "unexpectedly", dump the actual bytes before touching logic.

5. **Test bug class: byte-ranges vs byte-lists.** `SameExcept(a,b, 27, 31)`
   ignored two BYTES, but the rewrite changes two 4-byte FLOATS. Compare
   ranges, not offsets. Also: clone your original BEFORE the first call, not
   after reusing the array in another test.

6. **ldfld operands are IField, not IMethod.** My anchor search matched only
   `IMethod` names, so `ldfld HandlerContext::User` never matched. In dnlib,
   match BOTH: `(Ldfld && operand is IField f && f.Name=="User")` OR
   `(Callvirt && operand is IMethod m && m.Name=="get_User")`.

7. **Short stloc opcodes.** `stloc.0/1/2/3` have NO operand. Searching only
   for `Stloc/Stloc_S` (with Local operands) misses them. Resolve short forms
   via `body.Variables[n]`.

8. **SDK version vs tool version**: `ilspycmd` latest (11.2) refused to install
   on SDK 9 ("Format version is higher than supported"). Installing SDK 10
   alongside fixed it. And `ilspycmd -lv Embedded` is invalid — drop the flag.

### RAKION-SPECIFIC KNOWLEDGE GAINED

- The v925 client runs the Serious Sam engine; ALL combat is simulated on
  clients, server only relays. `EntitiesMP.dll` exports the full combat class
  list (7052 symbols) — grip chain: `HoldAttack → ERequestHoldAttack →
  CheckHoldAttack (victim) → EHoldAttack → ExecuteHoldAttack`. Grip failure
  under lag = victim's step-5 distance check (see CACHE.md §3.4).
- Two wire formats for the same event: full UDP datagram vs tunnel body
  (bytes 2..6 stripped). Route byte must be 1..4 or 6..7 or `TryParseEntityEvent`
  rejects the packet SILENTLY (no log) — that cost me 20 minutes in the E2E test.
- `ForceTunneling=1` (repo default): ALL player gameplay goes through TCP ops
  86/87, NOT the UDP relay. Hooking only the UDP path would have been a no-op
  in production. ALWAYS hook both paths.
- `ProcessBotTelemetry`/`BotTelemetryDatagram` = bot engine only (server-side
  bots). Don't hook for player features.
- No CRC/checksum on player gameplay datagrams → in-flight rewrite is safe.
  (`Engine925Datagram.Seal` CRC+crypto is bot-UDP only.)
- Grip `Argument` = cos(half-angle). Original ≈ cos(45°)=0.7071 (narrow fan).
  0 = ±90°, -1 = 360°. The victim's distance check is 3D, so "grip from below
  a jumping target" needs a wide fan, not a distance change.
- Client MD5 is enforced (`huellas-v925.txt`, `EnforceMD5`) — any client-side
  file change (perla XML etc.) needs a new approved hash or EnforceMD5=0.
- Server DB credentials also live in `config/servidor.json` (Servidor.exe) AND
  `config/worldserver.ini` (World) — keep both in sync when moving DBs.

### PROCESS RULES FROM THE USER (golden rules — always follow)

1. ALWAYS `git fetch`/fresh-clone the repo at the start of every task, no
   matter what.
2. The deliverable zip carries ONLY modified/created files — never untouched
   files, and never without CACHE.md + LEARNING.md.
3. Re-analyze only files recently edited (by me in a previous session, or
   recently in git history); don't re-derive the whole world from scratch.
4. Keep CACHE.md (where things are, what they do, how they connect) updated at
   all times — it is the cross-session memory.
5. Keep LEARNING.md updated with every lesson (this file).
6. TEST TO THE MAXIMUM before declaring done: unit tests, load tests, smoke
   tests, E2E with a live server; re-open every file I modified to check it
   isn't broken. (This session: 14/14 unit + smoke + E2E passed. The E2E
   caught a real bug the others missed.)
7. Every new fact about this Rakion server goes into CACHE.md §"knowledge".
8. *(S22/S23)* Verification of any DLL/data edit = disassembly of every
   copied instruction + emulation; "it loads" is never proof of "it works".
9. *(S23)* Every hand-off ships a LEEME: what happened, the cause, the fix,
   install steps, the rollback MD5, and what to do if it fails.
10. *(S24, user's new rule)* THE DICTIONARY RULE: every decompiled/identified
    fact (hex, IDs, names, offsets, wire formats) lives in machine-extracted
    TXT dictionaries — `scripts/generar_diccionarios.py` regenerates them
    straight from the binaries (entitiesmp.dll exports, .ecl manifests,
    creaturelist, items.dat, creatures.dat) into `DICCIONARIO-CLASES-DLL.txt`
    / `DICCIONARIO-ECL.txt` / `DICCIONARIO-ENTIDADES.txt` /
    `DICCIONARIO-HEX.txt` at the repo root. Nothing hand-typed: they are the
    100%-precise control dictionary, they ship in every zip, and they are
    REGENERATED after any DLL/data change so the control never drifts from
    reality.

### DELIVERED THIS SESSION (v1)

- `services/World/RakionWorldServer.dll` — patched: fused
  `GripRequestRewriter` type + 3 relay hooks (UDP + tunnel×2).
- `config/worldserver.ini` — new `[AmyRoseGrip]` section (documented).
- `CACHE.md` / `LEARNING.md` (this pair).
- Pending (not forgotten, needs client-side work): pearl 6s (RECETA B), see
  CACHE.md §8.

---

## Session 2026-12-02 — handoff verification of v1 → found + fixed a REAL latent bug (v1.1)

### GOAL
Fresh session: re-clone the repo (golden rule #1), verify the shipped v1 grip
patch end-to-end (golden rule #6), update CACHE/LEARNING.

### WHAT I FOUND (the important part)

The v1.0 DLL shipped in commit eadb844 could NOT execute the grip chain:
`Apply` threw `FileNotFoundException('RakionGripHelper')` at first call. Root
cause: the type fusion rebound BODY operands but left METHOD SIGNATURES
(return types, param types, locals) and the `_settings` FIELD DECLARATION
(leaf TypeRef inside the `volatile` modreq wrapper) pointing at TypeRefs
scoped to the dead external satellite. The v1.0 tests passed because they
never exercised the real chain in the real assembly: the E2E datagram drop
happens in the relay's early auth check and lobby traffic never reaches
`RelayToField`. Fixed with a module-wide signature rebind patcher (v1.1) and
verified through 5 levels (structural, deepscan, reflection battery, smoke
boot with live MariaDB, live UDP E2E) — see CACHE.md §6.1.

### WHAT WORKED (keep doing this)

1. **Verify handoffs functionally, not structurally.** Byte scans + IL dumps
   all looked "clean-ish", but the FIRST functional reflection test
   (`LoadSettings.Invoke`) exposed the dead-assembly load instantly. For any
   injected code, ALWAYS run the real chain via reflection against the real
   assembly before calling a patch shipped.
2. **Invoke in PRODUCTION ORDER.** Testing `Apply` first (as the hooks call
   it), then the internals, pinpointed which stage threw.
3. **Stage-by-stage diagnosis.** GetCharName ✓ / get_Current ✗ localized the
   bug to one method immediately.
4. **Baseline before attribution.** First E2E "died right after the
   datagrams" — looked like a datagram crash. Baseline run WITHOUT datagrams
   also died → the killer was `setsid` (sandbox silently reaps detached
   sessions ~15-40s in), NOT my code. Plain `( cmd & )` subshell launches
   survive. ALWAYS re-run the no-action baseline before blaming the action.
5. **dnlib writer prunes orphan metadata.** After rebinding all references,
   the dead AssemblyRef/TypeRef rows disappeared on write — no manual
   metadata table surgery needed.
6. **Portable MariaDB without root works well** (apt download + dpkg -x, see
   CACHE.md §9) — full 127-table import in 0.1s, identical boot to baseline.

### WHAT FAILED (never do this again)

1. **Shipping a fused type without scanning signatures + field decls.**
   dnlib fusion guides focus on body operand rebinding; that is NOT enough.
   Required: sig rets, sig params, locals, field decl sigs (incl. modreq
   wrappers), plus the body operands. Then run the exhaustive scanner
   (`scripts/deepscan_assembly.cs` — it checks base types, interfaces,
   property/event sigs, generic constraints, custom attrs, every operand
   shape).
2. **My first scan missed nested-scope refs.** A TypeRef scoped by ANOTHER
   TypeRef (nested types!) does NOT match "DeclaringType.ResolutionScope is
   AssemblyRef" — must walk the scope chain TRANSITIVELY. Same for field sigs
   inside modreq wrappers: `ToTypeDefOrRef()` digs through the modreq and
   resolves by name, HIDING the bad leaf ref — walk the TypeSig tree
   (`sig.Next`) and compare leaf TypeRefs by identity instead.
3. **dnlib API names cost me three compile cycles:** modifier sig classes are
   `CModReqdSig`/`CModOptSig` (not ModReqSig); `MemberRef` implements BOTH
   `IMethod` and `IField` (disambiguate with `IsFieldRef` FIRST, else field
   loads match as method calls); `MemberRef.FieldType` doesn't exist
   (`FieldSig?.Type`).
4. **Hex↔decimal from memory is STILL a trap** (2nd session in a row): the
   old chat notes said "26279945 = 0x01920209" — WRONG (that's 26345993);
   26279945 = **0x01910009**. The user corrected me mid-session that the
   EventId bug "was already solved" — and they were right: the DECIMAL in the
   shipped artifacts was always correct. Compute hex from decimal with code,
   always.
5. **`&` precedence in Bash tool commands**: `A && B & C` backgrounds the
   whole `A && B` chain and runs `C` immediately in the OLD cwd — broke my
   launcher twice. Use a launcher script + `( script & )` subshell.

### RAKION-SPECIFIC KNOWLEDGE GAINED (see CACHE.md §6 for the full version)

- The fused helper reads settings from `CWD/worldserver.ini` ONLY; production
  CWD is the repo root (servidor.ps1 `WorkingDirectory=$Here`), so the
  `[AmyRoseGrip]` section in `config/worldserver.ini` is DECORATIVE — the
  helper silently uses hardcoded defaults (which today match: 1.5 / 0.0 /
  AmyRose / enabled).
- The INI mini-parser is section-agnostic and LAST-match-wins — keys must be
  globally unique; `Enabled=` appears 6x in worldserver.ini and today's last
  one ([Clan]=1) coincidentally keeps the buff enabled.
- `AllowVerticalGrip` is parsed nowhere — vertical gripping comes from
  `FanCosine <= 0`.
- `Rewrite` is defensively CLONING (`Array.Clone()`) before writing grip
  packets — the original buffer is never mutated (my "in-place" expectation
  was wrong; the hooks consume the RETURN value, so this is correct).
- The relay's unauthenticated-datagram drop happens EARLY (before the grip
  hook matters for unauthenticated senders) — a UDP probe E2E proves the
  datagram path runs without exceptions, but only a REAL in-game session (or
  the reflection battery) proves the rewrite semantics.

### DELIVERED THIS SESSION (v1.1)

- `services/World/RakionWorldServer.dll` — REPAIRED: 15 signature/field
  references rebound to the local fused types; dead RakionGripHelper
  AssemblyRef pruned by the writer. Verified: structural + deepscan + full
  reflection battery (both wire formats, negative cases, defaults AND real
  INI) + smoke boot (127-table MariaDB, "World listo") + live UDP E2E
  (5 datagrams processed, process alive).
- `CACHE.md` — §5 rewritten (complete rebind checklist), §6 corrected and
  extended (real settings behavior, defensive clone), new §6.1 (bug +
  fix + verification ladder), §8/§9 updated (v1.2 TODO, test assets).
- `LEARNING.md` — this entry.
- Zip contains ONLY: the repaired DLL + CACHE.md + LEARNING.md (golden
  rule #2).

---

## Session 2026-12-02 (later) — the bead guard (v1.2): reverse-engineering EBead, fusion lesson #2

### GOAL
User asks: (1) the "perla" is the BEAD that repels other players' attacks —
make it more powerful for AmyRose (the standing rule), configurable; (2) the
v1.1 CWD/INI trap ("I don't even know where that cwd is") must become
configurable. User supplied the key clue: `16001.lua` (BeadButtonLimitTime).

### WHAT I FOUND (the investigation)
- The beads are items 16001-16010 (iteminfo type 17, cash shop; names live in
  items.dat client-side): 16001-04 = Basic/Range/Special/Grip attack Bead
  ("Can repel any attacks by clicking keys Guard + Enemy direction — must get
  the correct timing" = a timed parry), 16005-10 = stat beads.
- EntitiesMP.dll: `CPlayer::Bead()` (button), `CPlayer::SetBead(attacker,
  DamageType)` (on hit → sends `EBead` id 0x019A0019=26869785 to the ATTACKER),
  `ESpawnBead` =26869786 (decimals corrected in v1.5; old notes had
  26961497/26961498); event registry table in .data pairs (id, factory).
- **EBead has an EMPTY wire payload**: GetSizeOf()=8 = [vtable 4][base event
  id u32 4], zero own fields. The "float stored at object+4" in SetBead was a
  compiler stack temp written BEFORE the ctor — the base ctor overwrites +4
  with the event id. Corollary: wire payload = GetSizeOf() − 8 for every
  CEntityEvent subclass (grip request: 24−8=16 ✓ server-verified).
- Therefore the parry knockback CANNOT be boosted server-side (each client
  computes it locally from its own items.dat). The boostable thing on the wire
  is **PlayerDamage** (EventId 26279947, payload 40: victimSeat/damageType/
  motionType/reserved/HP@+8/AP@+12/2 vectors) — the attacker's client sends
  it and the victim's client APPLIES those values from the packet (same trust
  model as the grip). v1.2 bead guard = multiply HP/AP for the configured
  character. `TryParsePlayerDamage` exists in the server but is NEVER called
  → rewriting is invisible to the server itself.
- PE import-table parsing of EntitiesMP.dll resolved the bound thunks
  (`call [0x354be2a0]` = `CEntity::SendEvent(CEntityEvent const&, int)` etc.)
  — Engine.dll exports them by name. Static analysis of this client needs
  that trick when the real code lives in another module.
- ClientSession (C#): CharName/FieldId are PROPERTIES but **FieldSeat is a
  FIELD** — reflection plans must try both (`GetProperty` AND `GetField`).

### WHAT FAILED (never do this again)
1. **Fusion lesson #2 — dnlib Importer + ToTypeSig() breaks value types.** My
   v1.2 patcher "improved" on the v1.0 approach by importing every system
   type: `Importer.Import(tdr).ToTypeSig()` produced a CLASS sig for
   `System.ValueTuple`2` → `TypeLoadException ... value type mismatch` at
   first Apply JIT. The v1.0-proven approach is MINIMAL-TOUCH: carry
   system/foreign sigs and operands over AS-IS (donor and target share the
   same corelib identity) and rebind ONLY donor-SELF references, rebuilding a
   sig tree ONLY if it contains a donor-self leaf (SigContainsSelf guard).
   AGAIN: functional reflection tests catch this, structure checks do not.
2. **Anchor matching must accept short opcode forms**: `stloc.2`/`ldloc.1` are
   `Stloc_2`/`Ldloc_1` opcodes with NULL operands — my first anchor checker
   required `Stloc`+Local operand and failed. Handle every form.
3. **Test expectations are code too** — 3 of my first FuncTest12 failures were
   bugs in the TEST (wrong reference compared; hardcoded 150 where the mode
   multiplies by 2.0; zero-MaxDist grip still rewrites the fan into a clone —
   that is v1.1 semantics, not a passthrough).
4. Sandbox again lost `/home/z/.dotnet/tools` (reinstall ilspycmd 8.2.0.7535,
   and it needs `DOTNET_ROOT` exported; the latest tool version wants SDK 10).

### WHAT WORKED (keep doing this)
1. **The user's clue unblocked the whole session**: 16001.lua → items.dat
   names → EntitiesMP classes → event ids. Ask for/share client files —
   they answer questions static analysis of the server never could.
2. **Diff the pristine vs patched DLL to recover hook positions** (HookDiff):
   the v1.2 patcher re-injected at the EXACT v1.1 positions (verified equal
   by the structural checker) instead of trusting old notes.
3. **Rebuild from pristine (git initial commit) instead of stacking patches**
   on the v1.1 DLL — one clean fusion, one clean anchor validation, no
   legacy type left behind.
4. Process-isolated scenario tests for process-cached settings (one mode per
   process; the runner script asserts each exit code).
5. The full ladder again ALL GREEN: structure (21 checks), deepscan, 7-scenario
   FuncTest12, smoke boot (127-table MariaDB), live UDP E2E.

### DELIVERED (v1.2)
- `services/World/RakionWorldServer.dll` — rebuilt: `AmyRoseEnhancer`
  (grip buff v1.1 semantics + bead guard) fused, same 3 hooks at identical
  positions; MD5 049744763a0714e465bba5bfb2c6c119.
- `config/worldserver.ini` — new `[AmyRoseBead]` section (Enabled /
  CharacterName / DamageFactor=0.25); settings NOW section-aware,
  first-match-wins, and resolved from $RAKION_WORLD_INI → CWD/worldserver.ini
  → CWD/config/worldserver.ini → assembly dir → ../../config/ (the production
  layout finally reads the real config).
- `CACHE.md` (§4 beads, §6/6.2 v1.2, §7 MariaDB/ilspycmd commands, §8/§9) and
  this entry. Zip contains ONLY: the DLL, the INI, CACHE.md, LEARNING.md.

---

## Session 2026-12-02 (later still) — v1.3: the bead PARRY (the user's real ask) + reflect

### GOAL
User clarified what the bead complaint really was: "cuando ejecuto la defensa
para ejecutar el bead solo dura unos instantes" — the CLIENT parry window
(Guard + enemy direction, "must get the correct timing") is too short. They
want it ALWAYS ACTIVE while Guard+direction is HELD (Shift alone = normal
block). Second request: creature speed should improve with level (today only
HP/reaction improve).

### WHAT I FOUND
1. **The parry window is client Lua, one loose file**: `scripts/item/16001.lua`
   — ONE file holding all ten Bead16001..16010 tables with
   `BeadButtonLimitTime = 0.2` (0.2 SECONDS = "unos instantes"). items.dat's
   10 bead records all reference `Scripts\item\16001.lua`. Fix = plain text
   edit (raised to 30.0). The client is OURS (rix.exe + entitiesmp.dll + the
   whole `datos de rakion` folder ship from this repo) — no binary patching.
2. **The server can SEE the guard state**: relayed action datagrams carry the
   current normal animation — type 785 (animation change; full 10/12 B:
   [6]=seat [8]=kind [9]=anim; tunneled 5/7 B: [2]=seat [3]=kind [4]=anim,
   literally `{0x0311, seat, kind, anim}` per Tunnel925Bodies), type 783
   periodic sync (AnimatorValue @ [10]/[5] IS the current animation — proven
   by BotMovement.SynthesizeKeystate writing Stand=1), type 778 moves
   (keep-alive only). PlayerNormalAnimation: 17 Guard, 18 StruckGuard,
   19-26 Guard+direction — exactly the "Shift only" vs "Guard+direction"
   distinction the user described.
3. **Reflect injection is safe and cheap**: the tunnel body carries NO
   sequence, and ClientSession.SendMessage(87, [u16 len][body]) is the same
   call the relay itself makes (SendBotGameplay uses it from the UDP thread).
   The synthesized PlayerDamage (victim↔attacker seats swapped, payload
   victimId = attacker seat, HP/AP = reflect%) is byte-identical in shape to
   what a real bead repel produces — the attacker's client MUST apply it
   (that's how the real item works).
4. **creatures.dat structure**: 160 creatures × 21 series × 99 u32; s01 =
   the exp curve (the ONLY series the server reads, via RAKION_CREATURES925);
   s13 = a CONSTANT float per creature over all 99 levels (Nak 4.0, Panzer
   2.0, CrossBow 5.0, LongBow 5.5, IceWind 3.0, Nak2/3/4 = 2.0/3.0/1.0) —
   consistent with a movement period (lower = faster). This IS the "speed
   never improves with level" observation. NOT shipped: unverified whether
   the engine reads s13 for real movement or it is creature-book UI data
   (CConstCreatureBookData exists in EntitiesMP.dll).
5. The earlier "16001" hot tip resolved fully: 16001 = the Basic attack Bead
   item (client items.dat tooltip "the 25% damage to creature, Probability
   5%" + the shared Lua). DB iteminfo has 16001-16010 (type 17) but NO
   stage_equipment_effect rows — the beads' effect is 100% client-side
   (that's why the server-side path needed its own implementation).

### WHAT WORKED (keep doing this)
1. **Asking "what did the user actually mean" before building**: the v1.2
   flat reduction was NOT the ask — the ask was the WINDOW. A 5-line
   clarification beats shipping the wrong feature twice.
2. **The harness clone**: copying work/verify/v12 → work/v13 (HelperSource +
   donor-agnostic Patcher + Verify + FuncTest) made the v1.3 build a ~1h
   exercise instead of a day. Keep the harness donor-agnostic (it fuses
   WHATEVER AmyRoseEnhancer the donor DLL contains).
3. **Donor-comparison verification** (Verify13 compares the fused type's
   method/field NAME SETS against the donor) instead of hardcoded counts —
   robust against adding methods; catches missing/duplicated members.
4. **FakeSession grew SendMessage + UsesTunneling recorders** — the reflect
   path (op 87 frame) is now asserted field-by-field, not just "no crash".
5. **Conservative state machine for the guard tracking**: 785-Normal is
   authoritative; 783-sync is trusted ONLY for the guard family 17-26 (a
   stray "Stand" sync cannot clear a known guard state); Attack kind CLEARS
   (guard is released to attack); StruckGuard (18) keeps the parry alive so
   multi-hit combos don't drop the parry mid-combo.

### WHAT FAILED (never do this again)
1. **AliveMs=1 is untestable via reflection** (invoke overhead alone exceeds
   1 ms): the first "fresh" case failed. Test time-based logic with a
   threshold comfortably above the harness overhead (150 ms + 250 ms sleep).
2. **The pristine DLL is NOT in git history** — the repo's committed DLLs
   (eadb844 etc.) are dnlib-rewritten artifacts; the TRUE pristine
   (3,497,472 B, the one whose RelayToField matches the patcher anchors)
   lives at `work/v12/RakionWorldServer.pristine.dll` (extracted from commit
   3613034). NEVER assume "the previous commit's DLL" is the pristine.
3. Background `nohup` processes do not survive between Bash tool calls in
   this sandbox (the decomp died twice) — run long jobs in the FOREGROUND
   with a timeout, or list/decompile single types (`ilspycmd -l c`, `-t Foo`).

### DELIVERED (v1.3)
- `services/World/RakionWorldServer.dll` — rebuilt: AmyRoseEnhancer v1.3
  (grip + PARRY-GATED bead: guard-state tracking from 785/783/778 datagrams,
  DamageFactor reduce + ReflectPercent reflect-injection via op 87 while
  Guard+direction is held) fused at the same 3 anchors.
- `config/worldserver.ini` — `[AmyRoseBead]` v1.3 keys: Enabled /
  CharacterName / RequireDirection / AliveMs / DamageFactor / ReflectPercent.
- `datos de rakion/scripts/item/16001.lua` — BeadButtonLimitTime 0.2 → 30.0
  ×10 (client-side parry window for EVERYONE's beads).
- `CACHE.md` (§4/§6/§6.3/§8/§9) + this entry. Zip contains ONLY the 5 files.
- Verification ladder ALL GREEN: Verify13 (donor-set + 3 hooks @133/36/47 +
  constants + volatile + no donor refs), DeepScan clean, FuncTest13 8
  scenarios ALL PASS (~100 checks incl. field-by-field reflect frames),
  smoke boot "World listo" 0 exceptions, live UDP E2E 5 datagrams processed.
- NOT shipped (needs verification first): creature speed per level
  (creatures.dat s13 series — next step: RE NpcNak/CEnemyBase stat
  application in entitiesmp.dll).

---

## Session 2026-12-02 (latest) — v1.4: reflect 30 s window, projectile parry, Diablo ramp

### GOAL
User's four points: (1) "if I distribute the client, everyone gets that parry,
right?" — architecture confirmation; (2) AmyRose's REFLECT should last "esos
30 seg" (like the client bead button) and must NOT be something others get
from the distributed client; (3) the parry bead should also work against
PROJECTILES ("make the projectile turn against the enemy — damage him, never
allies or herself"); (4) Diablo attack speed should reach a max of 0.9 at
Lv99 (all 4 Diablos).

### ANSWERS / FINDINGS
1. **Client vs server split (the architecture answer)**: a CLIENT change
   (16001.lua, creatures.dat) applies to EVERYONE who runs the distributed
   client — and each edited client needs its fingerprint approved
   (`./servidor.ps1 approve-fingerprint`) or login is rejected. A SERVER
   change applies per-character ([AmyRoseBead] CharacterName). That is why
   the 30 s parry WINDOW is client (everyone's beads) but the reflect BUFF is
   server (only the configured character) — exactly what the user wanted.
2. **The reflect is now a limited buff**: ReflectWindowMs (default 30000).
   First parried hit arms it; expiry reverts to normal blocking until the
   guard is released and re-held (TrackAnimations clears the armed state on
   any non-guard animation or Attack kind). 0 = v1.3 always-on.
3. **Projectiles ride the same wire event**: ONE damage class in the client
   (EPlayerDamage; applied via CPlayer::ApplyReceiveDamage) — melee, arrows,
   fireballs, shurikens all send PlayerDamage 26279947 with just a different
   damageType byte @+23 (the beads 16001-16004 = Basic/Range/Special/Grip are
   that byte). The v1.3 guard was already type-agnostic → projectiles were
   COVERED; v1.4 adds the proof battery (range-damage scenario, type
   preserved in the reflect frame, reflect goes to the SHOOTER's session).
4. **creatures.dat IS live engine data** (the §6.3 doubt resolved):
   `ReadNpcDataFromFile` → loader @0x3A9410 opens `DataSetup\Creatures.dat`,
   parses per NPC (stride 8316 = 21 series × 99 levels × u32) into an
   NPCData array; `CNpcBase::GetNpcData` (1355 call sites) hands entities
   their per-level stats; the init stat-copy maps series F5-F12+G15 →
   entity+0x56c-0x58c/+0x7e0. Series F13 (per-level struct +0x44) is the
   ONLY field consumed outside that copy — read by CNpcBase::CreateNpcWatcher
   (and NpcSoulCannon4::SetDefaultProperties) as a float for the NPC's
   targeting/attack watcher, CONSTANT per level for every creature (Diablo
   2.0, Nak 4.0, CrossBow 5.0...) = the user's "speed never improves".
   F14 (+0x48) is never read (dead data). Shipped: linear F13 ramp for
   blocks 147-150 (the 4 Diablos), 2.0 → 0.9 @ Lv99, only those 1568 bytes
   changed, both copies kept identical, server exp-parse still valid.

### WHAT WORKED (keep doing this)
1. **capstone xref scanning on the symbolized client**: dump ALL 7052 export
   names once (`/tmp/exports_all.txt`), then scan .text for `E8` rel32 calls
   to a target (1355 GetNpcData sites) or `69` imul-by-imm32 (0x84/0x3710)
   and label each site with the nearest export above it — turned a hopeless
   "who consumes this field" question into a table.
2. **String xrefs beat guessing field names**: the stat-name cluster
   ("MaxCP/Speed/AttackSpeed/AP/HP/CHit/Hit1-4") lives in .rdata; searching
   .text+.data for the 4-byte addresses of those strings exposed the
   creature-book parser (a Lua/XML binding with the per-level struct field
   order) — no hex-dump archaeology needed.
3. **Args-driven harness reuse**: the v13 Patcher/Verify13/DeepScan are
   donor- and path-agnostic — v1.4 needed ZERO new infrastructure, only a
   new donor + a new FuncTest. Keep every tool args-driven.
4. **Time-based logic tested with tiny windows**: ReflectWindowMs=1 + sleep
   20 ms proves arm → expire → re-arm deterministically (the v1.3 lesson
   about AliveMs=1 being untestable applied: 1 ms window + 20 ms sleep is
   comfortably above harness overhead).
5. **Edit + validate data files with a script that proves its own blast
   radius**: the creatures.dat editor asserts the F13 base is exactly 2.0
   BEFORE editing, re-parses the server's exp curves AFTER, and lists every
   changed byte to prove nothing outside the 4 Diablo F13 series moved.

### WHAT FAILED (never do this again)
1. **4 test-expectation bugs again** (INI said AliveMs=5000, CheckSettings
   expected 2000) — same class as v1.2 lesson #3: when a battery fails only
   in settings checks, read the scenario INI before touching the helper.
2. **My first two "function start" heuristics failed** (prologue scan landed
   in a destructor; padding regions confuse RVA math) — instead of hunting
   function starts, disassemble the KNOWN call site and read the repeating
   template directly (call → fld → fstp).
3. **The automated loader field-map script mislabelled readers** (it grabbed
   the first call AFTER the lea, which for encrypted fields is the STORE
   helper, not the file READ) — raw disassembly of the loop beats a clever
   parser when only 24 fields matter.

### DELIVERED (v1.4)
- `services/World/RakionWorldServer.dll` — v1.4 (AmyRoseEnhancer + reflect
  window `_reflectUntil` + `BeadReflectWindowMs`), same 3 anchors
  (133/36/47), MD5 d49ec6f844cc92e2aa2bca5b9d2f76dc.
- `config/worldserver.ini` — [AmyRoseBead] ReflectWindowMs=30000 (documented)
  + projectile semantics documented.
- `client-data/creatures.dat` + `datos de rakion/datasetup/creatures.dat` —
  the 4 Diablos' F13 ramp 2.0 → 0.9 @ Lv99 (identical copies).
- `CACHE.md` (§6.4, §6.3 resolution, §8, §9) + this entry.
- Verification ladder ALL GREEN: Verify13 donor-set (22 m/25 f + 11 nested),
  DeepScan 0 hits, FuncTest14 12 scenarios ALL PASS, smoke boot "World
  listo" 0 exceptions, live UDP E2E (4× descartado, process alive).
- Zip carries ONLY: the DLL, worldserver.ini, both creatures.dat copies,
  CACHE.md, LEARNING.md.

---

## v1.5 — server-enforced bead exclusivity (2026-12-02)

### WHY
The user realized the v1.3 client-side fix (16001.lua
BeadButtonLimitTime 0.2 → 30.0, shipped in the DISTRIBUTED client) gives
EVERY player a 30 s vanilla bead stance ("si toco a este me parreará
siempre"); the design was always "los 30 seg únicamente para Amy". They
asked: server validation, or a special 9999999999-time bead item / client
DLL injector? Server validation WINS: 16001.lua is a plain text file any
player can edit (client-side exclusivity is impossible in principle), and
the vanilla repel numbers never even transit the server (EBead/ESpawnBead
have EMPTY payloads) — the server can only PASS or KILL the event, which
is exactly what the gate does.

### LEARNED (keep doing this)
1. **The event registry table in .data is the authority for wire ids**:
   [id u32][factory ptr u32] pairs (scripts/find_table_start.py walks it;
   EBead=0x019A0019=26869785 @factory RVA 0x26AAB0, ESpawnBead=0x019A001A
   =26869786 @0x26AB20). The OLD notes' decimal 26961497 was a bad hand
   conversion of the same hex — ALWAYS re-derive decimals from the binary,
   never trust a hand-converted constant (Verify15 now pins both).
2. **GetSizeOf() includes the 8-byte [EventId][len] wire header**: ERequest-
   HoldAttack GetSizeOf=0x18 ↔ server payloadLen 16; EBead/ESpawnBead
   GetSizeOf=8 ⇒ wire payloadLen 0 (packet 19 B full / 14 B tunneled). The
   server codec's `packet.Length == 19 + num` exact-length rule confirms it.
3. **vtable adjacency proves shared transport**: EHoldAttack/EBead/
   ESpawnBead vtables sit in the same .rdata block (0x50A330/0x50A380/
   0x50A394) — same base class, same send machinery as the grip events we
   already relayed, so EBead rides EntityEvent 33548 without new plumbing.
4. **Defang > drop**: rewriting the EventId to 0xFFFFFFFF (unknown to every
   client event factory) keeps the packet length and every other byte
   identical — nothing downstream can choke, the relay needs no drop path,
   and re-running Apply on a defanged packet is a no-op (idempotent across
   the 3 hook sites).
5. **Deny-by-default for unknown senders**: the gate defangs EBeads from
   sessions with no name/FieldId — an unauthenticated source can never keep
   a vanilla bead alive.
6. **Time-based gate = the vanilla skill**: arm the window on guard-family
   ENTRY (kind=0 change into 17-26, or trusted 783 sync entering the
   family), do NOT re-arm on family-internal moves (holding ≠ re-pressing).
   200 ms default = the original 0.2 s game, re-press = a fresh timed
   parry, exactly like pre-mod Rakion.

### WHAT FAILED (never do this again)
1. **Test-state bleed**: one battery check assumed "no guard" but an
   EARLIER section had left Amy guarding within AliveMs (2000 ms) — the
   "passthrough" assertion failed in exactly the 3 gate modes (and passed
   with the gate off, which misdirected suspicion to the gate). Fix the
   assertion source: either reset the state (ANIM_STAND) or assert BOTH
   sides (still-guarding reduces + releases passes). The accidental check
   was actually a FREE coexistence proof: gate active AND her v1.3/v1.4
   server guard still reduces + reflects.
2. **Graceful SIGINT shutdown needs the stdin holder gone**: `sleep 60 |
   dotnet ...` keeps stdin open — SIGINT within the window does not stop
   the process in time; verify with pgrep and force-kill the leftover
   before starting another E2E (a live leftover silently eats port 40709).

### DELIVERED (v1.5)
- `services/World/RakionWorldServer.dll` — v1.5 (AmyRoseEnhancer + gate:
  `RewriteBeadGate`/`Defang`, `_guardArmedAt`, `EBeadEventId`/
  `ESpawnBeadEventId`/`DefangedEventId`, setting `BeadOthersParryLimitMs`),
  same 3 anchors (133/36/47), donor 24 methods/29 fields + 12 nested.
- `config/worldserver.ini` — [AmyRoseBead] OthersParryLimitMs=200
  (documented: 200=vanilla, 0=dead for others, -1=gate off).
- `CACHE.md` (§4 decimal fix, §6 header, §6.5, §8, §9) + this entry.
- Verification ladder ALL GREEN: Verify15 (incl. EBead/ESpawnBead constants
  + `_guardArmedAt`), DeepScan 0 hits, FuncTest15 16 scenarios ALL PASS,
  smoke boot "World listo" 0 exceptions, live UDP E2E (grip + PlayerDamage
  + EBead + ESpawnBead all 0x830C-descartado, process alive).
- Zip carries ONLY: the DLL, worldserver.ini, CACHE.md, LEARNING.md.

---

## Session 2026-12-02 (latest) — v2.0: inventory auto-sync at char selection (the "no ir al inventario" fix)

### GOAL
User: "arreglar el sistema de sincronización para que los items y demás puedan
cargarse en la selección de personaje — no que me mande al puto inventario —
los datos ya sincronizan cuando entro al inventario pero quiero que sincronicen
en la selección de personaje, para no pasar por el inventario cada que inicio."
The repo already had TWO failed attempts (the PRIME opens the inventory panel AT
char-select; the DRESS sends 0xE7+0x31 that the client silently rejects).

### WHAT I FOUND (the client RE that explains EVERYTHING)
1. **rix.exe has a STATIC lobby-op dispatch table at .rdata 0x600970** indexed by
   wire op (0..359). Verified by content-matching ops 12/44/49 to their known
   handlers. This is now the fastest way to answer "how does the client handle
   op X" — dump table[X] and disassemble.
2. **op 44 (0x2C-ack) is the ONLY door to inventory data** — its handler
   (0x4272f0) parses the signature, DESTROYS the current screen object at
   [menu+0x1b4] and CREATES the inventory UI (0xda4 bytes) there. That is
   literally "te manda al inventario" — the PRIME's behavior, by design.
3. **ALL inventory-data write paths are gated on the menu state** ∈ {0x19
   Inventory, 0x1A Shop, 0x1B Enchant, 0x1D EventShop, 0x1E, 0x21 LetterBox}
   ("Move item. Not Invectory"): op-49 moves (0x42b110 via 0x42fa30), op-93
   record writes (0x412ee0), and the 0x40e2f0 write-record helper ALL ALSO
   dereference UI cell pointers from [menu+0x1b4] (0x5798c0 → [ui+0xc9c]
   chains, uiCell+0x1cc writes) — feeding item data while a non-inventory UI
   is the current screen would write through garbage pointers. The REAL 0xE7
   snapshot parse lives in the UI layer (handler-object arrays at [obj+0x16fc]);
   the net-table entries for 231/227 are orphan-watchdogs that reply ops 220/217.
4. **The inventory DATA MODEL is embedded in the net object at net+0x2c**
   (records at +0x92+slot*56, the same 56-B layout as the server's
   Shop925Writer) and PERSISTS across screen changes within a session — that's
   why the manual "open the inventory once" ritual fixed the whole session.
5. **The 0x0C char list carries NO equipment** in our reimplementation (the
   7-slot CharacterPreview is computed but never sent; ops 752/753 that could
   carry gear are BEYOND the client's dispatch table = dead server code).
6. **op 45 (0x2D leave-result, 0x4164e0):** WITH an active character it closes
   the current UI and CREATES THE CHANNEL LOBBY (0xc94, vtable 0x626974) — the
   same visual as the manual inventory close. Without one it leaves the UI
   as-is (why the primed panel at char-select had to be closed manually).

### THE DESIGN DECISION
A server-only fix at the CHAR-SELECT SCREEN is impossible (the client will not
process inventory frames there, and a rix.exe patch is deep surgery). But the
client ALREADY accepts the full manual ritual sequence at the LOBBY (with an
active character) — so v2.0 performs that exact wire sequence automatically at
lobby entry: balances → 0x2C-ack (panel opens) → 0xE7 snapshot → active-zone
repaint (0xE7+0x31, accepted in menu state 0x19) → 0x2D (auto-close back to the
lobby). ~300 ms flash, zero user action, no client patch, no fingerprint change.

### WHAT WORKED (keep doing this)
1. **Answer protocol questions from the CLIENT binary before designing server
   patches.** The dispatch-table discovery (0x600970) turned "why doesn't the
   dress work" into 30 minutes of reading instead of another failed experiment.
2. **The log is a goldmine**: world.log already contained the full manual
   ritual sequence AND both failed mechanisms' trace lines — reconstruct the
   working wire sequence from the log before REing anything.
3. **Hook a SYNC method** (WorldServer.EnterChannelLobby — called exactly once
   per character selection) instead of an async one (HandleCharacterSelectAsync
   is a state machine — messy to hook). The helper delays via
   System.Threading.Timer, so hooking at method entry is safe even though the
   method sets Status=2 INSIDE.
4. **Thread-safety is verifiable from the decomp**: SendRaw locks _sendLock,
   PacketCrypto.Encrypt locks _gate — the timer-thread sends are safe.
5. **The FuncTest 'realplan' scenario** (validate every reflected member EXISTS
   on the real ClientSession/LobbyFrames/Log with compatible signatures) is a
   cheap guard against silent dead features — keep it in every future battery.
6. **The full ladder again ALL GREEN**: Verify20 17/17 + DeepScan 0 + FuncTest20
   10/10 + smoke boot (MariaDB 11.8.9 portable, 127 tables) + live UDP E2E.

### WHAT FAILED (never do this again)
1. **FieldDefUser DROPS field Constants silently** — my v2.0 patcher cloned the
   donor's `const BindingFlags All = 60` field WITHOUT `f.Constant` → the
   patched DLL had All=0 → the reflection plan would find NOTHING → the whole
   feature dead with zero errors (v1.0-class latent bug). CAUGHT by comparing
   donor vs patched constant values in a throwaway check, then encoded in
   Verify20. RULE: copy Constants explicitly, and VERIFY donor-vs-patched
   const values in every future patcher.
2. **A donor module's OWN type references are TypeDefs, not TypeRefs** — my
   first self-detection only handled TypeRef leaves (scope → donor AssemblyRef)
   → sig leaves carrying donor TypeDefs crashed the writer
   (GetRid KeyNotFoundException). RULE: detect self BOTH ways
   (TypeRef via scope chain AND TypeDef via .Module == donor).
3. **Type operands need rebinding too**: `state as TimerOwner` compiles to
   isinst with an inline TYPE operand — MapOperand must handle ITypeDefOrRef
   or the write crashes the same way.
4. **Nested-type shells BEFORE members**: the root's fields reference the
   nested SyncSettings; cloning members first leaves the clone unresolvable.
   Phase order: shells (whole tree) → members → bodies.
5. **FakeSessions need PROPERTIES, not fields**: the liveness checks
   (GetProperty) silently skip null properties — fields made the dead-session
   tests vacuously pass the WRONG way (the sequence fired anyway). Test fakes
   must mirror the real shape (properties + the exact member names).
6. **Test waits must target the FULL sequence length**, not a mid-sequence
   marker: spinning until "repaint" raced the final leave frame; spin until the
   expected final log count (6 entries) or sleep after the marker.
7. **capstone's linear sweep STOPS at the first undecodable byte** —
   sweep.py must restart after bad bytes (743K instructions vs ~thousands with
   the naive sweep).
8. Minor: apt on this Debian 13 sandbox 404s on some exact package versions —
   list the pool directory (curl the pool index) and download by exact file
   name; MariaDB 11.8.9 (trixie native) imports the v925 schema fine.

### DELIVERED (v2.0)
- `services/World/RakionWorldServer.dll` — v2.0: CharSelectAutoSync925 fused
  (13 methods/15 fields + nested SyncSettings/TimerOwner) + hook
  `ldarg.1; call Apply` at the start of WorldServer.EnterChannelLobby; the
  v1.5 AmyRoseEnhancer + its 3 relay hooks UNTOUCHED (verified).
  MD5 53112b5e0f3522b095f8b628a580fba5.
- `servidor.ps1` — the "FIX v3" env block: RAKION_V925_LOBBY_AUTO_SYNC=1,
  RAKION_V925_LOBBY_AUTO_SYNC_MS=250, RAKION_V925_LOBBY_AUTO_CLOSE=1;
  old PRIME/DRESS disabled (both -1; NOTE: unset PRIME_MS defaults to 1200 =
  ON — it must be -1 or 'off' explicitly).
- `CACHE.md` (§6.6 + client-architecture knowledge + §8/§9) + this entry.
- Zip carries ONLY: the DLL, servidor.ps1, CACHE.md, LEARNING.md.

## Session 2026-12-02 (v2.1) — the STUCK BUG fix: never race the client's scene load

### GOAL
User reported (with a screenshot): "al entrar con el personaje salta el tema de
la tienda, me manda ese mensaje y de ahí no puedo salir ni hacer absolutamente
nada" — at lobby entry the client showed the storage room with a MODAL
"Move Item. Not Invenotry" (sic) dialog and the player was completely stuck.
Same session also asked: the sync protocol must run when you actually ENTER the
server (the 10:57 log shows the user re-selected the character and got NO sync
— v2.0's once-per-session dedup).

### THE DIAGNOSIS (screenshot VLM + RE + world.log timeline)
1. The screenshot message "Move Item. Not Invenotry" IS the rix.exe 0x5fffbc
   string of the op-49 (0x31 move) state gate (0x42fa30): a 0x31 arriving while
   the menu state ∉ {0x19 Inventory, 0x1A Shop, 0x1B Enchant, 0x1D EventShop,
   0x1E, 0x21 LetterBox} pops a modal dialog. v2.0 sent the 0x31 repaint frames
   ~2 ms after the 0x2C ack — the client's menu state only becomes 0x19 AFTER
   the storage-room SCENE finishes loading (async, hundreds of ms). Fast client
   (10:57 session) won the race; slow client (11:27 session) got the modal +
   stuck (our 0x2D close was already consumed; the player's close attempts fight
   the modal). A "sent ok" server log is NOT client-side proof of acceptance.
2. The manual flow NEVER had this problem: the server's own repaint is always
   ≥900 ms after the ack (`ActiveZonePaintDelayMs`, env
   RAKION_V925_ACTIVE_PAINT_DELAY_MS, default 900). The ack+0xE7-snapshot pair
   back-to-back IS proven safe (the server's own manual 0x2C handler sends
   exactly that pair).
3. The 10:57 log's second char selection (10:57:47) had NO auto-sync line —
   the v2.0 ConditionalWeakTable dedup fired once per SESSION, not per entry.
   (The user's flow at 10:57 — enter, leave, re-enter, leave, exit — was them
   hunting exactly this.)

### THE FIX (v2.1 — timed, re-arming, takeover-aware)
- Multi-step chain with the manual flow's pauses: balances → ack 0x2C → box
  0xE7 (the proven pair) → WAIT STEP_MS (default 900) → repaint 0xE7/0x31 →
  WAIT CLOSE_MS (default 150) → close 0x2D. All steps re-check SessionAlive
  (dead OR Status!=2 → abort — also protects the player entering a game room
  mid-chain) and ServerUiOpen (the PLAYER opened the inventory manually via
  `_inventoryUiState.IsOpen` reflection → stand down, never close THEIR panel).
- Re-arming guard: every EnterChannelLobby CANCELS any pending chain and starts
  a fresh one (CWT<object,object> holding the current RunOwner + a lock) — the
  sync now fires on EVERY character selection. One System.Threading.Timer per
  chain, re-armed with timer.Change(due, Timeout.Infinite), InCallback
  re-entrancy flag.
- REBUILT ON THE v1.5 BASE from git history
  (`git show bce8441:services/World/RakionWorldServer.dll`), NOT layered on the
  shipped v2.0 (the patcher aborts when the fused type already exists). The
  patcher itself needed ZERO logic changes — only the donor changed.

### WHAT WORKED (keep doing this)
1. **The user's screenshot + world.log timeline beat any static analysis.**
   VLM on the screenshot gave the exact dialog text; matching it to the v2.0 RE
   note ("Move item. Not Invectory", rix.exe 0x5fffbc) identified the failing op
   in minutes. ALWAYS ask for (or read) screenshots with the vision model.
2. **Mimic the OBSERVED working flow's timing, not just its frame order.** The
   manual flow's ≥900 ms ack→repaint gap was sitting in the code all along
   (ActiveZonePaintDelayMs). When replaying a client flow, copy the PAUSES too.
3. **Encode the bug as a regression assertion**: FuncTest21's "enabled" scenario
   now measures the repaint-gap (≥90 ms with STEP=120) — the v2.0 code would
   FAIL this test (gap 0-2 ms). Timing properties deserve assertions, not just
   order properties.
4. git history as the pristine base for rebuilds; smoke boot with the FULL env
   set (boot21.sh); re-run the whole ladder after ANY change (19/19 + 14/14 +
   boot + UDP E2E all green before shipping).

### WHAT FAILED (never do this again)
1. **Sending state-gated client frames back-to-back with the frame that creates
   the state.** The client's UI creation is ASYNC (scene load); wire order is
   NOT processing order. The 10:57 "success" was LUCK (fast client) — a race
   that happened to win once is not a verified behavior.
2. v2.0's once-per-session dedup was a latent UX bug — dedup should be per
   ENTRY (cancel+replace), not per session lifetime.
3. Sandbox recycled again: the dotnet SDK died (reinstall: `curl -sSL
   https://dot.net/v1/dotnet-install.sh | bash -s -- --channel 9.0
   --install-dir /home/z/.dotnet`) and MariaDB moved to work/mdb/ (root+data
   split, needs `--skip-ssl` on the CLI too, and ~15 s InnoDB recovery before
   the World server can connect — wait for "ready for connections").
4. The World server reads ./worldserver.ini from the CWD (NOT ./config/) — a
   missing ini silently falls back to DB defaults (localhost:3306) and the boot
   fails with "Unable to connect to any of the specified MySQL hosts". Copy the
   ini to the worldtest root before booting.
5. Dispatch-table detail CORRECTED (v2.0's note was off): the table base is
   .rdata 0x600800 with 436 entries; LOBBY ops index at +92 (net ops 0..91
   first) → max lobby op 343. Wire ops 12/44/49/231 map identically either way;
   ops 752/753 (S925/P925) are still dead code. The table's base address NEVER
   appears as an immediate in .text (accessed via a computed base — don't
   bother hunting xrefs by immediate).

### DELIVERED (v2.1)
- `services/World/RakionWorldServer.dll` — v2.1: CharSelectAutoSync925 fused
  (21 methods/19 fields + nested SyncSettings 1/5 + RunOwner 1/11) + the SAME
  single hook (ldarg.1; call Apply) at WorldServer.EnterChannelLobby; the v1.5
  AmyRoseEnhancer + its 3 relay hooks UNTOUCHED. Built on the v1.5 base from
  git history. MD5 f9aa65e6a423503e05a8a5bbe5ea9ea2.
- `servidor.ps1` — the "FIX v4" env block: RAKION_V925_LOBBY_AUTO_SYNC=1,
  _MS=250, _STEP_MS=900 (with a DO-NOT-LOWER warning), _CLOSE_MS=150,
  AUTO_CLOSE=1; old PRIME/DRESS still -1.
- `CACHE.md` (§6.6 rewritten for v2.1 + §7 mariadb paths + §8/§9) + this entry.
- Zip carries ONLY: the DLL, servidor.ps1, CACHE.md, LEARNING.md.

---

## Session 2026-12-03 — the golden-rules pack + the ONE-TIME full desglosamiento (docs-only session)

### THE GOLDEN RULES (user law, now standing operating law for EVERY session)
1. **ALWAYS fetch the repo at the start of every query** — never work from a
   stale copy, no matter what ("sin importar la circunstancia").
2. **The zip carries ONLY modified/created files** — nothing intact.
3. Re-analyze ONLY files that were recently edited (or the ones I edited myself
   before a pull) — never re-desglosar what CACHE.md already documents.
4. Investigate fully and keep the record IN THE REPO so future chats know what
   each thing does — the cache is the safety net for every new session.
5. **LEARNING.md is the memory**: write down every hit and every miss, keep
   building on it.
6. Verify 100 % — test and re-test until certain; after every change, re-open
   the files I modified and check they are correct (a broken DLL or a half-
   patched file is worse than no patch).
7. This is a RAKION server — every detail learned counts.
8. WORKLOG.md tracks the advance so no section ever loses context (born today).
9. The breakdown (exe, server DLLs, entity, data tree) is done ONCE and lives
   in CACHE §10/§11 — future work = observe, compare, done.

### GOAL
Set up the permanent memory pack + complete the desglosamiento the user asked
for ("desglosas el exe del juego, los dll del servidor, el entity, etc.")
without re-doing anything already documented.

### WHAT WORKED (keep doing this)
1. **Verify the repo BEFORE writing docs**: HEAD MD5 vs documented MD5
   (f9aa65… = v2.1 ✓), SQL 127 tables ✓, `git diff 5d132c9..HEAD` = empty ✓.
   Result: docs matched reality exactly — zero drift to repair.
2. **git history AS an asset**: `git show <hash>:services/World/RakionWorldServer.dll
   | md5sum` across every commit produced the full lineage map (9 versions,
   pristine 11fe9d98… @3613034, v1.5 base 0dac52… @bce8441). When the sandbox
   dies, git history IS the recovery plan — documented in CACHE §12.
3. **pefile export-table reads identify unknown binaries instantly**:
   gamemp.dll = GAME_Create/GAME_Destroy/SE_SetGameMPData (Serious Sam GameMP
   session layer), gameguimp.dll = CGameGUI settings dialogs ("GAME DLL © 1997"
   Croteam template). The two binaries the cache had NOT yet identified,
   resolved in seconds from exports alone.
4. Building the file dictionary from `git ls-files` + an os.walk stats script =
   complete coverage of 3,278 files in one pass; family-level entries for
   repetitive families (leveldata/ 217 txt, texturessv/ 2,262 tex) instead of
   3,278 individual lines — the dictionary stays readable AND complete.
5. LEARNING.md's session headers + git log timestamps reconstruct the whole
   project timeline for WORKLOG.md without guessing.

### WHAT FAILED / GOTCHAS (never do this again)
1. **GitHub REST API rate limit hit from the sandbox IP** (api.github.com
   returned "rate limit exceeded") — do NOT depend on it; plain
   `git clone --depth 1` + `git fetch --depth 30` works fine.
2. **The previous sessions' sandbox assets are GONE** (work/v1x, work/v20,
   scripts/*.cs|py, the portable MariaDB, the RE caches ins.pkl/iat_map.pkl).
   Only the repo + git history survived. LESSON: whatever must survive a
   session goes INTO THE REPO or THE ZIP — the sandbox is scratch space.
   The dnlib/Roslyn rebuild recipes are in CACHE §5/§9; the DLL bases in §12.
3. Quick byte-search ".NET detection" heuristics misclassify (RakionAdmin.dll
   showed native=False→dotnet misread); trust pefile (or the deps.json
   runtimeconfig) for classification decisions.
4. `ls` on huge trees floods the context — use `git ls-files` + a stats script
   and read the SUMMARY, not the listing.

### DELIVERED (docs-only — no binary changes)
- CACHE.md → v3.0: header/pack rules; §1 tree completed ("datos de rakion"/,
  gamemp/gameguimp, logs/, the 3 memory files); dangling §10 ref in §6.6
  fixed; §9 REALITY CHECK (assets lost, what is durable); NEW §10 (native
  client binary dictionary + RE anchors), §11 (full file dictionary, every
  folder), §12 (integrity verification + DLL lineage + recovery commands).
- WORKLOG.md — BORN (S1..S9 reconstructed + this session).
- LEARNING.md — this entry.
- Zip = ONLY the 3 modified/created files (CACHE.md, LEARNING.md, WORKLOG.md).

---

## Session 2026-12-03 (S10) — the server-entry op map + answering the "sync at server entry" question

### GOAL
User asked: (1) do we have the exact data of the player-entering flow (channel
selection → character selection)? (2) can the server load DB info AT ENTRY to
keep the client synchronized, like RAKION_V925_INVENTORY_ACTIVE_SYNC does?

### WHAT WORKED (keep doing this)
1. **Consult the dictionary FIRST, then verify the gaps against the source.**
   CACHE §6.6 held the fragments (op 12 handler 0x408860, 0x0D@+500ms,
   EnterChannelLobby hook); the gap was the full op map → ONE decompile pass
   of the live DLL answered it (dotnet SDK 9 reinstall + ilspycmd 8.2.0.7535
   with DOTNET_ROLL_FORWARD=Major — the §7 recipe, unchanged).
2. **Cross-check decompiled facts against the production world.log** — every
   step of the new §6.7 map matches a real logged timestamp (11:57:39.701 →
   11:57:45.735). Docs and reality agree.
3. **rg on the 4.6 MB decompiled tree can TIME OUT** — target single files or
   explicit subdirs with `timeout 60`, never blanket-rg the whole worldsrc/.

### KEY KNOWLEDGE GAINED (now in CACHE §6.7)
- The server already loads EVERYTHING from the DB at login (wallet, active
  character, stats, the WHOLE hydrated inventory, ranks) — `LoadAndLogAsync`.
- Login burst pushes: char list 0x0C (name/class/lvl/stats/win-lose + clan +
  cash), wallet 0xE3/0xF4, daily/gacha/effects. Equipment op 753 IS sent at
  login but is DEAD client-side (beyond the 343-op dispatch table).
- EnterChannel = op 1, a confirmation of the PRE-ASSIGNED channel (no
  channel-list op in the World). CharacterSelect = op 0x14 → EnterChannelLobby
  → first line = CharSelectAutoSync925.Apply (the v2.1 sync point).
- So "load DB + sync client at server entry" ALREADY EXISTS and is LIVE =
  v2.1 (LOBBY_AUTO_SYNC + INVENTORY_ACTIVE_SYNC), firing at EVERY character
  selection; production log confirms the full sequence. The only data that
  CANNOT move earlier than char selection is inventory/box data (client
  screen-gating, §6.6 RE facts).

### WHAT FAILED / GOTCHAS
1. First `git clone` into the existing rakion-server/ silently fails (dir
   not empty) — `git fetch origin main` + `git rev-parse HEAD origin/main`
   is the correct "always fetch" for an existing clone.
2. The repo-root CACHE.md/LEARNING.md are the OLD v2.1 commit; the v3.x
   canonical lives in download/ until the user commits it (WORKLOG S9 next
   action still open).

### DELIVERED (docs-only — no binary changes)
- CACHE.md → v3.1: new §6.7 server-entry op map.
- WORKLOG.md S10 entry; LEARNING.md this entry.
- Zip = ONLY the 3 memory files.

---

## Session 2026-12-03 (S14) — the CP1b crash: four bugs in a shipped stub; emulation > disasm

**Context:** user deployed v3.1+CP1b, reported "se cierra solo el rakion
apenas entro al canal" (the client closes itself at channel entry). The
server design was right; the client stub was broken. Full detail: CACHE §6.10.

**Lessons:**
1. **A pointer's LIFETIME is part of its address.** [net+0x25530] (the
   field-state mirror) is NULL from the ctor until the player enters a
   room — copying the op-49 handler's deref pattern was correct IN ITS
   CONTEXT and fatal out of it. Before writing through ANY pointer the
   client already uses, find ALL its writers (ctor = NULL here) and ask
   when it becomes valid.
2. **Disassembly is NOT execution.** S13 verified CP1b
   "instruction-by-instruction" and shipped it — and it crashed on the
   FIRST real frame (a box-only frame alone was lethal: loop-end
   fall-through + ebx wrap). The S14 battery EXECUTES the stub (unicorn,
   real VAs, fake net/stack/frame, the exact server frames) and caught
   not only CP1b's bugs but THREE bugs in my own first CP1c build:
   (a) SIB byte 0x0A = index ECX when the stride carrier was EAX (SIB
   encodes register NUMBERS: EAX=0 → 0x02);
   (b) disp8 is SIGNED — 0x92 as disp8 = -0x6E (any disp > 0x7F needs
   disp32);
   (c) `mov cl,0xE` over a dirty ecx copies 1038 dwords, not 14 — the
   count register must be set WHOLE (push imm8; pop reg) or the upper
   bits survive. Rule: a patch is not "verified" until it has been
   EXECUTED against every input shape.
3. **Stubs must be total.** CP1b handled the happy sequence only: the
   loop end fell into the ACTIVE trampoline; the tail never re-read the
   slot byte; mixed box/active frames corrupted. CP1c re-dispatches per
   record, bounds-checks cells, guards the mirror, exits cleanly at
   count==0 AND after the last record.
4. **The emulator is now part of the toolkit** (unicorn + capstone in
   the sandbox; battery at work/s14/verify_cp1c_emu.py — parameterized by
   exe path so it can run against ANY future rix.exe patch and reproduce /
   disprove crashes in minutes). Batteries must assert the NEGATIVE too:
   the OLD broken exe through the SAME battery proved the root cause
   (fault destination literally 0xF2 — the NULL-mirror address).
5. **Client-only fixes are cheap when the bug is client-side** — the
   server v3.1 DLL needed ZERO changes; re-examine the server only when
   its own bytes/logic are implicated (golden rule 3: re-analyze only
   what changed).

---

## Session 2026-12-03 (S13) — v3.1+CP1b: the ACTIVE-cell dress fix — four hard lessons

1. **The production log is the FIRST evidence source, not the screenshots.**
   The world.log proved the user NEVER deployed v3.0/CP1 (zero flashless
   lines; the old experimental DRESS at 250 ms firing instead) — before any
   code reading, the deployment state was known. ALWAYS grep the log for
   the feature's own line before trusting "sigue igual".
2. **"Which model area does the SCREEN actually read?" must be answered
   before designing a sync.** v3.0 assumed the lobby/preview read the box
   records; they read the ACTIVE cells (net+0x242D1, mirror [net+0x25530]).
   The vtable-slot-3 vmethod (0x408830: lea eax,[ecx+0x241df]) and the
   op-49 move's two dest writes are the ground truth. Box-only syncs can
   never dress a character on this client.
3. **The R925/bridge protocol artifacts (op 336, magics 892483920/922) are
   DEAD on this client** — zero op-336 traffic in the production log, zero
   raw magic hits in rix.exe. Reconstructed-protocol code does not imply a
   living client counterpart. Verify BOTH sides before building on a
   "native" mechanism.
4. **The shipped CP1 stub clobbered ebx/esi/edi** (callee-saved) and jumped
   to the epilogue without restoring — a latent crash that structural
   checks missed. Register-preservation auditing is mandatory for any
   hand-written stub that exits through the original epilogue.
5. **C# records are PROPERTIES, not fields** — a reflection reader that
   only does GetField on ActiveZone925Frames.Record/ItemGrade reads nulls
   → all-zero wire records, silently. The byte-exact serializer test (a
   real record with rich values compared field-by-field against the
   WriteStorageRecord layout) caught it; the fake-class unit tests could
   not (fakes used real fields). ALWAYS byte-test against a REAL record.
6. **A hand-written E9 patcher bug class**: writing the rel32 at the E9's
   own offset clobbers the opcode — the first CP1b build had the exit jmp
   destroyed; caught only by re-disassembling the PATCHED file
   instruction-by-instruction (not by the assembler, which cannot fail).
7. **Patch-point budget realism**: the only in-file executable slack in
   rix.exe .text is the 79-B cave (used) + the 54-B tail (vsize-end to
   SizeOfRawData); the page-rounding slack beyond SizeOfRawData is
   memory-only zeros and CANNOT be patched through the file. Split-stub
   designs (cave + tail + jmp trampolines) are the way to fit.
8. **Old env-switched experimental paths left in a live server are land
   mines** — the user's old servidor.ps1 re-armed the 250-ms DRESS (0x31
   moves at char-select = the modal + a client crash). Neutralize retired
   paths IN THE BINARY when shipping the replacement.

## Session 2026-12-03 (S12) — the FLASHLESS login sync (CP1 + v3.0): re-Re of the client, the code-cave stub, and the vtable trap

**User's ask (verbatim)**: "el RAKION_V925_LOBBY_AUTO_SYNC xq me lanza de una al
inventario con un mensaje de [screenshot Move Item. Not Invenotry] … no es
gracioso en lo mas minimo. En el rakion original eso no sucede en si siempre
simcroniza … cuando entro al canal El personaje deberia mostrar los item su
estado y todo el pedo … aparece sin nada hasta que entre al inventario."
→ v2.1's storage-room flash is REJECTED; the character must be dressed at
channel entry like the original game.

### LESSON 1 (THE BIG ONE) — the "dispatch table" was a VTABLE: re-validate prior RE conclusions
The prior sessions' op→"handler" map (0x600800 + 92 indexing) accidentally
produced CORRECT sink addresses (vtable slot 91+N = the per-op sink) but the
wrong STRUCTURE story: the REAL router is 0x46f850 (ops ≤ 12 special-cased; op-12
parse at 0x46ef70) + jump table 0x470930 (ops 13..360); the 0x600800 region is
the net object's vtable (base 0x600804, 436+ slots). Every state gate lives
inside the SINK vmethods, NOT at the op-handler layer. Consequence: a "0x31 is
gated on menu state" conclusion built from the WRONG function (0x42b110) could
have been a different method entirely; ALWAYS re-verify the call chain from the
real router before trusting a behavioral conclusion (I did, this session:
op-44 0x4272f0 / op-45 0x4166e0 / op-49 0x4170e0 / op-231 sink 0x40fa10 all
re-confirmed from 0x46f850's jump table).

### LESSON 2 — the client hard-fact, now at the SINK level
op 231 (0xE7 box) → sink 0x40fa10: whole body gated on menu state
{0x19,0x1A,0x1B,0x1D,0x1E,0x21}; at any other state the snapshot is DROPPED.
op-49/50 sub-op families write small model bytes ungated but NO ungated
full-record write exists anywhere in the client → a server-only flashless sync
is IMPOSSIBLE; the rix.exe patch (CP1) is the only door to the ORIGINAL
"always synced at entry" behavior. Documented in CACHE §6.8 with the full
corrected dispatch map.

### LESSON 3 — the code-cave stub technique (x86)
A minimal-behavior-preserving patch: RETARGET an existing conditional branch's
rel32 (4 bytes) into an int3 cave carrying a stub that replicates only the data
writes (model records via rep movsd; the 0x39-stride advances esi to the next
record AUTOMATICALLY after the 56-byte copy — elegant). Gate states keep the
original path untouched; verify with byte-diff (exactly 2 regions) +
re-disassembly of gate+stub+epilogue from the PATCHED file.

### LESSON 4 — fakes MUST expose PROPERTIES, not fields (AGAIN)
FuncTest30's fakes used public FIELDS for Connected/ActiveCharId/Slot → the
donor's GetProperty returned null → silent _planFailed → "nothing happened".
The v2.x session had documented EXACTLY this in CACHE §9 ("FakeSession carries
PROPERTIES for the liveness checks") — I re-burned it by not re-reading §9
before writing the new harness. RULE: before writing a NEW test harness, re-read
the old one's gotcha list in CACHE §9.

### LESSON 5 — AssemblyResolve + LoadFrom self-recursion SIGABRTs
A bare `resolve → Assembly.LoadFrom(file)` handler recurses into itself when a
sub-dependency is missing → stack overflow → SIGABRT (134). Guard with a
HashSet-in-progress or return the pre-LoadFrom exception. Also: a FindV30-style
upward walk misses SIBLING folders (testlayout/) — prefer an explicit path or
check the sibling.

### LESSON 6 — env-var test batteries need one process per scenario
The donor reads env ONCE per process (by design). A test loop mutating the env
inside one process proves nothing; the v2.1 session already said "14 scenarios,
one process each" — same convention kept (run_functest30.sh).

### LESSON 7 — sandbox reality
The MariaDB portable + all prior RE tooling died with the recycle; dotnet SDK +
ilspycmd at /home/z/.dotnet SURVIVED. ilspycmd needs DOTNET_ROLL_FORWARD=Major.
`dnlib 4.4.0` fetches fine as a NuGet nupkg over plain HTTPS. dnlib gotchas
this session: FieldDefUser wants a FieldSig (wrap the imported type), ParamDefs
must NOT be copied manually, ldtoken of arrays yields internal TypeSpecMD →
handle via `case IType` in the operand mapper, numeric immediates (ldc.i4.s)
must pass through verbatim, and method SHELLS must ALL be registered before any
body binding (bodies reference each other).

### NOT RUN (honesty)
MariaDB smoke boot + live UDP E2E skipped (portable gone; rebuild out of
budget). Covered instead: full module GetTypes (1818 types, 0 loader
exceptions), Apply execution against fakes + the real-plan member checks. The
user's first boot + login is the final proof; rollback = env off + git.

---

## Session 2026-12-03 (S15) — the admin panel inventory fix: ILRepack, hand-written render trees, and CloseElement()

**User ask**: the account page's items section never showed the character's
inventory (only the equipped items) and there was no item-level editor (+1..+15).

1. **Diagnose the DATA PATH before touching a panel.** The panel read the
   legacy `itembox` table; the world server migrates itembox→useriteminfo at
   every boot and deletes the rows. "Feature X shows nothing" can simply mean
   X reads a table that the live server no longer uses — check what the LIVE
   server reads before blaming the UI.

2. **ILRepack beats dnlib type-fusion for adding Blazor pages.** §5's
   satellite-DLL ban is about RUNTIME lazy resolution; a MERGE is different:
   ILRepack internalizes the donor's references TO the primary assembly, so
   the helper (which must reference AdminDb types for [Inject] properties) is
   safe — exactly the thing hand-cloning gets wrong (properties, [Inject]/
   [Route]/[Authorize] attribute rows, async state machines, records). Write
   the helper as a normal classlib referencing the REAL RakionAdmin.dll,
   merge, then do the small dnlib surgeries on the merged DLL.

3. **The ILRepack nuget global tool is broken** ("DotnetToolSettings.xml was
   not found") for every version tried. Workaround: download the nupkg
   (nuget.org/api/v2/package/ILRepack/2.0.41), unzip, run tools/ILRepack.exe
   directly with dotnet — works fine.

4. **CloseElement() takes NO sequence number.** OpenElement(int, string),
   AddAttribute(int, string, string) and AddContent(int, string) take one;
   CloseElement/CloseComponent take NONE. I injected `ldc.i4 <seq>` before
   CloseElement in the patcher and dnlib refused to write the method:
   "Error calculating max stack value". Bisecting with minimal injections
   (nop → ldstr+pop → single callvirt with receiver) pinpointed it in
   minutes — a stack-simulation audit of ANY hand-written render tree
   (python: track Open/Close, flag close-on-empty + leftovers) belongs in the
   build loop, not the debugger: my first AccountItemsEditor tree had 3
   unbalanced closes and Blazor threw "Stack empty" at CloseElement only at
   render time.

5. **dnlib ldstr operand: pass a `string`, NOT a UTF8String.** `new
   Instruction(OpCodes.Ldstr, "span")` writes fine; `new UTF8String("span")`
   → "Invalid instruction operand" at write time.

6. **Reuse operand identities when injecting render-tree calls.** For
   OpenElement/AddAttribute/AddContent/Lang::T I reused the MemberRef
   operands from EXISTING instructions in the same body (identity guaranteed,
   correct overload only if you match the signature — the first 3-param
   AddAttribute in the body is the (int,string,MulticastDelegate) EVENT one,
   not the string one; match params[2]=="System.String").

7. **Portable MariaDB again (§7):** archive.mariadb.org/mariadb-10.5.27/
   bintar-linux-x86_64 works; it needs libaio.so.1 (debian pool .deb, ar x +
   tar xJf) and libtinfo.so.5 (only in the bullseye .deb — copy BOTH the
   lib/x86_64-linux-gnu/libtinfo.so.5* variant) dropped into root/lib/.
   With that, the panel was LIVE-tested in-sandbox (boot + login + prerendered
   HTML + a 14-check reflection API test on the real DLL) — worth the extra
   10 minutes every time a UI is hand-written; catching the render-tree
   imbalance AND a serial-collision edge case paid for it twice.

8. **The serial two-step can collide on drifted data.** The world server
   assigns item_sn=8000000+id (id = auto_increment). If ANY row drifted
   (imported by hand, old tools), a new row's serial collides on the unique
   index. The world server self-heals at boot; the panel's add now runs the
   same canonical repair inside its transaction (`WHERE item_sn<>8000000+id`
   — a no-op with zero row locks on a healthy DB) before inserting.

---

## Session 2026-12-03 (S26) — when the client's own log is useless: build EXTERNAL eyes (the MonitorRix kit)

**User ask**: v5 STILL closes the client at summon, and "the log only says
Exception!!" — so: build a monitor that watches EVERYTHING rix.exe does
and reports WHY it closes.

**Why that was the right call**: the "Exception!!" string lives in the
client's Engine.dll (not in any repo binary) and its console/log output is
swallowed before Windows sees it. When the software won't tell you why it
dies, observe it from OUTSIDE the process — Windows has all the hooks.

**The kit (monitor-rix/)**: MONITOR_RIX.bat (launcher, auto-elevates to
admin via `net session` check + Start-Process -Verb RunAs) ->
MonitorRix.ps1 (menu-driven engine, 5 capture layers):
1. **WER LocalDumps** (HKLM...\LocalDumps\rix.exe, DumpType=2 full):
   Windows itself writes a full memory dump at death — no external tools
   needed; option 7 uninstalls it.
2. **Live watchdog**: waits for rix.exe; at spawn dumps the loaded
   MODULES with MD5 (proving which entitiesmp.dll is actually in play —
   v5 = 9b20bc25…, v4 = 9d2923…, v3 = cd967e…; "DLL EN JUEGO" line) —
   the single most common silent failure is the patch never reaching the
   client's Bin\.
3. **Dialog hunter**: EnumWindows/GetForegroundWindow every 600 ms; when
   an engine MessageBox (#32770 class) appears, EnumChildWindows captures
   its FULL text (the "Exception!!" with its context) before the process
   dies.
4. **Event Log + Report.wer**: on death, pulls Application-log events,
   copies WER ReportArchive/Queue folders, parses Sig[4/6/7] = faulting
   module / exception code / offset, and EXPLAINS the code (0xC0000005
   access violation, 0xC0000374 heap corrupt, 0xE06D7363 C++ throw…).
   The informe flags whether the culprit is entitiesmp.dll (our patch:
   RVA known) vs engine.dll (native motor choking on data a class fed
   it).
5. **Optional ProcMon/cdb**: full file/registry/net trace or a run-under-
   cdb with `sxe -c '!analyze -v; g'` so every exception logs its stack
   WITHOUT stopping the game.
Output: informes\INFORME_<stamp>\ with INFORME.txt (verdict),
dialogos-capturados.txt, eventos-aplicacion.txt, reporte-wer.txt,
modulos_pid*.csv, and the .dmp (+ analisis-dump.txt if cdb exists).

**Lessons**
1. **PowerShell 5.1 reads .ps1 as UTF-8 ONLY with BOM** — no BOM means
   the system codepage (cp1252) mangles every accent into garbage.
   Always emit \xEF\xBB\xBF for .ps1 files with non-ASCII text.
2. **.bat files must be strictly ASCII** (cmd.exe codepage roulette):
   an em-dash (0xE2 0x80 0x94) prints as mojibake and can break parsing.
   Use plain '-'. My linter caught a real one in MONITOR_RIX.bat.
3. **A bespoke linter pays off when the runtime doesn't exist in the
   sandbox** (no pwsh here): brace/paren depth counter (character-wise,
   string-aware — NOT regex, nested parex broke my first attempt),
   here-string @"/"@ balance, BOM check, ASCII check for .bat, Spanish
   false-positive handling ('TODO' inside 'TODOS los eventos' — only
   flag FIXME/XXX, not TODO in Spanish text).
4. **Watch-Foreground must be non-blocking and silent-safe**: no
   Read-Host inside the polling loop; wrap EnumWindows in try/catch (a
   dying process invalidates its window handles mid-enumeration).
5. **Post-mortem waits 3 s before collecting** so WER finishes writing
   the dump; the dump is COPIED into the incident folder (LocalDumps
   keeps up to DumpCount=10 originals).
