# WORKLOG.md — Progress Log (RiXGames V925 Rakion server)

> **Purpose**: the chronological record of every piece of work done on this
> server, so no section of the advance ever loses context. Companion to
> CACHE.md (the knowledge) and LEARNING.md (the lessons/mistakes). Always ships
> in the zip. Newest sessions at the top; read top-down for a catch-up.

---

## Session index

| # | Date | Versions shipped | Theme |
|---|---|---|---|
| S61 | 2026-12-05 | GrandPaladinAngel v33 COMPLETA (stats+nombre EJECUTADOS sobre el repo del usuario) | USER pushed his full server repo (github.com/AmyRose21/Serverfiles-RiXGames-V925) with the v33 DLL (ddcc30a9) already in it — the missing data files were THERE. Golden rules re-issued (1-12 + work-copy rule). EXECUTED (fix_v33_creatures.py + fix_v33_nombre.py on copies of the repo trees): creatures.dat v33 (a3b179b4cb0aa554f91bbeac80ea4ae3) — block 156 only: s4 HP 1050->3000 nv1 (nv99 14760, scale 3000/1050), s16 dmg x1.65 (3.0->4.95), s10 recovery FLAT 1.5 all 99 levels, s9 vision x1.4 (216->302.4), s7 SpeedDist x2 (432->864), s11 AtkSpeedDist x2 (504->1008); s6 panel-speed (3.5) / s20 movspeed (100) / block 103 / all other 159 blocks UNTOUCHED. LINEAGE DISCOVERY: the 4 creatures.dat trees were 4 DIFFERENT lineages (root=v12 live e8540aa8 gates PASS; client-data=v9 89d579a9; datos-de-rakion=retail 2c636e07; DataSetup=old boss-tuned 4d3d0fb7 525-HP baseline) — canonical v33 built ONLY from the root v12 (rule #17), then propagated IDENTICAL to all 4 trees (house style v9-v12). items.dat 8156 'AngelKnightExp'->'Grand Paladin Angel' in BOTH trees (datos b3649678..., client 9adfa155...): insertion-only +5B, 4574 other records byte-identical (client-parser replica, sentinel 42501), the 5-byte pre-existing diffs between both trees preserved untouched. creaturebook.xml carries NO names (only ItemIDs) => nothing to rename (fix script confirmed). creaturelist.txt line 156 = Classes\NpcAngelKnight1Exp.ecl (internal .ecl name, untouched by design). entitiesmp.dll v33 re-verified in-repo: hook E8@RVA 0x176c10->stub 0x9a9a60, stub 18B = cmp [ecx+0x38ac],0x9c / jne+1 / ret / jmp 0x175690 (capstone), v32 stub gates @0x9a9900 intact, runtime node zone zeros, MD5 ddcc30a9... . VERIFICATION BATTERY: creatures 48/48 (12 checks x 4 trees) + items (parse/EOF/dup/name/content-shift+5) + DLL 5/5 + .ecl md5 => OVERALL OK. NOTE: my first 'v32 stub prologue' expectation was wrong (stub starts with the [0x7c4]==1 gate, not a push-ebp prologue) — rule #89 again: expectations from the documented design, not from generic boilerplate. |
| S60 | 2026-12-05 | GrandPaladinAngel v33 IMPULSAR (DLL imparable LISTO; stats+nombre listos para ejecutar sobre los datos del usuario) | USER: "cambiemos el nombre del angelkinghexp a Grand Paladin Angel y colocale el modo imparable (como el musketer king y diablo que no entran en anim de dolor)... energia 1050→3000, daño +65%, recovery 1.5, speed distanse +100%, atack speed distanse +100%, vision +40%; velocidad de movimiento igual". RE (deep8_imparable.py): vt[68] del boss = 0x35176b10 COMPARTIDO (Exp copy @0x9a9000, angel retail, musk-king @0x354fe8ec); 0x35176b10 = dispatch de EFECTOS por [DI+0x50] con EXENCION GOLEM IsOfClass(this,'NpcMasterGolem'/'NpcGoldGolem') vía IAT [0x354be07c] en CADA rama (0x72→stagger 0x175690 call @0x35176c10; 0x7f/0x70/0x81/0x83→efectos); LA COLA 0x35176d30+ aplica el DAÑO DESPUÉS (virtual slot 0x258 + [ebx+0xb8]) → saltar el stagger NO toca el daño (tratamiento golem retail). V33 DLL: hook E8 @0x176c10 → stub 18B @.exp2 0x9a9a60 (cmp [ecx+0x38ac],0x9c/jne/ret/jmp retail) — patrón v10, 0 relocs, MD5 ddcc30a9af14907940673877a930c5bb. VERIFICADO: verifica_v33 18/18 + emu_v33 unicorn 5/5 (bases 0x606b0000/0x70000000; boss sin stagger, angel/king/otros retail; pila balanceada; convergencia 0x176d30). PENDIENTE archivos del usuario (creatures.dat 3 copias, items.dat 2, creaturebook.xml, creaturelist.txt): fix_v33_creatures.py (auto-detect H por firma s6-v12 + compuertas linaje; s4 ×3000/1050, s16 ×1.65, s10 flat 1.5, s9 ×1.4, s7 ×2, s11 ×2; s6/s20/bloque-103 intactos) + fix_v33_nombre.py (items.dat 8156 'Grand Paladin Angel' rebuild +5B parser cliente; creaturebook.xml; .ecl NO se toca; iteminfo upsert al boot). REGLAS #88-90. |
| S59 | 2026-12-05 | v32 AIRTOUCH-FIRECHAIN = Plan B del usuario: replicar la cadena de daño de los proyectiles que SÍ dañan | USER: "ne... es inutil.... maldita sea... la espada solo traspasa al dragon!!!! Ok plan B >:l puedes tomar de referencia el ataque de la Nak o bombas del blazer. para saber que es lo que debe tener el proyectil para que haga daño" — la v31 tampoco golpeó en vivo. PLAN B EJECUTADO COMPLETO (RE deep6a..deep7o, ~22 scripts): (1) SISTEMA DE PROYECTILES COMPLETO DESMONTADO: los ataques ranged NPC (Blazer 0x4e, Dragon 0x57/0x58/0x5a, Crossbow 0x51, Longbow, Golem 0x50 piedra con physics flags DIFERENTES 0x40000207, Succubus 0x52, BerserkerWolf 0x53, Medusa 0x54, Pirate 0x55, Yeti 0x56) todos crean entidades "NpcProjectile" (clase id 0x1f5, registro @0x35642bd0: evento-id 1=tick 0x352cab50 + 0x1f50000-0x1f5001f → handlers 0x352d2xxx-0x352d4xxx, ctors 0x352ccbc0/blazer-init etc); cada init per-tipo (0x352ccbc0 = blazer/dragon FB) hace InitAsSkaModel + SetPhysicsFlags(0xa0000204) + SetCollisionFlags(0xa3ac08) + SetSkaModel(id arma 0x1f52x); el handler 0x1f5001a (0x352d4360, Main/state machine de CRationalEntity con Jump/Return/Call) procesa eventos 0x50003..0x50011 (0x50005=vuelo con GetNearestPolygon para el suelo); al IMPACTAR (handler 0x1f5001d=0x352d4b90, switch por [ent+0x368] tipo-arma) llama la explosion per-tipo (blazer/dragon → 0x352cf0f0 común) que spawnea HIJOS (SpawnChild+Initialize 0x352ca7b0 = CreateEntity(placement,0x1f501,-1,0)+Initialize) y el dealer de área (0x352d1930: CreateEntity(placement,0x1f504)+SetParent+Initialize(evDmg 0x3503ed90 con familia 0x25b0000: handlers 0x3503f6f0/900/ec00/eca0 — dealer = entidad LÓGICA pura, physics=0/collision=0, computa área con stats atacante×escala, radio vector dir×const). (2) LOS PROYECTILES NO ENTREGAN vt[68] ELLOS MISMOS: el scan de [reg+0x110] da 53 sitios TODOS en zona IA 0x3517-0x3525 (el tick veneno real 0x35214d60 entrega victim->vt[68](THIS=EL NPC DUEÑO,&DI) — atacante=combatiente real); ni NpcProjectile (0x352c-0x352e) ni la familia fire/espada (0x3515b-0x3515e) NI el dealer (0x3503f) llaman vt[68] — la entrega por esa vía con atacante=ESPADA (v31) la descarta el receptor. (3) LA CADENA DEL FIRE (lo único que SÍ daña al dragón) DECODIFICADA AL 100%: Fire 0x3515c1e0 = ctor DI (0x35004c90) + FillDamageInfoParam(0x35168980)(ESPADA,&DI,1) ret8 (lee stats del ATACANTE vía 0x35165140, escala por nivel 0x35165160) + DI+0x50=0x72 + evento EIceWind (ctor 0x35110500, vtable 0x354c8aa0, familia 0x49a0000, layout {vtable,+4,owner CEntityID+8,target+0xc,range float+0x10,DI+0x14 0x78B}) + GetPlacement + CreateEntity(ESPADA,placement,0x56a01,-1,1)=hijo CIceWind + Initialize(hijo,&ev,1) + RemRefs + ~ev; el hijo corre SU state machine (registro 0x49a @0x356307a8: 0x49a0001=0x3510fb90 init → timer+Jump; 0x49a0002=0x3510fdc0 vuelo; el spawner de IceBall 0x3510fd40=CreateEntity(placement,0x49a01)+Initialize(ev-copy 0x3510fca0) llamado desde 0x351101d4/0x351101ef); el IceBall (clase IceWind — el MISMO proyectil del dragón) recibe TOUCH del MOTOR (por sus physics/collision flags), filtra toucher==owner, 5 clases proyectil (IsOfClass), **TeamCheck(0x3533d9f0)(toucher,owner=ESPADA)** — por eso el fire daña al dragón: equipos distintos — y pasa a vt[104]+estado de daño. (4) POR QUÉ LA ESPADA ATRAVIESA: sin flags de física/colisión el motor NUNCA genera touch-events para ella. (5) LA LLUVIA (0x35158670) llama 0x3515ec70(sword,target,&sword+0x630) — [0x630] es un punto guardado derivado del target (la dirección fallback del Fire); pone [0x7d0]=0 y [0x7c4]=1. (6) THUNKS de import descubiertos y verificados (jmp [IAT], .text original, reloc-cubierto): CreateEntity 0x353fd1ee→[0x354be06c], Initialize 0x353fd1e8→[0x354be068], GetPlacement 0x353fd200→[0x354be078], CTString::ctor 0x353fd1fa, memset 0x353feab0→[0x354bf280], sqrt 0x353feba2, oper new 0x353fe9c0. DESIGN v32 (fix_v32_airtouch.py; mismo slot vt[73] @0x354e5158, stub 336B @0x9a9900): gates idénticos v31 (estado 1/latches/target/owner BOSS 156) + IsDead por thunk + CollisionDist [0,4.0] FPU-balanceado + latch [0x39b8] ANTES de construir + RECETA RETAIL EXACTA: ctor evento EIceWind REAL (0x35110500, escribe vtable relocada) + ctor DI REAL + Fill(ESPADA,&DI,1) + 0x72 + owner=espada/target=dragón/range=50.0f(0x42480000) + rep movsd 0x1e DI→evento + GetPlacement(ESPADA) por thunk + CreateEntity(ESPADA,placement,0x56a01,-1,1) por thunk + Initialize(hijo,&evento,1) por thunk → LA MISMA CADENA QUE YA DAÑA AL DRAGÓN NACE PEGADA A ÉL EN PLENO VUELO; SIN IsValidForEnemy, SIN vt[68] directo, SIN cono CanAttackEnemy; espada intacta ([0x368]/[0x7d0]/[0x7c4] sin tocar → fire del suelo retail sigue) + tail-jmp Main retail. BUGS de la sesión (lecciones #83-#84): memset es CDECL (ret 0, limpia el CALLER) — mock con ret 0xc desplazó la pila y el ctor DI leyó ebx/esi=0; SIGPIPE de `| head` MATÓ el fix script antes de escribir el DLL (siempre ver el MD5 final); typo de inmediato 0x42420000(48.5) vs 0x42480000(50.0) — ahora el imm va con struct.pack. EMU emu_v32_sword.py 17/17 ALL PASS (gates/centinela/NaN/ASLR/LOOP12/FPU-limpio/contenido completo del evento validado: vtable relocada+owner+target+range+DI+0x50=0x72+clase 0x56a01+placement de la espada+fire del suelo intacto; FS:[0] resuelto mapeando página 0 — unicorn 32-bit ignora FS_BASE y los ctors reales usan SEH). verifica_v32.py ALL OK (MD5 c29596ad6512d5a45c79708e17b13dec, stub 235f8c699fdb9b60046a40d188ae8ffc 336B, 8 calls externos+rep movsd+jmp Main, diffs solo slot+stub, .text/.reloc/headers byte-identicos, thunks verificados, 3 modelos retail). Modelos SIN CAMBIOS. PENDIENTE en juego: ver al dragón recibir la descarga del iceball naciendo de cada espada que lo toca en el aire. Reglas #83-#85. |
| S58 | 2026-12-05 | v31 SWORDHIT-FIREKEEP = fix de la v30 que no golpeaba EN VIVO (video del usuario) | USER: "coloque el entitiesmp pero no veo que la espada le haga daño al dragon... se nota que algunas espadas más bien traspasan al dragon... no era convertir esa espada en un ataque? que pueda golpear de forma independiente al fire... y claro que no se destruya como si fuera un proyectil... el cuerpo de la espada debía ser dañina obviamente que no solamente la explosion." DIAGNOSTICO DEL VIDEO (bandicam 22:36, dragon dorado volando en stage 7-4 Super, espadas atraviesan sin dano, juego ESTABLE): juego sin romperse global = el stub corria pero se salia por un gate ANTES de tocar el FPU (si el FPU se hubiera llenado de leaks, el motor entero seria QNaN). RAIZ (RE de los callees REALES): el stub v30 llamaba IsValidForEnemy(0x35166b20, THIS=ESPADA, target) — la funcion hace checks sobre el THIS que una espada visual no pasa: (1) cmp [this+0x7e8],0; (2) [IAT ?IsDead@CEntity](target)==0 (este SI pasaba); (3) cmp target,[this+0x628]; (4) TEAM CHECK 0x3533d9f0(target,this): compara byte [ent+0x26c] de AMBOS — la lluvia (0x158775..0x158ad8) solo escribe [0x364] owner / [0x368] target / [0x4e4]/[0x4e8] DI / [0x380] delay, NUNCA [0x26c] => espada con equipo por defecto => "mismo lado" que el dragon NPC => IsValidForEnemy retorna 0 CADA TICK => cero entregas. El llamador retail en la familia es ShouldHit(0x15c520) con THIS=EL FUEGO (CIceWind, un combatiente con equipo) — la espada NO es un fuego. POR QUE NO LO ATRAPO LA EMU: el callee estaba MARCADO (mock mov eax,valid) — la logica del stub era correcta, los DATOS vivos no. Leccion #80. (2) LEAK LATENTE del FPU confirmado por lectura del stub: tras CollisionDist (st0=dist) + fld 4.0 (st0=4.0,st1=dist) + fcom, los caminos tenian UN fstp (pop del 4.0) => DEJABAN EL dist en la pila x87 (1 registro/tick; a los 8 checks el motor entero NaN). Nunca se vio en vivo porque IsValidForEnemy cortaba antes. (3) CENTINELA latente: CollisionDist retorna -1.0 si GetRenderType(target) no es 9/0xA; "-1.0<=4.0" contaba como contacto => hit desde cualquier distancia. (4) La v30 ademas NILaba [0x368] del hit => la espada que golpeaba PERDIA su fire del suelo (contrario al pedido "no solamente la explosion"). FIXES v31 (fix_v31_swordhit.py, mismo slot vt[73] @0x354e5158, stub 237B @0x9a9900): (a) FUERA IsValidForEnemy; validacion minima correcta: target ?IsDead==0 via el THUNK DE IMPORT 0x353fd980 (jmp [IAT 0x354be59c]; FF 25 9C E5 4B 35 verificado; NUESTRA llamada es call rel32 = ASLR-seguro; el jmp [abs] del thunk es .text original cubierto por .reloc) + CollisionDist en [0,4.0]; (b) FPU balanceado: ftst (C0=dist<0=centinela => nohit con 1 pop) + fld 4.0/fcom (dist>4.0 o NaN => nohit con 2 pops; hit => 2 pops antes de entregar); (c) latch ONE-SHOT en [espada+0x39b8]=1 — CAMPO MUERTO verificado: en toda la familia (0x15b000-0x15d000 + zona angel 0x157000-0x159000) SOLO lo escribe el init del estado espada (0x15b2e0, evento {handler,global=0x354ce0a0,id=0x56a0008,param=-1} @0x35633c98: latch retail 0 + [0x39b8] 0 + estado 1 + Attack_01) y NADIE lo lee; [0x7c4]=1 SOLO lo pone ese init en la familia => toda espada nace con el latch en 0 garantizado; (d) EL TARGET NO SE NILA: la espada que golpea CONSERVA [0x368] => su FIRE DEL SUELO SALE IGUAL (pedido explicito) y [0x7d0] PROHIBIDO como latch (poll1 lo resetea con FIRE_Flag off => multi-hit). Tamaño DI verificado por RE del ctor 0x35004c90: escribe hasta +0x74 => 0x78 bytes exactos (el 0x78 del stub v30 era correcto). [0x39b8] esta IN-BOUNDS (Fire hace lea [esi+0x39bc] => struct >= 0x39c0). EMU emu_v31_sword.py 17/17 ALL PASS — SIN mock de IsValidForEnemy (no existe en el stub), IsDead mockeado EN EL SLOT DEL IAT (0x354be59c, como el loader) para ejercitar el THUNK real, + PROBE DE PILA FPU CONDUCTUAL (unicorn no modela el tag word del fnstenv: retorna 0x0000 constante): push x8 fld1 + fcom st(7) + fnstsw ax => limpio <=> (FSW-hi & 0x44)==0x40, en TODOS los escenarios y TODAS las iteraciones; + LOOP x12 (12 Mains, latch reseteado, dist=2.0) = 12/12 entregas (detector de leaks); + centinela -1.0 NO-hit, NaN NO-hit, 4.1 NO-hit, 3.9/4.0/0.5 hit, muerto NO-hit, rebase ASLR 0x60000000 hit con el IAT escrito en la base nueva. TEST NEGATIVO: la MISMA bateria contra el DLL v30 reproduce el fallo del video (12/17: las 5 escenas de hit entregan 0 — el IsValidForEnemy REAL con su TEAM CHECK real) — prueba de que la bateria es fiel al vivo y de que la raiz era esa. MD5 v31 67d466cacbc32820ec68cba480acbab6 (stub 97c6fa81762d203632d9c42dcc301fa3, 237B). Modelos: SIN CAMBIOS vs v30 (las mismas 3 restauraciones retail van incluidas). PENDIENTE en juego: ver el dragon recibir las espadas en pleno vuelo SIN perder los fires del suelo. Reglas #80-#82. |
| S57 | 2026-12-05 | v30 SWORDHIT = la espada golpea en el aire (PRIMER DLL desde v24) | USER: "ehhhhhh pero olvidamos lo principal. buscaba era colocarle hitbox a la espada del ataque 2 del angelknight_sword q es tecnicamente el modelo de la espada del angel no modificar el michael o como diablos se diga." — el usuario rechaza la ruta michael (v29) y re-pide la hitbox de la ESPADA que cae. RE profunda (deep5_swordhit / deep5b_entrega / deep5c_stubcheck + emu_v30_sword): (1) ACLARACION de nombres: la espada que llueve = Angelknight_Sword_Fire.SMC (nombre engañoso pero ES la espada que cae); michael.smc = el cuerpo del fire del suelo; angelknight_sword.smc = la espada melee (mano). (2) La lluvia VIVA (0x158670, base v24) spawnea 10 espadas por volea (cmp eax,0xa @0x158ad5 — S51 documento 7 en el binario retail de entonces), cada espada FreeFall con owner [+0x364]=angel, target [+0x368]=[angel+0x628], DI pre-construido en [+0x494] (FillDamageInfoParam(ANGEL,...,1), [+0x4e4]=1, [+0x4e8]=0xc), delay i*0.75 en [+0x380]. (3) Main 0x15b1c0 = base 0x176780 + 2 polls FIRE_Flag: poll2 (0x15b24b..c3) exige state[+0x7c4]==1 && latch[+0x7d0]==0 && target[+0x368]!=0 → Fire(this,&target,&bonePos("R Hand"),50.0,state) + latch=1; poll1 (inverso) resetea latch + vt[157] cuando FIRE_Flag se apaga. (4) Fire 0x15c1e0: DI local (ctor 0x35004c90 + FillDamageInfoParam(this=ESPADA,DI,1) ret8 + DI+0x50=0x72 @0x15c24f) + EIceWind{owner=espada,target,range 50} + CreateEntity(0x56a01)=CIceWind (Michael.smc) en el hueso "R Hand" apuntado al target SI CanAttackEnemy(cono cos[0x354c1a08]=20.0 — CONST COMPARTIDA 134 xrefs) pasa, o RECTO ABAJO — por eso el fire del suelo nunca alcanza al volador. (5) ENTREGA retail decodificada (tick veneno 0x214d60 @0x215011-23): edx=[victim]+0x110; push &DI; push ATACANTE; ecx=victim; call edx (ret 8). IsValidForEnemy 0x166b20 ret4 (vivo, equipo, no-owner, no-item). CollisionDist 0x16a2f0 ret4 = dist centros − 0.5×Zlen(caja ENEMIGO) − 0.5×Zlen(caja PROPIA); GetRenderType(target)∉{9,0xA} (IAT 0x354be3a0=?GetRenderType@CEntity) → retorna −1.0 (centinela). (6) VTABLE 0x354e5034: ~320+ entradas (vt[73]+0x124=Main, 68=ReceiveDamage 0x15c840, 104=ShouldHit, 130=SetDefaultProperties, 157=0x15c170, 158=Fire +0x278); compartida por FreeFall+CIceWind (stamps PERSISTENTES: 0x158fab ctor FreeFall + 0x15c820 New CIceWind; otros 2 stamps re-sellan 0x354e52b4 = otra familia — NO van por Main). (7) DESIGN v30 (1 cambio): slot vt[73] @0x354e5158 c0b11535→0x359a9900 (la entrada HIGHLOW de .reloc ya cubre el slot → el loader aplica delta al valor NUEVO = ASLR-seguro, 0 edits de reloc) + stub 208B @ .exp2 0x9a9900 (la vieja zona v14, ceros; zona libre 0x9a9850..0x9aa000, 0x9aa000..0x9bb3a0 OCUPADO 70KB no tocar): gates [0x7c4]==1 / [0x7d0]==0 / [0x368]!=0 / [owner 0x364]→[+0x38ac]==156 → IsValidForEnemy → CollisionDist<=4.0f (idiom retail fcom st(1)+fnstsw ax+test ah — NI capstone NI unicorn soportan FCOMIP) → entrega directa (ctor DI + Fill(this=ESPADA)+0x72 + victim->vt[68](espada,&DI)) → latch one-shot = NILAR [+0x368] (los polls retail saltan con target==0 → cero side effects; [0x7d0] PROHIBIDO como latch: dispara poll1) → tail-jmp Main retail con ecx=this. Todo rel32/vtable-indirect/immediatos = CERO refs absolutas en el stub. (8) CONFOUND DETECTADO: la caja del .smc de la espada ENTRA en CollisionDist (0.5×Zlen propio) → la caja v27 (Z 50.25) convertiria el umbral 4.0 en una burbuja de ~32 unidades → v30 RESTAURA las 3 cajas: michael.smc pristine (842791c9) + sword_fire{,_b}.smc retail (2 lineas c/u, diff exacto vs v27, MD5s 7bb1368f/97e81f5e) — van en el zip. BUILD fix_v30_swordhit.py: mini-ensamblador 1 pasada+fixups, verificacion instr-a-instr (62), diff containment, .text/.reloc/headers byte-identicos, regeneracion determinista byte-exacta → entitiesmp.dll v30 MD5 52729380ea250dfc6a57d942b6018e0e (stub 208B MD5 24c1ed5a). EMU emu_v30_sword.py 12/12 ALL PASS (imagen real mapeada + callees marcados: gates fuego/bullet/retail-angel/invalido/lejos, contacto 0.5/3.9/4.0 hit vs 9.0 no-hit, attacker=&DI=0x72, latch 2do tick, stack+sentinel, ecx al Main, rebase ASLR 0x60000000 con relocs aplicadas). verifica_v30.py ALL PASS. REGLAS #75-#79. PENDIENTE en juego: ver dragones voladores recibir la espada en pleno vuelo. |
| S56 | 2026-12-05 | v29 FIREBOX = Michael.smc (el modelo REAL del fire) | USER: "no podemos mejorar el ice no? xq eso afectaria a las icewind y las haria mas fuertes... el codigo es lo unico que puede resolverlo?" VEREDICTO (RE solo lectura sobre el entitiesmp.dll de GitHub = el v24 vivo, MD5 c486cc10 verificado byte a byte): el usuario tenia razon x2 y la v28 fue un DOBLE error. (1) IceWind.smc/redIceWind.smc son los CUERPOS de las criaturas retail IceWind (NpcIceWind2→IceWind.smc, NpcIceWind4→redIceWind.smc, CBlackIceWind→BlackIceWind\IceWind.smc) — tocarlas = cambiar las IceWind (el veto del usuario). (2) El fire NUNCA uso IceWind.smc: S55 lo INFIRIO del nombre del manifiesto ({3,0x56a01}="EFNMClasses\IceWind.ecl" @0x4989db) sin verificar el mapeo id→archivo; el init-thunk del fire (0x158bd0 — el Initialize del RECORD, NO el virtual exportado ?SetDefaultProperties@CIceWind@@=0x110080 que es un field-reset) llama SetSkaModel(0x56b0a), y el UNICO registro de 0x56b0a en todo el binario (proj 0x498890) apunta a **"EFNMModelsSV\NPC\Michael\Michael.smc"** (el espiritu arcangel Michael; sus efectos de estado = Michael\Attack_02/03/04\rebirth.mdl). CENSO QUIRURGICO: 0x56b0a aparece EXACTAMENTE 2 veces (definicion 0x498890 + consumo 0x158c21); el string Michael.smc se empuja 1 vez; NO existe michael.ecl; NINGUN export contiene Michael (sin CNpcMichael); el unico otro consumidor de la ruta IceWind.SMC en codigo = el CELL-MAPPER 0x131c84 (indice de cell→modelo, caso IceWind @0x131d00) del lado CRIATURA => Michael.smc es EXCLUSIVO del fire: editarlo = 100% quirurgico, 0 bytes del DLL, 0 collateral IceWind. (4) "EFNM" = prefijo del namespace de datos del cliente (EFNM+ruta relativa al root del cliente). (5) El float range 50.0 @0x354c2580 DESCARTADO como palanca: 80+ referencias en todo el engine (constante COMPARTIDA). (6) Respuesta a "el codigo es lo unico?": NO — el hitbox del fire es un ASSET de modelo (Michael.smc), jamas fue un problema de DLL. EDIT v29 (texto, DLL v24 INTACTO): michael.smc (ruta repo "datos de rakion/modelssv/npc/michael/michael.smc"; original MD5 842791c9...; Default {-0.5,0,-0.5,0.5,2.7,0.5} = fosforo) → Default **Y** ALLFRAMESBBOX = {-8.0,-23.5,-23.5,8.0,23.5,23.5} (X 16, Y 47, Z 47 hacia el target). MD5 v29 d3a9784778a79b64b1371390a3ed7002. VERIFICADO: verifica_v29.py ALL PASS (19 checks: original byte-verificado, valores exactos en AMBAS lineas, solo 2 lineas cambian, ASCII+LF, DLL intacto+no incluido, veto IceWind, memoria limpia, tool round-trip set-michael). PENDIENTE en juego. NO instalar v28 (si se instalo: restaurar ambos originales IceWind del git, MD5 67c2d3d7.../a9fc7c40...). v27 espada: irrelevante para el dano (quedar o quitar). Escalera: si TODO el dano del fire se detiene (regla #65, L=47 sample de sector) bajar a 32/26; si el dragon altisimo sigue sin recibir subir a 63/79 — siempre 2 lineas, jamas el DLL. REGLAS #71-#74 (ver CACHE S56). |
| S55 | 2026-12-05 | v28 LA HITBOX DEL FIRE + RE total del dano | USER: "sigue igual... hagamos algo distinto: podemos colocar que la espada pueda golpear tambien? esta el fire que sale cuando golpea el suelo, se le puede colocar a la espada una hitbox?". RE COMPLETO (solo lectura): (1) **FreeFall::Main 0x15b1c0 NO tiene NI UNA linea de dano a enemigos** — la espada que cae es 100% visual (Update fisica/FSM + huesos marcador + Fire al frame FIRE_Flag); darle hitbox en el aire = codigo nuevo = ZONA PROHIBIDA de stubs (v14-v22); (2) **Fire 0x15c1e0 tampoco dana**: arma EIceWind{owner, target=EL DRAGON GUARDADO [0x368], range=50.0 (const 0x354c2580), DamageInfo tipo 0x72 (stats)} + CreateEntity 0x56a01 (CIceWind) en el hueso "R Hand" ORIENTADO al target (GetBonePositionAbs + DirectionVectorToAngles, o recto abajo si CanAttackEnemy(target, cos20) falla); (3) **el CIceWind (el FIRE) es el UNICO que dana** — CIceWind::SetDefaultProperties 0x158bd0 = SetSkaModel(0x56b0a)+Jump(0x56a0031); su modelo IceWind.smc y su caja "Stand" {-0.5,0,-0.5,0.5,2,0.5} es "the damaging projectile body" (1x2x1, un fosforo); (4) **POR QUE v25-v27 NO MEJORARON**: la caja de la espada solo alimenta el muestreo de SECTOR de ShouldHit (eye+dir*L), NUNCA fue volumen de dano — no era el tamaño, era el MODELO EQUIVOCADO; (5) ShouldHit 0x15c520 completo: SIN parametros, solo el target guardado; sector-nacimiento==sector-sample => EXITO (caso normal de arena abierta; corrige S53: el cruce de sectores es el caso B alternativo, no la condicion principal); s14==1 salta la ventana de rango (confirma #63); bloqueado mientras Attack_02/03/04 se reproducen; (6) IsBoneFlagOn 0x166e10 = hueso marcador con posRel Y>0 (truco de animacion); GetBoneID 0x15f7c0 con hueso inexistente => FatalError — por eso las entidades de esta familia solo usan modelos con huesos FIRE_Flag/HIT_Flag/R Hand (angelknight.bs e icewind.bs los tienen; la espada NO: 2 huesos Blade_Start/End); (7) vtable 0x354e5034 completa mapeada (slots 68/73/104/157/158 etc.); FreeFall y CIceWind comparten la clase (misma vtable), difieren modelo/evento/estado [0x7c4] (1=espada, 2/3/4=fire). EDIT v28 (solo texto, DLL v24 INTACTO): IceWind.smc + redIceWind.smc, Stand **Y** ALLFRAMESBBOX = {-8.0,-23.5,-23.5, 8.0,23.5,23.5} (X 16, Y 47, Z 47; original 1x2x1). MD5 7996c304.../1f04f2e5... Tool nuevo preset `set-fire`. VERIFICADO: verifica_v28.py ALL PASS. PENDIENTE en juego. Proxima palanca si falta: el float range 50.0 @0x354c2580 (DWORD-safe sin relocs) o el timing del FIRE_Flag. |
| S54 | 2026-12-05 | v27 HITBOX x47 (20 no era suficiente) | USER: "aun no puede golpearlo, 20 no es suficiente, colocale 47". Sin RE nueva: el mecanismo ya estaba mapeado (S52/S53) y probado; v27 = la misma palanca de texto al numero del usuario. EDIT v27 (solo texto, DLL v24 INTACTO): ambas variantes, DOS lineas cada una: COLISION y ALLFRAMESBBOX = {-1.5,-0.75,-47.0, 1.5,0.75,3.25} (Z 23.25->50.25: 47 arriba + 3.25 abajo intactos; X 3.0 y Y 1.5 IGUALES que v26, no se tocan). MD5 ddef208f.../00c34e20... VERIFICADO: verifica_v27.py ALL PASS (valores exactos en AMBAS lineas, solo esas 2 lineas cambian vs git HEAD, ASCII+LF, DLL intacto, memoria limpia, tool round-trip con DEFAULT_MIN -47.0). RIESGO vigente (regla #65, crece con L): L=50.25 tambien es la distancia del sample de sector de ShouldHit; v26 (L=23.25) mantuvo los golpes vivos en juego; si TODOS los golpes se detienen -> bajar en escalones -38/-32/-26 (2 lineas por archivo, nunca el DLL). Si el dragon alto SIGUE sin recibir -> la caja ya no es el bloqueador: proxima palanca = altura de spawn de la lluvia (float 0x354cf180, DWORD-safe) o caja del proyectil CIceWind (IceWind.smc "Stand"). Escalera: v25 8 arriba -> "mejora parece"; v26 20 arriba -> sigue sin llegar; v27 47 arriba -> PENDIENTE en juego. |
| S53 | 2026-12-05 | v26 HITBOX TALLER (20 arriba) + RE del porque | USER: "noto la mejora parece... las espadas aun no alcanzan a los dragones, puedes aumentar su hitbox de fire". RE: (1) el bracket de rango de ShouldHit es la serie s14 (u16 @NpcData+nivel*0x84+0x48 — S49 la llamo s18 por error): s14==1 en slots 0/9/103/156 en TODOS los niveles => la ventana de rango se SALTA => el rango NO era el bloqueador; (2) el trío de sectores: [sword+0x3790] = sector propio de la espada (guardado por la fn @0x165180, GetSectorFromPoint IAT 0x354beb1c); ShouldHit exige sector(eye+dir*L)==sector(ojo ahora) Y [0x3790]!=ese sector Y [0x3790]==sector(enemigo) => la espada solo golpea DESPUES de cruzar del sector del cielo al sector del piso (por eso 'la hitbox solo esta cuando impacta'); (3) ACOPLAMIENTO: L=maxZ-minZ es TAMBIEN la distancia del sample de sector — si la caja muy alta saca el sample del sector, TODOS los golpes se detienen (modo de falla a vigilar); (4) mapeados New thunk 0x157fe0 y SetStateData 0x16ef90. EDIT v26 (solo texto, DLL v24 INTACTO): ambas variantes, DOS lineas cada una: COLISION y ALLFRAMESBBOX = {-1.5,-0.75,-20.0, 1.5,0.75,3.25} (Z 3.2->23.25: 20 arriba + 3.25 abajo intactos; X 1.0->3.0; Y 0.3->1.5). MD5 60366971.../b6d1d3e3... VERIFICADO: verifica_v26.py ALL PASS (valores exactos en AMBAS lineas, solo esas 2 lineas cambian vs git HEAD, ASCII+LF, DLL intacto, memoria limpia, tool round-trip). PENDIENTE en juego: dragones hasta ~20 sobre la banda de impacto. Si TODOS los golpes se detienen -> sample de sector roto con L=23.25 -> bajar la caja a -14/-12 (1 linea). Si aun fallan -> proximas palancas: subir la altura de spawn de la lluvia (float 0x354cf180, DWORD-safe) o la caja del proyectil CIceWind (IceWind.smc). |
| S52 | 2026-12-05 | v25 HITBOX DEL MODELO (SMC, 0 bytes del DLL) | USER: "Ibamos por la parte de las hitbox... los modelos tenian las hitbox como tal" (continuar el ultimo chat). RE-VERIFICADO en el DLL: la lluvia 0x158670 copia [angel+0x39ac] ("Angelknight_Sword_Fire.SMC"/_B) a [FreeFall+0x378] @0x1588f2; ShouldHit 0x15c520 llama a **GetCollisionZLength 0x166680** (corrige S49: no es GetCurrentColisionBox directo; 0x166680 llama IAT 0x354beb9c y retorna maxZ-minZ de la caja {min[3],max[3],CTString,0x1c}); luego sample point eye+dir*L con dir=(sin(pitch+90),0,-cos(pitch+90)), sector IAT 0x354beb1c, bracket s18 y rangos [0x57c..0x584] vs [0x5a8]. ESPACIO DE MODELO: Y-up (147/178 bboxes), la espada es larga en +Z (0.05..3.25) y cae punta abajo a pitch 90 => minZ = alcance HACIA ARRIBA. EDIT v25 (solo texto): ambas variantes angelknight_sword_fire{,_b}.smc COLISION {-0.5,-0.15,0.05,0.5,0.15,3.25} -> {-1.0,-0.5,-8.0,1.0,0.5,3.25}: Z 3.2->11.25 (8.0 arriba + 3.25 abajo intactos), X 0.5->1.0, Y 0.15->0.5. MD5 51d955c7.../725b95bf...; DLL v24 c486cc10 INTACTO. VERIFICADO: verifica_v25.py ALL PASS (6 floats, min<max, valores exactos, solo cambia la linea COLISION vs git HEAD, ASCII+LF, DLL intacto, memoria sin conflictos, tool round-trip). PENDIENTE: test en juego; si no gana alcance, invertir el signo (maxZ 8.0/minZ 0.05) y/o ampliar ALLFRAMESBBOX. |
| S51 | 2026-12-04 | RE conteo de espadas (solo lectura) | USER: "es posible que la lluvia del exp tenga 15 espadas y +1 cada 3 niveles?" (con miedo a crash, una cosa a la vez). HALLAZGOS: el conteo = imm8 del cmp eax,7 @ 0x35158ad5 (83 f8 07) — NO hay constante .rdata de conteo (el float 7.0 @0x354c38a8 tiene 73 refs NO relacionados); la skill NO lee el nivel del angel (unico campo por-nivel en la zona = [esi+0x39ac] = CTString del target); las 7 espadas nacen EN UNA llamada (loop 0x158775..0x158ad8) y la volatera se re-arma por TIMER del angel: 0x158ade SetTimerAfter([0x354be278]) -> al vencer, event 0x45f000b -> handler 0x35157950 hace Return(event 0x45f000a) -> event 0x45f000c = lluvia -> al terminar hace Jump(0x45f000b, 0x45f000c, 0) [@0x354be050 = CRationalEntity::Jump] = BUCLE INFINITO por timer mientras el angel viva (auto-recurrencia del FSM, no re-entrada). TABLA DE EVENTOS de la clase decodificada COMPLETA (22 entradas {handler, global, event-id, param} en 0x356339c8..0x35633b28, dueño = record NpcAngelKnight1 ID 1120 0x356338a8; lluvia = event 0x45f000c; TODAS las funciones 0x35157xxx/0x35158xxx son handlers). RUTAS: A) imm 7->15 = 1 byte (83 f8 0f) count fijo, sin stubs, ASLR-immune, sin relocs — pero afecta retail AngelKnight1+Exp JUNTOS (codigo compartido sin gate) y NO escala por nivel; B) 15+lvl/3 = NECESITA leer nivel + computo = stub = ZONA PROHIBIDA (v18-v22); C) NO existe ruta hibrida sin codigo (ninguna serie de creatures.dat alimenta el conteo). Presupuesto: retail ya tiene loops de hasta 60; 48 espadas = ~700KB/volatera ok. DECISION PENDIENTE DEL USUARIO. |
| S50 | 2026-12-04 | RE skill estado + reach | USER: "la skill del angel es individual por angel o todos comparten el mismo buff?" + tarjeta datos v23 + crash reports 02:29-02:48 (MD5s mapeados: 65301DBE=desconocida/no-nuestra, D44561F8=v22 del commit aja 01:05, 885FA38A=v13 en el crash final 02:48 => los crashes nocturnos NO son de la v23; ojo: la v23 no aparece en ningun informe todavia). VEREDICTO SKILL: 100% PER-INSTANCE (veneno: [this+0x3bbc..bcc] dentro del alloc del angel; lluvia: [this+0x7d0/0x7c4] + 7 espadas independientes con owner/target/spawn-point propios; AcidPoison: latch y nube POR VICTIMA [victim+0x396c/0x3968]). Los unicos absolutos = consts .rdata/IAT, no estado. creatures.dat es por-SLOT (todos los angeles del mismo slot comparten stats). FLYING map completo: dragones 9/39-41, black 42-45, blazer3 22, icewind 8/36/37, firebirds 80-82/88/89, twinhead 92/93, gargoyle 113 = 1; angel 103/156 = 0. s18 hitdex: angelExp 2880 vs dragon 3000 vs blazer 1200 vs IceWind 1500 nv1. Zip "DATOS-v23-tarjeta.zip" entregado (ficha + tabla MD5 + hoja reach). |
| S49 | 2026-12-04 | RE espadas solo-lectura | USER: 'averigua su dex y todo... sin que el juego explote'. MAPA COMPLETO (33/33 checks, scripts/verifica_hitbox_espadas.py): lluvia 0x158670 = 7x FreeFall 0x45f01 (consts dispersion 4.0, +1.5, +7.5Y, 0.75s delay, FillDamageInfoParam(1)); FreeFall 0x45f vtable 0x4e5034 Main 0x15b1c0 / ShouldHit vt[104] 0x15c520 (GetCurrentColisionBox = hitbox DEL MODELO animado + serie s18 por nivel + rangos [ent+0x57c..584] vs [ent+0x5a8]) / Fire vt+0x278 0x15c1e0 (DamageInfo 0x72 + CreateEntity 0x56a01); CIceWind 0x56a IceWind.ecl alloc 0x39c8 MISMA vtable, FIRE 0x15bc30/0x15b100 (event 8000, timer*0.3); daño = stat*u16*0.01[0x354c0ed8]*0.65[0x354e5f38]; vt[68] 0x15c840 ReceiveDamage dispatch {0x72/0x70 AcidPoison/0x7f/0x81/0x83}, golems exentos. LEVERS: stats creatures.dat / consts .rdata floats (sin relocs) / colision box del .mdl (asset) — PROHIBIDO stubs (cadena v14=v18-v22). |
| S48 | 2026-12-04 | FUSION v23 (espadas v13 + veneno v17) | USER: 'haz una sola version que tenga las espadas buenas y el veneno bueno' (con ambos zips). DIF v13 vs v17 = 10 regiones/317B: 5 = fix veneno (thunk XCU re-id 0x4c001->0x45f01 + nodos BSS->.exp2 0x359a9b00/18/30 + thunk nube {3,0x4ab04} + dtor 2->3 + record+0x18/+0x1c=3 + relocs), 5 = stub espadas v14 (la cadena de crashes v18-v22). FUSION = v13 + 5 regiones veneno de v17, 49 bytes, MD5 31afe1ecb394ec2183a225e6965332b1. VERIFICADO: battery estructural 24/24 + emulacion unicorn XCU en base reubicada 0x606b0000 (295387 relocs, 3 thunks, vecino asesino simulado, walk del motor encuentra los 3 nodos). Zip v23 = DLL + LEEME + manifiesto + scripts + memoria. |
| S33 | 2026-12-03 | v12 speed 3.5 | USER (captura del panel): 'no cambiaste nada aqui la speed sigue enorme cuando deberia ser de 3.5'. Diagnostico: Speed del panel = serie s6 bloque 156 ([0x56c]); la v9 la doblo (12.6->47.5 nv99) y v10/v11 jamas la tocaron. FIX: fix_v12_creatures.py copia la curva retail s6 del bloque 103 (byte-exact) al 156 en las 3 copias: 3.5/8.4/13.2 nv1/50/99. MD5 creatures v12 e8540aa8; DLL v11 SIN cambios (1379fdfa). VERIFICADO: loader-replica s6 exacto; diff vs v10 = 379 bytes 100% dentro del area s6 (0x13d286..0x13d411), 0 cambios fuera del bloque 156, bloque 103 byte-identico. Zip v12 = creatures + DLL(v11 igual) + LEEME + manifiesto + memoria. |
| S32 | 2026-12-03 | AngelKnightExp-BOSS-v11 (veneno expansivo correcto) | USER: 'el veneno es su ataque expansivo, sale una calavera y envenena a los que estan en rango; nunca en basicos'. v10 estaba MAL (veneno en basicos) -> revertido. RE COMPLETO de la maquinaria del king: think 0x215070 (contenedor +0x3bcc ctor 0x15af0, +0x3bbc/+0x3bc0/+0x3bc4) -> tick 0x214d60 generico (enumerador AABB, filtro equipos 0x33d9f0, DamageInfo+0x50=0x70, falloff, FireOrHit -> ESpawnPoison -> AcidPoison 0x168220 con DamageInfo 0x78 POR VALOR + victima). Angel alloc 0x39b0->0x3c00 + wrapper .exp2 0x9a9700 en vtable copy slot[73] (+2 relocs HIGHLOW): Main original -> gate slot 156 -> init contenedor una vez -> time via vtable[76] -> cada 6s re-arm (3 sub-ticks, 17.0) -> tick. Dos salidas, stack balanceado. VERIFICADO: battery 10/10 + unicorn 3 escenarios en base reubicada ALL PASS (detecto 5 bugs de ensamblado a mano: jcc p+2, TEST AH f6c441, jmp5/jcc6, polaridad invertida x2, epilogo doble). MD5 1379fdfa; creatures.dat v10 SIN cambios (ac90e1f4). Zip v11 = DLL + LEEME v11 + manifiesto + scripts + memoria. |
| S31 | 2026-12-03 | AngelKnightExp-BOSS-v10 (nerf velocidad + recovery + veneno) | USER: 'nerf su velocidad (dejarla como antes), buff recovery time (musqueter 1.0), 3ra habilidad = veneno del musketer king 8052'. HALLAZGOS RE: s20=movspeed real (100 intacto; el 'rapido' eran timers s8/s12 a x0.28 net); Recovery Time=s10 (curva king 8052 = 1.0->10.8); veneno del king = CODIGO DLL (DamageInfo+0x50=0x70 via think 0x215070->0x214d60; ReceiveDamage dispatch 0x70=ESpawnPoison->AcidPoison). ENTREGADO: creatures.dat v10 (s8/s12=boss-v2 /1.8; s10=curva king; bloque 156 solo; MD5 ac90e1f4; 3 copias; 103 intacto) + entitiesmp.dll v10 (sobre v7 vivo; hook 5B en 0x158493 mov eax,1 -> e9 stub .exp2 0x9a9620: slot 156 -> eax=0x70 veneno, resto -> eax=1 intacto; rel32 ASLR-inmune sin relocs nuevos; MD5 aeeac4c1). VERIFICADO 100%: battery completa + emulacion unicorn full-chain en base reubicada 0x606b0000 (156->0x70; 103/52/0->1). Zip v10 = 2 binarios + LEEME v10 + manifiesto + scripts v10 + memoria. |
| S30 | 2026-12-03 | AngelKnightExp-BOSS-v9 (fix stats +100%) | LA REGRESION v8 DIAGNOSTICADA Y ARREGLADA: usuario reporto "al aumentar el ataque hizo que el resto de stats bajaran del king exp; necesito que aumenten 100% mas". CAUSA RAIZ (dos capas): (1) MULTI-TREE OVERWRITE: creatures.dat vive en 3 arboles (DataSetup raiz = bloque 156 BOSS-TUNED HPx2.1/statsx1.8 que EL USUARIO JUGABA; client-data y datos-de-rakion = retail plano); el zip v8 construyo su creatures.dat desde la copia RETAIL => instalar v8 PISO el archivo boss-tuned => todos los stats volvieron a retail (y el F2 x1.5 de v8 tambien se perdio: se aplico sobre retail y reemplazo al boss). (2) EL MODELO DE SERIES ERA FALSO: el "21 series x u32" documentado era INCORRECTO — desensamblado el loader REAL (0x3a9482..0x3a9974): 25 series de ANCHO MIXTO (17x4B + 8x2B = 84B/nivel x 99 = 8316; el modelo viejo sumaba 8316 POR COINCIDENCIA). Tabla completa decodificada en CACHE §14e: s2=STR(2B), s4=HP(u16 2B — el "misterio 16544" era el HP u16, no un half-float), s5=rango golpe, s6=stat base [0x56c], s9=rango deteccion, s13=cono watcher, s16=mult daño, s22=flag volador, s23/s24=ground/sky attack. FIX v9 (+100% sobre el baseline boss): s2 STR 55->110, s4 HP 525->1050 nv1 (=4.2x retail; nv50 3108; nv99 5166), s5 9->18, s6 6.3->12.6, s7 216->432, s9 108->216, s10 7.2->14.4, s11 252->504, s16 mult daño 1.5->3.0, s17 144->288, s18 2880->5760; s8/s12 /2 (timers, misma direccion del tune boss); INTACTOS: s0/s1/s3/s13/s14/s15/s19/s20/s21/s22/s23/s24 (EXP, cono, flags). Escrito en las 3 COPIAS (identicas, MD5 89d579a97c2867686ccdfbbdba64ac58); bloque 103 byte-exacto retail; ningun otro bloque tocado; saturacion u16 verificada (max 39628 < 65535). VERIFICADO con scripts/verifica_v9.py (replica del loader + valores exactos nv1/nv50): TODO OK. REGLAS nuevas: #17 diff TODAS las copias multi-arbol y construye desde la copia del ESTADO VIVO INTENCIONADO, #18 decodifica layouts desde el DISASM del loader (la aritmetica que suma bien puede seguir siendo estructuralmente falsa), #19 los valores esperados derivan de los datos (s9/s12/s13 tienen transiciones por nivel, no son constantes). Zip v9 = creatures.dat (unica pieza modificada) + LEEME v9 + manifiesto + scripts fix/verif + memory pack |
| S26 | 2026-12-03 | MonitorRix-S26.zip (kit de monitoreo externo de rix.exe) | El usuario reporto que la v5 SIGUE cerrando el cliente y que el log no da el porque (solo "Exception!!" del Engine.dll). Como el cliente se traga su propio error, se construyo un kit de OBSERVACION EXTERNA: monitor-rix/ (MONITOR_RIX.bat lanzador admin + MonitorRix.ps1 menu de 5 capas: WER LocalDumps full-dump del proceso al morir, vigia con volcado de MODULOS+MD5 al arrancar (verifica que entitiesmp.dll v5 9b20bc25 sea la cargada), caza-dialogos que captura el TEXTO COMPLETO del MessageBox del engine antes de morir, Event Log + parseo Report.wer con modulo culpable/codigo de excepcion/offset explicados, opcional ProcMon/cdb con traza de todas las excepciones sin parar el juego) -> informes/INFORME_* con veredicto. Validado con linter propio (no hay pwsh en el sandbox): profundidad de llaves/parentesis caracter-a-cadena, here-strings, BOM UTF-8 agregado al ps1 (PS 5.1 sin BOM = codepage cp1252), .bat forzado a 100% ASCII (el em-dash era real), falsos positivos TODO en espanol excluidos. Pendiente del diagnostico: el INFORME del proximo crash dira modulo culpable + offset exacto y confirmara la version del DLL en juego |
| S27 | 2026-12-03 | AngelKnightExp-BOSS-v6 (ASLR-reloc fix: THE crash closed) | El dump del MonitorRix llego (INFORME_20261203_141109: Engine.dll!CEntityClass::New+0x17, c0000005 leyendo 0x359a9028, a los 87.9s = la invocacion) y el usuario subio engine.dll al repo (commit "que"; "ajam" lo ceraba a 0B — recuperado con git show). Desensamble cruzado engine+entitiesmp: el New thunk instala la vtable de la entidad con un inmediato crudo (0x359a9000, VA preferida de .exp2) SIN entrada .reloc; DYNAMICBASE ON, DLL cargado en 0x606b0000 -> vtable muerta -> crash en la PRIMERA llamada virtual del engine. El retail SI tiene reloc para su inmediato equivalente (0x156532) — clonamos el patron, no la plomeria. FIX v6 (6 bytes): 2 entradas HIGHLOW nuevas (offsets 0x426 SEH + 0x48e vtable) en el bloque de pagina 0x9a9000, 364->368 B, dir 0x93860->0x93864; MD5 61eaae2829c425b2ddbd9bcf3255bfa1; diff total = exactamente 6 bytes, exports 7053/registro 1216/.exp2 intactos. VERIFICADO con simulacion de loader a la base REAL del dump (0x606b0000): v5 instala vtable muerta (crash REPRODUCIDO), v6 instala 0x61059000 (ARREGLADO) + emulacion unicorn de la cola del thunk. Reglas nuevas: #12 verificar DLLs SIEMPRE con base reubicada (la emulacion S23 en base preferida fue el falso PASS), #13 escaneo de dwords da falsos positivos por solapamiento (3b f0 74 35 = cmp+je — capstone-confirmar antes de escribir relocs), #14 el fetch siempre trae evidencia (commit casual "que" traia engine.dll). Zip v6 entregado (entitiesmp.dll + LEEME v6 + manifiesto + scripts fix/verif); LEARNING S27 + CACHE §14b (mapa de engine.dll) + WORKLOG actualizados |
| S29 | 2026-12-03 | AngelKnightExp-BOSS-v8 (4 mejoras de balance/IA) | Pedidos del usuario sobre el boss YA CONFIRMADO EN JUEGO: lifesteal en golpe basico, fuerza 55->+50% ("va mejorando con el nivel como siempre"), IA anti-grupo ("lluvia de espadas con prioridad"), fear 35%. HALLADO el "55": serie F2 de creatures.dat (par u16 (STR,STR+2): 55/57 nv1, +2/nv, 251 nv50; layout archivo = serie-major 21x396, el loader 0x3a9410 transpone a nivel-major 0x3710/0x84; daño = stat*0.65). FIX stats: F2 x1.5 + F14 x1.5 SOLO bloque 156 (ambas copias; el 8103 intacto). LIFESTEAL (nueva capacidad engine, construida a mano): hook e9 en CNpcBase::FireOrHit (0x172ee0) -> stub .exp2 @0x9a9512 con FILTRO [this+0x38ac]==156 (los demas NPCs: passthrough = 5 bytes salvados + jmp, byte-identico): trampoline -> GetHP -> heal=0.3*[0x56c] -> SetHP (clamps del engine). FEAR 35%: mismo stub, LCG (seed .exp2), <35% -> ctor EFearEffect + victim->SendEvent(ev&,1) via IAT + dtor — patron byte-exacto de CPlayer::UseFearType1. IA anti-grupo (parcial honesto): cola del thunk init-stats (0x9a9412) -> stub: [0x580] melee x0.6 + [0x584] detect x1.4 (abre distancia y prioriza el ataque a distancia contra grupos; no existe API de conteo en 7053 exports). LECCION #16 (codificacion de stubs en DLL rebasable): calls intra-modulo = rel32 con target RVA (base-independiente); derefs absolutos (const .rdata/IAT/seed) = imm32 BASE+RVA + reloc HIGHLOW (page = rva & ~0xFFF, NO >>12; filtrar falsos page-0 del PE header); disciplina de stack thiscall callee-cleaned (nunca add esp tras call; &ev en [ebp-4], nunca push esp; passthrough re-ejecuta los bytes salvados + jmp +5). VERIFICADO con emulacion reubicada (base 0x606b0000, IAT resuelta, relocs aplicados): NO-Exp HP intacto 500 (cero cambio a otras criaturas); Exp HP 500->530.0 exacto (0.3*100); fear: SendEvent(victim,&ev,1) con seed disparador (y seed normal lo salta); IA: 100->60, 200->280. 7 relocs nuevos, 0 perdidos (diff de sets). MD5 v8 2c57d065bfb9d6815ab3ccf7eee8398d. Zip v8 (DLL + creatures.dat + LEEME + manifiesto + scripts) |
| S28 | 2026-12-03 | AngelKnightExp-BOSS-v7 (component-id fix) — ✅ CONFIRMADO EN JUEGO | Segundo INFORME del MonitorRix (INFORME_20261203_152542 + 2 eventos 1000: Engine.dll+0x1421ea, c0000005, 88.4s = la invocacion; el analisis cdb del .dmp fallo pero el offset WER basto; el crash de la v6 0x145587 NO ocurrio — la v6 funciono, eslabon siguiente). Decodificado con la tabla de exports del engine.dll del usuario: 0x1421d0 = SetSkaModel@CEntity -> ComponentForTypeAndID@CDLLEntityClass (0x145950, camina {+0x18 array, +0x1c count} buscando (type,id)) -> NULL -> [NULL+0x14] boom. Causa: el Initialize RETAIL compartido (0x156430) pide el modelo con id 0x4600a (hardcoded); el nodo donante decia 0x4c00a (id custom v5) y el registro exponia count=1 -> NULL. FIX v7 (2 bytes, MD5 c0ae03116a316cc176f69da301dfc6e7): push 0x4c00a->0x4600a en el XCU donante + registro+0x1c 1->2 (el array ya tenia ambos nodos: {3,0x4c001,FreeFall.ecl} y {5,id,AngelKnight.SMC}). VERIFICADO: mini-loader con base 0x606b0000 + IAT resuelta contra exports reales del engine + ctor emulado (nodos {3,0x4c001}/{5,0x4600a} construidos) + simulacion semantica del walk (v7 FOUND, v6 NULL reproducido). Sistema de componentes decodificado completo (CACHE §14c: nodos 0x18 en BSS, registro +0x18/+0x1c, herencia +0x2c). REGLA #15: el codigo retail compartido pide ids hardcoded — el clon debe registrar LOS MISMOS ids (los custom que nadie consulta son media plomeria). Zip v7 entregado. CONFIRMACION DEL USUARIO MISMO DIA: "Check 100% confirmado. Ya funciona" — la entidad invoca y corre en el juego real; primera version funcional de punta a punta tras 7 sesiones (S22-S28). Camino destilado al skill reutilizable skills/clonar-clase-entity-dll/SKILL.md |
| S25 | 2026-12-03 | AngelKnightExp-BOSS-v5 (metadata-donor fix: the REAL summon-crash root cause) | THE METADATA SMOKING GUN: with v4 the 8156 still closed the client, now with "Exception!!" (Engine.dll's SEH report — the string exists in NONE of our binaries; the server world.log has only ConnectionReset ~6 s into the round). Re-verified v4 byte-perfect (ID 1216, record layout, vtable[130]) => incomplete, not broken. NEW census: the 419 records' (a0,a8,a18) metadata-pointer triples = 418 DISTINCT — the ONLY duplicate in the whole DLL was our clone (Exp == AngelKnight1). Decoded the pointers: +0x00/+0x08/+0x18 -> the class's OWN CTFileName/CEntityProperty/CEntityComponent BSS objects (constructed at load by XCU ctor-thunks; component id = (class_id<<8)|kind, kind 3 = nested .ecl class, kind 5 = the .SMC model; CEntityProperty registers entity field offsets 0x39a8/0x39ac for sync). Two classes claiming the same objects = double-linked metadata = delayed corruption = exception at first entity creation. FIX v5 (11 dwords): donor-repurpose the DEAD CNpcBullBase (1187, no .ecl anywhere, never registered): its thunks now construct ANGEL content (FreeFallModel.ecl + AngelKnight.SMC) with our ids 0x4c001/0x4c00a; our record points at the donor zone (0x3565d3f0/d3f4/d414); the bull's record de-fanged. VERIFIED: capstone disasm of both patched thunks; unicorn emulation fault-free with ctor calls landing exactly right (nop'd the 3 fs:[0] sites in the emulated copy — there are THREE per thunk: prologue read, mid write, epilogue write); v6 battery ALL PASS; triple census now 419/419; diff v4->v5 = exactly the 11 dwords, 0 stray bytes. MD5 v5 9b20bc25a930f6f6542e401ab4c4b446 (v4 rollback 9d2923…). LEEME v5 + CACHE §15 (the class metadata system decoded) + LEARNING S25 (6 lessons: clone = identity, uniqueness for EVERY field; unique-triple invariant; XCU-args metadata decoding; dead-class donors; unicorn FS traps; virtual-vs-raw .data BSS trap) |
| S24 | 2026-12-03 | Diccionarios-8156 (RULE #10: machine-extracted control dictionaries) | THE DICTIONARY RULE BORN: the user's new golden rule — "todo lo descompilado identificado… como un diccionario 100% preciso para llevar el control" — implemented as `scripts/generar_diccionarios.py`: one regenerable script that re-extracts EVERYTHING from the real artifacts (entitiesmp.dll export table, the 491 .ecl manifests, creaturelist.txt, items.dat, creatures.dat) into 4 greppable TXT dictionaries at the repo root (1,378 lines): DICCIONARIO-CLASES-DLL.txt (all 419 *_DLLClass: ID+0x28, export, clase, registro RVA, New-thunk RVA, vtable VA, censo de IDs duplicados 345/1205/3531, rango 0..21174), DICCIONARIO-ECL.txt (491 manifests: Package, Class, slots, ID resuelto; 77 clases solo-código del engine; 6 slots con .ecl FALTANTE en el árbol: 42-45 BlackDragon, 79, 83), DICCIONARIO-ENTIDADES.txt (los 124 ítems criatura 8xxx con la cadena completa item→slot→.ecl→clase→ID; hallazgo: el 8116 WhiteDestroyer NO tiene línea en creaturelist), DICCIONARIO-HEX.txt (almanaque: mapa de secciones, layout del registro CTClass, offsets de entidad, RVAs de funciones clave, mapa file-offset de .exp2, formatos de protocolo, checklist por-slot). Building it surfaced 3 Linux-trap matching bugs (backslash basename, 3 spellings of class names, case-insensitive exists) — all fixed + banked in LEARNING S24. Nothing hand-typed: edit → regenerar → zip. |
| S23 | 2026-12-03 | AngelKnightExp-BOSS-v4 (silent crash fix: class ID inside retail range) | THE SILENT CRASH ROOT-CAUSED: after the v3 fix the warning was gone but summoning the 8156 closed the client with no message (server log: plain ConnectionReset ~6 s into the round). Forensics ruled out EVERYTHING we own, byte by byte: full disasm of BOTH .exp2 methods (New thunk instruction-identical to 0x351564e0, both rel32 targets resolve), record −0x10 list-node zone matches retail, vtable diff = the intended 1 entry, .exp2 flags RWX, both .ecl copies correct (the "Exp1" scare was a head/wc artifact), creaturelist/creaturebook/npceffect/tex/items.dat(8156=8103 clone)/creatures.dat(block156=block103) all verified in BOTH trees, server = pure UDP relay for the summon (UdpGameplay→RelayToUdpPeers; AmyRoseEnhancer only rewrites 0x830c events, never the 33543 NPC-creation), and a FULL unicorn emulation of the New thunk with all 1214 IAT slots stubbed + fs:[0] SEH prologues neutralized: our .exp2 bytes execute 100 % fault-free. The ONLY outlier left: the v3 class ID 32011 sat ABOVE the retail maximum 21174 (census of all 419 _DLLClass records; NPC cluster 1001–1363) → engine registry overflow at registration → silent corruption → crash at first use. Fix: scripts/fix_angel_exp_id_1216.py — ID 32011→1216 (0x4C0, free, inside the retail NPC cluster); v6 verifier battery re-run ALL PASS; new DLL MD5 9d29238984a36d5d62888aae39f4046c. LEEME v4 written. |
| S22 | 2026-12-03 | AngelKnightExp-BOSS-v3 (class-ID crash fix) | THE CRASH ROOT-CAUSED AND FIXED: the "two entity classes share the same class ID! 1120" warning = the Exp CTClass record byte-cloned from CNpcAngelKnight1 kept the original class-id dword at +0x28 (0x460); PLUS 24 rel32 calls in the copied methods were encoded without the image base (0x15e980 instead of 0x3515e980 — would crash on first summon) and the "datos de rakion" .ecl copy pointed at the wrong class. Fix: unique ID 0x7D0B (32011), 24 calls re-based, both .ecl copies corrected; verified by export-table scan + capstone disasm + UNICORN EMULATION of the patched SetDefaultProperties (zero faults, reads slot 156, fills all fields). entitiesmp.dll v3 MD5 cd967ec6… |
| S21 | 2026-12-03 | AngelKnightExp-v5 (client-side analysis) | THE CLIENT SIDE DECODED (the user's theory put to the test): "the client is what allows/blocks equipping — I'd bet it's the item.dat, not the DB" → decoded the ENTIRE client chain from the binaries: the items.dat parser (?Initialize@CConstItemData, EntitiesMP 0x3a59b0 — full record layout, the reader family 0x3ac460..0x3ac580, the SENTINEL STOP rule the server lacks: u16@0 = 42501 = the last record, the 8-u16 sanitization for creature ids 8000-9000, the level-requirement byte run25[15] the server never reads; CLASS=bB(63) and TYPE=run25[13](8) are the same bytes both sides read) + the equip gates (rix.exe drag gate 0x17a8c0 → expiry → type-switch → link → 0xe200 class/level → the 0x31 move; the login layout validator CheckItemError 0x3a56b0; the equip-fail language strings 445/1510/558/1686/1687) + GetCellType = (id%30000)-8000. PROVEN with the exact client-parser replica (scripts/replica_parser_cliente.py): both repo items.dat copies = 4575 records, 0 dups, exact EOF, the 8156 = record #1418 = byte-clone of the 8103, and the gate chain traced with the real values ACCEPTS it ⇒ the repo files cannot be the blocker. Shipped the DISCRIMINATOR: scripts/diagnostico_cliente_8156.py (runs ON THE USER'S PC against THEIR game folder: parses their items.dat with the client's exact parser, checks the other 6 platform files, MD5-compares with the server's copies, prints PowerShell copy fixes; tested green on the repo tree + red on an empty folder) + LEEME v5 + §6.16. NO server/client data files touched |
| S20 | 2026-12-03 | AngelKnightExp-v4 (DB verification) | THE DB-STATE VERIFICATION: the user delivered their live DB export (after two failed uploads: structure-only, then a same-name re-export that didn't land — the RAR worked). The dump CONFIRMED S19's fix end-to-end: iteminfo 4,946 rows WITH the 8156 (identical to the 8103), useriteminfo id 2921 = the 8156 in the bag (panel-add 03:29), character healthy — AND the user's last login (00:35-00:42) PREDATES the 8156 entering the inventory ⇒ nothing left to fix, just log in and equip. Mapped useriteminfo's REAL layout from live data (characterid=0 = bag 0..119; characterid≠0 = on-char equipment cells: 0-5 gear, 6 necklace, 7-9 rings, 10-13 types 17/19/20/21, 14-16 pets, 17-22 potions STACKED; sn_type 1=gold/2=cash/3=panel), decoded the 0x31 handler as a CELL SWAP (occupied pet cells never block — the old creature lands in the bag) and documented the DB-side timeline technique (loguserconnect/stage ledger/logbuycashitem/admin_audit). Shipped: scripts/analiza_db.py (read-only dump analyzer with Spanish verdict), LEEME v4, memory pack. NO server/client files touched — the DB proved they're all in place |
| S19 | 2026-12-03 | AngelKnightExp-v3 (restart fix) | THE STALE-BOOT CLOSURE: the user reported the 8156 still "no inventory image + can't equip" — root cause was NOT the files (25/25 OK) but the PROCESS: the running World was booted 21:35 Dec 2, BEFORE v1 landed (23:21) and before v2 (00:44); its in-memory catalog ("adaptados 4574 / importados 0 / 4945" = pre-v1 items.dat) never had the 8156 ⇒ FindItemDef null ⇒ "0x31 objeto incompatible"; the last login (00:42) also predated v2's .tex so the portrait was never seen. Diagnosed via world.log's 3 catalog lines as a loaded-catalog fingerprint + git timeline + estado.runtime.json. PROVEN LIVE with the real RakionWorldServer.dll + portable MariaDB 11.8.9 seeded WITHOUT the 8156 row: boot imported it ("76 importados; 4946 definiciones") and AUTO-INSERTED the iteminfo row (type 8, Class 63, level 1) — items.dat is authoritative at boot (Catalog925.Apply imports + EnsureItemCatalogAsync upserts; manual INSERT = fallback only). Shipped: scripts/verificar_reinicio_8156.py (user-side verdict from the last boot's 3 lines; tested stale= MAL and imported= BIEN), replica_catalogo925.py (exact Catalog925.Parse port), test_reinicio_8156.sh (the live-proof recipe), portable paths for verificar_8156{,_v2}.py, LEEME v3 (restart-first instructions), memory pack |
| S18 | 2026-12-03 | AngelKnightExp-v2 (8156 fix) | THE "NO EQUIP / NO PORTRAIT" FIX: root-caused why the 8156 couldn't be equipped and had no portrait — the creature PORTRAIT lives in per-SLOT textures `texturessv/ui/cells/charged_<slot>.tex`/`uncharged_<slot>.tex` (0..155 existed, 156 missing; UIToolKit.dll builds the names at runtime — precedent: the Diablo patch 147-150 shipped portraits with the creatures); + the creaturebook.xml entry + npceffect/156.xml (crown) + the creatures.dat SECONDARY region (103→156, 363 B — Diablo proves it non-blocking, copied for fidelity); decoded the client parsers (?ReadCreatureListFile 0x345FF0 — no slot cap, unterminated last line OK; ?ReadNpcDataFromFile 0x3a9410 — 160 slots, 99 levels, then 11 sub-records per slot from the secondary region) and the SERVER equip gate (HandleInventoryMoveAsync → CanPlaceInActiveZone → FindItemDef from the iteminfo DB row — NULL row ⇒ "0x31 objeto incompatible con slot activo"; with the row: Type 8 → slots 14-16, Class 63 = all-classes bitmask). Fix = scripts/arreglar_8156_v2.py, verify = verificar_8156_v2.py (25 checks OK), zip = RiXGames-AngelKnightExp-v2.zip (incremental) |
| S17 | 2026-12-03 | creature 8156 + CREATURAS-AI.md + work/s17 dumps | THE AI CATALOG + THE EXPERIMENTAL CREATURE: decoded the creature-AI semantics from entitiesmp.dll (AIR-vs-LAND targeting = the creatures.dat +0x78 flying flag → [ent+0x38d0], attack choice via Active_01 with +0x7c ground/+0x80 sky flags; CNpcWatcher::Watch per-family strategies — LongBow flying-first, BombNak NPC-only; patrol = CEnemyBase-only with markers+tactics 1/2/3; full state tables) — all documented in the NEW root file CREATURAS-AI.md; CREATED creature 8156 "AngelKnightExp" = byte-exact clone of AngelKnight 8103 (new .ecl → same CNpcAngelKnight1 class + creaturelist slot 156 + creatures.dat block 103→156 + items.dat 8156 + iteminfo row), verified with Python replicas of the server's Catalog925/CreatureCurve925 parsers. Rebuilt the S16 dumps as work/s17 (sandbox had recycled them) + the 3 generator scripts now in scripts/ |
| S16 | 2026-12-03 | docs (CACHE §6.11/§11.7 + dumps) | CREATURE-AI LOCATED: dumped entitiesmp.dll's 7052 exports (CNpcBase 364 methods, CNpcWatcher targeting brain, ~418 classes) + decoded the user-pushed classes/ folder: every .ecl is a 47-byte TEXT redirector (`Package: TFNM Bin\Entities.dll` + `Class: CNpcXxx`) ⇒ behavior-class swap = one text line (47 dead classes flagged). The 4 ranked ways to change creature behavior (creatures.dat / .ecl redirect / DLL patch / NpcSpawn). Pull of the user's 5 commits done stash-safe |
| S15 | 2026-12-03 | RakionAdmin.dll patch v1 | THE PANEL INVENTORY FIX: the admin panel read/wrote the LEGACY itembox table (empty since the world server migrates it to useriteminfo at boot) — the account page showed equipped items but NEVER the inventory, and added items needed a world restart to reach the player. Rewired to the real useriteminfo (SQL swap + UI filters + audited add/remove helpers via ILRepack-merge + dnlib surgery) + NEW page /account/{Id}/items with the item-level editor (+0..+20 equipment / Nv 1..99 creatures). LIVE-TESTED in-sandbox with MariaDB 10.5.27 (boot/login/render + 14/14 API checks incl. audit trail + equipped-row protection). CACHE §13 |
| S14 | 2026-12-03 | CP1c (client-only) | THE CRASH FIX: CP1b's stub dereferenced the NULL field-state mirror [net+0x25530] at login/lobby → write at 0xF2 → client closed at channel entry; +3 more stub bugs (loop fall-through, stale eax, ecx-zeroed LEA). CP1c rebuilt+EMULATED (unicorn 10/10 incl. the crash scenario; the old exe faults reproduced) — server v3.1 UNCHANGED (§6.10) |
| S13 | 2026-12-03 | v3.1 + CP1b | THE REAL dress fix: ACTIVE-zone 0xE7 (slots 0x80|celda) writes the equip/creature cells flashless at LOGIN — char-select preview EQUIPPED like the user demands; CP1 stub rewritten (reg-clobber fixed); DRESS/PRIME neutralized |
| S12 | 2026-12-03 | v3.0 + CP1 | FLASHLESS login sync: rix.exe patched (0xE7 model-only path) + server v3.0 — character dressed at channel entry, no storage-room flash (§6.8) — DESIGN FLAW found in S13: box-only never dresses (see §6.9) |
| S10 | 2026-12-03 | docs v3.1 | Server-entry op map (§6.7) — login→channel→char-select→lobby, verified vs world.log |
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

## S22 — 2026-12-03: the AngelKnightExp class-ID crash fixed (BOSS v3)

**User report**: launching the 8156 closed the client with `WARNING: two
entity classes share the same class ID! ID is: 1120 — NpcAngelKnight1.ecl vs
NpcAngelKnight1Exp.ecl`.

**Root cause (three defects in the previous DLL patch, all mine)**:
1. The new CNpcAngelKnight1Exp CTClass record (the 7053rd export, in the
   appended .exp2 section at RVA 0x9a94c0) was byte-cloned from
   CNpcAngelKnight1's and kept its class ID at +0x28 = 0x460 (1120) → the
   engine's class registry saw a duplicate → client closed at load.
2. 24 rel32 CALL/JMP targets inside the two copied methods
   (SetDefaultProperties @0x9a9270 and the New thunk @0x9a9420) were encoded
   WITHOUT the image base — `call 0x15e980` instead of `0x3515e980` — a
   guaranteed crash on first summon had bug 1 not fired first.
3. The `datos de rakion/classes/npcangelknight1exp.ecl` copy pointed at
   CNpcAngelKnight1 (the original class) instead of the Exp class.

**Fix** (scripts/fix_angel_exp_classid.py, in-place, idempotent):
- Class ID → 0x7D0B (32011), verified absent among all 7052 original
  class-record ids (retail npc ids cluster 0x44d..0x6c63; 0x7D0B is free).
- All 24 base-less rel32 targets re-encoded with the 0x35000000 base
  (22 in SetDefaultProperties + 2 in the New thunk).
- Both .ecl copies now read `Class: CNpcAngelKnight1Exp`.
- entitiesmp.dll v3 MD5: cd967ec6e02e5c962d765a75d2705101
  (v2 buggy: 60898ad4d554701d7a7123e8e7604f0c; pristine: 775ac542…).

**Verification** (scripts/verificar_angel_exp_v6.py — ALL PASS):
PE sections; export table 7053/7053 unique names, ordinals 1:1, addrs
resolvable; Exp export present + originals intact; class id unique vs 7048
scanned records; record name NpcAngelKnight1Exp; ZERO base-less call targets;
all targets inside .text; vtable[130] → the Exp SetDefaultProperties with
stats slot 0x9c (156); **unicorn emulation of the patched method**: runs to
ret with zero faults, writes [0x38ac]=156, [0x618]=1 and every float field
from the fake NpcData correctly (222/333/666/777/111/555/444/888/999).

**Shipped**: RiXGames-AngelKnightExp-BOSS-v3.zip (entitiesmp.dll + both .ecl
+ MANIFIESTO-MD5 + LEEME-AngelKnightExp-BOSS-v3.txt + the 2 scripts + the
memory files). DataSetup/creatures.dat (the Boss-tuned block 156) unchanged
from v2 — not in the zip.

**PENDING (user, live)**: replace the client's entitiesmp.dll (verify v2
hash first), copy the fixed .ecl to the client Classes\, launch, summon the
8156 — no warning, angel fights with Boss stats (HP ~525 at Lv1).


## S21 — 2026-12-03: the client side of equipping decoded — the 8156 proven clean, the discriminator shipped

**User input**: calm and constructive: "el problema es de cliente no de
server — el cliente es el que permite o no equipar; el server solo mira
cosas como el +15; apostaría que es el item.dat, no la base de datos."

**Investigation** (disassembly of the repo's client binaries; toolchain
rebuilt as /home/z/my-project/scripts/disas_lib.py — capstone+pefile):
1. WHO reads items.dat in the client = EntitiesMP.dll, `?Initialize@
   CConstItemData` 0x3a59b0 (found via the 'DataSetup\Items.dat' string @
   RVA 0x51f7dc → single xref 0x3a59f6). rix.exe imports the whole item DB
   from EntitiesMP (253 imports: GetItemInfo 0x3a5670, CheckItemError
   0x3a56b0, GetItemSetupData, GetCellType 0x33d430, GetCreatureStr,
   Convert_ItemCharClass…).
2. The client parser's FILE layout decoded read-by-read (the reader family
   0x3ac460 ReadRaw / byte / u16 / u32 / NUL-string) — matches the server's
   walker byte-count-wise (114 B + 5 strings after the model string) BUT:
   the client stops at the first record with id >= the u16 sentinel at file
   offset 0 (42501 = this file's LAST record); sanitizes 8 u16 fields for
   creature ids 8000-9000 (>20/10/30/1500 → 0); and reads a LEVEL-REQ byte
   (run25[15]) the server never uses (server "level" = bC, used by the client
   only in the level-tie case). CLASS (bB, 63=all) and TYPE (run25[13], 8)
   are the same bytes both sides read.
3. The equip gates: drag gate rix.exe 0x17a8c0 (callers 0x17eb6b/0x17f058/
   0x17fb6b) → expiry pre-check 0xa21a0 ([userItem+7] = limittime) →
   GetItemInfo → type switch (tables 0x57ac94/0x57ac9c; raw 8 → case 0) →
   link check ([rec+0xC] → 0x2dc70 IsItemEquipped over the 23 slots) →
   0xe200 = the class/level gate (ret 5=class, 1=level<run25[15], 2=level
   tie+class, 4=bA, 6=link) → messages 445/1510/558/1686/1687 → default =
   THE MOVE vt45(0,src,1,dst) = op 0x31. Plus the login layout validator
   (0xa780, CheckItemError, msg 1672) and GetCellType = (id%30000)-8000.
4. THE PROOF: scripts/replica_parser_cliente.py (the exact client parser in
   Python) → BOTH repo items.dat copies parse to 4575 records / 0 dups /
   EOF exact; the 8156 = record #1418, byte-clone of the 8103 (only id,
   int_id, name); the gate chain traced with the real values ACCEPTS it
   (class 63→skip, level 1≤30, link 0, permanent, slot 156). The .ecl,
   creaturelist 156, creatures.dat 156 (prim+sec), creaturebook, .tex TVER,
   npceffect/156.xml all re-verified byte-exact; no .xfs in the client tree.
   ⇒ the repo files cannot be the blocker.

**Conclusion**: the user's theory (client decides) is CORRECT as
architecture — but the repo's data is provably clean, so the remaining
suspects are (a) THE USER'S GAME-FOLDER copy of the 7 client files (their
bet, relocated) and (b) the live server's 0x31 answer.

**Shipped** (RiXGames-AngelKnightExp-v5.zip — docs/scripts only, rule 2):
- `scripts/diagnostico_cliente_8156.py` — THE DISCRIMINATOR: runs on the
  user's PC against their game folder; parses their items.dat with the
  client's exact parser (embedded replica), checks the other 6 platform
  files, MD5-compares against the server's "datos de rakion" copies, and
  prints the exact PowerShell copy commands for anything stale. Read-only.
  Tested green (repo tree → "TU CLIENTE ESTÁ PERFECTO") and red (empty
  folder → 8 problems + fixes).
- `scripts/replica_parser_cliente.py` — the sandbox-side client-parser
  replica (the verification tool for every future .dat edit).
- `LEEME-AngelKnightExp-v5.txt` — Spanish: the proof, the 2-minute action,
  the "if everything is green → paste the world.log 0x31 lines" branch, and
  the custom-item knowledge (sentinel, class byte, level-req byte,
  sanitization).
- CACHE.md §6.16 + header, LEARNING.md S21, WORKLOG S21 (this entry).

**PENDING (user, live)**: 1) run the diagnostic on their game folder;
2) if red → copy the named files, re-enter the game (approve fingerprint
once); 3) if green → paste `Select-String -Path .\logs\world.log -Pattern
"0x31" | Select -Last 12` from the failed attempt → that closes it.

---

## S20 — 2026-12-03: the user's real DB verified — fix CONFIRMED, pending the in-game test

**User input**: the live DB export, delivered in three attempts (structure-
only export → re-export that didn't land on disk → RAR, which worked). No new
bug report — implicit ask: "check my DB".

**Analysis** (scripts/analiza_db.py, read-only over the dump):
1. iteminfo = 4,946 rows INCLUDING 8156 (type 8, Class 63, level 1, shop 2,
   cash 4000) — identical to the original 8103 ⇒ the World restarted after
   v1 and the auto-import ran (4946 = post-import, 4945 = pre-restart).
2. useriteminfo id 2921 = the 8156 in the account bag (cell 13, level 1,
   sn_type 3, serial 8002921, permanent) — panel-added 03:29 Dec 3.
3. Character: AmyRose class 4, level 30, exp 37881, advance 1 — healthy;
   last login 00:35–00:42, last stage 00:53 (exp 28881→37881 = current).
4. **The last login PREDATES the 8156 entering the inventory** ⇒ the "error"
   the user feared was simply never re-tested after everything landed.
5. All 3 pet cells occupied (8147 lv50, 8150 lv35, 8115 lv50) — decoded the
   0x31 handler: it SWAPS cells, so occupied cells never block equipping.
6. Independent file re-verification: replica_catalogo925.py OK on both
   items.dat (server + client, 8156 present), charged/uncharged_156.tex OK.

**Delivered**: RiXGames-AngelKnightExp-v4.zip (angelknightexp-v4/):
LEEME-AngelKnightExp-v4.txt (verdict + "log in and equip" instructions),
scripts/analiza_db.py (reusable dump analyzer with Spanish verdict), CACHE.md
§6.15 (useriteminfo layout map + 0x31 swap semantics + DB-side timeline
technique), LEARNING.md (S20), WORKLOG.md (this entry). ZERO server/client
files modified — the DB proved the deployed state is correct.

## S19 — 2026-12-03: the 8156 "still can't equip / no image" = STALE BOOT (the process, not the files)

**User report**: "resuelve la imagen del angel duplicado (AngelKnightExp) —
no tiene imagen de inventario y no puedo equiparla; el juego dice que si se
puede equipar pero al equipar me dice que no."

**Investigation** (fetch first per golden rule 1; git unshallowed to full
history; zero data files touched):
1. The repo state the user pushed = v1+v2 fully applied —
   `verificar_8156_v2.py` -> 25/25 OK (run after fixing its stale hardcoded
   path). So the FILES were never the problem this time.
2. world.log cross-examined: every equip attempt (sessions [4][6][7], Dec 2
   23:44 -> Dec 3 00:35) ends in `WARN 0x31 objeto incompatible con slot
   activo`; the LAST boot = 21:35:33 Dec 2 with catalog lines
   `adaptados 4574 / importados 0 / 4945 definiciones`.
3. `scripts/replica_catalogo925.py` (the exact Catalog925.Parse ported to
   Python) parses the CURRENT client-data/items.dat = **4575 records incl.
   8156**, and the PRE-v1 git blob = **4574** => the running server booted on
   the pre-v1 file. Git: v1 applied 23:21:56 (1b1a899), v2 applied 00:44:43
   (998f5da) — both AFTER the 21:35 boot; estado.runtime.json shows that
   process still online => **no restart ever loaded the new catalog**.
4. The user's last login (00:42) also PREDATES v2 => the missing portrait was
   the v1-only state (no .tex); the v2 portraits were never seen in-game.
5. Server equip chain re-verified end-to-end in the decomp:
   HandleInventoryMoveAsync -> CanPlaceInActiveZone -> FindItemDef(8156)=null
   (not in the stale map) => reject. With the def present:
   EquipmentRules.CanPlace — Class 63 & (1<<4) OK, ComposeGroup 0 OK, level 1
   <= 30 OK, Type 8 -> slots 14-16 OK => ACCEPT. No other gate.
6. LoadItemDefsCacheAsync re-read: the DB map gets items.dat APPLIED over it
   (adapting + IMPORTING unknown ids) and EnsureItemCatalogAsync =
   INSERT..ON DUPLICATE KEY UPDATE over the whole map => **the 8156 row
   self-installs at boot**; the manual INSERT (LEEME v1/v2) is only a
   fallback. (This corrects CACHE 6.13.5's half-truth.)

**LIVE PROOF (the real binaries, sandbox)**: portable MariaDB 11.8.9 (debs
unpacked under work/mdb — no root) on :3306; DB rakion + user rixgames; seed
rixgames-base.sql loaded; **the 8156 row deleted** (simulating the live DB if
the INSERT was never run); the real services/World/RakionWorldServer.dll
booted with RAKION_ITEMS925=client-data/items.dat -> boot log:
`adaptados 4499; 76 importados; catalogo de objetos cargado: 4946
definiciones` and iteminfo afterwards CONTAINS
`(8156, type 8, Class 63, level 1, shop 2, gold 0, cash 4000)` —
auto-inserted. The creature table also loaded (16000 entries = creatures.dat
curves incl. slot 156). Script: scripts/test_reinicio_8156.sh (one Bash call
— sandbox daemons die between calls).

**Conclusion**: RESTARTING the World is THE fix; nothing on disk needs to
change. After restart the 8156 enters the catalog + DB automatically, the
equip passes, and the v2 portraits (already in place) render.

**Shipped** (RiXGames-AngelKnightExp-v3.zip — docs/scripts only, rule 2):
- `scripts/verificar_reinicio_8156.py` — user-side: re-checks the data files,
  decodes the LAST boot's 3 catalog lines, verdict (BIEN = importados>=1 or
  adaptados>=4575; MAL = 4574/0 "reinicia el World"), lists recent 0x31 moves.
  Tested against both states (current log -> MAL; the live-proof log -> BIEN).
- `scripts/replica_catalogo925.py` — the exact server parser in Python
  (prints per-item fields + silently-skipped records).
- `scripts/test_reinicio_8156.sh` — the reproducible live-proof recipe.
- `scripts/verificar_8156.py` + `scripts/verificar_8156_v2.py` — made
  portable (repo root = script's parent dir or argv[1]; the hardcoded sandbox
  path from S18 broke them).
- `LEEME-AngelKnightExp-v3.txt` — Spanish, restart-FIRST instructions with
  the post-restart checks.
- CACHE.md 6.14 + header (v3.9), LEARNING.md S19, WORKLOG S19 (this entry).

**PENDING (user, live)**: 1) restart the World; 2) confirm the boot line
says "importados del catalogo" >= 1 (or run verificar_reinicio_8156.py ->
BIEN); 3) login (approve the fingerprint once if asked — the .tex are client
files); 4) equip the 8156 into the creature cell -> the log must show
`0x31 move: ... item=8156` with NO "incompatible" WARN; the portrait + the
inventory icon must show the angel.

---

## S18 — 2026-12-03: the 8156 "can't equip / no portrait" fix (per-slot assets)

**User report**: "sale su info y todo pero no puedo equiparla en el slot de
criatura ni tampoco tiene retrato" (the 8156 item shows its info but can't
be equipped into the creature slot and has no portrait).

**Investigation** (work/s18/ disassemblies; the sandbox reverted the repo to
the git state TWICE mid-session — everything rebuilt from the v1 zip):
1. The portrait is NOT in the items.dat record (no icon path — the record
   carries the model path `ModelsSV\npc\Angelknight\Angelknight.SMC`);
   portraits are per-SLOT textures in `texturessv/ui/cells/`
   (charged_0..155 + uncharged_0..155, NO 156). The Diablo precedent
   (147-150 shipped with their own .tex) proves new slots need them.
2. creaturebook.xml (datasetup/xml/creaturebook/) lists creatures by ItemID —
   8103 present, 8156 missing.
3. npceffect/<slot>.xml = per-slot bone effects (103 = the angel's crown);
   only 102/103/144 exist.
4. creatures.dat secondary region (363 B/slot after the 160 primaries):
   103 has packed floats; 147-150 (working Diablos) have ALL-ZERO — so not a
   blocker, but copied 103→156 for the exact clone.
5. Server equip gate (decomp): CanPlaceInActiveZone → FindItemDef = the
   iteminfo DB ROW; NULL ⇒ MoveResult(4) + "0x31 objeto incompatible con
   slot activo" in world.log. With the row: Type 8 → active slots 14-16,
   Class 63 (all classes), Level 1 → passes.
6. Creaturelist parser (?ReadCreatureListFile): GetLine_t-based, no slot cap,
   unterminated last line parses fine (slot 155 works) — the v1 missing
   trailing newline was NEVER the problem.

**Fix shipped** (scripts/arreglar_8156_v2.py, idempotent, .orig backups):
charged_156.tex + uncharged_156.tex (= 103's, magic TVER, 16480 B),
creaturebook 8156 entry (108 total, XML well-formed), npceffect/156.xml,
secondary 103→156 in BOTH creatures.dat copies. Verified:
verificar_8156_v2.py → 25/25 OK. Zip RiXGames-AngelKnightExp-v2.zip
= incremental (2 .tex + creaturebook.xml + npceffect/156.xml + 2
creatures.dat + scripts + docs + LEEME v2 with the DB-row SELECT check
FIRST). PENDING (user): apply over v1, verify the iteminfo row exists,
restart the world, approve-fingerprint if the login asks, re-test equip.

---

## S17 — 2026-12-03: creature-AI semantics decoded + creature 8156 born (the experiment platform)

**User ask**: "Primero hay que investigar bn. Debes registrar que cosa hace
cada cosa (cual es la de patrulla y etc) pero la que me interesa es los tipos
de objetivos (aire/tierra)… además quisiera crear otra versión del
AngelKnight 8103, copia exacta para experimentar; crearla primero con el
comportamiento del angel original, después la modificaremos."

**Research** (work/s17/ regenerated: exports_all.txt 7052 symbols + annotated
batch disassemblies with Engine.dll IAT names; scripts: pe_exports.py,
disfn.py, batch_dis.py):
- The air/land mechanics: flying flag creatures.dat +0x78 → [ent+0x38d0];
  dispatcher Active_01 picks AttackSkyEnemy vs AttackEnemy with the sky/ground
  flags (+0x80/+0x7c); the 7 flying base classes; vision cones 3D vs plane
  (IsInPlaneFrustum ignores height); watcher per-family search order.
- The patrol: CEnemyBase DoPatrolling/MoveToRandomPatrolPosition/
  MoveThroughMarkers + the tactics system (types 1/2/3 + TacticsHolder fields).
- The CNpcBase FSM (0x44d0025..0x44d009b) and CNpcWatcher FSM
  (0x44f0002..0x44f000b) fully mapped. Everything in CREATURAS-AI.md (new
  root file that ships in the zip).

**The creature 8156 "AngelKnightExp"** (scripts/crear_angelknight_exp.py,
idempotent, .orig backups):
- classes/npcangelknight1exp.ecl → Class: CNpcAngelKnight1 (EXACT copy of the
  8103 behavior; the class hard-codes its stats slot 103 so the copy fights
  identically);
- creaturelist.txt slot 156 (both copies) → the new .ecl; creature number
  8156 = 8000+156;
- creatures.dat: block 103 copied over the (template) block 156 in both
  copies — the server's exp-curve reader now has the real curve for 8156
  (CellLevelExp uses ItemId−8000);
- items.dat: record 8156 (byte-clone of 8103's, id/name changed, inserted
  after the 8xxx block) in both copies;
- database/rixgames-base.sql: iteminfo row 8156 + the live-DB INSERT printed.

**Verification**: Python replicas of the SERVER's parsers (Catalog925.Parse
boundaries + CreatureCurve925.Parse with its exact assertions) — 4575 items
records zero gaps, curve 156 == curve 103, both .dat copies identical;
creaturelist slot maps checked. PENDING live steps (user): run the INSERT,
restart the world, approve-fingerprint ONCE (4 client files changed), give
8156 to a test account and summon — then the experiments begin (first
candidates: block 156's +0x78/+0x7c/+0x80 air/land flags).

**Delivery (added post-session, user asked for the zip)**: pre-zip re-verify
with `scripts/verificar_8156.py` → TODO OK (slot 156 maps to the new .ecl in
BOTH copies; block 156 == block 103 byte-exact; items.dat 8156 record is a
true byte-clone of 8103 at offset 494481 in both copies and the
Catalog925-style walk covers the file exactly; SQL row present; 8156 record
identical across copies). NOTE: items.dat has a PRE-EXISTING 5-byte delta
between client-data/ and "datos de rakion"/datasetup/ (shop-flag byte on
items 10165/13002/13003/13004/14001 — present BEFORE S17, untouched by it,
offsets 596067/671023/671266/671534/675884). Zip =
RiXGames-AngelKnightExp-v1.zip: all changed files (4 .dat/.txt/.sql pairs +
new .ecl) + CREATURAS-AI.md + LEEME-AngelKnightExp-v1.txt (Spanish install
guide: INSERT, world restart, approve-fingerprint, summon test) + the 3
generator/verify scripts + memory files + work/s17 dumps.

---

## S16 — 2026-12-03: creature AI located + the .ecl redirector decoded (docs/dumps)

**User ask**: "hay datos nuevos los ecl y otras cosas… Vuelvo a repetir: ¿cómo
modificar su comportamiento (de las criaturas)?" + the golden-rules pack
re-confirmed (fetch every consult; zip = ONLY changed files; re-analyze only
recently-edited files; keep CACHE/LEARNING/WORKLOG current, in English).

**Pull (stash-safe)**: fetched the user's 5 commits (cd4d308..65e3875) — 643
ADDED files: `datos de rakion/classes/` (490 .ecl + save.dat + locale.ini +
junk txt), `datos de rakion/models/editor/` (~80 editor .mdl/.tex), plus my
own s15 panel scripts the user upstreamed (scripts/s15_panel/*). Local WIP
was stashed (2 stashes kept: full-local-wip + wip-local-s16), pulled clean,
my CACHE §6.11 re-applied onto HIS version — nothing of his overwritten.
NOTE: his push advanced the DLL lineage — server v3.1 MD5 ee65a0e9… is
current, and S15 already shipped the panel inventory fix (item-level editor
included; the earlier session summary's pending "panel items" task is DONE).

**The answer (docs: CACHE §6.11 + §11.7 rows; dumps: scripts/dump_npc_exports.py
→ work/s16/exports_all.txt 7052 symbols + exports_npc.txt 1545 filtered)**:
1. NO AI script file exists — the behavior is compiled x86 inside
   entitiesmp.dll: CNpcBase (364 methods, H0x044d00XX dispatched state steps),
   CNpcWatcher (the targeting brain, reads creatures.dat F13), CEnemyBase
   (tactics/patrol + TacticType), ~418 *_DLLClass creature/enemy classes.
2. THE .ecl DECODED: every classes/*.ecl is a ~47-BYTE TEXT manifest
   (`Package: TFNM Bin\Entities.dll` + `Class: CNpcXxx`) — the engine
   resolves the class inside entitiesmp.dll's TFNM package. So: a one-line
   text edit swaps a creature's ENTIRE behavior class (visuals follow the
   class; per-level stats still come from creatures.dat by creaturelist
   slot). 204/251 classes verified present in the DLL; 47 dead (LeopardSoccer
   ×39 country variants, bare SnowMan/Spider/Knight, dummy variants) —
   must-check before redirecting.
3. Ranked modification routes: (A) creatures.dat series (proven, v1.4),
   (B) .ecl redirect (new — no binary work), (C) entitiesmp.dll binary
   patch (SetDefaultProperties@CNpcX / state handlers, CP1-style workflow),
   (D) leveldata NpcSpawn (what spawns in stages).
4. LEARNING S16 + CACHE §11.7 updated (classes/ + models/editor/ rows).

**Next (user decision pending)**: pick a target behavior change (e.g. more
aggressive Nak / different watcher timing / a creature acting like another
class) and the route; then build the .ecl editor/validator or the DLL patch
with the full verification ladder + fingerprint re-approval reminder.

---

## S15 — 2026-12-03: the admin panel inventory fix + the item level editor

**User report**: "panel admin en el apartado account — no muestra el inventario
del personaje, muestra lo equipado pero no el inventario del mismo; tampoco hay
un editor de niveles de los objetos (a +1 +15 etc)". (Verified working state
carried from S14: CP1c client + v3.1 server — the channel crash is FIXED and
login stays synced across server changes.)

**Root cause (RakionAdmin.dll, decompiled)**: the panel's "Almacén" section
queried the LEGACY `itembox` table; the World server migrates itembox →
useriteminfo at every boot and DELETES the migrated rows, so the list was
always empty. Add/remove wrote itembox too (items only reached the player at
the next world boot). And no editor existed for `useriteminfo.level` (the +N
enchant of equipment / the creature Lv).

**Done** (new pipeline: helper classlib → ILRepack merge → dnlib surgery —
§13.4 has the exact recipe):
1. `AdminBoxItems` helper (fused into the DLL): audited writes through
   ExecuteAuditedBatchAsync (reflection, private) — add (free cell, serial
   8000000+id with canonical repair first), remove (characterid=0 only),
   SetItemLevelAsync (clamp +0..+20 / Nv 1..99, exp handling), list reads with
   level + type.
2. `AccountItemsEditor` — new page `/account/{Id}/items` (Blazor Server,
   InteractiveServer, [Authorize]) with equipped + inventory tables, per-row
   level editor, remove buttons, add-by-ID. Discovered by the Router
   (AppAssembly = the merged assembly).
3. dnlib surgery on the merged DLL: ListBoxAsync SQL → useriteminfo
   (characterid=0); 5 AccountDetail lambdas QSlot filters → Type filters
   (non-potions grid / potions row); AddItemBoxAsync/DeleteBoxItemAsync stubs →
   helper calls; link "Editor de niveles →" injected into the account page.
4. Verification: decompile diff, structural diff (344→369 types, 0 missing, 0
   donor refs), LIVE boot on portable MariaDB 10.5.27 + libaio/libtinfo5:
   login OK, account page shows the REAL inventory (8 items, names resolved),
   items page renders the levels, and a reflection API test against the real
   DLL passed 14/14 (clamps, add, delete, audit rows, equipped protection).
   Rolled into services/Panel/RakionAdmin.dll (MD5 b38c0e71d0989b6ef898c8e35f23784a → 6baaa66063c36c0aab27f3d566d911e9).

**IN-GAME VALIDATION (user)**: replace `services/Panel/RakionAdmin.dll` ONLY
(world server + rix.exe unchanged), restart the Panel (servidor.ps1 restart
Panel), open the panel → Cuentas → the account → the "Almacén" now lists the
character's inventory; click "Editor de niveles →" → the items page shows
+N/Lv per item with a level editor (type a level → Guardar; con la sesión del
personaje abierta, reloggear el personaje para ver el cambio en el juego).
Add-by-ID now lands in the inventory INSTANTLY (no world restart). Rollback:
restore RakionAdmin.dll from git.

---

## S14 — 2026-12-03: CP1c — the CP1b crash fix (client-only; server v3.1 stays)

**User report**: with v3.1+CP1b deployed, "se cierra solo el rakion apenas
entro al canal" — the client closes itself at channel entry.

**Root cause (RE + reproduction, full detail in CACHE §6.10):** the shipped
CP1b stub dereferenced the field-state mirror [net+0x25530] — NULL from the
net ctor (0x426570, ebx=0) until the player enters a room (assigner
0x42a2d5) — so at login/lobby its mirror write went to address 0xF2 →
access violation. Three more stub bugs: the mirror LEA used ecx AFTER rep
movsd zeroed it (every record hit mirror cell 0); the tail never re-read
the slot byte (stale eax); a box-only frame's loop end fell through into
the ACTIVE trampoline (wild write at net+0x25E89 + endless loop) — even a
plain box 0xE7 was lethal at any non-inventory state.

**Done:**
1. Fresh disasm of the pristine sink 0x40fa10 (the wire frame = {count,
   records ptr at +1}; [ebp-0x10] = this+0x2c model) and of the op-49 move
   handler (0x42b338-0x42b36d: main ACTIVE = vtable[3]()+0xF2+cell*56 —
   vtable[3] = 0x408830 = lea eax,[ecx+0x241df] ✓; mirror = [ebx+0x25530]
   unguarded, only safe in-room); the mirror LIFETIME mapped (ctor NULL /
   room-enter assign).
2. **CP1c built from the pristine 4388881e** (MD5 →
   bae5928c657cc4bc2a41e88ffc85c94f): cave 75/79 B (per-record dispatch,
   box branch, count==0 clean exit, no loop fall-through, ACTIVE mask +
   cell≤0x16 bounds) + tail 52/54 B (eax carries cell*56 across both LEAs;
   clean push0xE/pop ecx counts; mirror write ONLY when non-NULL; ebx/esi/
   edi preserved; epilogue = the original drop target). Byte-diff = 3
   regions (3+75+52 B), size unchanged. Patcher:
   scripts/rix_patch_cp1c.py (capstone round-trip self-check inside).
3. **EXECUTION verification (the missing S13 step):** unicorn battery
   (work/s14/verify_cp1c_emu.py) — 10/10 scenarios (count=0; box-only;
   active+NULL mirror = the crash scenario; active+valid mirror; mixed;
   malformed cells; the REAL 120-box/23-active frames; stack balance +
   callee-saved + no-stray-writes asserted everywhere). The SAME battery
   run against the shipped CP1b reproduces every fault (destination 0xF2,
   cell-0 pileup, box-only crash) = the root-cause proof. The battery
   itself caught three bugs in my first CP1c build (SIB 0x0A vs 0x02;
   disp8 0x92 sign-extends; mov cl over dirty ecx → 1038-dword copy).
4. Server v3.1 UNCHANGED (ee65a0e9…): the frames it sends are correct;
   CP1c consumes them safely at every state. servidor.ps1 unchanged.
5. Docs: CACHE v3.4 (§6.10 + §6.9 SUPERSEDED note + lineage row), LEARNING
   S14, this entry. Delivery zip = ONLY modified/created files: rix.exe
   (CP1c), rix_patch_cp1c.py, CACHE.md, LEARNING.md, WORKLOG.md.

**IN-GAME VALIDATION (user)**: replace ONLY rix.exe, keep the v3.1 server
DLL + servidor.ps1 already deployed, `./servidor.ps1 approve-fingerprint
bae5928c657cc4bc2a41e88ffc85c94f`, restart, login → equipped preview,
Enter → dressed channel entry, the client STAYS OPEN. Rollback: restore
rix.exe from git (server untouched).

---

## S13 — 2026-12-03: v3.1 + CP1b — the REAL dress fix (ACTIVE cells flashless)

**User evidence (two screenshots, 17:08 vs 17:13)**: at login the char-select
preview shows the character UNEQUIPPED (empty slots, base outfit, base stats,
no creatures); the "correct" screenshot shows it EQUIPPED (4 items, black
costume, 3 creatures, +HiddenStat, boosted stats). "Failed sigue igual".

**Root-cause hunt (all RE-verified on the pristine client 4388881e...)**:
1. Production world.log PROOF: the user NEVER deployed v3.0/CP1 (zero
   flashless lines; the old experimental DRESS at 250 ms was firing instead)
   AND v3.0's own design was insufficient anyway.
2. The char-select preview + channel lobby render the ACTIVE cells
   (net+0x242D1+cell*56, mirror [net+0x25530]+0xF2+cell*56) — NOT the box.
   v3.0 sent box-only 0xE7 → the char could never look dressed.
3. Every client writer of the ACTIVE cells (op-49 moves 0x42b110, op-93
   0x412ee0, the op-231 full body 0x40fa10) is gated on menu state
   {0x19..0x21} — outside = modal (moves) / drop (others). The R925
   equipment bridge (op 336, magic 892483922) = dead protocol artifact (the
   client never sends op-336, does not recognize the magic, 0 raw hits).
4. The shipped CP1 stub CLOBBERED ebx/esi/edi (callee-saved) — latent crash
   bug (never exercised: the user never ran it).

**v3.1 + CP1b (both rebuilt from the canonical bases)**:
- rix.exe CP1b (MD5 4388881e... → 6089985f b4f1db79d40f5790ad74d23f): the
  op-231 gate-fail path now runs a rewritten stub (cave 0x4ebef1, 60/79 B +
  .text tail slack 0x5FD5CA, 53/54 B — the only exec slack left in .text):
  slots with bit7 CLEAR → box cells (model+0x92+slot*56) as CP1; bit7 SET
  (0x80|cell) → ACTIVE cells (main + mirror, the same two writes the op-49
  move does). ebx/esi/edi pushed/popped (clobber FIXED). Inventory-ish
  states keep the original full path. Byte-diff = exactly 110 B in the gate
  + cave + tail regions; disassembled instruction-by-instruction post-write.
- Server v3.1 (v2.1 base f9aa65 → MD5 ee65a0e90d30299b09b9fc96f8dce563):
  LoginActiveSync925 rebuilt with TWO hooks — Apply at EnterChannelLobby
  (wallet + box + ACTIVE frame) and ApplyAtLogin at the END of
  SendLoginResponse (box + ACTIVE frame, right after the login burst, while
  the char-select screen is still being created ~500 ms later → the preview
  renders EQUIPPED at login). The ACTIVE frame = a 1314-B op-231 with 23
  records [0x80|cell][56 B] built from ActiveZoneRecord(cell) via
  reflection; the 56-B record layout is byte-exact WriteStorageRecord
  (FuncTest31 'serialize' scenario verifies EVERY field offset against the
  real record: id/level/count/expiry/posted/serial/6 sockets/grade/options/
  appearance/dye/periodStart/bless). Records are C# records → the reader
  tries GetField THEN GetProperty (the S12 donor read fields only — would
  have written all-zero records; caught by the byte-exact test).
- DRESS + PRIME neutralized IN THE BINARY (ParseDelay → -1 always): the
  user's old servidor.ps1 (DRESS_MS=250 + EXPERIMENTAL_DRESS=1) made the
  OLD experimental dress send 0x31 moves at char-select = the
  "Move Item. Not Invenotry" modal + a client crash (ConnectionReset in
  world.log 1.2 s after the repaint). Neutralization makes that impossible
  whatever the env says.
- servidor.ps1: RAKION_V925_LOGIN_ACTIVE_SYNC=1 (both moments), LOBBY_AUTO_SYNC=0.
- Verification: FuncTest31 13 scenarios / 27 checks ALL PASS (both hooks,
  env gating, guards, empty cells → zeroed records, real-plan on the REAL
  ClientSession, neutralizations, serializer byte-exact, module load 1818
  types); CP1b post-patch disassembly verified end-to-end; byte-diffs exact.
  NOT run: MariaDB boot + live UDP E2E (sandbox lost them again) — user's
  boot = final proof as always.

**IN-GAME VALIDATION (user)**: replace rix.exe AND RakionWorldServer.dll
(this time BOTH — v3.0 was never deployed), approve
`./servidor.ps1 approve-fingerprint 6089985fb4f1db79d40f5790ad74d23f`,
restart. Login → the char-select preview shows AmyRose EQUIPPED (screenshot
2 state) BEFORE pressing Enter; Enter → the channel entry dressed; world.log
shows "active-sync de login (flashless): caja 0xE7=ok, equipo activo=ok"
right after "datos de ingreso enviados". Unpatched clients: both frames
dropped silently = old behavior, zero risk.

## S12 — 2026-12-03: the FLASHLESS login sync — v3.0 server + CP1 client patch

**State at start**: repo HEAD dc1916c (v2.1 binaries live, the user's memory-pack
commit); LOBBY_AUTO_SYNC already turned 0 upstream by the user (the flash ritual
rejected); sandbox recycled (MariaDB portable gone; dotnet SDK + ilspycmd
survived at /home/z/.dotnet).

**User ask**: entering the channel must show the character WITH items/creatures/
potions "como siempre" (original behavior), no inventory flash, no modal.

**Done**:
1. Fresh RE pass of rix.exe (the S12 RE toolkit under work/s11/): found the
   REAL dispatch (router 0x46f850 + jump table 0x470930; the 0x600800 region =
   the net object's VTABLE — the prior session's table was an accidental alias;
   CACHE §6.6/§10 corrected). Hunted every model-write path: the op-231 (0xE7)
   SINK 0x40fa10 is gated on inventory-ish menu states and DROPS the whole
   snapshot otherwise; op-49/50 sub-ops write model bytes ungated but no
   ungated full-record write exists → server-only flashless sync impossible →
   the client patch is the only door.
2. **CP1 (rix.exe)**: retargeted the sink's rejected-state jne (0x40fa43, 4
   bytes) into a 49-byte model-only stub at the int3 cave 0x4ebef1: the 0xE7 now
   writes the inventory MODEL at ANY state without touching any UI. MD5
   4388881e23b1… → **17f083ef4aa158299723ca378aaaeba2** (size unchanged; diff =
   exactly 52 bytes in 2 regions; gate+stub+epilogue re-disassembled from the
   patched file). Patcher preserved: scripts/rix_patch_cp1.py.
3. **v3.0 (RakionWorldServer.dll)**: fused `LoginActiveSync925` (reflection
   donor, v2.1 plumbing style) + prepended its hook at EnterChannelLobby before
   the retained v2.1 hook; Apply sends SendStorageBalances() (wallet) +
   SendStorageSnapshot925() (whole box 0xE7) right after the char-select ack —
   the client is still at char-select, the model fills, then the client's own
   0x2D re-creates the lobby which READS the model → the character enters the
   channel DRESSED, ZERO flash. Built on the LIVE v2.1 base (f9aa65…); MD5
   **c3a99f750d21728e8798f4b071bb3e52**.
4. servidor.ps1: RAKION_V925_LOGIN_ACTIVE_SYNC=1 (new), RAKION_V925_LOBBY_AUTO_SYNC=0
   (ritual retired; still available as the unpatched-client fallback).
5. Verification: CP1 byte+disasm proof; Verify30 (30 structural checks, ALL
   PASS incl. the const-All S4 check); ilspy decompile proof; FuncTest30 10/10
   scenarios (one process each); module GetTypes 1818 types / 0 loader
   exceptions. MariaDB smoke boot + UDP E2E NOT run (portable gone — LEARNING
   S12); user's boot + login = final proof. Rollback: env=0 + git restore.
6. Docs: CACHE v3.2 (§6.8 + §6.6/§10 corrections + §12 lineage + §9 assets),
   LEARNING S12 (7 lessons incl. the vtable trap + the fakes-properties re-burn),
   this entry.

**IN-GAME VALIDATION (user)**: approve the CP1 MD5 (approve-fingerprint
17f083ef4aa158299723ca378aaaeba2), distribute the patched rix.exe, restart,
login → the character enters the channel dressed with NO flash; re-select
re-syncs; unpatched clients keep the old behavior with zero risk.

---

## S10 — 2026-12-03: the server-entry op map (docs v3.1)

**State at start**: HEAD cd4d308 (v2.1 binaries live); memory pack v3.0 in
 download/ (NOT yet committed at repo root — repo-root copies are still the
old v2.1 docs; user action pending from S9).

**User question**: exact data of the player-entry flow (channel selection →
char-select) + can the server load DB info at entry to sync the client, like
RAKION_V925_INVENTORY_ACTIVE_SYNC does?

**Done**: dotnet SDK + ilspycmd reinstalled (sandbox recycled); ONE decompile
pass of the live RakionWorldServer.dll (f9aa65…, verified = v2.1); extracted
the complete entry op map — wire frame format, DispatchAsync chain, op 12
login payload + the LoadAndLogAsync DB-query list, SendLoginResponse burst
(char list 0x0C contents, dead op 752/753 confirmed from source, wallet
0xE3/0xF4 at login), op 14 SuccessUdp, op 1 EnterChannel (pre-assigned
group), op 20 CharacterSelect → EnterChannelLobby (first line = v2.1 sync).
Cross-checked every step against world.log 11:57:39→11:57:45. CACHE.md →
v3.1 (new §6.7); LEARNING.md S10; WORKLOG.md this entry.

**Answer shipped to the user**: the mechanism they describe already exists and
is live = v2.1 (fires at EVERY character selection; world.log confirms the
full 5-step sequence). The server loads the whole DB at login and pushes what
the client can accept at each screen state; inventory data can never be
delivered earlier than char selection (client screen-gating). Open idea from
CACHE §8 that WOULD add value: the post-match re-sync.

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
