# CACHE.md — Rakion Server Knowledge Base (RiXGames V925)

> **Purpose**: This file is the persistent memory/cache of how this server works.
> Read this FIRST in any new session before touching anything. Keep it UPDATED
> every time you learn or change something. This file MUST always ship in the zip.
>
> **The memory pack = CACHE.md + LEARNING.md + WORKLOG.md. The zip ALWAYS carries
> those three (and ONLY modified/created files — never intact ones).**

**Repository**: https://github.com/AmyRose21/Serverfiles-RiXGames-V925

**S60 (2026-12-05 — v33 GRAND PALADIN ANGEL: MODO IMPARABLE)**: USER: "cambiemos el nombre del angelkinghexp a Grand Paladin Angel y colocale el modo imparable (como el musketer king y diablo que no entran en anim de dolor); energia 1050→3000, daño +65%, recovery 1.5, speed distanse base +100%, atack speed distanse +100%, vision +40%; velocidad de movimiento igual". RE (deep8_imparable.py): vt[68] ReceiveDamage del boss = 0x35176b10 COMPARTIDO (Exp copy @0x9a9000 slot[68]; angel retail; musk-king @0x354fe8ec) — el "no dolor" del king NO está en el vtable. 0x35176b10 = dispatch de EFECTOS por [DI+0x50] con EXENCIÓN GOLEM en CADA rama: IsOfClass(this,'NpcMasterGolem' str @0x354e570c / 'NpcGoldGolem' @0x354e56fc) vía IAT [0x354be07c] → skip; ramas: 0x72→stagger 0x175690 (call @0x35176c10 tras guardar daño [this+0x390c] vía 0x35158f40), 0x7f→0x167f80, 0x70→AcidPoison, 0x81→0x1680c0, 0x83→0x175410; stagger 0x175690 = knockdown 0x170230 + estado 0x125ed0(this+0x3920) + efecto visual CreateEntity clase 0x44d09; 13 call-sites al stagger en .text. LA COLA 0x35176d30+ aplica el DAÑO DESPUÉS del dispatch (virtual slot 0x258 + [ebx+0xb8] atacante + [ebx+0xbc] tiempo + factores NpcDragon2/NpcPanzer4 tipos 6/0xa/0xb/0xe vía IAT [0x354be6a0]) → saltar el stagger NO toca el daño (el tratamiento golem retail). V33 DLL (fix_v33_imparable.py, sobre v32): hook E8 5B @0x176c10 → stub 18B @.exp2 0x9a9a60: cmp [ecx+0x38ac],0x9c / jne retail / ret / retail: jmp 0x35175690 (patrón v10; ecx=this del 'mov ecx,ebx' previo; E8 igual → solo 4 bytes diff; rel32 → 0 relocs, ASLR-inmune). MD5 ddcc30a9af14907940673877a930c5bb. VERIFICADO: verifica_v33.py 18/18 (solo .text rel32 del hook + stub 18B; .reloc/.rdata/.data/headers idénticos; nodos runtime 0x9a9b00 intactos; stubs v11/v32 intactos) + emu_v33.py unicorn 5/5 (bases 0x606b0000/0x70000000: boss→mock-stagger NO ejecutado, pila balanceada; angel 103/king 52/slot 0→mock ejecutado; convergencia 0x176d30). PENDIENTE archivos del usuario (creatures.dat 3 copias, items.dat 2, creaturebook.xml, creaturelist.txt — NO están en el sandbox): fix_v33_creatures.py (auto-detect H por firma s6-v12 3.5/8.4/13.2 en bloques 103+156 distan 53×8316 + compuertas linaje v12: s4-156=1050/3108/5166, s4-103=250/740/1230, s7 432, s9 216, s10 1.0, s11 504, s16 3.0, s20 100; CAMBIOS bloque 156: s4 ×3000/1050 (nv1 3000, nv99 14760), s16 ×1.65 (3.0→4.95), s10 FLAT 1.5, s9 ×1.4 (216→302.4), s7 ×2 (432→864), s11 ×2 (504→1008); INTACTOS s6 panel-Speed 3.5 y s20 movspeed 100 y bloque 103; series offsets in-block: s0@0 s1@396 s2@792 s3@990 s4@1188 s5@1386 s6@1782 s7@2178 s8@2574 s9@2970 s10@3366 s11@3762 s12@4158 s13@4554 s14@4950 s15@5148 s16@5544 s17@5940 s18@6138 s19@6336 s20@6534 s21@6930 s22@7326 s23@7524 s24@7920 end@8316; 4B-float: s0,1,5,6,7,8,9,10,11,12,13,15,16,20,21,23,24; 2B-u16: s2,3,4,14,17,18,19,22) + fix_v33_nombre.py (items.dat 8156 'AngelKnightExp'→'Grand Paladin Angel', parser cliente completo + rebuild +5B nombre NUL variable, sentinel u16 42501 @offset 0; creaturebook.xml replace; creaturelist.txt check-only; .ecl NO se toca; iteminfo re-sincroniza al boot por Catalog925 upsert). REGLA #88 (imparable = exención por NOMBRE por rama; NUNCA renombrar la clase del boss a nombre golem — cruza a todos los IsOfClass del juego), #89 (expectativas de batería desde el diff computado, no el tamaño nominal; offsets absolutos consistentes), #90 (editores de datos con auto-detección por firma + compuertas de linaje que abortan).
**S61 (2026-12-05, LATEST — v33 COMPLETA: stats+nombre EJECUTADOS sobre el repo del usuario)**: USER pushed github.com/AmyRose21/Serverfiles-RiXGames-V925 (33,807 files, single commit cac239b4 'ewe') containing the v33 DLL (ddcc30a9) + ALL the data trees that S60 was waiting for. Executed on WORK COPIES (golden rule: copy first, work on the copy; pristine backups in /home/z/my-project/work-orig/). (1) creatures.dat v33 = MD5 a3b179b4cb0aa554f91bbeac80ea4ae3 (1,388,640 B): fix_v33_creatures.py gates PASSED on the ROOT copy (H=0; s6 sig 3.5/8.4/13.2 hits incl. blocks 103/156 at 0x13301a/0x13d286 = 53*8316 apart): block 156 ONLY — s4 u16 HP x3000/1050 (1050->3000 nv1, 8880 nv50, 14760 nv99), s16 float dmg-mult x1.65 (3.0->4.95), s10 recovery FLAT 1.5 (99 levels), s9 vision x1.4 (216->302.4), s7 SpeedDist x2 (432->864), s11 AtkSpeedDist x2 (504->1008); UNTOUCHED: s6 panel speed (3.5/8.4/13.2), s20 real movspeed (100), block 103, all other 159 blocks. (2) FOUR-TREE LINEAGE MAP of creatures.dat in the repo: root=v12 live e8540aa8 (s6=3.5, s10 king curve 1.0..10.8, s16=3.0, s4=1050); client-data=v9 output 89d579a9 (s6=12.6, s10=14.4, s4=1050); 'datos de rakion'=retail 2c636e07 (s4-156=250=103, s16=1.5); DataSetup=old pre-v9 boss-tuned 4d3d0fb7 (s4=525, s7=216, s9=108, s11=252, s10=7.2, s16=1.5 = the S30-documented boss-tune baseline v9 doubled). Canonical v33 built ONLY from root v12 (rule #17: build from the INTENDED LIVE state) then propagated IDENTICAL to all 4 trees (house style of v9-v12 '3 copias'). (3) items.dat 8156 rename 'AngelKnightExp'->'Grand Paladin Angel' BOTH trees: datos a06ab463->b3649678, client 14f469e3->9adfa155; insertion-only +5B at name field (0x78b9f), 4574 records re-parse identical IDs, all other records byte-identical (content compare with +5 shift after record #1418), tail sentinel region identical; the 5 PRE-EXISTING inter-tree diff bytes (0x9196d/0xa3e39/0xa3f2c/0xa4038/0xa5136 = tiny flags in other records) preserved untouched. (4) creaturebook.xml = ItemIDs ONLY (no names; 108 <Creature ItemID=...> entries incl. 8156) => NOTHING to rename — fix_v33_nombre.py correctly reported 'no aparece'. creaturelist.txt line 156 = Classes\\NpcAngelKnight1Exp.ecl (internal name, by-design untouched). (5) entitiesmp.dll v33 in-repo re-verified independent of the house script (which hardcodes /home/z/my-project/work/repo/v32+v32 paths): hook E8@RVA 0x176c10 (file 0x177010 due .text VA 0x1000/raw 0x400) -> rel32 = stub 0x9a9a60; stub 18B @file 0x6dd660 = 81 B9 AC 38 00 00 | 9C 00 00 00 (cmp [ecx+0x38ac],0x9c) | 75 01 (jne+1) | C3 (ret) | E9 1E BC 7C FF (jmp 0x175690 stagger retail); capstone-confirmed; v32 stub @0x9a9900 opens with its documented gates (cmp [ecx+0x7c4],1; jne — NOT a push-ebp prologue); runtime node zone @0x9a9b00 all zeros; MD5 ddcc30a9af14907940673877a930c5bb. (6) BATTERY: creatures 12 checks x 4 trees = 48/48 + items x2 (parse 4574/EOF-177B-tail/dup-free/name swap/record content) + DLL 5/5 + .ecl 4e3ba3b3 untouched => OVERALL OK. PENDIENTE: user in-game test of v33 COMPLETE (imparable + stats + nombre); DB iteminfo auto-sync at World restart (Catalog925 upsert) or manual UPDATE iteminfo SET itemname='Grand Paladin Angel' WHERE itemid=8156.


**S59 (2026-12-05, LATEST — v32 AIRTOUCH-FIRECHAIN: Plan B, la espada dispara la CADENA RETAIL DEL FIRE al tocar)**: v31 tampoco dañó en vivo. USER pidió el Plan B: desmontar la Nak/Blazer para saber que necesita un proyectil para dañar. RE COMPLETA (deep6a-7o, ~22 scripts): (1) **SISTEMA NpcProjectile** (clase 0x1f5, registro de eventos @0x35642bd0: tick=0x352cab50, 0x1f50000-0x1f5001f→handlers 0x352d2xxx-0x352d4xxx): TODOS los ataques ranged NPC (Blazer tipo 0x4e / Dragon 0x57,0x58,0x5a / Crossbow 0x51 / Longbow / Golem 0x50 (physics 0x40000207 DIFERENTE) / Succubus 0x52 / BerserkerWolf 0x53 / Medusa 0x54 / Pirate 0x55 / Yeti 0x56) crean NpcProjectile con **SetPhysicsFlags(0xa0000204)+SetCollisionFlags(0xa3ac08)** — esos flags son los que hacen que el MOTOR genere touch-events; la espada NO los tiene => la atraviesa todo. El handler 0x1f5001a=0x352d4360 (Main/state machine CRationalEntity) procesa 0x50003..0x50011 (0x50005=vuelo, GetNearestPolygon para el suelo); impacto=handler 0x1f5001d=0x352d4b90, switch por [ent+0x368] tipo-arma; explosión común blazer/dragon=0x352cf0f0 → SpawnChild 0x352ca7b0 (CreateEntity(placement,0x1f501,-1,0)+Initialize) + **dealer de área** (0x352d1930: CreateEntity(0x1f504)+SetParent+Initialize(evDmg 0x3503ed00 familia 0x25b, handlers 0x3503f6f0/900/ec00/eca0 — entidad LÓGICA, physics/collision=0). (2) **NINGÚN proyectil entrega vt[68] directo**: 53 sitios [reg+0x110] TODOS en zona IA 0x3517-0x3525; tick veneno real 0x35214d60 entrega victim->vt[68](THIS=NPC DUEÑO,&DI) — atacante=combatiente con equipo; con atacante=ESPADA el receptor descarta (raíz de la falla v31). (3) **CADENA DEL FIRE AL 100%**: Fire 0x3515c1e0 = ctor DI 0x35004c90 + FillDamageInfoParam 0x35168980 (stats del ATACANTE vía 0x35165140(this,state), escala nivel 0x35165160/0x35029af0) + DI+0x50=0x72 + **evento EIceWind** (ctor 0x35110500: llama [0x354be23c] CEntityEvent::ctor(0x49a0000), vtable 0x354c8aa0, [0x354be4cc] CEntityID x2, [0x354be3b8] ClearToDefault(float&); layout {vtable,+4,owner+8,target+0xc,range+0x10,DI+0x14 0x78B}) + GetPlacement + **CreateEntity(ESPADA,placement,0x56a01,-1,1)=hijo CIceWind + Initialize(hijo,&ev,1)**; el hijo (registro 0x49a @0x356307a8: 0x49a0001=0x3510fb90, 0x49a0002=0x3510fdc0, spawner IceBall 0x3510fd40=CreateEntity(0x49a01)+Initialize ← llamado 0x351101d4/0x351101ef) recibe TOUCH del motor y filtra: toucher==owner / 5 clases proyectil (IsOfClass) / **TeamCheck(0x3533d9f0)(toucher,owner=ESPADA)** — por eso el fire daña al dragon (equipos distintos) → vt[104]+estado daño. La lluvia (0x35158670) llama 0x3515ec70(sword,target,&sword+0x630) ([0x630]=punto derivado del target, la dirección fallback del Fire) y pone [0x7d0]=0, [0x7c4]=1. (4) **THUNKS de import** (jmp [IAT], .text original reloc-cubierto): CreateEntity 0x353fd1ee→[0x354be06c], Initialize 0x353fd1e8→[0x354be068], GetPlacement 0x353fd200→[0x354be078], CTString::ctor 0x353fd1fa→[0x354be074], memset 0x353feab0→[0x354bf280] (¡CDECL!), sqrt 0x353feba2, oper-new 0x353fe9c0. (5) **v32 = slot vt[73] @0x354e5158 + stub 336B @0x9a9900**: gates v31 idénticos + IsDead(thunk) + CollisionDist [0,4.0] + latch [0x39b8] + **RECETA FIRE RETAIL EXACTA**: ctor evento EIceWind REAL + ctor DI REAL + Fill(ESPADA,&DI,1)+0x72 + owner=espada/target=dragón/range=50.0f + rep movsd 0x1e + GetPlacement(ESPADA)(thunk) + CreateEntity(ESPADA,placement,0x56a01,-1,1)(thunk) + Initialize(hijo,&ev,1)(thunk) → la cadena retail nace PEGADA al dragón; espada intacta (fire del suelo sigue) + tail-jmp Main. EMU 17/17 (incluye contenido completo del evento validado + LOOP12 + ASLR + FS página 0). MD5 v32 **c29596ad6512d5a45c79708e17b13dec** (stub 235f8c699fdb9b60046a40d188ae8ffc 336B; v31 67d466ca SUPERADA). Modelos SIN CAMBIOS. REGLAS #83-87 (LEARNING S59): atacante-identidad; mocks CDECL vs ret-N; SIGPIPE de head; FS unicorn 32-bit = página 0; inmediatos con struct.pack.

**S58 (2026-12-05 — v31 SWORDHIT-FIREKEEP: fix de la v30 que no golpeaba EN VIVO; SUPERADA POR v32 — NO instalar)**: user instalo la v30, video: "las espadas atraviesan al dragon" sin dano y el juego ESTABLE. RAIZ: el stub v30 llamaba **IsValidForEnemy(0x166b20) con THIS=LA ESPADA** — la funcion real exige checks sobre el THIS que un efecto visual no pasa: cmp [this+0x7e8]==0; target!=[this+0x628]; y el **TEAM CHECK 0x33d9f0(target,this): compara byte [ent+0x26c] de AMBOS; la lluvia (0x158775..0x158ad8) solo escribe owner[0x364]/target[0x368]/DI[0x4e4,0x4e8]/delay[0x380] y NUNCA [0x26c] => espada con equipo por defecto = "mismo lado" que el dragon NPC => IsValidForEnemy retorna 0 CADA TICK => cero entregas. El llamador retail en la familia = ShouldHit(0x15c520) con THIS=EL FUEGO (combatiente con equipo). IsOfClass MapItem/BoxItem/Player+[+0xb9c] completan la funcion. (2) BUGS LATENTES hallados en auditoria del stub v30: LEAK x87 (CollisionDist st0=dist + fld 4.0 => tras fcom UN fstp deja el dist en la pila: 1 registro/tick, a los 8 checks el motor entero = QNaN) y CENTINELA (CollisionDist -1.0 con GetRenderType∉{9,0xA} contaba como contacto <= 4.0). (3) **v31 = mismo slot vt[73] @0x354e5158, stub 237B @0x9a9900**: FUERA IsValidForEnemy; validacion minima **IsDead via el THUNK DE IMPORT 0x353fd980 = jmp [IAT 0x354be59c] (FF 25 9C E5 4B 35, .text original reloc-cubierto; llamada nuestra rel32 = ASLR-safe)**; CollisionDist en [0,4.0] con **ftst** de centinela (C0=dist<0 => nohit 1 pop; dist>4.0/NaN => nohit 2 pops; hit => 2 pops); entrega = receta Fire exacta (ctor DI 0x78B — el ctor 0x35004c90 escribe hasta +0x74 — + Fill(ESPADA,&DI,1) ret8 + 0x72 + victim->vt[68](ESPADA,&DI)); **latch one-shot en [espada+0x39b8]=1** (CAMPO MUERTO: solo el init del estado espada 0x15b2e0 — evento {handler,global=0x354ce0a0,id=0x56a0008,param=-1} @0x35633c98 — lo pone =0 y NADIE lo lee; [0x7c4]=1 SOLO lo pone ese init => toda espada nace limpia; struct >=0x39c0 pues Fire lea [esi+0x39bc]) y **EL TARGET NO SE NILA: la espada que golpea CONSERVA [0x368] => su FIRE DEL SUELO SALE IGUAL** (pedido "no solamente la explosion"); [0x7d0] PROHIBIDO como latch (poll1 lo resetea => multi-hit). (4) EMU v31 17/17: IsDead mockeado EN EL SLOT DEL IAT (como el loader, ejercita el thunk real), PROBE DE PILA FPU CONDUCTUAL en cada escenario (unicorn NO modela el tag word del fnstenv: 0x0000 constante => probe = 8×fld1 + fcom st(7) + fnstsw ax, limpio <=> (FSW-hi & 0x44)==0x40) + LOOP x12 (12/12 entregas) + centinela -1.0/NaN/4.1 NO-hit + 3.9/4.0/0.5 hit + rebase ASLR 0x60000000. (5) **TEST NEGATIVO**: la MISMA bateria contra el DLL v30 reproduce el video (las 5 escenas de hit entregan 0 — IsValidForEnemy REAL con TEAM CHECK real) => bateria fiel al vivo. MD5 v31 entitiesmp.dll **67d466cacbc32820ec68cba480acbab6** (stub 97c6fa81762d203632d9c42dcc301fa3, 237B; base v24 c486cc10 intocada; v30 52729380 SUPERADA). Modelos: SIN CAMBIOS vs v30 (mismas 3 restauraciones retail incluidas). LECCIONES #80-82 (LEARNING S58): nunca llamar una funcion retail con un this de otra clase que el llamador original; mock de callee valida tu suposicion no los datos vivos (+ control negativo obligatorio); disciplina x87 = contar push/pop en cada camino (fstp st(0) saca lo ULTIMO, no el retorno de la funcion). PENDIENTE en juego. PALANCAS v32: radio 6.0/8.0 = 1 immediate (0x40C00000/0x41000000); golpear a CUALQUIER enemigo en el camino = enumerador AABB (contenedor 0x15af0 + IAT 0x354be4b8 + filtro de equipo del OWNER); si vuelve a fallar silenciosamente: log stub escribiendo [0x39b8]=2 al salir de cada gate.

**S57 (2026-12-05 — v30 SWORDHIT: LA ESPADA GOLPEA EN EL AIRE, primer DLL desde v24; SUPERADA POR v31 — NO instalar)**: user: "buscaba era colocarle hitbox a la espada del ataque 2 ... no modificar el michael". (1) NOMBRES: la espada que llueve = AngelKnight_Sword_Fire.SMC (aunque el nombre diga "fire"); michael.smc = cuerpo del fire del suelo; angelknight_sword.smc = espada melee. (2) LA LLUVIA VIVA (0x158670, v24): 10 espadas/volea (cmp eax,0xa @0x158ad5), cada FreeFall con owner[+0x364]=angel, target[+0x368]=[angel+0x628], DI[+0x494] (Fill(this=ANGEL,1)+[+0x4e4]=1), delay i*0.75[+0x380], dir[+0x398..3a4], modelo[+0x378]. (3) Main 0x15b1c0 = base 0x176780 + poll2 (state==1 && latch[0x7d0]==0 && target!=0 → Fire(this,&target,&bonePos,50.0,state) + latch=1) + poll1 (reset+vt[157]). (4) Fire 0x15c1e0: DI local (ctor 0x35004c90 + Fill(this=ESPADA,1) ret8 + DI+0x50=0x72) + CreateEntity(0x56a01)=CIceWind en "R Hand" apuntado al target SOLO si el cono cos[0x354c1a08]=20.0 pasa (134 xrefs=COMPARTIDA) — sino RECTO ABAJO: por eso el fire nunca llega al volador. (5) ENTREGA DIRECTA (tick veneno 0x214d60 @0x215011): edx=[victim]+0x110; push &DI; push atacante; ecx=victim; call edx ret8. IsValidForEnemy 0x166b20 ret4. CollisionDist 0x16a2f0 ret4 = dist centros − 0.5×Zlen(caja ENEMIGO) − 0.5×Zlen(caja PROPIA) (!!!); GetRenderType∉{9,0xA} → −1.0. (6) VTABLE 0x354e5034 (320+ entradas): 73=Main@+0x124, 68=ReceiveDamage 0x15c840@+0x110, 104=ShouldHit@+0x1a0, 130=SetDefaultProperties@+0x208, 157=0x15c170, 158=Fire@+0x278; compartida FreeFall(ctor 0x158f70/0x158fab)+CIceWind(New 0x15c7d0/0x15c820); los stamps 0x158ea0/0x159040 re-sellan 0x354e52b4 (otra familia). (7) **v30 = 1 cambio**: slot vt[73] @0x354e5158 (reloc HIGHLOW ya existente → swap de valor = ASLR-safe, 0 edits reloc) → stub 208B @.exp2 0x9a9900 (zona v14; libre 0x9a9850..0x9aa000; 0x9aa000+ OCUPADO 70KB): gates(state/latch/target/owner-slot156) → IsValidForEnemy → CollisionDist<=4.0f (fcom/fnstsw/test ah,1 + test ah,0x41>=0 — FCOMIP NO existe en capstone/unicorn) → ctor DI + Fill(this=ESPADA,1) + 0x72 + victim->vt[68](espada,&DI) → latch=nilar[+0x368] → jmp Main retail (ecx=this). Sin refs absolutas. (8) CONFOUND: la caja propia entra en CollisionDist → v27(Z 50.25) haria burbuja ~32 → v30 RESTAURA michael.smc (842791c9) + sword_fire{,_b}.smc retail (7bb1368f/97e81f5e, 2 lineas c/u vs v27). MD5 v30 entitiesmp.dll 52729380ea250dfc6a57d942b6018e0e (stub 24c1ed5a, 208B). EMU 12/12 (gates+contacto+latch+stack+ASLR rebase). REGLAS #75-#79 (LEARNING S57): patrón Main-wrapper = via segura; receta de entrega directa; latch=nilar target; CollisionDist usa la caja PROPIA; FCOMIP inexistente → idiom retail. PENDIENTE en juego. SI EL RADIO QUEDA CORTO: 1 immediate (0x40800000→6.0/8.0). SI QUIERE GOLPEAR A CUALQUIER ENEMIGO EN SU CAMINO: enumerador AABB (contenedor 0x15af0 + IAT 0x354be4b8 + filtro 0x33d9f0) = stub mas grande mismo patrón.

**S56 (2026-12-05 — v29 THE FIRE'S REAL MODEL = Michael.smc + the v28 correction)**: user vetoed the ice ("no podemos mejorar el ice... afectaria a las icewind y las haria mas fuertes... el codigo es lo unico que puede resolverlo?"). VERDICT (all read-only, on the GitHub entitiesmp.dll = the LIVE v24, MD5 c486cc10 byte-verified identical): the user was RIGHT, and v28 was a DOUBLE error. (1) IceWind.smc/redIceWind.smc are the BODIES of the retail IceWind CREATURES (NpcIceWind2 → "ModelsSV\NPC\IceWind\IceWind.smc" [0x354f44d0-area], NpcIceWind4 → redIceWind.smc, CBlackIceWind → "ModelsSV\NPC\BlackIceWind\IceWind.smc") — enlarging them changes the IceWind cells' bodies/reach = exactly the collateral the user feared. (2) THE FIRE'S MODEL WAS NEVER IceWind.smc: S55 INFERRED it from the class-manifest name ({3,0x56a01} = "EFNMClasses\IceWind.ecl" @proj 0x4989db) without verifying the id→file mapping. The fire's init thunk (0x158bd0 — the record's Initialize, NOT the exported virtual ?SetDefaultProperties@CIceWind@@ = 0x110080, a field-reset; CBlackIceWind's = jmp 0x110080) calls SetSkaModel(0x56b0a), and the ONLY registration of 0x56b0a in the whole binary (proj 0x498890) maps it to **"EFNMModelsSV\NPC\Michael\Michael.smc"** — the MICHAEL archangel spirit (its state-effect models: "ModelsSV\NPC\Michael\Attack_02/03/04\rebirth.mdl" @0x354c4df0/0x354c4e1c/0x354c4e48, pushed at proj 0x173d9/0x173ff/0x17425). (3) SURGICAL CENSUS: 0x56b0a appears EXACTLY TWICE in the binary (definition 0x498890 + consumer 0x158c21); the Michael.smc name-string is pushed ONCE; classes/ has NO michael.ecl (icewind.ecl/npcicewind.ecl/blackicewind.ecl/freefallmodel.ecl/basiceffect.ecl exist; icewind.ecl = "Package: TFNM Bin\Entities.dll / Class: CIceWind"); NO export contains "Michael" (no CNpcMichael); the ONLY other consumer of the IceWind.SMC path in code = the CELL-MAPPER (proj 0x131c84-area, jump table 0x35131d30, cell index → default body model; IceWind case @0x131d00 pushes [0x354e04dc]) which belongs to the CREATURE side. => **Michael.smc is EXCLUSIVELY the fire's damage body: editing it is 100% surgical — zero DLL bytes, zero IceWind collateral.** (4) "EFNM" = the client-data namespace prefix (EFNM + path relative to the client root: "EFNMClasses\IceWind.ecl" → classes\icewind.ecl; "EFNMModelsSV\NPC\Michael\Michael.smc" → modelssv\npc\michael\michael.smc). (5) The range-50.0 float @0x354c2580 is DEAD as a lever: 80+ .text references engine-wide (a SHARED constant — editing it would touch dozens of unrelated things; also kills the old "next lever" note from S55). (6) The DLL-side answer to "is code the only solution": NO — the fire's hitbox is a MODEL ASSET (Michael.smc), never a DLL problem; making the falling SWORD hit mid-air would need new code (forbidden), but the FIRE was always the damager and wears an editable file. v29 EDIT (text only, DLL untouched): michael.smc (repo "datos de rakion/modelssv/npc/michael/michael.smc"; pristine MD5 842791c91fea65b3c96257d3fe85e19a; original "Default" {-0.5,0,-0.5,0.5,2.7,0.5} = a matchstick + ALLFRAMESBBOX {-0.5,0,-0.5,0.5,2,0.5}) → BOTH lines = {-8.0,-23.5,-23.5, 8.0,23.5,23.5} (X 16 wide, Y 47 tall, Z 47 long toward the target — the fire spawns oriented at it). MD5 v29 d3a9784778a79b64b1371390a3ed7002. VERIFIED: scripts/verifica_v29.py ALL PASS (19 checks). PENDING in-game. v28 MUST NOT be installed (if it was: restore both IceWind originals from git, MD5s 67c2d3d74ce7f3479e477247c040f5d0 / a9fc7c4058d20712ea7b996bfd24d7a1). v27 sword files: damage-irrelevant either way (keep or revert). Ladder: if ALL fire damage stops (rule #65, L=47 feeds the sector-sample) step down 32/26; if the highest dragons still miss step up 63/79 — always 2 lines, never the DLL. RULES: **#71 NEVER infer a model file from a class/.ecl NAME — trace SetSkaModel(id) → the id's ONLY registration (AddComponent [0x354be218] / CreateClass [0x354be214] cluster at proj 0x4987xx-0x49axx) → the filename string; then CENSUS the id and the string (all pushes + data refs) before calling the edit surgical; #72 the model assignment lives in the class RECORD's init THUNK (0x158bd0 = the 7-thunk trailer pattern of S28), NOT in the exported virtual SetDefaultProperties (0x110080 = field reset)**; #73 IceWind.smc/redIceWind.smc = retail IceWind CREATURE bodies (NpcIceWind2/4) — user-vetoed, never edit; #74 Michael.smc = the fire's EXCLUSIVE damage body (the only entity in the whole game wearing it).

**S55 (2026-12-05 — v28 THE FIRE'S HITBOX + full damage-path RE; MODEL CLAIM CORRECTED BY S56)**: user: "sigue igual... hagamos algo distinto: la espada puede golpear tambien? se le puede colocar una hitbox?" COMPLETE RE (read-only, corrects the whole v25-v27 premise): (1) FreeFall::Main 0x15b1c0 has ZERO enemy-damage code — the falling sword is 100% cosmetic (CNpcBase::Update physics/FSM + marker bones + Fire at the FIRE_Flag frame). A mid-air sword hitbox would need NEW DLL code = the forbidden stub zone (v14-v22). (2) Fire 0x15c1e0 does NOT damage either: it builds EIceWind{owner=sword, target=THE STORED DRAGON [0x368], range=50.0 (float const @0x354c2580), DamageInfo type 0x72 filled via FillDamageInfoParam} and CreateEntity(0x56a01) spawns the CIceWind — the FIRE — at the "R Hand" bone position, ORIENTED toward the target (GetBonePositionAbs("R Hand") + target placement + target->vt[80]()+0x18 height offset; if CanAttackEnemy(target, cos(20 deg)) fails, direction = straight down). (3) The CIceWind is the ONLY damager: its init (0x158bd0) = SetPhysicsFlags(0x40000207) + SetCollisionFlags(0x37c02) + SetAlive + InitAsSkaModel + SetSkaModel(0x56b0a) + Jump(0x56a0031). MODEL CLAIM CORRECTED BY S56: S55 said "model = IceWind.smc" — WRONG, inferred from the .ecl name; the real model = Michael.smc (see S56). (4) WHY v25-v27 NEVER WORKED: the sword's box only feeds ShouldHit's SECTOR-SAMPLE distance (eye+dir*L) — it was NEVER a damage volume. Not the size — the wrong MODEL. (5) ShouldHit 0x15c520 FULLY decoded: takes NO parameters, tests ONLY the stored target [0x368]; IsValidForEnemy + 2 state machines idle + Attack_02/03/04 NOT playing + the sector logic: if birth-sector [0x3790] == GetSectorFromPoint(eye+dir*L) => SUCCESS (the normal open-arena case — CORRECTS S53, which over-generalized the sector-crossing branch as the main condition); else sample sector must equal the sword's current sector AND the target must be in the birth sector; then s14==1 skips the range window entirely. (6) IsBoneFlagOn 0x166e10 = marker bone whose RELATIVE Y > 0 (the animation-driven boolean trick); GetBoneID 0x15f7c0 on a MISSING bone = FatalError — so entities of this family can only use models with FIRE_Flag/HIT_Flag/R Hand bones (angelknight.bs and icewind.bs HAVE them; the sword .bs does NOT — only Blade_Start/End). (7) Full vtable 0x354e5034 mapped (68 ReceiveDamage 0x15c840, 73 Main 0x15b1c0, 104 ShouldHit 0x15c520, 157 = 0x15c170 HIT_Flag one-shot visual trigger for states 2/3/4, 158 Fire 0x15c1e0); FreeFall and CIceWind share the class code — state [0x7c4]: 1=sword, 2/3/4=fire visuals (Effect_HitNormal/Effect_Heal/ESpawnEffect); the per-state visual fns 0x15bc30/0x15b100/0x15bd10 send stage-effect events (0x1f40/0xbb8) via ApplyStageEffectItemSendEventByTargetType. v28 EDIT (SUPERSEDED/WRONG FILE — see S56): IceWind.smc + redIceWind.smc, COLISION "Stand" AND ALLFRAMESBBOX = {-8.0,-23.5,-23.5, 8.0,23.5,23.5}. MD5: 7996c3049dacd9b55372009b02e672f8 (icewind), 1f04f2e53dc8002a3272701f74bf0981 (red). Tool `set-fire` preset (retargeted to Michael.smc in S56, same values). VERIFIED: scripts/verifica_v28.py ALL PASS. RULES: #68 the falling sword is COSMETIC — all rain damage flows through the CIceWind fire entity; never tune the sword's box for damage; #69 bone flags = marker bones with relative Y>0, and GetBoneID on a missing bone = FatalError, so this entity family's models must carry FIRE_Flag/HIT_Flag/R Hand bones; #70 trace the damage volume before tuning boxes: follow Fire/CreateEntity + the spawned entity's init SetSkaModel — edit the DAMAGER's model, not the launcher's.

**S54 (2026-12-05 — v27 HITBOX x47, later found damage-irrelevant in S55)**: user feedback on v26: "aun no puede golpearlo, 20 no es suficiente, colocale 47". v27 EDIT (text only, DLL untouched): BOTH sword SMCs, COLISION **AND** ALLFRAMESBBOX = {-1.5,-0.75,-47.0, 1.5,0.75,3.25}: Z length 23.25 -> 50.25 (47.0 units ABOVE the hilt + the original 3.25 below); X 3.0 / Y 1.5 unchanged from v26. MD5: ddef208f8c7487588f1f851c575a7a76 (normal), 00c34e2074b800822e32f44fe29c1d84 (_B). VERIFIED: scripts/verifica_v27.py ALL PASS. In-game: "sigue igual" — and S55 later proved WHY: the sword's box was never a damage volume (only the sector-sample distance). The v27 files are still installed on the user's client; harmless (documented in MANIFIESTO-MD5-v28.txt for rollback).

**S53 (2026-12-05 — v26 HITBOX TALLER + RE del porque)**: user feedback on v25: "noto la mejora parece" but the swords still miss the dragons in the air ("puedes aumentar su hitbox de fire"). NEW RE (read-only): (a) the ShouldHit range bracket is series s14 (u16 @ NpcData+level*0x84+0x48 — S49 MISLABELED it s18): s14==0 -> distance window ([0x57c] < [0x5a8] <= [0x580]); s14==1 -> SUCCESS unconditionally; s14==2 -> hit if [0x5a8] >= [0x584] or > [0x580] (long-range mode). s14=1 for slots 0/9/103/156 at every level => the range check AUTO-PASSES for the sword => range is NOT the blocker. (b) THE SECTOR TRIO: [sword+0x3790] = the sword's OWN sector, stored by the fn @0x165180 (GetEyeVectorInAbsSpace + GetSectorFromPoint IAT 0x354beb1c). ShouldHit requires sector(sample = eye+dir*L) == sector(sword eye NOW) AND [0x3790] != sector(sample) AND [0x3790] == sector(enemy eye): the hit only registers AFTER the sword has LEFT its remembered sector into a new one (it fell from the sky sector into the arena's ground sector) — exactly the user's old "la hitbox solo esta cuando la espada impacta al suelo". (c) COUPLING: L = GetCollisionZLength = maxZ-minZ is ALSO the sector-sample distance — a taller box pushes the sample point farther horizontally; if the sample leaves the sword's current sector, ALL sword hits stop (the failure mode to watch). (d) FreeFall New thunk 0x157fe0: alloc 0x39b0, ctor 0x1777a0, vtable stamp 0x354e450c, CTStrings +0x39a8/+0x39ac; SetStateData 0x16ef90 fills [0x38d0]=s22 flying, [0x804]=s23, [0x808]=s24, HP via vtable calls — it does NOT fill [0x57c..0x584]. v26 EDIT (text only, DLL untouched): BOTH sword SMCs get COLISION **AND** ALLFRAMESBBOX = {-1.5,-0.75,-20.0, 1.5,0.75,3.25}: Z length 3.2 -> 23.25 (20.0 units ABOVE the hilt + the original 3.25 below, ground impact unchanged), X 1.0 -> 3.0, Y 0.3 -> 1.5; ALLFRAMESBBOX widened to the same values so the model bounding volume never culls the bigger collision box (broad-phase safety). MD5: 60366971e4573c0914247603864ebb21 (normal), b6d1d3e34c051fc5968b932d65796033 (_B); DLL v24 c486cc10 UNTOUCHED. VERIFIED: scripts/verifica_v26.py ALL PASS (6 floats, min<max, exact values in BOTH lines, only those 2 lines differ from git HEAD, ASCII+LF, DLL intact, memory clean, tool round-trip). PENDING in-game: dragons up to ~20 above the impact band should now be reachable. IF ALL sword hits stop -> the sector-sample broke with L=23.25 -> step the box down (-14/-12) one line. IF dragons still miss -> next levers: raise the rain spawn Y (float const 0x354cf180, DWORD-safe, no relocs) or the CIceWind projectile's own box (IceWind.smc). RULES: #63 the ShouldHit range selector is s14 (row+0x48), NOT s18 — s14==1 = skip the range window entirely; #64 a falling effect only hits after it CROSSES sectors ([0x3790] logic) — "hitbox appears at impact" is a sector condition, not a box size; #65 GetCollisionZLength couples the box Z extent to the sector-sample distance: if a taller box stops ALL hits, the sample left the sector — step the box down, never touch the DLL; #66 widen ALLFRAMESBBOX together with COLISION so the model bounding volume never culls the gameplay box.

**S52 (2026-12-05, LATEST — v25 MODEL HITBOX)**: the hitbox continuation (user: "Ibamos por la parte de las hitbox... los modelos tenian las hitbox como tal"). VERIFIED IN THE DLL (read-only, capstone): the rain fn 0x158670 copies [angel+0x39ac] (the CTString "Angelknight_Sword_Fire.SMC", or the _B variant) into [FreeFall+0x378] at 0x1588f2 (CTString assign IAT 0x354be590). FreeFall ShouldHit 0x15c520 calls **CNpcBase::GetCollisionZLength 0x166680** — a correction to S49, which named GetCurrentColisionBox directly: 0x166680 calls IAT 0x354beb9c (CModelInstance::GetCurrentColisionBox), reads the 6-float box {min[3],max[3],CTString,0x1c} and returns maxZ-minZ. ShouldHit then builds the reach sample point eye + dir*L with dir=(sin(pitch+90),0,-cos(pitch+90)) (sin/cos IAT 0x354be74c/0x354be750), gets its sector (IAT 0x354beb1c) and compares it with the enemy's sector, then applies the s18 bracket (0/1/2 at [NpcData+level*0x84+0x48]) and the range triple [0x57c..0x584] vs [0x5a8]. CONSEQUENCE: the sword's reach is the Z LENGTH of its SMC COLISION box — a plain-text asset, zero DLL bytes. MODEL SPACE: Y-up (147/178 NPC bboxes have Y as the dominant axis; dragon COLISION Stand Y 0..2.5, Z -2.75..2.75); the sword COLISION is long along +Z (0.05..3.25) and thin in X/Y, and the rain spawns it with pitch 90, so +Z points DOWN: minZ is the UPWARD reach, maxZ the downward blade. v25 EDIT (text only): both `angelknight_sword_fire.smc` and `angelknight_sword_fire_b.smc` COLISION {-0.5,-0.15,0.05, 0.5,0.15,3.25} -> {-1.0,-0.5,-8.0, 1.0,0.5,3.25}: Z length 3.2 -> 11.25 (8.0 above the hilt + the original 3.25 below, so ground impact is unchanged); X 0.5->1.0, Y 0.15->0.5 for horizontal forgiveness. VERIFIED: scripts/verifica_v25.py ALL PASS (6 floats, min<max, exact values, only the collision line differs from git HEAD, ASCII+LF, DLL MD5 c486cc10 untouched, memory clean, tool round-trip). RULES: #59 hitbox size is a MODEL ASSET — edit the SMC COLISION line, never the DLL; #60 GetCollisionZLength = maxZ-minZ, so the Z extent is the reach knob and the entry name ("Collision"/"Stand"/"Default") is just a label; #61 model space is Y-up and the sword's +Z is DOWN at pitch 90, so minZ is the upward reach (keep maxZ to preserve ground impact); #62 widen X/Y for horizontal forgiveness; ALLFRAMESBBOX (Y 0..2) does not match the COLISION long axis (Z) — treat COLISION as the gameplay box, not the mesh bbox.

**S50 (2026-12-04, LATEST — RE READ-ONLY #2)**: the SKILL-STATE question (user: "la skill del angel es individual por angel o todos comparten el mismo buff?"). VERDICT: EVERYTHING IS PER-INSTANCE, NOTHING SHARED BETWEEN ANGELS. Evidence (disasm, all read-only): (a) v11 poison wrapper 0x9a9700 reads/writes ONLY [esi+0x3bbc..0x3bcc] (next-time, sub-tick count, damage, container) = fields INSIDE the angel's own 0x3c00 alloc; gate = [esi+0x38ac]==156 (its OWN stats slot). (b) sword-rain 0x158670 writes [esi+0x7d0]=0 / [esi+0x7c4]=1 (its own skill-state counters) then spawns 7 FreeFall entities 0x45f01 in loop 0x158775..0x158ad8 (cmp eax,7 jl); EACH sword gets owner=[edi+0x364]=angel, target=[edi+0x368]=[angel+0x628], own pos [edi+0x36c..0x374], own spawn point [edi+0x398..0x3a4] (S39 field map). (c) AcidPoison 0x168220: per-VICTIM state — latch [victim+0x396c], cloud-entity ptr [victim+0x3968]; if latch!=0 it only checks the OLD cloud's flags (0x18365/0x18375) and reuses/refreshes it — one cloud entity PER VICTIM, each with its own ESpawnPoison ctor 0x162a0 (vtable 0x354c4140, fields +0x8/+0xc CTSkull/params, 0x4a00000 const). (d) The only ABSOLUTE/global addresses in all three (0x354c5f10 dispersion, 0x354c8600 lateral, 0x354cf180 height, IAT slots, the __security_cookie 0x356482d8) are CONSTANTS and engine imports, not per-angel state. IMPLICATIONS: two angels in the field have independent timers/damages/clouds; a per-angel skill tune = the per-slot stat series (shared by all angels of that SLOT though — creatures.dat is per-SLOT not per-individual); individual-per-angel tuning would need an entity field, NOT a global. FLYING/REACH data (the dragon/sky-blazer complaint): s22 flying flags — dragons 9/39/40/41, BlackDragons 42-45, Blazer3 22, IceWind 8/36/37, firebirds 80/81/82/88/89, twinhead 92/93, gargoyle 113 ALL =1; ANGEL 103/156 = 0 (grounded). s18 hitdex per level: angel Exp 2880 (x2 boss) vs dragon 3000, blazer 1200, IceWind 1500 — the sword's ShouldHit reach (series s18 read per level, vt[104] 0x15c520) is in the SAME magnitude as the dragon's, but the sword's collision box comes from the ANIMATED MODEL (GetCurrentColisionBox) at impact height, and the melee cone (v13 widened cos 0) still needs the target within [this+0x580] 3D range. The "dragons too high" is a GEOMETRY problem: sword falls from Y+7.5 with dispersion 4.0, its box is model-frame-sized, dragon flies above the trajectory — NOT a stat problem. SAFE per-slot levers: s18 (hitdex), s5 (melee range), s9 (detect); per-angel levers: NONE in data (need entity-field patch — forbidden zone until re-planned).

**S49 (2026-12-04, LATEST — RE READ-ONLY)**: the sword-rain hitbox map, decoded WITHOUT touching the DLL (user: "averigua su dex y todo si queremos modificarla ESTA VEZ sin que el juego explote"). THE CHAIN (33/33 static checks PASS, scripts/verifica_hitbox_espadas.py): angel skill "lluvia" fn 0x158670 spawns 7 FreeFall entities 0x45f01 per volley (dispersion pwRandF*4.0, +1.5 lateral, Y+7.5, pitch 90/azimut 360, 0.75 s delay) each initialized with owner/target/dir/damage field 1; FreeFall (0x45f, FreeFallModel.ecl — the same {3,0x45f01} node our Exp record registers!) vtable 0x4e5034 {Main vt[73]=0x15b1c0, ShouldHit vt[104]=0x15c520, Fire vt+0x278=0x15c1e0, ReceiveDamage vt[68]=0x15c840}; Fire builds DamageInfo via FillDamageInfoParam(1) 0x168980 (stat u16 * 0.01 [0x354c0ed8], final factor 0.65 [0x354e5f38]) stamps type 0x72 and creates the REAL damaging projectile CIceWind 0x56a01 (IceWind.ecl, alloc 0x39c8, SAME vtable 0x4e5034 family) whose FIRE (0x15bc30/0x15b100) sends event 8000 with timer*0.3 to the owner's slot. THE HITBOX IS NOT A DLL CONSTANT: ShouldHit reads GetCurrentColisionBox (0x166680 -> IAT CModelInstance::GetCurrentColisionBox) = the box OF THE ANIMATED MODEL per frame (AngelKnight_Sword_Free_Fire.SMC / IceWind .mdl), plus per-level u16 series s18 (nivel*0x84+0x48) and the entity range triple [ent+0x57c..0x584] vs [ent+0x5a8]. SAFE LEVERS ranked: (1) damage = creatures.dat series (s14 dmg mult, s18) — proven path; (2) rain SHAPE = .rdata float consts (no relocs needed — floats are DWORD-safe); (3) hitbox SIZE = edit the .mdl/.SMC collision box ASSET (outside the DLL entirely); NEVER redirect code (the v14 stub = the v18-v22 crash chain). RULES: #31 read-only RE before any sword edit: 0x158670 = the rain, 0x4e5034 = the FreeFall/CIceWind shared vtable, DamageInfo+0x50 types {0x72 sword, 0x70 poison}; #32 collision geometry lives in the MODEL assets, not the DLL — resize hitboxes by editing the .mdl, not by hooking.

**S48 (2026-12-04, LATEST)**: v23 = THE FUSION the user ordered after the v13 rollback: "v17 tiene el veneno resuelto pero las espadas bug; la v13 las espadas buenas pero el veneno bug — haz UNA version con las espadas buenas y el veneno bueno". METHOD: byte-diff v13 vs v17 (both zips provided by the user) = exactly 10 regions / 317 bytes, attributed by feature: 5 regions = v17's POISON fix (XCU thunk 0x49a640: FreeFall node re-id 0x4c001->0x45f01 + node relocation BSS 0x3565d4xx -> .exp2 0x359a9b00/18/30 [the v17 BSS-overlap fix], third-node thunk 0x49a6c0 for the poison cloud {3,0x4ab04, KingSkeletonEffect.ecl}, array-dtor 0x4b8f60 2->3 nodes, record 0x9a94c0 +0x18->0x359a9b00 +0x1c=3, reloc edits [stale 0x49a6ce/0x49a6d3 out, 0x49a6d7 in, slot[181]=0xb4d8 type-11 dummy]) and 5 regions = the v14 SWORD STUB (call 0xfa6e8->0x9a9900, 314B stub, relocs slots 177/180) = the v18-v22 crash chain. FUSION = v13 + the 5 poison regions (49 bytes; creatures.dat v12 unchanged e8540aa8). MD5 31afe1ecb394ec2183a225e6965332b1. VERIFIED (regla #6): structural battery 24/24 (verifica_v23.py: two-directional diff containment, stub area = 314B zeros, call 0xfa6e8 -> retail 0xfa2e0, S27 relocs 0x9a9426/0x9a948e intact, record decode, v11 wrapper + v13 melee stub byte-identical) + unicorn XCU-load emulation at rebased base 0x606b0000 (emu_v23_xcu.py: 295,387 relocs applied, 3 XCU thunks run in real order, the killer-neighbor ctor simulated, nodes {3,0x45f01}{5,0x4600a}{3,0x4ab04} built in .exp2, engine walk FINDS all three, old 0x4c001 NULLs). RULES: #28 user-directed merges with both binaries = diff-driven feature attribution, NO re-derivation; #29 two-directional diff containment is the strongest static guarantee for any merge; #30 reusable XCU-load emulation battery (emu_v23_xcu.py) for any future component-record change.
**S33 (2026-12-03, LATEST)**: v12 = SPEED FIX: the in-game panel "Speed" stat = series s6 of block 156 ([0x56c], row+0x28). The v9 +100% (BOOST_X2 incl. s6) had doubled it on top of the boss baseline (6.3->12.6 nv1, 47.5 nv99) and v10/v11 never touched it (user: "no cambiaste nada aqui la speed sigue enorme cuando deberia ser de 3.5"). FIX: scripts/fix_v12_creatures.py copies block 103's s6 curve byte-exact into block 156 in all 3 copies -> Speed 3.5 / 8.4 / 13.2 (nv1/50/99). creatures.dat v12 MD5 e8540aa8fb5fd5bb1ed2a5b5874d82ec; DLL v11 UNCHANGED (1379fdfa). Panel-series map (from the user's screenshot + dumps): s4 HP (1050), s2 STR (110), s5 rango golpe (18), s6 Speed (was 12.6 = the complaint), s7/s11 big stats (432/504), s9 rango deteccion (216). VERIFIED: loader-replica readout s6=3.5/8.4/13.2; byte-diff vs v10 = 379 bytes ALL inside block-156 s6 area (0x13d286..0x13d411), block 103 untouched, 3 copies identical. RULES: #26 route stat complaints via the panel-series map (s6=Speed [0x56c], s5=range, s4=HP, s2=STR); #27 when the user says 'no cambiaste nada', diff their live file series FIRST before blaming the last session — the culprit here was v9 (two sessions back).

**S32 (2026-12-03, LATEST)**: v11 = the CORRECT poison per the user's correction ("es su ataque expansivo... sale una calavera y envenena a los que estan en rango; nunca en basicos"). v10's basic-attack poison REVERTED (0x158493 = retail; .text byte-identical to live v7). THE KING'S REAL POISON MACHINERY (RE): think 0x215070 keeps an enemy container at +0x3bcc (ctor 0x15af0, marker +0xc==0x10), fields +0x3bb8 acc / +0x3bbc next / +0x3bc0 sub-ticks / +0x3bc4 damage(17.0) and calls the GENERIC tick 0x214d60: AABB enumerator [0x354be4b8]+container, enemy filter 0x33d9f0 (team byte +0x26c), FillDamageInfoParam(field 1) + DamageInfo+0x50=0x70 @0x214e05, distance falloff, FireOrHit per enemy -> ESpawnPoison(0x162a0) -> CNpcBase::AcidPoison 0x168220 (thiscall: this, DamageInfo 0x78 BY VALUE, victim ptr; proven by ArchangelBase caller 0x15c9d4) = CAcidPoison skull-cloud entity + DOT. Musk entity alloc 0x3be0 > angel 0x39b0 -> v11 ENLARGES the angel alloc (New thunk push 0x3c00 @0x9a9444) so the tick's offsets are valid. v11 wrapper @0x9a9700 (168B) in vtable copy slot[73] (+2 HIGHLOW relocs: slot dword 0x9a9124, fld [const6] operand 0x9a976e): original Main 0x158520 -> slot gate 156 -> container ctor once -> engine time via vtable[76] (king's own idiom, ASLR-free) -> if time > [+0x3bbc]: re-arm (next=+6.0 const @0x9a97a4, count=3, dmg=17.0, acc=time) -> call tick 0x214d60. Two exits (gate exit skips add esp,4). MD5 1379fdfa85f8e36dbf715ecbd39ad3cd; creatures.dat v10 UNCHANGED (ac90e1f4). VERIFIED: battery 10/10 + unicorn full emulation at rebased base (3 scenarios: due/not-due/other-slot; stack balanced; re-arm values exact) — the emulation caught 5 hand-assembly bugs (jcc operand p+2, TEST AH = f6 c4 41, jmp5/jcc6 fixup kinds, INVERTED branch polarity twice, two-exit epilogue). RULES #23 reuse retail machinery by offset when the class is bigger (enlarge alloc, don't copy code); #24 ALWAYS emulate x87 hand-assembly before shipping; #25 user corrections are the spec — re-derive from their description, not from the previous session's model.

**S31 (2026-12-03, LATEST)**: v10 = speed nerf + recovery buff + POISON 3rd skill. (1) REAL movspeed = series s20 (row+0x6c -> [NpcData+0xf0] -> +0x38b4; angel 100.0 const, king musketeer 220.0); v9 never touched it — the 'too fast' was the s8/s12 timers at x0.28 net. Fix: s8/s12 back to boss-v2 (/1.8 of retail: s8=1.111 const, s12=1.667->0.556). (2) Recovery Time (book label 474) = s10 -> [0x570]; king musketeer 8052 curve 1.0->10.8 copied to block 156 (angel was 4.0->13.7). creatures.dat v10 = block 156 only, MD5 ac90e1f41340f746ed3b1310d698964b, 3 copies, 103 intact. (3) POISON: the king's poison is DLL code (think 0x215070 -> 0x214d60 stamps DamageInfo+0x50=0x70; CPlayer::ReceiveDamage dispatch 0x70..0x82, 0x70=ESpawnPoison->AcidPoison DOT). Angel attack 0x1581e0 stamps type=1 at 0x158493 ('mov eax,1', esi=entity, [esi+0x38ac]=slot). entitiesmp.dll v10 (base = live v7 c0ae0311; MD5 aeeac4c1932e1847c02ad7de37ea906f): 5B hook 0x158493 -> .exp2 stub 0x9a9620: slot==156 -> eax=0x70 else eax=1, jmp back 0x158498. rel32 = ASLR-immune, .reloc untouched. Verified: full battery + unicorn full-chain emulation at rebased base 0x606b0000 (156->0x70; 103/52/0->1). RULE #20: for 'which stat is X' questions walk the CONSUMER disasm, not names; RULE #21: 5-byte mov-imm hooks need no relocs (rel32 rebases free); #22: slot-gate shared-code patches via [esi+0x38ac].

**S30 (2026-12-03, LATEST)**: the v8 creatures.dat REGRESSION diagnosed + FIXED with v9 (+100% all stats, see §14e). USER REPORT: "al aumentar el ataque hizo que el resto de stats bajaran del king exp". ROOT CAUSE (2 layers): (1) the v8 zip built its creatures.dat from the client-data copy (block 156 = PLAIN RETAIL) instead of the root DataSetup copy (block 156 = BOSS-TUNED: HP x2.1, stats x1.8 — the v2 tune that WORKED in game) — installing v8 OVERWROTE the boss stats; (2) the old series model "21 x u32" was WRONG: the real loader (0x3a9482..0x3a9974) reads 25 series of MIXED width (17x4B + 8x2B = 84 B/level x 99 = 8316) — decoded completely in §14e with the full series table (s2=STR, s4=HP u16, s5=melee range, s6=base stat [0x56c], s9=detect range, s13=cone, s16=damage mult, s22=flying, s23/s24=ground/sky attack). v9 = boss baseline x2.0 on ALL combat series (STR 55->110, HP 525->1050, dmg mult 1.5->3.0, ranges/  stats x2, timers /2): 3 repo copies identical MD5 89d579a97c2867686ccdfbbdba64ac58, block 103 intact, verified TODO OK by scripts/verifica_v9.py. RULES BORN: #17 multi-tree files: diff ALL copies before building a patch and build from the tree that carries the INTENDED LIVE state; #18 series layouts must be decoded from the loader DISASM, not inferred from arithmetic that happens to sum right (the 21x396 model summed right but was wrong — mixed widths hide in plain sight); #19 after ANY creatures.dat change re-run the loader replica check (verifica_v9.py battery). LEARNING S30 + WORKLOG S30 + DICCIONARIO-HEX updated; zip v9 = creatures.dat (3 copies) + memory pack + LEEME v9.

**S29 (2026-12-03, latest)**: v8 shipped — the 4 balance/AI features for the CONFIRMED-WORKING boss (user ask: lifesteal, strength +50% ("55 a nv 1"), group->sword-rain priority, fear 35%). (1) The stat 55 = **creatures.dat series F2** (u16 pair (STR, STR+2) per level: 55/57 nv1, +2/nv, 251 nv50; F1=EXP, F13=watcher, F14=damage multiplier; damage = stat*0.65) — FIX: F2 x1.5 + F14 x1.5 on block 156 only, both copies (8103 untouched). (2) LIFESTEAL 30%: hand-built engine capability — e9 hook on CNpcBase::FireOrHit (0x172ee0) -> .exp2 stub FILTERED by [this+0x38ac]==156 (others: passthrough = 5 saved bytes + jmp, byte-identical): trampoline->retail, GetHP, heal=0.3*[0x56c], SetHP (clamps). Emulation: HP 500->530.0 exact. (3) FEAR 35%: same stub, LCG seed in .exp2; <35% -> ctor EFearEffect(0x262830) + victim->SendEvent(ev&,1) via IAT 0x4be2a0 + dtor 0x4be05c — byte-pattern of CPlayer::UseFearType1; verified with triggering seed (SendEvent(victim,&ev,1)) and skipping seed. (4) ANTI-SWARM partial: init-stats thunk tail (0x9a9412) -> AI stub: [0x580] x0.6, [0x584] x1.4 (opens distance, distance-attack priority vs groups; no count API exists). LESSON #16 (the encoding rule): stub refs split TWO ways — rel32 with RVA targets (base-independent) for intra-module calls; BASE+RVA imm32 + HIGHLOW reloc for absolute derefs (const/IAT/seed); reloc page = v & ~0xFFF (NOT >>12), filter page-0 PE-header false positives. Stack-discipline rules: callee-cleaned thiscall (no add esp after call), &ev in [ebp-4] (never push esp), passthrough re-executes saved bytes + jmp +5. v8 MD5 2c57d065bfb9d6815ab3ccf7eee8398d; 7 new relocs, 0 lost (set-diff verified); .reloc full re-serialize = semantic-identical but big byte-diff (prefer S27-style append when the page block exists). PENDING IN-GAME confirmation of all 4 features.

**S28 (2026-12-03, latest — CLOSED IN-GAME ✅)**: user confirmed the entity works in the real game ("Check 100% confirmado. Ya funciona") — first fully working version after 7 sessions (S22-S28). Crash chain fully closed: 0x145587 (S27, vtable reloc) → 0x1421ea (S28, component id) → WORKING. : the SECOND crash closed (§14c): user's MonitorRix INFORME_20261203_152542 + 2 Event-1000s showed Engine.dll+0x1421ea c0000005 at 88.4 s = the summon (the v6 vtable crash did NOT recur — one link further). Decoded with the engine.dll export table: 0x1421d0 = `?SetSkaModel@CEntity` → `?ComponentForTypeAndID@CDLLEntityClass` (0x145950, walks {+0x18 array, +0x1c count, +0x2c chain} matching (type,id)) → NULL → `mov ecx,[eax+0x14]` on NULL. The entity Exp runs the RETAIL Initialize (0x156430: SetPhysics/SetCollision/SetAlive/InitAsSkaModel/**SetSkaModel(0x4600a)**/Jump — shared via the record's 7-thunk trailer) which asks for the model id **0x4600a**; our donor node said 0x4c00a (custom) and the record exposed count=1 → NULL → crash. FIX v7 (2 bytes, MD5 c0ae03116a316cc176f69da301dfc6e7): XCU donor `push 0x4c00a`→`0x4600a` + record+0x1c 1→2 (the array already held both nodes: {3,0x4c001,FreeFall.ecl} @0x3565d414 + {5,id,SMC} @0x3565d42c). VERIFIED: mini-loader at 0x606b0000 with IAT resolved against the real engine exports; engine ctor emulated → nodes {3,0x4c001}/{5,0x4600a} built; walk simulated semantically from the disasm: v7 FOUND nodo[1], v6 NULL (crash reproduced). RULE #15 born: shared retail code hard-codes ids — a clone must register the ids ITS OWN shared code asks for; per-class lookup means repeated ids across classes don't collide. Lesson-set distilled into reusable skill `skills/clonar-clase-entity-dll/SKILL.md` (recon → donor clone → WER-offset crash loop → few-byte fixes → rebased verification → ship) so future entity-clone work does not re-step on these mines.

**S27 (2026-12-03)**: THE CASE CLOSED — the dump arrived and reproduced+fixed the exact crash (§6.20): user's MonitorRix INFORME_20261203_141109 showed Engine.dll fault at RVA 0x145587 (CEntityClass::New+0x17), c0000005 reading 0x359a9028, 87.9 s after launch = the summon moment. Disassembled the USER-UPLOADED engine.dll (repo commit "que", 3,323,392 B, ts 0x57733B19 — matches the dump's module; note commit "ajam" zeroed it, recover via git show). Crash decoded: `mov edx,[esi]; mov eax,[edx+0x28]` with esi=entity, edx=0x359a9000 — the entity was born with vtable = our .exp2's PREFERRED VA. Our New thunk installs the vtable via a raw immediate (RVA 0x9a948c `c7 06 00 90 9a 35`) that has NO .reloc entry; the loader never rebases it; DYNAMICBASE is ON, DLL loaded at 0x606b0000 → dead pointer at the engine's first virtual call. Retail's own immediate (0x156532) HAS a reloc — we cloned the pattern, not the plumbing. FIX v6 (6 bytes, MD5 61eaae2829c425b2ddbd9bcf3255bfa1): 2 HIGHLOW entries appended to the page-0x9a9000 block (offsets 0x426=SEH push, 0x48e=vtable imm), block 364→368, dir 0x93860→0x93864. VERIFIED by simulating the loader at the dump's base 0x606b0000: v5 installs dead vtable 0x359a9000 (crash reproduced), v6 installs 0x61059000 (fixed); unicorn tail-emulation confirms; diff v5→v6 = exactly 6 bytes. RULES BORN: #12 verify every DLL patch at a REBASED base (ASLR blind spot — S23's preferred-base emulation was the false-PASS), #13 dword scans give false positives by overlap (3b f0 74 35 = cmp+je, NOT a pointer — capstone-confirm every reloc target), #14 binary evidence in casual user commits (fetch ALWAYS; "que" carried engine.dll).

**S25 (2026-12-03)**: the summon crash's REAL root cause found + fixed (§6.19): with v4 the 8156 still closed the client (`Exception!!` = Engine.dll's SEH report — that string is NOT in any of our binaries). Root cause: the Exp CTClass record was byte-cloned INCLUDING the three metadata self-pointers (+0x00/+0x08/+0x18 -> AngelKnight1's CTFileName/CEntityProperty/CEntityComponent BSS objects). Census: 418 unique triples / 419 classes — the ONLY duplicate in the whole DLL was our clone; two classes claiming the same metadata objects = double-linked = delayed corruption = exception at first entity creation. Fix v5 (MD5 9b20bc25a930f6f6542e401ab4c4b446, 11 dwords): donor-repurpose the DEAD CNpcBullBase (1187, no .ecl anywhere) — its XCU thunks now construct ANGEL content (FreeFallModel.ecl + AngelKnight.SMC) with class-encoded ids 0x4c001/0x4c00a ((class_id<<8)|kind), our record points at the donor zone (0x3565d3f0/d3f4/d414), the bull record de-fanged. Verified: disasm + unicorn emulation of both thunks (ctor calls land correctly) + v6 battery ALL PASS + triple census 419/419 + diff = exactly the 11 dwords.

**S24 (2026-12-03)**: RULE #10 born + the control dictionaries shipped (§14): `scripts/generar_diccionarios.py` regenerates 4 machine-extracted TXT dictionaries from the real artifacts — DICCIONARIO-CLASES-DLL.txt (419 clases: ID, export, clase, registro, New thunk, vtable), DICCIONARIO-ECL.txt (491 manifests: Package/Class/slots/ID resuelto; 6 slots con .ecl faltante), DICCIONARIO-ENTIDADES.txt (124 ítems criatura: cadena completa item→slot→.ecl→clase→ID), DICCIONARIO-HEX.txt (almanaque de offsets: registro CTClass, entidad, funciones, .exp2, protocolo). REGLA: tras cualquier cambio de DLL/datos, re-ejecutar el generador (edit → regenerar → zip); nada se teclea a mano. Hallazgos de datos: el 8116 WhiteDestroyer NO tiene línea en creaturelist; 6 slots (42-45 BlackDragon, 79, 83) apuntan a .ecl inexistentes en el árbol del cliente.

**S23 (2026-12-03)**: the SILENT crash after v3 root-caused and fixed (§6.18): with the v3 DLL (class ID 32011) the warning was gone but summoning the 8156 closed the client with NO message. Forensics verified EVERYTHING we own is byte-correct (both .exp2 methods disasm'd, record list-node zone, vtable, .exp2 RWX flags, .ecl both copies, creaturelist/creaturebook/npceffect/tex/items.dat/creatures.dat both trees, server = pure relay; full unicorn run of the New thunk with all 1214 IAT slots stubbed — our code 100 % fault-free). Root cause: the v3 ID 32011 sat ABOVE the retail max 21174 (census of all 419 _DLLClass records; NPC cluster 1001–1363) → engine registry overflow at load → silent corruption → crash at first use. Fix: `scripts/fix_angel_exp_id_1216.py` — ID **1216 (0x4C0)**, free AND inside the retail NPC cluster; v6 battery re-run ALL PASS. entitiesmp.dll v4 MD5 9d29238984a36d5d62888aae39f4046c.

**S22 (2026-12-03)**: the AngelKnightExp class-ID crash fixed (§6.17): the "two entity classes share the same class ID! 1120" warning = the Exp CTClass record byte-cloned the original class-id dword at +0x28; plus 24 rel32 calls in the copied methods were encoded without the image base, and one .ecl copy pointed at the wrong class. Fix: unique ID 0x7D0B, 24 calls re-based, both .ecl corrected — verified by export-table scan + capstone disasm + UNICORN emulation (zero faults, reads slot 156, fills all fields). entitiesmp.dll v3 MD5 cd967ec6e02e5c962d765a75d2705101.

**S21 (2026-12-03, latest)**: the CLIENT side of equipping decoded end-to-end
(the user's theory put to the test — they said the CLIENT is who allows/blocks
equipping and bet on "the item.dat"): the items.dat parser lives in
EntitiesMP.dll (?Initialize@CConstItemData 0x3a59b0) and the equip gates in
rix.exe (drag 0x17a8c0 → class/level 0xe200 → the 0x31 move). The client
parser has a STOP RULE the server lacks (first u16 of the file = sentinel id
42501 = the LAST record — parse ends at the first id ≥ it), sanitizes 8 u16
fields for creature ids 8000-9000, and reads a LEVEL-REQUIREMENT byte
(run25[15]) the server never sees; the CLASS byte (63=all) and the TYPE byte
(run25[13]=8 creature) are the SAME bytes the server reads. PROVEN with the
exact client-parser replica (scripts/replica_parser_cliente.py): both repo
items.dat copies parse to 4575 records / 0 dups / exact EOF, the 8156 = record
#1418, byte-clone of the 8103, and the gate chain traced with the real values
ACCEPTS it (class 63 → skip, level 1 ≤ 30, link 0, permanent, slot 156) ⇒
the repo files CANNOT be the blocker. Shipped the user-side diagnostic
scripts/diagnostico_cliente_8156.py (parses THE USER'S GAME-FOLDER items.dat
with the client's exact parser + checks the other 6 platform files + prints
PowerShell copy fixes) + LEEME v5 + §6.16.

**S19 (2026-12-03)**: the 8156 "STILL can't equip / no image" case
CLOSED — root cause = STALE BOOT: the running World was booted 21:35 Dec 2,
BEFORE the v1 files landed (23:21) and long before v2 (00:44 Dec 3); its
in-memory catalog ("adaptados 4574 / importados 0 / 4945 defs" = pre-v1
items.dat) never contained the 8156 ⇒ FindItemDef null ⇒ "0x31 objeto
incompatible". The files were already perfect (25/25). Fix = RESTART the
World (items.dat is authoritative at boot: Catalog925.Apply imports new ids
+ EnsureItemCatalogAsync upserts them into iteminfo). PROVEN LIVE in-sandbox
with the real RakionWorldServer.dll + a portable MariaDB seeded WITHOUT the
row: boot printed "importados" + the 8156 row auto-appeared (type 8, Class
63, level 1). Shipped: scripts/verificar_reinicio_8156.py (user-side,
decodes the 3 catalog lines of the last boot → verdict) + LEEME v3 + §6.14.

**S17 (2026-12-03)**: the creature-AI SEMANTICS decoded + the
experimental creature 8156 created (a byte-exact clone of AngelKnight 8103:
new .ecl -> same CNpcAngelKnight1 class + creaturelist slot 156 + creatures.dat
block copy + items.dat 8156 "AngelKnightExp" + iteminfo row). The full catalog
of "what each thing does" (watcher/targeting AIR-vs-LAND, CNpcBase FSM,
CEnemyBase patrol/tactics, creatures.dat field map incl. +0x78 flying /
+0x7c ground-attack / +0x80 sky-attack) now lives in **CREATURAS-AI.md** (a NEW
root file that MUST ship with the zip alongside the memory pack). §6.12 added;
work/s17 rebuilt (the S16 dumps were sandbox-recycled). No server/panel
binaries touched: server v3.1 (ee65a0e9…) + S15 panel stay current.

**S16 (2026-12-03)**: pulled the user's 5 commits (643 files:
classes/ 493 + models/editor/ 107). Creature-AI located + the .ecl TEXT
redirector decoded — §6.11; §11.7 rows added; LEARNING S16 + WORKLOG S16.
No binaries touched (docs/dumps only): server v3.1 (ee65a0e9…) + the S15
panel stay current.

**Last updated**: 2026-12-03 (v3.9 — §6.14 S19: the stale-boot closure of
the 8156 saga — how to read world.log's 3 catalog lines as a fingerprint of
the LOADED catalog (4574/0/4945 = pre-v1; ≥4575-adapted or ≥1-imported =
the 8156 is in), the full item-catalog pipeline (DB → Catalog925.Apply
overlay → EnsureItemCatalogAsync upsert ⇒ items.dat rules at boot, manual
INSERT unnecessary), the live-proof recipe (portable MariaDB v11.8 + dotnet
9 + real World boot, all in ONE Bash call), and the S18 CACHE correction)
v3.8 below = §6.13 the S18 fix (per-slot assets + the equip gate);
v3.7 = §6.12 + CREATURAS-AI.md: the S17
deep-RE of the creature AI — CNpcWatcher's per-family targeting strategies
(LongBow = flying-first, BombNak = NPCs-only, default = player+NPC), the
AIR/LAND mechanics (the target "in the air" = the creatures.dat +0x78 flying
flag → [ent+0x38d0], NOT a height; attack choice = Active_01 dispatcher with
sky/ground-attack flags +0x80/+0x7c), the patrol FSM of CEnemyBase
(DoPatrolling/MoveThroughMarkers/tactics 1-3) and the 8156 experimental clone
workflow; CREATURAS-AI.md is the new full reference)
(prior: v3.5 — §13 the ADMIN PANEL fix — RakionAdmin
read/wrote the LEGACY `itembox` table (empty since the world server migrates it to
useriteminfo at boot) so the account page showed equipped items but NEVER the
inventory; S15 rewired it to the real useriteminfo + a NEW page /account/{Id}/items
with the missing item-level editor (+0..+20 equipment / Lv 1..99 creatures). MD5
b38c0e71d0989b6ef898c8e35f23784a -> 6baaa66063c36c0aab27f3d566d911e9, LIVE-TESTED
against MariaDB 10.5.27 in the sandbox, 14/14 functional checks)
(prior: v3.4 — §6.10 CP1c crash fix; v3.3 §6.9; v3.2 §6.8)
(prior: v3.3 — §6.9 added: v3.1+CP1b the ACTIVE-cell dress fix; §6.8 corrected (see §6.9)
(v3.0 server + CP1 client patch) that dresses the character at channel entry with
NO storage-room flash and NO "Move Item" modal — the user's "como en el rakion
original" ask; §6.6/§10 dispatch-table CORRECTION (the real router is 0x46f850 +
jump table 0x470930; the 0x600800 region is the net object's vtable whose slots
hold the per-op SINKS); §12 lineage: v3.0).
Prior: v3.1 §6.7 server-entry op map; v3.0 full-repo desglosamiento (§10/§11/§12)
**Client version**: Rakion v925 (Serious Sam engine, native C++ client, built 2016-06-29)
**Server stack**: .NET 9 (C#), MariaDB/MySQL, TCP+UDP gameplay relay

---

## 1. Repository layout (what each thing is)

```
Serverfiles-RiXGames-V925/
├── Servidor.exe              # .NET launcher/GUI wrapper (Mono/.Net assembly, x64)
│                              # (servidor.ps1 is the REAL launcher: it exports the v925
│                              #  sync env vars — see §6.6 for the v2.0 block)
├── servidor.ps1              # PowerShell start script
├── estado.runtime.json       # live status published by the panel (online/capacity)
├── rix.exe                   # ⭐ THE GAME CLIENT exe (native x86, 3.5 MB — §10)
├── entitiesmp.dll           # ⭐ THE ENTITY dll (7,052 C++ exports — §10)
├── gamemp.dll                # Serious Sam GameMP (GAME_Create session layer — §10)
├── gameguimp.dll             # Serious Sam GameGUI (console/settings GUI — §10)
├── config/
│   ├── worldserver.ini       # ⭐ MAIN World config: ports, DB, relay, [AmyRoseGrip]
│   ├── servidor.json         # DB credentials + panel URLs for Servidor.exe
│   ├── huellas-v925.txt      # approved client MD5 fingerprints
│   ├── eventos-*.json        # event configs (hot-time, discount, lottery...)
│   └── chaos-dungeon.json, creature-combo.json ...
├── services/
│   ├── World/                # ⭐ THE GAME SERVER (RakionWorldServer.dll + exe)
│   │   ├── RakionWorldServer.dll      # main assembly (~3.4MB, .NET 9, no source in repo)
│   │   ├── RakionWorldServer.exe      # host
│   │   ├── RakionWorldServer.deps.json
│   │   ├── RakionServer.Common.dll    # shared lib (IniFile, Log, PacketReader/Writer, Blowfish925...)
│   │   ├── MySqlConnector.dll         # DB driver 2.3.7
│   │   └── World.rar                  # backup copy of the service
│   ├── Authentication/ (RakionLauncherWeb.dll)  # login service
│   ├── Broker/                                  # server list broker
│   ├── Buddy/                                   # friends system
│   └── Panel/ (RakionAdmin.dll)                 # admin panel
├── client-data/              # data the World serves/reads for the v925 client
│   ├── items.dat             # ⭐ item catalog v925 (env var RAKION_ITEMS925 points here)
│   ├── players.dat, players2.dat  # per-class stat curves
│   ├── leveldata/*.txt       # stage/level definitions
│   └── xml/                  # mirrors client XMLs (incl. StageEffectEquipment)
├── database/
│   └── rixgames-base.sql     # ⭐ full schema + seed (127 tables)
├── logs/                     # runtime logs (world.log is the World's own — §11.8)
├── "datos de rakion"/        # ORIGINAL v925 client data tree (2,879 files — §11.7:
│                              # datasetup/ + scripts/ + texturessv/ + a zip backup)
├── Settings/                 # GameServers.ini, Settings.ini (launcher-side)
└── CACHE.md + LEARNING.md + WORKLOG.md   # the 3-file memory pack (§12 integrity)
└── CREATURAS-AI.md                      # ⭐ S17: the creature-AI catalog (air/land
                                          # targeting, FSMs, creatures.dat field map,
                                          # the 8156 experiment) — ships in the zip
```

**No C# source in the repo** — everything ships as compiled DLLs. To work on the
World server: decompile `RakionWorldServer.dll` with `ilspycmd -p` (works, 699
files), but **do not try to recompile the decompiled project** (722 decompiler
artifacts). Patch the original DLL with **dnlib** instead (see §5).

## 2. Server architecture (who does what)

```
Client (v925, EntitiesMP.dll, native C++)
   │
   ├── TCP 40708 ──► World (login, lobby, rooms, shop, AND gameplay when tunneling)
   │                   └── ops 86 (FieldGameTunnelingAll) / 87 (FieldGameTunnelingOne)
   │                       carry gameplay datagrams as [u16 len][body] inside TCP
   └── UDP 40709 ──► UdpGameplay relay (P2P gameplay when clients can reach the server)
                       RelayToField → RelayToUdpPeers (raw byte forwarding)
Broker 40706 (IPC UDP 40708), Buddy 8600, Auth (HTTP), Panel (HTTP 18081)
```

- With `ForceTunneling=1` (default in worldserver.ini) ALL v925 gameplay goes
  through the TCP tunnel ops 86/87. The UDP relay path still exists.
- `BotTelemetryDatagram` / `ProcessBotTelemetry` is a separate path used only by
  the built-in bot engine (server-side bots), NOT by real players.
- The relay forwards bytes UNCHANGED (no CRC/checksum on player gameplay
  datagrams; CRC+crypto only exists in `Engine925Datagram.Seal` for bots).

## 3. Gameplay datagram wire formats (CRITICAL — memorize these)

### 3.1 Full datagram (UDP relay path; parsed by `GameplayPeerDatagramCodec`)
```
[0-1]   type (u16 LE)     33548 (0x830C) = EntityEvent
[2-5]   sequence (u32)
[6]     transportSourceSeat
[7]     senderSeat
[8]     route             valid: 1..4, 6..7 (0 REJECTED by TryParseEntityEvent!)
[9]     primaryEntitySeat
[10]    secondaryEntitySeat
[11-14] EventId (u32 LE)  26279945 = RequestHoldAttack (grip request)
                           26279946 = HoldAttack (grip confirmation)
[15-18] PayloadLength (u32)
[19..]  payload
```

### 3.2 Tunnel body (TCP ops 86/87; = full datagram minus bytes 2..6)
```
[0-1]   type (u16 LE)     33548
[2]     senderSeat
[3]     route
[4]     primaryEntitySeat
[5]     secondaryEntitySeat
[6-9]   EventId (u32 LE)
[10-13] PayloadLength (u32)
[14..]  payload
```
(Derived from `Engine925Datagram.FromTunnelBody` which strips [2..6] when a
datagram goes into the tunnel, and re-inserts seq+seat when it comes out.)

### 3.3 Grip request payload (16 bytes, EventId 26279945)
```
+0  EntityWord   (u32) attacker entity id
+4  EntityIndex  (u8)
+5  EntitySubIndex (u8)
+6  Reserved     (u16)
+8  MaximumDistance (f32 LE)  ← grip RANGE, validated by the VICTIM
+12 Argument     (f32 LE)     ← cos(half-angle) of the grip cone/fan
```
So: **UDP offsets MaxDistance@27, Argument@31 | Tunnel offsets MaxDistance@22,
Argument@26.**

### 3.4 How the client validates a grip (EntitiesMP.dll, x86)
```
CPlayer::HoldAttack(int)      @0x3527bd40  attacker builds & sends request
CPlayer::CheckHoldAttack(E&)  @0x35296880  VICTIM validates:
    1. victim mode [CPlayer+0x2c74] in {1 classup,2 chaos,3 zombie} → reject
    2. victim IsInvincible → reject
    3. resolve attacker by EntityWord → null → reject
    4. entity states ([+0x140]=1/2/3, [+0x144]) → reject
    5. 3D distance |victim-attacker| vs MaximumDistance (from the PACKET)
       → distance > MaxDistance → SILENT REJECT
    6. dot(attackerHeading, dirToVictim) vs cos-derived threshold from Argument
    7. all pass → victim sends EHoldAttack back → both play the grip anim
```
The distance check is fully 3D (includes Y). The angle check uses the ATTACKER's
horizontal heading, which is why a target directly above can fail the cone test
unless the fan is wide enough (lower cos = wider fan; 0 = ±90°, -1 = 360°).

## 4. Database (MariaDB, database/rakion)

Key tables (127 total): `usergameinfo`, `characterinfo` (charname/Class/level),
`iteminfo`, `classinfo` (base class stats), `classlevelinfo` (exp curve, 594
rows), `stage_equipment_effect_v925` (stage gem effects), `enchant_catalyzer`,
`pu_config`, `questdefinition_v925`, `achievementeffect_v925` (title stats).

**Stage gems ("perlas")**: items 15121-15125 = Defense D/C/B/A/S Gem,
type 16, effect 11 (damage reduction), field `time_ms` is MILLISECONDS
(1000 = 1s; current value 0 = lasts one hit-frame). Others: 15326-30 Random,
15331-35 HP-regen (type 9), 15511-15 Unbeatable (type 12 = INVINCIBLE,
1000-5000ms), 15516-20 Counter (type 13 = reflect % of received damage).
Full doc in the Korean comment of `client-data/xml/.../StageEffectEquipment.xml`.
Client reads the same data via `ReadStageEffectItemDataFromFile` (EntitiesMP.dll)
from the .xfs inside the client, so BOTH sides must match (DB + client XML).

**Beads ("perlas de protección", 16001-16010)**: iteminfo type 17, cash shop
(1000/600). From `client-data/items.dat` (names live client-side):
16001 Basic attack Bead, 16002 Range attack Bead, 16003 Special attack Bead,
16004 Grip attack Bead, 16005 Cell destruction, 16006 Max energy, 16007 Max
armor, 16008 Attack speed, 16009 Move speed, 16010 Max cell point.
"Can repel any attacks by clicking keys Guard + Enemy direction (must get the
correct timing)" — a timed parry. Client: `CPlayer::Bead()` (button),
`CPlayer::SetBead(attacker, DamageType)` (on hit: computes the repel vector,
sends `EBead` event id 0x019A0019 = 26869785 back TO THE ATTACKER,
`ESpawnBead` = 26869786 (0x019A001A; both decimals CORRECTED in v1.5 — the
old notes said 26961497/26961498, a bad hand conversion); both 8-byte
objects = EMPTY wire payload (GetSizeOf 8 = the id+len header only; the
payloadLen on the wire is 0, total packet 19 B full / 14 B tunneled) — the
repel power/animation is computed locally by each client from its own item
data). Client Lua: `scripts/item/16001.lua` (ONE file for all ten beads;
`BeadButtonLimitTime=0.2` original = the "instantes" parry window — raised to
**30.0** in v1.3; all ten Bead16001..16010 tables live in that single file).
The per-hit damage the ATTACKER's client computes for the victim rides in the
**PlayerDamage** EntityEvent (id 26279947, payload 40: victimSeat u32,
damageType u8, motionType u8, reserved u16, HP f32 @+8, AP f32 @+12, 2 vectors)
and the victim applies those values from the packet — so the SERVER can weaken
attacks in transit (that is the v1.2 bead guard, §6.2).

## 5. How to patch RakionWorldServer.dll (proven workflow)

1. Decompile for READING: `ilspycmd -p -o out --nested-directories <dll>`
2. Write the new logic as **normal C#** compiled by Roslyn into a tiny DLL
   (reference `packs/Microsoft.NETCore.App.Ref/9.0.23/ref/net9.0/*.dll`, NOT the
   shared-framework facades — they lack predefined types).
3. Patch with dnlib:
   - **Fuse the helper TYPE into the target assembly** (clone TypeDef + methods
     + bodies, remap branch targets by index, rebind self-references to the
     cloned defs). Do NOT use an external satellite DLL: the .NET host will NOT
     lazily resolve it at JIT time even with a deps.json entry (verified by
     E2E test — assembly load exception in production-shaped run).
   - **REBIND EVERYTHING, not just body operands** (v1.1 lesson, cost a real
     production bug): after fusing a type, the following must ALL be rebound to
     the local cloned defs — method RETURN types, method PARAM types, BODY
     LOCALS, instruction operands (calls/field loads), and **FIELD DECLARATION
     SIGNATURES** (a field type can hide a leaf TypeRef inside a `modreq`
     wrapper — `volatile` fields!). One missed signature = FileNotFoundException
     on the dead satellite at JIT/first-call time = feature silently dead
     (swallowed by try/catch) or relay crash. dnlib names: modifier classes are
     `CModReqdSig` / `CModOptSig` (NOT ModReqSig); `MemberRef` implements BOTH
     `IMethod` and `IField` — disambiguate with `IsFieldRef` BEFORE matching.
   - Verify with an EXHAUSTIVE scanner (scripts/deepscan_assembly.cs): every
     TypeRef whose transitive ResolutionScope reaches the dead AssemblyRef, across
     base types, interfaces, method/property/event/field sigs, locals, generic
     constraints, custom attrs, and every IL operand shape. The dnlib WRITER
     then prunes the now-orphan AssemblyRef/TypeRef rows automatically.
   - Inject hooks as 4-instruction sequences right where the byte[] exists:
     `ldloc sender; ldloc arr; call Apply; stloc arr`.
   - IL anchors in THIS build (verify with the inspect tool before each patch):
     * `RelayToField`: packet = **ldarg.2 param**, sender = **stloc.0**, span
       created via `op_Implicit` at idx 132 → rewrite the param with `starg.s`
       BEFORE the first op_Implicit.
     * `Op_FieldGameTunnelingAll`: `Bytes()` → stloc.2 (array), user = stloc.0
       (from `ldfld HandlerContext::User`).
     * `Op_FieldGameTunnelingOne`: `Bytes()` → stloc.3, user = stloc.0.
     * `ProcessBotTelemetry`: ReadOnlySpan param passed through, bot-only → NO
       hook (verified).
   - Abort without writing if any anchor mismatches (no half-patches).
4. Verify: reload with dnlib, decompile with ilspycmd, run unit tests against
   the REAL assembly via reflection, then a smoke test with a local MariaDB
   (import `database/rixgames-base.sql`, set `[DB] Port=` to the test instance,
   `export RAKION_ITEMS925=<repo>/client-data/items.dat`, `dotnet RakionWorldServer.dll`).
5. E2E: send a synthetic grip datagram to UDP 40709 → expect
   `[udp] datagrama 0x830C descartado de endpoint no autenticado` (proves the
   hook path executes without exceptions; the drop is the relay's own security).

## 6. The AmyRose enhancer (what was implemented — v1.5)

**Feature A — GRIP BUFF (v1.1 behavior, unchanged)**: the character named in
`[AmyRoseGrip] CharacterName` gets:
- **+50% grip range** (`MaximumDistance *= 1.5`) — attacker-authoritative: the
  victim validates with the boosted value, so the grip connects even under
  desync (this is the "puppet grip" effect: if it looked in range on AmyRose's
  screen, it lands).
- **Wider fan** (`Argument = FanCosine`, default 0.0 = ±90° cone; the default
  client cone is cos(45°)≈0.707). Lower = wider; -1 = 360°.
- **Vertical grip** works because the victim's distance check is already 3D and
  the fan at 0° cos accepts targets above the attacker (jump case).

**Feature B — BEAD PARRY GUARD (v1.3; replaced the v1.2 flat reduction)**:
the user's real complaint about the beads was the 0.2 s client parry window
("solo dura unos instantes"). Fixed on BOTH sides:
- CLIENT: `scripts/item/16001.lua` `BeadButtonLimitTime` 0.2 → 30.0 (all ten
  beads) — everyone's bead window is now effectively "while you hold it".
  Loose Lua file in `datos de rakion/scripts/item/`; if the client file
  fingerprint changes at login, approve once:
  `./servidor.ps1 approve-fingerprint` (reads the last "huella v925 no
  aprobada" from logs/world.log).
- SERVER: the reduction is now PARRY-GATED. The helper learns every player's
  CURRENT normal animation from the relayed action datagrams — type 785
  (animation CHANGE; full: [8]=kind 0=Normal [9]=PlayerNormalAnimation;
  tunneled: [3]=kind [4]=anim), type 783 periodic sync (AnimatorValue,
  trusted ONLY for the guard family 17-26), type 778 moves (keep-alive only).
  Guard animations: 17 Guard (NO direction), 18 StruckGuard (hit while
  guarding — KEEPS the parry alive for multi-hit combos), 19-26
  GuardForward/Backward/Left/Right + diagonals (Guard + DIRECTION held).
  PARRY ACTIVE = anim in {18,19..26} (or {17..26} with RequireDirection=0)
  AND her last datagram within AliveMs. While ACTIVE: PlayerDamage (EventId
  26279947) against her gets HP/AP × DamageFactor AND ReflectPercent% of the
  ORIGINAL damage is returned to the attacker as a synthesized PlayerDamage
  event delivered through the attacker's own tunnel (ClientSession.SendMessage
  op 87, [u16 54][tunneled 54-byte body] — same wire shape a real bead repel
  takes; only for tunneling sessions, skipped when victim==attacker).
- Matches EntityEvent type 33548, **EventId 26279947 (PlayerDamage)**,
  PayloadLength 40 — on both wire formats (full-UDP: total 59, HP@27/AP@31;
  tunnel: total 54, HP@22/AP@26).
- The victim is resolved by an authenticated `(FieldId, FieldSeat) ->
  CharName` table the helper learns from every session that relays traffic
  (via reflection on the session object — `ClientSession.CharName` is a
  property but **`FieldSeat` is a FIELD**, `FieldId` is a property; each is
  resolved as either). Never trusts packet bytes, and requires payload
  PlayerId == primaryEntitySeat (malformed passes through).
- With the parry INACTIVE (no guard / guard without direction when
  RequireDirection=1 / attacking / animation cleared) damage flows UNCHANGED
  ("bloqueo normal"). The server itself ignores PlayerDamage contents
  (TryParsePlayerDamage exists but is never called), so nothing desyncs.
  Stage/NPC damage events are not touched.

**Where it lives**:
- Type `RakionServer.World.Network.AmyRoseEnhancer` FUSED inside
  `services/World/RakionWorldServer.dll` (public static `Apply(sender, packet)`
  — replaces v1.1's GripRequestRewriter).
- Hooked at the SAME three points as v1.1 (verified anchor positions):
  `UdpGameplay.RelayToField` (insert @131, call @133, rewrite param with
  `starg.s packet` before the op_Implicit feeding RelayToUdpPeers),
  `WorldHandlers.Op_FieldGameTunnelingAll` (after `Bytes()`/stloc.2, call @36),
  `WorldHandlers.Op_FieldGameTunnelingOne` (after `Bytes()`/stloc.3, call @47).
  (v1.3: 22 methods + 24 fields, nested `EnhancerSettings` 10 fields.)
- `Apply` = gatekeeper: null/short guard (len < 8), settings gate, resolve
  session (cached reflection plan per type), learn seat table, then per-feature
  gates: grip rewrite if sender == grip char; damage rewrite if the packet's
  victim seat maps to the bead char. Whole method wrapped in try/catch that
  returns the original packet. `Rewrite*` defensively `Array.Clone()` before
  writing; non-matching packets return the SAME array reference, zero copies.

**How settings are read (v1.2 — FIXED, was the v1.1 CWD trap)**:
- INI resolution order (first EXISTING file wins):
  1. `$RAKION_WORLD_INI` env var
  2. `CWD/worldserver.ini` (legacy)
  3. `CWD/config/worldserver.ini`  ← the production repo layout (THIS is the fix)
  4. `<assembly dir>/worldserver.ini` (services/World)
  5. `<assembly dir>/../../config/worldserver.ini` (services/World → repo config)
- Parsing is **SECTION-AWARE**: `[AmyRoseGrip]` keys only affect grip,
  `[AmyRoseBead]` keys only affect the bead guard, and **first-match-wins per
  key** — a later `Enabled=` in `[Clan]` (or duplicate keys in a repeated
  section) can no longer hijack or disable anything (that was the v1.1
  last-match-wins hazard).
- Keys: grip `Enabled/CharacterName/DistanceMultiplier (0.1..100)/FanCosine
  (-1..1)`; bead `Enabled/CharacterName/RequireDirection/AliveMs
  (0..600000)/DamageFactor (0..1)/ReflectPercent (0..1000)/ReflectWindowMs
  (0..600000)`. Defaults: grip 1 / AmyRose / 1.5 / 0.0; bead 1 / AmyRose /
  RequireDirection=1 / AliveMs=2000 / DamageFactor=0.25 / ReflectPercent=100 /
  ReflectWindowMs=30000 (v1.4). Floats parse with
  the INVARIANT culture (NumberStyles.Float + InvariantCulture).
- Settings load once (lazy, cached in a volatile field) — config edits need a
  server restart. `AllowVerticalGrip` remains documentation-only.

### 6.1 v1.0 → v1.1: the incomplete-fusion repair (2026-12-02)

The v1.0 DLL (commit eadb844) had a **latent production bug** the previous
session's tests missed: the type fusion rebound body operands but left method
signatures (returns/params/locals) and the `_settings` field declaration
(inside the `volatile` modreq wrapper) pointing at TypeRefs scoped to the
abandoned external `RakionGripHelper` satellite. Consequence: the first call
to `Apply` threw `FileNotFoundException('RakionGripHelper')` at JIT time — for
real traffic it surfaces inside Apply's try/catch, so the buff was 100% dead in
production with zero log output (the v1.0 smoke/E2E never actually exercised
the hook: lobby traffic never reaches RelayToField, and the
unauthenticated-datagram drop is the relay's own early security check).

Fix (v1.1, `scripts/repair_grip_patch.cs`): rebound 15 references (2
signature-returns, 1 signature-param, 2 locals, 9 field/call operands, 1
field-declaration sig preserving the `IsVolatile` modreq) to the local cloned
types, module-wide. dnlib pruned the now-orphan `RakionGripHelper`
AssemblyRef + TypeRef rows on write.

**Verification ladder for v1.1 (all green, 2026-12-02)**:
1. Structural (`scripts/verify_grip_patch.cs`): fused type, exactly 3 hooks,
   constants 33548 + 26279945, signatures all-local.
2. `scripts/deepscan_assembly.cs`: ZERO references into the dead scope, and
   the dead AssemblyRef row is gone from the written DLL.
3. Functional reflection battery (`scripts/functest_grip.cs`): Apply executes
   the full chain and rewrites bytes — full-UDP: MaxDistance 100→150,
   Argument 0.7071→0.0; tunnel: same; original buffer untouched (defensive
   clone); negative cases (other char, other EventId, short packet, null
   sender) pass through; verified BOTH with defaults (no INI in CWD) and with
   the real `config/worldserver.ini` copied to CWD.
4. Smoke boot (full local MariaDB, 127 tables, 4870 iteminfo rows):
   "World listo (ServerId=1)", 4945 items, 300 quests — identical to the
   previous session's baseline.
5. Live E2E: 5 synthetic grip datagrams to UDP 40709 → all processed
   ("datagrama 0x830C descartado de endpoint no autenticado" ×5), relay and
   process stay alive.

### 6.2 v1.1 → v1.2: bead guard + configurable INI (2026-12-02)

Rebuilt from the PRISTINE DLL (git commit 3613034, 3,497,472 bytes) with a new
donor (`AmyRoseEnhancerLib`, work/verify/v12/HelperSource) fused by the v1.2
patcher (work/verify/v12/Patcher). The v1.1 fused type GripRequestRewriter is
GONE — replaced by AmyRoseEnhancer (grip + bead + new INI loader).

**Fusion lesson #2 (found by the FuncTest12 battery, NOT by structure checks)**:
importing system types through dnlib's `Importer` + `.ToTypeSig()` breaks VALUE
TYPES — `ConcurrentDictionary<(int,byte), string>` produced
`TypeLoadException: System.ValueTuple`2 ... value type mismatch` (ToTypeSig()
defaults to CLASS flavor). The v1.0-proven approach is minimal-touch: carry
system/foreign sigs + operands over AS-IS (donor and target share the same
corelib identity; dnlib emits the extra AssemblyRef rows) and rebind ONLY the
donor-SELF references (sig trees are rebuilt only where they contain a
donor-self leaf — SigContainsSelf check in the patcher).

**Verification ladder for v1.2 (all green, 2026-12-02)**:
1. Structural (`work/verify/v12/Verify12`): fused type (14 methods, 14 fields
   incl. 5 consts) + nested settings (7 fields); exactly 3 Apply call sites at
   the same anchor positions as v1.1 (RelayToField call @133 with starg.s back
   into the packet param; TunnelingAll call @36, TunnelingOne call @47, both
   ldloc.0/ldloc.N/call/stloc.N); constants 33548/26279945/26279947 present;
   `_settings` keeps the `volatile` modreq and its leaf type is the LOCAL
   nested def; no donor AssemblyRef in the written module.
2. `scripts/deepscan_assembly.cs` (target `AmyRoseEnhancerLib`): clean.
3. Functional reflection battery (`work/verify/v12/FuncTest12` +
   `scripts/run_functest12.sh`, 7 scenarios, one process each because settings
   are cached): ALL PASS —
   - grip-default: both wire formats 100→150, fan→0.0, defensive clone,
     negatives (other char, noise, short, null sender, zero range, garbage).
   - bead-default: HP 100→25 / AP 50→12.5 both formats, original untouched,
     zero damage stays zero, other-victim/malformed/wrong-EventId/wrong-length
     passthrough, seat-collision across FieldIds passthrough, grip+bead
     coexistence.
   - ini-repolayout: CWD/config/worldserver.ini READ (the v1.2 fix).
   - ini-legacy: CWD/worldserver.ini wins over CWD/config/worldserver.ini.
   - ini-env: $RAKION_WORLD_INI honored.
   - ini-sections: [Clan] Enabled=0 does NOT disable; [Clan]
     DistanceMultiplier=99/CharacterName=Hacker ignored; duplicate keys
     first-match-wins; [AmyRoseBead] CharacterName=Perla redirects the guard.
   - real-config: repo root as CWD reads the real config/worldserver.ini.
4. Smoke boot (full local MariaDB, 127 tables): "World listo (ServerId=1)",
   same catalog counts as the v1.1 baseline.
5. Live E2E: 5 synthetic datagrams to UDP 40709 (grip, PlayerDamage, noise,
   grip, PlayerDamage) → all processed ("datagrama 0x830C descartado de
   endpoint no autenticado"), relay and process stay alive.

### 6.3 v1.2 → v1.3: bead PARRY guard (2026-12-02)

The user's clarification: the bead complaint was never the flat reduction — it
was the CLIENT parry window ("Guard + enemy direction, must get the correct
timing", BeadButtonLimitTime=0.2 s = "solo dura unos instantes"), and they
want it effectively ALWAYS ACTIVE while Guard+direction is HELD (plain Guard
= normal block). Rebuilt from the same PRISTINE (commit 3613034) with the v13
donor (work/v13/HelperSource — 22 methods: +TrackAnimations, +ParryActive,
+SendReflect, +BuildReflectFrame, +Frame, +SessionUsesTunneling,
+WriteU16/WriteU32). Same patcher (donor-agnostic, work/v13/Patcher), same
3 anchors → SAME hook indices as v1.2 (RelayToField call @133, TunnelingAll
@36, TunnelingOne @47).

Key wire facts learned (see §3 for formats):
- Action datagrams: 778 Move (26 B full / 21 B tunneled, [6]/[4]&0x1F seat),
  783 Sync (14/9 B, AnimatorValue @ [10]/[5] — the CURRENT normal animation,
  proven by BotMovement.SynthesizeKeystate writing Stand=1), 785 Animation
  (10/12 B full [8]=kind [9]=anim; 5/7 B tunneled [3]=kind [4]=anim —
  Tunnel925Bodies.NormalAnimation = `{0x0311, seat, kind, anim}`).
- PlayerNormalAnimation: 17 Guard, 18 StruckGuard, 19-26 Guard+direction.
- The reflect event is delivered via `ClientSession.SendMessage(87, frame)`
  (public, called from relay threads by SendBotGameplay — same-thread proven);
  tunneled bodies carry NO sequence → no seq desync risk.

**Verification ladder for v1.3 (all green, 2026-12-02)**:
1. Structural (`work/v13/Verify13`, donor-comparison based — method/field
   name sets must EQUAL the donor): 22 methods/24 fields + nested 10; exactly
   3 Apply call sites at the SAME indices as v1.2 (133/36/47, same shapes);
   constants 33548/26279945/26279947/778/783/785; volatile modreq intact;
   no donor AssemblyRef.
2. DeepScan (target AmyRoseEnhancerLib + RakionGripHelper): clean.
3. Functional battery (`work/v13/FuncTest13` + `scripts/run_functest13.sh`,
   8 scenarios): ALL PASS — no-guard passthrough (THE v1.3 semantic),
   Guard+direction → HP/AP × factor + reflect frame parsed field-by-field
   (op 87, [u16 54][54 B body], seats swapped, victim id = attacker seat,
   HP/AP = reflect %, damageType/motion preserved) on BOTH wire formats,
   plain Guard passthrough under RequireDirection=1 (and reduced with =0),
   StruckGuard keeps the parry (multi-hit combos), cleared by Move/Attack
   animations, 783 sync refresh (guard family only — a stray Stand does NOT
   clear), moves are keep-alive only, non-tunneling attacker = reduce without
   reflect, self-damage skip, zero-damage skip, malformed/negative
   passthroughs, [Clan] new-key leak protection, AliveMs fresh/stale expiry.
4. Smoke boot: "World listo (ServerId=1)", all catalogs, 0 exceptions.
5. Live E2E: same 5 synthetic datagrams → processed and dropped correctly,
   process alive.

**Creature speed (user's second request — ANALYZED, then SHIPPED in v1.4)**:
see §6.4 below: the client's creatures.dat IS the live engine data
(`ReadNpcDataFromFile` @EntitiesMP 0x3A9410 opens `DataSetup\Creatures.dat`,
per-NPC blocks of 8316 B = 21 series × 99 levels × u32; `CNpcBase::GetNpcData`
returns the per-NPC array — 1355 call sites — and the entity init copies the
per-level stats out of it). Series F13 (block+13*396, stored at per-level
struct +0x44) is the ONLY series consumed outside the init stat-copy: read in
`CNpcBase::CreateNpcWatcher` (+ SoulCannon's SetDefaultProperties) as a float
and handed to the NPC's targeting/attack watcher — constant per level for
every creature (Diablo 2.0, Nak 4.0, Panzer 2.0, CrossBow 5.0, LongBow 5.5,
IceWind 3.0; 0 = use the .ecl class default). That constant IS the "speed
never improves with level" observation. F14 (+0x48) is NEVER read by the
engine (dead data / UI only). v1.4 ships a linear F13 ramp for the 4 Diablos
(see §6.4).

### 6.4 v1.3 → v1.4: reflect 30-second window + projectile parry + Diablo ramp (2026-12-02)

User's asks this round: (1) if I distribute the client, everyone gets the 30 s
parry window — right? (YES: 16001.lua is client data; but the server guard is
per-character via [AmyRoseBead] CharacterName, and any edited client needs its
fingerprint approved with `./servidor.ps1 approve-fingerprint`); (2) AmyRose's
REFLECT should last "esos 30 seg" like the bead button — not be something
everyone gets from the client; (3) the parry bead should also work against
PROJECTILES ("el proyectil se vuelve el contra del enemigo" — damage the
shooter, never allies or herself); (4) Diablo attack speed should reach a max
of 0.9 at Lv99 (all 4 Diablos).

**1. ReflectWindowMs (new [AmyRoseBead] key, default 30000)**: with the parry
ACTIVE (Guard+direction), the FIRST parried hit arms a window lasting
ReflectWindowMs; while armed, parried hits are reduced (DamageFactor) AND
reflected (ReflectPercent). When the window EXPIRES the guard goes back to
blocking normally until she RELEASES the guard and holds Guard+direction
again — TrackAnimations clears the armed state when the animation leaves the
guard family (17-26) or an Attack kind arrives, so only a NEW parry session
re-arms. 0 = always-on (v1.3 behavior). This mirrors the client's 30 s
BeadButtonLimitTime — but it is enforced by the SERVER, so it is exclusive to
the configured character (the client change alone gives everyone only the
bead item's own client-side repel).

**2. Projectile coverage (verified, no code change needed)**: ALL player
weapon damage — melee, ranged (arrows, bolts, fireballs) and shurikens —
rides the SAME PlayerDamage event (EntityEvent 33548, EventId 26279947,
payload 40) the guard already processes: the client has ONE damage event
class (`EPlayerDamage`; victims apply it via `CPlayer::ApplyReceiveDamage`),
and the beads' own per-type split (16001 Basic/16002 Range/16003 Special/
16004 Grip) is just the damageType byte @+23. The v1.3/v1.4 guard is
type-agnostic (processes any damageType; the reflect frame preserves the
type). The reflect is delivered through the ATTACKER's own tunnel session —
for a projectile that is the SHOOTER (the event's authenticated sender), never
allies, bystanders or the victim herself (victim==attacker is skipped). A
literal visual "projectile turn-around" (spawning a reflected arrow) would
need the server to know positions/synthesize a ShootWeapon event — deferred;
the reflected damage to the shooter achieves the gameplay effect.

**3. Diablo attack-speed ramp (creatures.dat data edit)**: series F13 of NPC
blocks 147-150 (NpcDiablo1-4 per creaturelist.txt) rewritten from the constant
2.0 to a linear ramp 2.0 (Lv1) → 1.45 (Lv50) → 0.9 (Lv99) — float bits,
99 values per NPC. Only F13 of those 4 blocks changed (1568 bytes total),
file size unchanged (1,388,640 B), the server's exp-curve parse still passes
(series 1 untouched), and BOTH copies (client-data/ + datos de
rakion/datasetup/) stay identical. F13 feeds CNpcBase::CreateNpcWatcher —
high confidence this is the attack/watch timing (constant-per-level for every
creature = exactly the user's complaint; SoulCannon classes override it in
their SetDefaultProperties), but IN-GAME CONFIRMATION IS PENDING: if the
devils' attack cadence does not visibly change with level, the next
candidate is the .ecl class timing (the watcher param may be the target-scan
interval instead) — revert with git (the original is in history).

**Verification ladder for v1.4 (all green, 2026-12-02)**:
1. Structural (Verify13 reused — donor-set comparison): fused type 22
   methods/25 fields + nested 11 (the +1s are `_reflectUntil` and
   `BeadReflectWindowMs`); exactly 3 Apply call sites at the SAME indices
   (133/36/47, same shapes); constants 33548/26279945/26279947/778/783/785;
   volatile modreq intact; no donor AssemblyRef.
2. DeepScan: clean (0 hits — the donor row is gone entirely).
3. Functional battery (work/v14/FuncTest14 + scripts/run_functest14.sh,
   12 scenarios, one process each): ALL PASS — grip/bead regression
   batteries unchanged; window-arm (ReflectWindowMs=1: first parried hit
   arms + reflects, expired hit PASSES THROUGH even while still parrying,
   release+re-guard re-arms, attack-then-guard re-arms); window-wide (three
   hits in a row inside 60 s all apply); window-off (v1.3 always-on);
   range-damage (damageType 2/3/9 — ranged, tunneled, unknown — all reduced
   + reflected to the shooter with the type preserved); INI matrix
   (repolayout/legacy/env/sections incl. [Clan] ReflectWindowMs=999999 leak
   protection; ini-sections also proves [Clan] cannot hijack the window);
   AliveMs expiry; real-config (the shipped INI parses: win:30000).
4. Smoke boot (live MariaDB, work/worldtest): "World listo (ServerId=1)",
   catalogs loaded, 0 exceptions.
5. Live E2E: 5 synthetic datagrams (2 grip + 2 PlayerDamage + 1 noise) to
   UDP 40709 → 4× "datagrama 0x830C descartado de endpoint no autenticado",
   0 exceptions, process alive, clean stop.

### 6.5 v1.4 → v1.5: server-enforced bead exclusivity (2026-12-02)

The user's follow-up on the distributed client: with BeadButtonLimitTime=30 in
16001.lua ANY player holds the vanilla bead parry stance for 30 s ("si toco a
este me parreará siempre") — the original design was "los 30 seg únicamente
para Amy". Client-side exclusivity is IMPOSSIBLE in principle: 16001.lua is a
plain text file anyone can edit, and a client DLL injector would leak the same
way. Only the SERVER knows who is really who (authenticated session), so v1.5
adds the gate THERE (user explicitly chose server validation over a "special
9999999999-time bead item": an item-side window is still client data and the
numbers never even transit the server).

**OthersParryLimitMs (new [AmyRoseBead] key, default 200)**: the vanilla bead
repel rides EBead (26869785) / ESpawnBead (26869786) — EntityEvents 33548
with payloadLen 0 (full 19 B / tunneled 14 B). TrackAnimations now timestamps
each sender's guard-family ENTRY (kind=0 change into 17-26 from non-guard, or
a trusted 783 sync entering the family; family-internal moves do NOT re-arm
— `_guardArmedAt`). RewriteBeadGate, for every sender EXCEPT
[AmyRoseBead] CharacterName: if the EBead/ESpawnBead does not arrive within
OthersParryLimitMs of that press, the packet is DEFANGED — EventId rewritten
to 0xFFFFFFFF (no client event class matches the id → every receiving client
silently discards it; same length, every other byte identical → nothing can
choke; idempotent across the 3 hook sites). 200 = the original 0.2 s game
(timed bead still works for everyone with skill); 0 = the vanilla bead NEVER
works for others; -1 = gate OFF (v1.4 behavior). The configured character is
always exempt (her client bead AND her server-side v1.3/v1.4 guard both stay
fully hers; the gate also denies senders with unknown sessions). The v1.3/v1.4
server guard (reduce+reflect) is UNTOUCHED by the gate — it is PlayerDamage
(26279947/40), a different event; FuncTest15 proves both coexist.

**Verification ladder for v1.5 (all green, 2026-12-02)**:
1. Structural (work/v15/Verify15): fused type 24 methods/29 fields + nested
   12 (the +2 methods are RewriteBeadGate+Defang; +4 fields are EBead/
   ESpawnBead/Defanged constants + `_guardArmedAt`); exactly 3 Apply call
   sites at the SAME indices (133/36/47); constants incl. 26869785/26869786;
   volatile modreq intact; no donor AssemblyRef.
2. DeepScan: clean (0 hits).
3. Functional battery (work/v15/FuncTest15 + scripts/run_functest15.sh, 16
   scenarios, one process each): ALL PASS — the v1.4 regressions (grip, bead,
   window-arm/wide/off, range-damage, ini-repolayout/legacy/env/sections/
   alivems, real-config with the shipped OthersParryLimitMs=200) + the new
   gate battery: beadgate-def (no-guard denied both formats; fresh press
   passes; held-too-long denied; family move does NOT re-arm; re-press
   re-arms; sync entry arms; AmyRose exempt even past the limit and with no
   guard; defang stable through Apply; EBead id with payload!=0 untouched;
   unknown session denied; her parry STILL reduces+reflects while the gate is
   active — coexistence), beadgate-off (-1), beadgate-dead (0), beadgate-ini
   (1500), ini-sections (the exemption follows CharacterName=Perla; [Clan]
   OthersParryLimitMs=999999 does not leak).
4. Smoke boot (live MariaDB, work/worldtest, boot-v15.out): "World listo
   (ServerId=1)", 0 exceptions.
5. Live E2E (scripts/e2e_v15_udp.py): 4× "0x830C descartado" — grip,
   PlayerDamage, EBead AND ESpawnBead all traverse the hook path, 0
   exceptions, process alive.

### 6.6 v2.1 — CharSelectAutoSync925: inventory auto-sync at EVERY server entry (2026-12-02)

> **DISPATCH CORRECTION (S12, 2026-12-03)**: the "client handler addresses" in
> this section (op44 0x4272f0, op45 0x4164e0/0x4166e0, op49 0x42b110, op12
> 0x408860…) are the net object's VTABLE SLOTS (see §6.8/§10) — they ARE the
> per-op sinks (the behavior analyses were right), but the real ROUTER is
> 0x46f850 + jump table 0x470930 and the state GATES live inside the sinks.
> v2.1 is now DEFAULT-OFF in servidor.ps1 — superseded by the flashless v3.0
> (§6.8); keep v2.1 only as the fallback for unpatched clients.

The user's ask (v2.0): items must load at character selection WITHOUT passing
through the inventory manually every login (the old PRIME opened the inventory
panel AT char-select — "me manda al puto inventario"; the DRESS never worked —
see the client facts below). v2.1 fixes the v2.0 STUCK BUG the user hit in-game
(screenshot: modal "Move Item. Not Invenotry" over the storage-room screen,
client unusable) and makes the sync fire on EVERY character selection.

**THE v2.0 BUG (why v2.1 exists — verified from the user's screenshot + RE):**
v2.0 sent the whole wire sequence in a ~30 ms burst: ack 0x2C → 0xE7 box →
0x31 repaint → 0x2D close. The op-49 (0x31) move handler is GATED on the
client's menu state ∈ {0x19 Inventory, ...} — and the state only becomes 0x19
AFTER the storage-room SCENE finishes loading (async, hundreds of ms). When the
client was fast (10:57 test session) the race was won; when slow (11:27
session) the 0x31s hit a non-inventory state → rix.exe 0x42fa30 pops the modal
"Move Item. Not Invenotry" (string 0x5fffbc) and the player is left in the
storage room, STUCK (our 0x2D close had already been sent and consumed; the
player's own close attempts race the modal). The MANUAL flow NEVER had this
problem because the server's own repaint is always ≥900 ms after the ack
(`ActiveZonePaintDelayMs`, env RAKION_V925_ACTIVE_PAINT_DELAY_MS, default 900).

**CLIENT ARCHITECTURE (rix.exe RE, all verified by disassembly — see §9 for the
tooling and §10 for the client binary dictionary):**
- The lobby-protocol dispatch is a STATIC table at .rdata **0x600800**, 436
  entries; LOBBY ops are indexed at **+92** (net ops 0..91 first), so wire op
  N (lobby) → table[92+N] and the max lobby op is 343. (v2.0's note said the
  table base was 0x600970 / 0..359 — that was the same table cut at +92; ops
  12/44/49/231 map identically either way.) Ops 752/753 (S925/P925 char
  equipment) are still BEYOND the table = dead server code, unchanged.
- **op 44 (0x2C-ack, handler 0x4272f0):** parses status+signature, then DESTROYS
  the current screen UI at [menu+0x1b4] (the char-select UI at char-select!) and
  CREATES the inventory UI (0xda4 bytes) in its place. That is literally "te manda
  al inventario" — this is what the PRIME did. It is the ONLY client door to
  inventory data.
- **op 49 (0x31 move, handler 0x42b110):** gated on the MENU STATE
  ([menu+4]) ∈ {0x19 Inventory, 0x1A Shop, 0x1B Enchant, 0x1D EventShop,
  0x1E, 0x21 LetterBox} via 0x42fa30 — outside those the move is REJECTED
  WITH A MODAL "Move Item. Not Invectory" (rix.exe 0x5fffbc) — the v2.0 bug.
  The state flips to 0x19 only AFTER the storage scene load completes →
  NEVER send 0x31s back-to-back with the 0x2C ack; ≥900 ms is the proven window.
- **op 231/227 net entries (0x4257d0/0x4257a0):** orphan-watchdogs — an
  unsolicited 0xE7/0xE3 latches an error and REPLIES op 220 (QuestInfo925) /
  op 217 (LimitedSaleRecount925). The REAL 0xE7 snapshot parse lives in the
  UI layer (the handler-object arrays at [obj+0x16fc]) — it only exists while
  an inventory-ish UI is the current screen. (The ack+0xE7-snapshot pair sent
  back-to-back IS safe — the server's own manual 0x2C handler does exactly
  that, proven by years of manual flow.)
- The inventory DATA MODEL is embedded in the net object at **net+0x2c**
  (records at +0x92+slot*56, 56 B each — same layout as Shop925Writer records)
  and PERSISTS across screen changes within a session (why the manual
  "open inventory once" ritual worked for the whole session).
- **Every client inventory-data write path** (0x31 moves, op 93/0x5D record
  writes 0x412ee0, the 0x40e2f0 write-record helper) both writes the model AND
  dereferences UI cell pointers from [menu+0x1b4] (0x5798c0 → [ui+0xc9c]
  chains) — you CANNOT feed item data to the client while a non-inventory UI is
  the current screen (garbage pointers → crash). Patching rix.exe would be deep
  surgery; NOT needed for this feature.
- **op 45 (0x2D leave-result, handler 0x4164e0):** with an ACTIVE character it
  closes the current UI and CREATES THE CHANNEL LOBBY (0xc94 bytes, vtable
  0x626974) — exactly what the manual inventory close does. Without an active
  character it leaves the UI as-is (that's why the old prime's panel had to be
  closed manually at char-select). Closing works at ANY time after char
  selection (v2.1 relies on this).
- **op 12 (0x0C char list, handler 0x408860):** does NOT create the char-select
  screen itself — it only refreshes the CURRENT screen at [menu+0x1b4] if one
  exists AND a data-ready flag ([obj+0x22d34]) is set (the net layer parses the
  char list; the screen creation happens in the login flow, ~500 ms after the
  burst — the server already knows: LoginAdditionalDelayPolicy sends the 0x0D
  block at +500 ms "char-select ya creado").

**THE FIX (v2.1 — timed, re-arming, takeover-aware):**
The client only accepts inventory data while an inventory-ish panel is the
current screen — v2.1 performs the manual ritual's wire sequence at lobby entry
WITH the manual flow's pauses, on EVERY character selection:
1. `SendStorageBalances()` (0xE3/0xF4 — same preamble as the manual 0x2C flow)
2. `BuildInventoryEnterAck(0)` → SendEncryptedFrame → the client swaps to the
   inventory UI (menu state 0x19 — data now flows)
3. `SendStorageSnapshot925()` (0xE7 with the whole box — the proven ack+box pair)
4. **WAIT STEP_MS (default 900 — the manual flow's proven repaint window)**
5. `RepaintActiveZone925()` (0xE7 + 0x31 moves — accepted in state 0x19; requires
   RAKION_V925_INVENTORY_ACTIVE_SYNC=1)
6. **WAIT CLOSE_MS (default 150)**
7. `LobbyFrames.InventoryLeaveResult(0)` → SendEncryptedFrame (op 0x2D) →
   the client closes the panel and re-creates the channel lobby.
Guards on EVERY step: session dead/Status!=2 → abort silently (also protects
against the player entering a game room mid-sequence — the 0x31s would hit a
non-inventory screen); the server's own inventory-UI tracker says the PLAYER
opened the inventory manually (`_inventoryUiState.IsOpen` via reflection) →
cancel the rest and let the manual flow own the UI (never close THEIR panel).
Re-arming: v2.0's dedup (a ConditionalWeakTable entry per session) made the
sync fire only ONCE per session (the user's 10:57 log proves it: second char
selection → no sync). v2.1 cancels any pending chain and starts a fresh one on
EVERY EnterChannelLobby — each character selection re-syncs.
Thread-safety: one System.Threading.Timer per chain re-armed with
timer.Change(due, Timeout.Infinite); SendRaw locks _sendLock, PacketCrypto.
Encrypt locks _gate (unchanged from v1.5/v2.0 analysis).

**Where it lives (services/World/RakionWorldServer.dll, built ON the v1.5 base
from git history (`git show bce8441:services/World/RakionWorldServer.dll`) —
NOT layered on the shipped v2.0 (the patcher aborts if the type already
exists; the v1.5 AmyRoseEnhancer + its 3 relay hooks are untouched):**
- Type `RakionServer.World.Network.CharSelectAutoSync925` fused (21 methods /
  19 fields + nested SyncSettings 1/5 + RunOwner 1/11; no async state
  machines, no closures, no LINQ — plain static C# like v1.5).
- Hook: 2 instructions at the START of `WorldServer.EnterChannelLobby(session)`
  (the ONLY caller is char selection): `ldarg.1; call CharSelectAutoSync925::
  Apply(object)` — IDENTICAL to v2.0 (that method is sync, no state machine).
- MD5 f9aa65e6a423503e05a8a5bbe5ea9ea2.
- Config (env, read ONCE per process — restart to change; servidor.ps1 sets them):
  * `RAKION_V925_LOBBY_AUTO_SYNC` = 1 → enable (default OFF in code)
  * `RAKION_V925_LOBBY_AUTO_SYNC_MS` = delay after lobby entry (default 250,
    clamp 0..30000)
  * `RAKION_V925_LOBBY_AUTO_SYNC_STEP_MS` = delay between the 0x2C ack and the
    0x31 repaint (default 900 = the proven manual window; DO NOT lower without
    live testing — the v2.0 stuck bug was exactly this gap being ~2 ms)
  * `RAKION_V925_LOBBY_AUTO_SYNC_CLOSE_MS` = delay between the repaint and the
    0x2D close (default 150)
  * `RAKION_V925_LOBBY_AUTO_CLOSE` = 0 → skip the auto 0x2D close (default: send)
- The OLD mechanisms remain OFF in servidor.ps1: RAKION_V925_CHARSEL_PRIME_MS=-1
  (the prime opened the inventory AT char-select — the hated behavior) and
  RAKION_V925_CHARSEL_DRESS_MS=-1 (the dress's 0x31s were always rejected by the
  client — dead by design). Note ParseDelay(NULL) for PRIME defaults to 1200
  (ON) — it MUST be set to -1 or 'off' explicitly.

**Verification ladder for v2.1 (all green, 2026-12-02):**
1. Structural (work/v20/Verify20/Verify21.cs, 19 checks): fused type + nested
   SyncSettings/RunOwner with the donor's member sets; _settings keeps the
   volatile modreq AND points at the CLONED SyncSettings; the const `All = 60`
   compared donor-vs-patched (encoded as a permanent check — it caught the real
   v2.0 latent bug); v1.5 hooks = 3 intact; exactly 1 new hook = ldarg.1; call
   Apply at EnterChannelLobby[0..1]; ldnull prologue preserved at [2]; 0 donor
   references.
2. DeepScan (Patcher mode): 0 references to CharSelectAutoSyncLib, in-memory
   AND on the written file.
3. Functional battery (work/v20/FuncTest20/FuncTest21.cs + run_functest21.sh,
   14 scenarios, one process each): ALL PASS — defaults-disabled, enabled (FULL
   ORDERED SEQUENCE **WITH THE TIMING ASSERTED**: repaint-gap ≥90 ms and
   close-gap ≥25 ms with STEP=120/CLOSE=40 — the assertion that would have
   CAUGHT the v2.0 bug), AUTO_CLOSE=0, dedup (Apply×2 while pending → ONE
   sequence), **reentry (Apply → full sequence → Apply again → SECOND full
   sequence — v2.0 failed exactly this)**, deadconn/deadchar/deadstatus,
   **deadmid (Status!=2 mid-sequence → no repaint, no close)**,
   **manualopen0 / manualopenmid (player's manual inventory open → nothing /
   no repaint+no close of THEIR UI)**, fastms (26 ms full sequence at
   MS=0/STEP=1/CLOSE=1), plan-missing fake, realplan (every member EXISTS on
   the real ClientSession/LobbyFrames/InventoryUiState/Log with compatible
   signatures — including the NEW `_inventoryUiState` field + `IsOpen`).
4. Smoke boot (work/v20/worldtest, MariaDB 11.8.9 portable on :3307, 128
   tables): "World listo (ServerId=1)", all catalogs, 0 exceptions. NOTE: the
   server reads ./worldserver.ini from the CWD (NOT config/) — copy it to the
   worldtest root or the boot silently uses DB defaults.
5. Live E2E (work/v20/e2e_v20_udp.py): 5 datagrams (grip/PlayerDamage/EBead/
   noise/grip) to UDP 40709 → 5× "datagrama 0x830C descartado de endpoint no
   autenticado", 0 exceptions, process alive — the v1.5 relay hooks still work
   inside the v2.1 DLL.

### 6.7 Server-entry op map — login → channel → char-select → lobby (S10, 2026-12-03)

> Extracted ONCE from the decompiled source (ilspycmd 8.2: ClientSession /
> WorldServer / WorldHandlers / LoginHandler / CharSelect writers) and
> cross-checked against live world.log timestamps. This is the dictionary for
> "cuando el jugador entra al servidor". Frame + op facts:

**Wire frame (TCP 40708, both directions):** `[u16 totalLen][1B unk]
[cipher([u16 opcode][u16 seq][data])]` — payload decrypted only when
`Crypto.Enabled && (len-3) % 16 == 0` (Blowfish925 blocks). Sequence rule:
expected seq = `_clientSeq + 3` (wrap 65000) → mismatch = DISC 2. Pre-login
exceptions: op 15 = keepalive, op 127 (seq 0, 8 zero bytes) = sequence reset.
Main dispatch: `ClientSession.DispatchAsync` (login op) → `TryHandle925Connection`
→ `TryHandleLobbyEntry` → `WorldHandlers.Dispatch` (the op table, `Build()`).

**THE FLOW (client ↔ World):**
1. **op 12 (0x0C) LOGIN** (only while `!Authenticated`) → `LoginHandler`:
   payload = [u8 verifyMode][str33 fingerprint][str18 account][str22 credential]
   [u16 tail] → `OnLoginSuccessAsync` (auth/ban/dup checks) → `LoadAndLogAsync`
   loads EVERYTHING from the DB: LoadGameInfoAsync (gold/bag/slots/clan),
   EnsureCashWallet+GetCash, LoadChatState, LoadRefineState, LoadPowerPack,
   PurgeExpiredInventory, **LoadActiveCharacterAsync** (class/lvl/exp/win-lose-draw/
   stats[10]/potions/effects), **HydrateInventoryAsync** (the WHOLE item table,
   e.g. "objetos=2359 box=18"), LoadStageRanks, LogUserConnect.
   `GroupId = Groups[0]` — the channel is pre-assigned at login.
2. **`SendLoginResponse` burst (server→client):** 0x0C char list; op 752 char
   slots; **op 753 equipment per char (Opcode=753, Magic 892483920, 14B header +
   1325B body — DEAD client-side: beyond the dispatch table, max lobby op 343;
   the server already TRIES to sync equipment at login, the v925 client ignores
   it)**; `SendStorageBalances()` = 0xE3 gold + 0xF4 balances (**THE WALLET IS
   SYNCED AT LOGIN**); PostStamp DailyLimit(3); gacha tickets; lobby effects;
   limited sale. Scheduled after: 0x0D 117B block at +500 ms (LoginAdditional-
   DelayPolicy "char-select ya creado"; carries bagCount 1..5, relay/buddy
   endpoints, refine gauge, stage-level-free marker, ladder flag — connection
   data, NOT items); char-list relist (RAKION_V925_LOGIN_RELIST_MS); PRIME/DRESS
   (both disabled, §6.6). 0x0C per-char block: id, name(≤12), gender, win/lose/
   draw, classRank, auth, totalRank, class×2, level, exp, levelPoint, stats[10]
   (u16), kills 28B, companion preview. Also clan block + account displayName/
   power markers/cash/slotCount.
3. **op 14 (0x0E) SuccessUdp** → `LobbyFrames.Endpoints` (observed/advertised)
   + GameGuard challenge ("endpoints v925 registrados; confirmación UDP v925
   enviada").
4. **op 1 (0x01) EnterChannel** — THE CHANNEL STEP: client confirms entry to the
   pre-assigned GroupId; server sets lobby status (GM/special channels) and
   acks op 1. NO channel-list op exists in the World — channel choice happens
   launcher-side / is pre-assigned.
5. **op 20 (0x14) CharacterSelect** ([i32 CharacterId]) → `SelectCharacterAsync`
   (DB) + LoadActiveQuest → ack (status/UserId/fingerprint/questId) + quest sync
   → `Status=2` → **`EnterChannelLobby`** whose FIRST LINE is
   `CharSelectAutoSync925.Apply(session)` (§6.6 — the v2.1 inventory auto-sync
   fires HERE, at EVERY character selection) → channel join + SessionInfo
   broadcast + ChannelSnapshot (member list) + creature combo + letter state +
   potion slots.

**What reaches the client, when:** at login = char list + wallet (+ the dead 753);
at character selection = wallet re-push + full storage box 0xE7 + active-zone
0x31 + auto-close 0x2D (v2.1). Inventory data can NEVER be delivered earlier
(client screen-gating, §6.6) — the char-select screen itself only reads the
0x0C list. Verified against world.log 11:57:39.701→11:57:45.735 (login → burst
→ 0x0D@+500ms → UDP confirm → auto-sync at char selection, all lines present).


### 6.8 v3.0 + CP1 — the FLASHLESS login active-sync (S12, 2026-12-03)

> The user's ask, verbatim: entering the server should show the character WITH
> its items "como siempre" (like the original Rakion), no storage-room flash, no
> modal. v2.1's ritual (§6.6) flashed the storage room ~1.3 s and could pop the
> "Move Item. Not Invenotry" modal — REJECTED. This is the replacement.

**THE CLIENT FACTS (rix.exe RE, all re-verified S12 by disassembly — the CORE
of the whole feature):**
- The REAL lobby-protocol router is `0x46f850` (called from the frame consumer
  0x470ec4 loop): ops ≤ 12 are special-cased (op 12 = login char list — its
  parse is 0x46ef70, matching the RiX writer field-for-field, NO equipment);
  op 0xFFFE special; ops 13..360 go through the **jump table at 0x470930**
  (0x15C entries, one trampoline per op calling the net-object vmethod sink).
  Dead client ops (trampoline → 0x47092d no-op): 15, 17, 35, 36, 43, 48, 63,
  64, 76, 77, 86, 91, 94, 96, 100-106, 108-110, 117-119, 121, 122, 125, 127,
  136, 138-145, 147-149, 152, 157, 167, 169, 173, 177, 186, 210, 225, 241,
  281-283, 298, 299, 358.
- The .rdata 0x600800 region (436 dwords) = **the NET OBJECT'S VTABLE
  (base 0x600804)**: slot 91+N holds the SINK vmethod for lobby op N (this is
  why the old "+92" table reading produced accidentally-correct sink
  addresses: old-dump lobby-op N = slot N+91). The net object (global
  0x685320 == 0x68b698, ctor 0x426570, size 0x255c4) owns everything.
- **op 231 (0xE7 box snapshot) sink = vtable slot 0x14F → 0x40fa10.** The op-231
  handler 0x46ca60 parses {u8 count; records of 0x39 (57) B: [slot u8][56 B
  data]} into a heap array and calls the sink. THE SINK GATE (0x40fa24):
  menu state [menu+4] ∈ {0x19 Inventory, 0x1A Shop, 0x1B Enchant, 0x1D
  EventShop, 0x1E, 0x21 LetterBox} → full body (clears 150 UI cells, writes the
  MODEL records at model+0x92+slot*56 via `rep movsd` of 14 dwords + the
  active-zone mirror at model+0x1cc+boxIndex*…, updates the UI cells);
  **ANY OTHER state → the whole snapshot is DROPPED.** This single gate is why
  items only ever loaded while an inventory-ish screen was current — the
  client hard-fact behind v2.1's ritual design.
- The channel lobby = menu state 0x00 (the state helper 0x414f00(menu, 0) is
  called everywhere; the lobby-creation vmethod = vtable slot 0xE2 → 0x422890,
  which READS the model — empirical proof: after the manual inventory open, the
  recreated lobby shows the equipment from the freshly-written model).
- op 20 (0x14 CharacterSelect) sink = vtable slot 0x72 → 0x463090 (thin: status/
  u16/u8 → vmethod). Server-side, EnterChannelLobby is called from
  HandleCharacterSelectAsync (op-20 handler) BEFORE the client's own op-45 leave
  request → the 0x2D that re-creates the lobby arrives AFTER everything the
  server pushed during op-20 processing (TCP ordering).
- op 49 (0x31) real handler = 0x4636d0 (7-byte payload) → sink vtable slot
  0x8C → 0x4170e0: a ~51-sub-op dispatcher; the sub-ops write small model bytes
  UNGATED and post refresh window-messages (0x1b8/0x2d4/0x2d5/0x27f/0x4bc) to
  the CURRENT UI, UI part gated on 0x42fa30 (same 6 states). NO full-record
  ungated write exists anywhere → a server-only flashless sync is IMPOSSIBLE on
  this client; the rix.exe patch is the only door (that's why the ORIGINAL
  server's "always synced" behavior needs the patched client).
- Wallet ops 227/244 (0xE3/0xF4): parsed UNGATED (that's why the wallet shows at
  login).

**CP1 — the rix.exe patch (patcher: `scripts/rix_patch_cp1.py`, reproducible):**
- 2 byte-regions change: (1) the sink's rejected-states branch: `jne 0x40fb1e`
  at 0x40fa43 is retargeted to a 49-byte stub placed in the int3 cave at
  0x4ebef1 (79 B, verified all-CC) — 4 rel32 bytes change; (2) the stub itself.
- The stub = the sink's record loop WITHOUT any UI touch: read count/records
  from the handler struct, per record: `dest = model + slot*56 + 0x92`, copy 56
  bytes (`rep movsd` ×14), esi self-advances 0x39 per record, then `jmp
  0x40fb1e` (the sink epilogue). Inventory-ish states keep the ORIGINAL full
  path — LetterBox 0x21 still falls through to the full path (only the jne
  target changed).
- Net effect: **op 231 (0xE7) now writes the MODEL at ANY menu state**
  (char-select 0x17, lobby 0x00, transitions) — the UI part still only runs in
  inventory-ish states. The 0x31/0x2C/0x2D ritual becomes unnecessary.
- rix.exe MD5 4388881e23b1… (pristine, = git HEAD) →
  **17f083ef4aa158299723ca378aaaeba2 (CP1)**. Size unchanged; 52 bytes differ in exactly 2 regions
  (verified byte-diff). MUST be approved on the server (huellas-v925.txt /
  approve-fingerprint) because EnforceMD5 is on; distribute CP1 to players.

**v3.0 — the server side (RAKION_V925_LOGIN_ACTIVE_SYNC):**
- New fused type `RakionServer.World.Network.LoginActiveSync925` (5 methods /
  12 fields incl. the `All` BindingFlags const — constants copied explicitly,
  S4 lesson applied) + ONE prepended hook at `WorldServer.EnterChannelLobby`:
  `[ldarg.1; call LoginActiveSync925::Apply]` BEFORE the v2.1 hook (which stays,
  default-OFF). Base = the LIVE v2.1 (f9aa65…, git 5d132c9) — lineage
  v3.0 = c3a99f750d21728e8798f4b071bb3e52.
- Apply(session): guards (session null / env off / Connected / ActiveCharId>0 /
  plan built) → `SendStorageBalances()` (wallet 0xE3/0xF4, fire-and-forget) +
  `SendStorageSnapshot925()` (the WHOLE box as 0xE7, up to 120 records) — both
  via reflection on ClientSession (the proven v2.1 plumbing), then the
  world.log line "active-sync de login (flashless): cartera=ok, caja 0xE7=ok".
- Env `RAKION_V925_LOGIN_ACTIVE_SYNC`: default ON; "0"/"off"/"false" = off.
  Read ONCE per process (restart to change). servidor.ps1 now ships it =1 and
  RAKION_V925_LOBBY_AUTO_SYNC=0 (the flash ritual retired by default).
- WHY IT WORKS: at char-select (state 0x17) the 0xE7 lands AFTER the op-20 ack
  and BEFORE the client's op-45 leave → TCP ordering guarantees the model is
  written while still at char-select → the 0x2D then re-creates the channel
  lobby, which reads the model → the character enters the channel DRESSED.
  Creatures and potion counts ride the same records → all show at entry.
- Unpatched clients: the gate drops the 0xE7 silently (the sink returns; the
  handler frees the array — no leak, no crash) → zero risk; those players keep
  the manual-open ritual (or the admin can re-enable v2.1 for them).

**Verification ladder v3.0/CP1 (all green, 2026-12-03):**
1. CP1: byte-diff = exactly 52 bytes in 2 regions; post-patch disassembly of
   the gate + stub + epilogue verified instruction-by-instruction; cave
   pre-verified all-CC; file size unchanged.
2. Structural (Verify30, 30 checks): fused type member set incl. const All =
   60 (Instance|Static|Public|NonPublic) NOT dropped (S4); v2.1 type intact
   (21 methods); hook order [v3.0][v2.1][ldnull] at EnterChannelLobby; v1.5
   AmyRoseEnhancer hooks = 3; 0 LoginActiveSyncLib refs.
3. Decompile proof: ilspycmd renders LoginActiveSync925 exactly as the donor;
   EnterChannelLobby decompiles with `LoginActiveSync925.Apply(session);
   CharSelectAutoSync925.Apply(session);`.
4. Functional battery (FuncTest30, 10 scenarios, one process each — settings
   load once per process): default-ON (+re-select re-arm), env 0/off/1, null
   session, dead connection, dead char (silent plan failure isolated per type),
   plan-fail isolation, swallowed exception, real-plan (all 5 members exist on
   the REAL ClientSession). ALL PASS.
5. Module-load proof: `asm.GetTypes()` on v3.0 = 1818 types, 0 loader
   exceptions (with a recursion-guarded AssemblyResolve resolver — the bare
   LoadFrom resolver SIGABRTs on missing sub-deps, see LEARNING S12).
6. NOT run this session: MariaDB smoke boot + live UDP E2E (the portable
   MariaDB died with the sandbox recycle; rebuilding it was out of session
   budget). Module load + Apply execution + real-plan above cover the v1.0-class
   latent-fusion-bug surface; the v1.5 relay hooks are untouched inside the
   v2.1 base. The user's own boot + first login = the final proof.

**IN-GAME VALIDATION CHECKLIST (user, first run):**
1. Copy rix.exe (CP1) into the client folder players launch + `./servidor.ps1
   approve-fingerprint 17f083ef4aa158299723ca378aaaeba2`; restart services.
2. Login → select the character → the character enters the channel DRESSED
   (armor/weapon/creatures/potion counts visible, NO storage-room flash, NO
   modal). world.log shows the flashless line after every "seleccionó el
   personaje".
3. Switch characters → re-select → syncs again every time.
4. Open the inventory manually afterwards → everything must match (same box).
5. If anything looks off: `RAKION_V925_LOGIN_ACTIVE_SYNC=0` restores the old
   behavior; restore rix.exe from git for the client side.

### 6.9 v3.1 + CP1b — the ACTIVE-cell dress fix (S13, 2026-12-03)

> **SUPERSEDED by §6.10 (S14):** the SHIPPED CP1b stub crashed the client at
> channel entry (the user's report: "se cierra solo el rakion apenas entro al
> canal"). The server v3.1 design was RIGHT; the client stub had four bugs
> (§6.10). CP1c replaces the exe; the DLL is unchanged.

> The continuation of §6.8 after the user's in-game rejection ("Failed sigue
> igual" + the 17:08/17:13 screenshots: char-select preview UNEQUIPPED at login
> vs EQUIPPED after a sync). v3.0/CP1 shipped in S12 was NEVER deployed by the
> user (world.log: zero flashless lines, old experimental DRESS at 250 ms
> firing instead) — AND its design was wrong anyway:

**THE v3.0 DESIGN FLAW (§6.8's blind spot, corrected here):** the
char-select preview and the channel lobby render the character from the
**ACTIVE cells** — net object `net+0x242D1+cell*56` (vtable-slot-3 vmethod
0x408830 returns `net+0x241df`, cell = base+0xF2+cell*56) plus the mirror
`[net+0x25530]+0xF2+cell*56` — NOT from the box cells (net+0x2c model,
`+0x92+slot*56`). v3.0 sent the box 0xE7 only → the char could never appear
dressed. Every client writer of the ACTIVE cells is state-gated:
- op-49 moves (sink 0x42b110): gate-fail = the "Move Item. Not Invenotry"
  MODAL (string 0x5fffbc) — verified in the disassembly.
- op-93 0x5D record writes (0x412ee0): same gate set, silent drop.
- op-231 0xE7 full body (0x40fa10): writes box cells only + UI cells.
- The R925 "equipment bridge" (op 336 request → op-231 frame with a
  slot-0xFF magic record): DEAD protocol artifact — the v925 client never
  sends op-336 (zero R925 lines in the production log) and the magic
  892483922 has ZERO raw hits in rix.exe. The RiX reconstruction carried it
  from the original server but nothing consumes it.
- The op-49 sub-op dispatcher 0x4170e0 (51 sub-ops, model writes ungated)
  writes only control bytes (sub-op 0 → model+0x91) — NOT records.
⇒ No unpatched path exists; the client patch is the only door (CP1b).

**CP1b (rix.exe, pristine 4388881e23b1... → 6089985fb4f1db79d40f5790ad74d23f):**
- The op-231 gate-fail jne (0x40fa43) → cave 0x4ebef1 stub REWRITTEN:
  per record, `test al,0x80` — bit7 clear (box slots 0..119) → box cell
  (model+0x92+slot*56) exactly like CP1; bit7 set (0x80|cell, 0..22) →
  ACTIVE cell (net+0x242D1+cell*56 AND the mirror [net+0x25530]+0xF2+
  cell*56 — the same dual write the op-49 move performs). ebx/esi/edi
  push/popped around the whole stub — **the shipped CP1 clobbered all three
  callee-saved regs and jumped to the epilogue without restoring them**
  (latent crash, never exercised in production).
- Stub split: cave (60/79 B: prologue/loop/box branch/trampoline/exit) +
  the .text tail slack at 0x5FD5CA (53/54 B: the ACTIVE branch — the ONLY
  remaining in-file executable slack in .text; page-rounding slack beyond
  SizeOfRawData is memory-only and un-patchable).
- Byte-diff = exactly 110 B (3 gate + 60 cave + 53 tail); post-patch
  disassembly of gate/cave/tail/epilogue verified instruction-by-
  instruction (this caught a rel32/E9 clobber bug in the first build).

**Server v3.1 (base v2.1 f9aa65 → ee65a0e90d30299b09b9fc96f8dce563):**
- LoginActiveSync925 (donor rebuilt): TWO hooks —
  `Apply` prepended at EnterChannelLobby (wallet+box+ACTIVE, guards
  Connected/ActiveCharId>0) and `ApplyAtLogin` APPENDED at the end of
  `ClientSession.SendLoginResponse` (box+ACTIVE — the wallet is already in
  the burst; guards Connected/PreviewCharId>0 — the ACTIVE char is
  hydrated at login by HydrateInventoryAsync, so _potionSlot is loaded
  BEFORE any char selection).
- The ACTIVE frame: 1314-B op-231, 23 records `[0x80|cell][56 B]`, built
  via reflection from `ActiveZoneRecord(cell)` (the session's canonical
  record builder, the same one v2.1's proven repaint used). 56-B layout =
  byte-exact WriteStorageRecord. **Records are C# records (properties, not
  fields) — the reader tries GetField then GetProperty** (the fields-only
  reader would have silently written all-zero records; caught by the
  FuncTest31 byte-exact scenario).
- Empty cells → zeroed records (a true snapshot: clears stale client cells).
- DRESS + PRIME neutralized in the binary (both ParseDelay → -1): the
  user's old servidor.ps1 envs can never re-arm the old experimental
  0x31-at-char-select modal path (the world.log shows it fired + a client
  ConnectionReset 1.2 s after its repaint).
- servidor.ps1: RAKION_V925_LOGIN_ACTIVE_SYNC=1, LOBBY_AUTO_SYNC=0.
- FuncTest31: 13 scenarios / 27 checks ALL PASS (hooks, env gating, guards,
  empty cells, real-plan on the REAL ClientSession, neutralizations,
  serializer byte-exact, module load 1818 types / 0 loader exceptions).

**WHY the login preview works:** the server fires box+ACTIVE immediately
after the login burst (inside SendLoginResponse's tail); TCP ordering
delivers them while the client is still creating the char-select screen
(~500 ms — the reason LoginAdditionalDelayPolicy delays the 0x0D). The
CP1b stub writes the model cells instantly (no UI dependency) → the screen
renders the preview from the FILLED model → EQUIPPED at first paint, no
flash, no modal, no moves. At op-20 the same pair re-fires → the 0x2D
lobby re-creation reads the dressed model → dressed channel entry.
Unpatched clients: both frames hit the unpatched gate → silent drop (the
original v925 behavior — the login preview was NEVER equipped in the
original server; the "como siempre" memory = the state after a sync).

**IN-GAME VALIDATION (user, first run):** deploy BOTH files (rix.exe CP1b +
services/World/RakionWorldServer.dll v3.1 — v3.0 was never deployed last
time), `./servidor.ps1 approve-fingerprint 6089985fb4f1db79d40f5790ad74d23f`,
restart, login → equipped preview, Enter → dressed entry; world.log line
"active-sync de login (flashless): caja 0xE7=ok, equipo activo=ok" right
after "datos de ingreso enviados". Rollback: env=0 + restore rix.exe from
git.


### 6.10 CP1c — the CP1b CRASH root cause + the fixed stub (S14, 2026-12-03)

**User report (the crash):** with v3.1+CP1b deployed, "se cierra solo el
rakion apenas entro al canal" — the client closes itself the moment the
sync frames hit. Root-caused by RE + REPRODUCED by emulation before fixing.

**THE ROOT CAUSE (four bugs in the shipped CP1b stub, all RE-verified):**
1. **The mirror [net+0x25530] is NULL outside a game room.** Ground truth:
   the net-object ctor 0x426570 writes ebx=0 to [esi+0x25530] (with
   [esi+0x255bc]/[esi+0x255c0]/[esi+0x22e58..0x22e60] = the field-state
   family zeroed) and the ONLY assigner is 0x42a2d5
   `mov [eax+0x25530],edi` where edi = 0x404070()'s return (a COPY of the
   field state — 0x404070 is a field-by-field copy ctor) inside the
   enter-field/room function 0x42a070 (the 7×0x134f stride array at
   net+0x218e). So at login / channel list / char-select / lobby the
   mirror is NULL — CP1b's tail did `mov edx,[edx+0x25530]; lea edi,
   [edx+ecx+0xF2]` → edi=0xF2 → `rep movsd` wrote 56 bytes at 0xF2 →
   ACCESS VIOLATION → the client dies. (op-49's own handler 0x42b358 does
   the same deref UN-guarded — it only ever runs IN a room where the mirror
   exists; that is why the pattern looked safe.)
2. The mirror LEA used ecx AFTER `rep movsd` had zeroed it → every record
   wrote mirror cell 0.
3. The tail loop never re-read the slot byte (stale eax) → every active
   record after the first wrote the FIRST record's cell.
4. A box-only frame's loop end FELL THROUGH into the ACTIVE trampoline →
   one wild active write at cell = (last box slot)&0x7F (0x77=119 →
   net+0x25E89, past the object end) + ebx wrapped to -1 → endless loop.
   ⇒ even a plain box 0xE7 snapshot crashed CP1b at any non-inventory state
   (reproduced: "box-only 3 records" faults in the emulator).
**REPRODUCTION PROOF:** unicorn emulation of the SHIPPED CP1b bytes —
scenario "box-only 3 records, mirror NULL" → UC_ERR_WRITE_UNMAPPED with the
faulting destination literally 0xF2; scenario "active-only, mirror VALID" →
all 3 records land on cell 0. CP1c passes the same battery 10/10.

**CP1c (rix.exe; pristine 4388881e23b1… → bae5928c657cc4bc2a41e88ffc85c94f):**
- Same gate retarget (0x40fa43 jne → cave 0x4ebef1). Cave (75/79 B):
  dispatch loop re-reads the slot byte EVERY record (box/active may
  interleave); box branch = model+0x92+slot*56 (the original's own write,
  [ebp-0x10]=this+0x2c); count==0 → clean exit; loop end → EXIT (no
  fall-through); ACTIVE block masks `and al,0x7F` + bounds `cmp al,0x16;
  ja SKIPR` (cells >22 skipped 57 B — malformed-frame safety) → tail.
- Tail (52/54 B, same 0x5FD5CA footprint): eax = cell*56 carries the
  stride across BOTH LEAs (rep movsd never touches eax; both copy counts
  are clean `push 0xE; pop ecx` pairs — never a partial `mov cl` over a
  dirty ecx); main ACTIVE cell net+0x242D1+cell*56 always written; the
  mirror [net+0x25530]+0xF2+cell*56 **only when non-NULL** (in-room =
  full op-49 parity; at login/lobby the main write alone feeds the preview
  and the lobby render). ebx/esi/edi pushed/popped; epilogue = the original
  drop target 0x40FB1E.
- Byte-diff vs pristine = exactly 3 regions (gate 3 B + cave 75 B + tail
  52 B; size unchanged). Verification: post-patch disasm
  instruction-by-instruction + a capstone round-trip self-check in the
  patcher + **unicorn execution battery 10/10** (count=0; box-only;
  active-only mirror NULL — the CP1b crash scenario; active-only mirror
  VALID; mixed interleaved; malformed cells skipped; the REAL frames
  120-box / 23-active / both; stack balance + callee-saved restored +
  no-stray-writes asserted every scenario). Patcher:
  scripts/rix_patch_cp1c.py; battery: work/s14/verify_cp1c_emu.py.
- THREE assembler bugs were caught by the battery during the build (SIB
  index=ECX instead of EAX; disp8 0x92 sign-extends to -0x6E → needed
  disp32; `mov cl,0xE` over a dirty ecx copied 1038 dwords): **disassembly
  alone does NOT validate a stub — execute it before shipping.**

**SERVER v3.1 UNCHANGED** (ee65a0e90d30299b09b9fc96f8dce563 stays
CURRENT): the frames it sends (box 0xE7 + the 23-record ACTIVE frame at
SendLoginResponse's tail and at EnterChannelLobby) are correct — CP1c now
consumes them safely at every state. Unpatched clients still drop them
silently (original behavior, zero risk).

**IN-GAME VALIDATION (user):** replace ONLY rix.exe (keep the v3.1
RakionWorldServer.dll and servidor.ps1 already deployed),
`./servidor.ps1 approve-fingerprint bae5928c657cc4bc2a41e88ffc85c94f`,
restart, login → equipped char-select preview, Enter → dressed channel
entry, NO client close. world.log: "active-sync de login (flashless):
caja 0xE7=ok, equipo activo=ok" right after "datos de ingreso enviados".
Rollback: restore rix.exe from git (the pristine 4388881e… or the CP1b
copy) — the server needs no rollback.

### 6.11 Creature-AI location map + the .ecl REDIRECTOR (S16, 2026-12-03)

User's ask: "¿cómo modificar su comportamiento (de las criaturas)?" — answered
by dumping entitiesmp.dll's export table (7052 symbols, `scripts/
dump_npc_exports.py`; work/s16/exports_all.txt + exports_npc.txt) + analyzing
the NEW `datos de rakion/classes/` folder the user pushed (490 .ecl files,
see §11.7 row).

**1) Where the AI lives (entitiesmp.dll, compiled x86 — NO lua/ini script):**
- `CNpcBase` (364 exported methods) — the creature state machine:
  Attack01/02, AttackEnemy, AttackSkyEnemy, DistanceAttack01, BeIdle(+6 steps),
  MoveToDestination(+4), ReturnToStartPosition(+4), Death/Die/DeathSequence,
  AcidPoison, SetTarget/SetPriorTarget/CheckValidPriorTarget, CanAttackEnemy,
  CheckEnemyInTheAir, AdjustFlyHeight, CalcDist*… state steps are dispatched
  handlers named `H0x044d00XX_<State>_NN`.
- `CNpcWatcher` — the targeting brain: FindClosestPlayerInSector/InWorld,
  FindClosestFlyingPlayerInSector, FindClosestInSector_FirstNpc,
  FindLongDistancePlayerInSector + Active_01..04/Inactive steps. Created by
  `CNpcBase::CreateNpcWatcher` — reads creatures.dat F13 (the v1.4 Diablo knob).
- `CEnemyBase` — stage enemies: StandardBehavior(+2), DoPatrolling(+6),
  MoveToRandomPatrolPosition, ApplyTactics/InitializeTactics/StartTacticsNow +
  CTacticsHolder/CTacticsChanger + TacticType enum (per-entity override).
- Per-creature subclasses, each with `SetDefaultProperties` (default knobs:
  detect range, attack range, speeds): CNpcNak1-4/Base, CNpcDiablo*/Base,
  CNpcPanzer1-4, CNpcGolem1-4, CNpcTaurus1-4, CNpcCrossBow/Blazer/SoulCannon/
  LongBow families, CEnemyDive/Fly/RunInto… ~418 *_DLLClass registrations.

**2) THE .ecl REDIRECTOR (the user's new files — the big discovery):** every
`classes/*.ecl` is a ~47-byte TEXT manifest, NOT a compiled DLL:
```
Package: TFNM Bin\Entities.dll
Class: CNpcNak1
```
The engine reads the .ecl, then resolves `Class:` inside the TFNM package of
entitiesmp.dll (the `EFNM`/`TFNM` + `Classes\*.ecl` strings we saw in the DLL
are this registry). Consequences:
- **Class-swap WITHOUT touching binaries**: edit `Class: CNpcNak1` →
  `Class: CNpcDiablo1` in the .ecl and that creature slot now RUNS the
  Diablo behavior class (model/animation/stats-defaults come with the class —
  the visual becomes Diablo's too; per-level stats still come from
  creatures.dat indexed by the creaturelist.txt slot, NOT the class).
- 204/251 NPC/Enemy classes referenced by the .ecl exist in entitiesmp.dll;
  47 do NOT (dead leftovers from older builds: LeopardSoccer by country ×39,
  dummy variants, CNpcSpider/Knight/SnowMan bare names — the DLL has
  SnowMan1/2/3 etc.). Redirecting TO a missing class = engine error; the
  mapping list lives in work/s17/exports_all.txt (S17 rebuild; the S16 copy
  was sandbox-recycled) to check before swapping.
- `blob.ecl` is the only one pointing at `TFNM Bin\pwEntities.dll` (a second
  package the base client ships; absent in our tree — blob is unused).
- classes/save.dat = editor state (Rakion.bin + size/checksum lines);
  classes/locale.ini = Language=English; classes/b0adb4d9….txt = junk marker.
- Client-side files ⇒ any edit needs the `approve-fingerprint` dance (same as
  creatures.dat/16001.lua in v1.3/v1.4) and MUST keep both distributed copies
  in sync if we ever mirror them.

**3) The four ways to change creature behavior (ranked):**
A) `creatures.dat` series (F13 watcher timing PROVEN v1.4; F5-F12 stat knobs)
   — per-level, no binary work, fingerprint re-approval only.
B) `.ecl` class redirect (NEW, proven by format above) — swaps an entire
   behavior class (with visuals) in one text line; also lets us alias a
   dead .ecl to a working class.
C) Binary-patch entitiesmp.dll — `SetDefaultProperties@CNpcX` (default
   ranges/timings per class) or the H0x044d00XX state handlers (the actual
   decision code); x86 capstone workflow (rix CP1-style, §6.9/§6.10).
D) `leveldata/*.txt` NpcSpawn entries (class+level+destination) — controls
   WHAT spawns in stages, not how it fights.
Server side: zero creature AI (relay only + CreatureCurve925 exp curves).
The creature-combo.json / evento-criatura-ronda.json are economy events, not
AI. zombie.dat = the zombie-event float stat table (1990 B).

### 6.12 S17 — the AI semantics (CREATURAS-AI.md) + creature 8156 born (2026-12-03)

User ask: "registrar que cosa hace cada cosa… la que me interesa es los tipos
de objetivos (aire/tierra)" + "crear otra versión del AngelKnight 8103, copia
exacta para experimentar".

**1) THE AIR/LAND ANSWER (the user's core question):**
- A target "en el aire" is a FLYING CREATURE, identified by the flag
  `creatures.dat NpcData[+0x78]` (WORD) → field `[ent+0x38d0]==1` — NOT by
  height. The 7 flying base classes (CheckEnemyInTheAir's list): NpcDragonBase,
  NpcFireBirdHumanBase, NpcIceWindBase, NpcFireBirdBase, NpcGargoyleBase,
  NpcFallinCupidBase, NpcLoversCupidBase.
- Attack choice is the CNpcBase dispatcher `H0x044d007b_Active_01`:
  enemy NPC flying & my `[+0x808]` (sky-attack, dat +0x80) → **AttackSkyEnemy**
  (0x44d003a); enemy NPC ground & my `[+0x804]` (ground-attack, dat +0x7c) →
  **AttackEnemy** (0x44d003f); players → AttackEnemy.
- Vision does NOT separate air: acquisition = 3D-cone `IsInFrustum(en,
  Cos([watcher+0x134]))` (angle from dat +0x44) + LOS + range dat +0x34;
  `IsInPlaneFrustum` (yaw-only, used by CanAttackEnemy with Cos(30°)) ignores
  height entirely; `IsInVerticalFrustum` = elevation band (exported, no
  internal callers).
- `CNpcWatcher::Watch()` per-family search strategy: LongBow family =
  FindClosestFlyingPlayerInSector FIRST (anti-air priority) → any NPC →
  player; IceWind = NPC→player; BombNak = NPCs ONLY (never players);
  everything else (AngelKnight included) = FindClosestPlayerInSector(0) =
  players AND NPC creatures mixed.

**2) The patrol answer**: patrol exists ONLY for stage enemies (CEnemyBase):
DoPatrolling (stand 0.5–1 s then a random ring-walk around the current
"Enemy Marker" via MoveToRandomPatrolPosition) + MoveThroughMarkers
(marker-chain routes, per-marker varsets/tactics/pauses). Summoned creatures
(CNpcBase) NEVER patrol — they BeIdle/ReturnToStartPosition near the summoner.
Tactics (TacticsHolder types 1/2/3) = combat orbit overrides.

**3) The full registry**: CREATURAS-AI.md (NEW root file, ships with the zip) —
the complete state tables (CNpcBase 0x44d0025..0x44d009b, CNpcWatcher
0x44f0002..0x44f000b, CEnemyBase 0x1360006..0x1360083), the 7 Find*
comparison table, the frustum geometry, the creatures.dat field map (offset
table §7 of that file) and the AngelKnight family specifics
(CNpcAngelKnight1 hard-codes `[0x38ac]=0x67` → stats ALWAYS from block 103).

**4) Creature 8156 "AngelKnightExp" CREATED** (scripts/crear_angelknight_exp.py,
idempotent, .orig backups): slot 156 in creaturelist.txt (BOTH copies) →
classes/npcangelknight1exp.ecl → `Class: CNpcAngelKnight1` (EXACT behavior);
creatures.dat block 103→156 copy (both copies; the 160-slot file layout =
160×8316 primary blocks + 160×363 secondary tail; the client loader reads the
first 160 sequentially column-wise, the server reads exp at slot*8316+396);
items.dat record 8156 = byte-clone of the 8103 one with the new id/name
"AngelKnightExp" inserted after the 8xxx block (both copies; Catalog925-walker
verified: 4575 records, zero gaps); iteminfo row 8156 in the seed .sql + the
live INSERT printed. Verified with Python replicas of the SERVER parsers
(Catalog925 boundaries + CreatureCurve925.Parse incl. its assertions): all
green. PENDING live: run the INSERT on the real DB, approve fingerprints
(4 client files changed), summon-test in-game.
- KNOWN PRE-EXISTING divergence (NOT introduced by S17, do not "fix" blindly):
  "datos de rakion"/datasetup/items.dat and client-data/items.dat already
  differed at 5 flag bytes before any S17 edit (596067: 00/01, 671023: 00/01,
  671266: 00/01, 671534: 00/01, 675884: 00/03). creaturelist.txt and
  creatures.dat ARE byte-identical between the copies. S17 applied the SAME
  edit to both; the new 8156 record is byte-identical in the two copies.

### 6.13 S18 — the 8156 "can't equip / no portrait" fix: the per-slot asset map + the equip gate (2026-12-03)

**User report**: item 8156 shows its info but cannot be equipped into the
creature slot and has no portrait. **Root causes found** (all evidence in
`work/s18/` disassemblies + data dumps):

1. **PORTRAIT = per-SLOT textures**: `texturessv/ui/cells/charged_<slot>.tex`
   + `uncharged_<slot>.tex` (slot = creaturelist number). Files exist for
   slots 0..155 ONLY — the whole cells/ folder is keyed by creature slot
   (147-155 even have a +6B newer header variant: the Diablo patch shipped
   portraits with the new creatures). No "charged_" string exists in ANY
   binary — UIToolKit.dll (imported by rix.exe, NOT in the repo) builds the
   names at runtime. FIX: `charged_156.tex`/`uncharged_156.tex` = byte copies
   of the 103's (16480 B, magic "TVER").
2. **creaturebook**: `datasetup/xml/creaturebook/creaturebook.xml` lists every
   creature by `<Creature ItemID>` (8103 present, 8156 added next to it).
   Parsed by `?ReadCreatureBookDataFromFile` → `CConstCreatureBookData`.
3. **npceffect**: `scripts/item/npceffect/<slot>.xml` = per-slot bone effects
   (103 = AngelKnight's crown `ModelsSV\npc\AngelKnight\crown\crown.mdl`).
   Only 102/103/144 exist; copied to 156.xml for the exact clone.
4. **creatures.dat SECONDARY region**: layout = [160 × 8316 B primary]
   [160 × 363 B secondary]; the client parser (`?ReadNpcDataFromFile` →
   0x3a9410) reads 160 slots (cmp 0xa0), levels 1..99 (cmp 0x64, stride
   0x84), THEN 11 sub-records per slot from the secondary region. Diablo
   slots 147-150 work with ALL-ZERO secondary ⇒ NOT a blocker; copied
   103's secondary (packed floats 1.0/-1.0/1.3 = scale/effect records) to
   156 anyway for exact-copy fidelity.
5. **The EQUIP gate (server)**: `HandleInventoryMoveAsync` (op 0x31) →
   `CanPlaceInActiveZone` → `_server.FindItemDef(itemId)` — **ItemDef comes
   from the iteminfo DB TABLE** (not items.dat!). NULL row ⇒ REJECT with
   MoveResult(4) + world.log `"0x31 objeto incompatible con slot activo"`.
   With the row present: `EquipmentRules.CanPlace`: Type 8 (pet) → slots
   14-16; Class=63 = bitmask of the 6 char classes; Level 1. The 8156 row
   (8156,8,63,1,2,0,4000,...) passes. ⇒ if the user skipped the v1 INSERT,
   the SERVER rejects the equip — verify with SELECT first.
6. `?ReadCreatureListFile` (entitiesmp RVA 0x345FF0): GetLine_t('\n')-based,
   tokenizes `<slot>\t<Class>.ecl`, registers the .ecl class via the
   Engine's encrypted-memory registry; NO slot-count cap and the
   unterminated last line parses fine (slot 155 works) ⇒ the missing
   trailing newline is NOT an issue.

**Fix shipped** = `scripts/arreglar_8156_v2.py` (idempotent, .orig backups):
charged_/uncharged_156.tex + creaturebook entry + npceffect/156.xml +
secondary 103→156 in BOTH creatures.dat copies; verified by
`scripts/verificar_8156_v2.py` (25 checks TODO OK). Zip =
RiXGames-AngelKnightExp-v2.zip (incremental over v1). NOTE: the sandbox
reverted rakion-server/ to the git state TWICE during S18 (HEAD=cd4d308 +
working-tree rollbacks) — everything was rebuilt from the v1 zip + re-run
scripts; the repo's *.md are restored from the zip, the git history was
already stale at S18 start (user's 65e3875 not pulled this time).

### 6.14 S19 — the 8156 stale-boot closure: the catalog-fingerprint diagnostic + the auto-import proof (2026-12-03)

**User report**: "the AngelKnightExp 8156 still has no inventory image and
can't be equipped (the game says equipable, equipping says no)". Files on
disk were ALREADY correct (verificar_8156_v2.py 25/25 on the pushed repo).

**Root cause — STALE BOOT** (the timeline, America/Caracas):
| time | event | evidence |
|---|---|---|
| Dec 2 21:35:33 | LAST World boot | world.log line 4469, catalog 4574/0/4945 |
| Dec 2 23:21:56 | v1 applied+committed (items.dat 4575 recs) | git 1b1a899 |
| Dec 2 23:44, Dec 3 00:31 | equip attempts → "0x31 objeto incompatible" | sessions [4][6][7] |
| Dec 3 00:44:43 | v2 applied+committed (.tex etc.) | git 998f5da; last login 00:42 PREDATES it |
| — | **no World restart after either** | estado.runtime.json: the 21:35-boot server still "online" at 00:44 |

The running process's in-memory catalog predated the new items.dat, so
FindItemDef(8156) = null → CanPlaceInActiveZone false → reject. The missing
portrait was equally untested-with-v2 (the .tex landed at 00:44, after the
user's last login).

**The diagnostic technique (NEW, reusable)**: world.log's 3 boot lines are a
fingerprint of the LOADED catalog —
`adaptados para N objetos; M importados` + `catálogo v925 sincronizado (K ops)`
+ `catálogo de objetos cargado: D definiciones`. For this repo:
- 4574 / 0 / 4945 ⇒ pre-v1 items.dat (no 8156) — STALE;
- M ≥ 1 (or N ≥ 4575) ⇒ the 8156 IS in the map — EQUIPABLE.
Cross-check the file side with `scripts/replica_catalogo925.py` (the exact
Catalog925.Parse ported to Python — silently-skipped records included in its
report; current file = 4575 records, 0 skipped).

**The catalog pipeline, complete** (corrects §6.13.5's "DB row, not
items.dat"): LoadItemDefsCacheAsync = DB iteminfo rows → Catalog925.Apply
(items.dat OVERLAYS: adapts known ids, IMPORTS unknown ids) →
EnsureItemCatalogAsync = `INSERT INTO iteminfo … ON DUPLICATE KEY UPDATE
type,Class,level,shop,gold,cash` in 200-row batches over the WHOLE map ⇒
**items.dat is authoritative at boot; a new valid record self-installs into
the DB. The manual INSERT is only a fallback.** (Then
UpdateItemSetCompositionAsync for type-10 sets.)

**Live proof (in-sandbox, with the REAL binaries)**:
`scripts/test_reinicio_8156.sh` (repo-relative) recipe — portable MariaDB 11.8.9 under
`work/mdb/` (debs: mariadb-server + server-core + client + client-core +
common, liburing2, libaio1t64, libncurses6; basedir needs `bin/` `sbin/`
`share/` symlink farms: bin←usr/bin+usr/sbin, share←usr/share, sbin←usr/sbin;
libncurses.so.6 must come from the real libncurses6 deb — symlinking the
system's libncursesw fails on version symbols), started on :3306 with
`--no-defaults --user=$USER`; DB `rakion` + user `rixgames` (pwd from
worldserver.ini [DB]); seed `database/rixgames-base.sql` loaded; the 8156 row
DELETED (worst case = the user's live DB if the INSERT was never run); then
the real `services/World/RakionWorldServer.dll` booted with
`RAKION_ITEMS925=client-data/items.dat`, `RAKION_CREATURES925=…creatures.dat`,
`RAKION_WORLD_INI=config/worldserver.ini`,
`ConnectionStrings__Rakion="Server=127.0.0.1;Port=3306;Database=rakion;Uid=rixgames;Pwd=…;SslMode=None;AllowPublicKeyRetrieval=True"`,
`RAKION_LOG_FILE`/`RAKION_SERVER_STATUS_PATH` redirected to /tmp. Result:
`adaptados 4499; 76 importados; 4946 definiciones` and the 8156 row
AUTO-INSERTED (type 8, Class 63, level 1, shop 2, gold 0, cash 4000) — the
exact values that pass EquipmentRules.CanPlace (class-bitmask 63∧16, level
1≤30, type 8 → slots 14-16). Also: `tabla de niveles de criaturas cargada:
16000 entradas` = creatures.dat curves OK for slot 156.
ALL IN ONE BASH CALL (daemons die between sandbox calls).

**Shipped (S19)**: `scripts/verificar_reinicio_8156.py` (user-side: re-checks
the data files + decodes the last boot's 3 lines + lists recent 0x31 moves;
verdicts: importados≥1/4575-adapted ⇒ BIEN, 4574/0 ⇒ "reinicia el World";
tested against BOTH states), portable paths for
verificar_8156{,_v2}.py (repo root = script's parent or argv[1]),
`scripts/replica_catalogo925.py` (sandbox-side Catalog925 replica),
LEEME-AngelKnightExp-v3.txt (the restart instructions), memory pack updated.
NOTE: the portable MariaDB lives OUTSIDE the repo (default $REPO/work/mdb, overridable via MDB=...); `scripts/test_reinicio_8156.sh` AUTO-DOWNLOADS and unpacks the debs on first run, so it is self-sufficient in any fresh sandbox (the 342 MB tree is sandbox-only scaffolding, NOT in the zip — rule 2).

### 6.15 S20 — the user's REAL DB dump verified: useriteminfo layout map + the 0x31 SWAP + DB-side state verification (2026-12-03)

**Input**: the user's live DB export ("para la IA.rar" → "para la IA.sql",
HeidiSQL 12.21, 868 KB, 129 tables, MariaDB 11.4.14). Analyzer:
`scripts/analiza_db.py` (read-only; prints catalog/8156 row/char layout/
timeline/verdict — reuse it on ANY future dump; run it WITH the dump path or
leave the dump next to the repo). The first two upload attempts failed: (1)
structure-only export ("La exportación de datos fue deseleccionada", 7 KB of
nothing — HeidiSQL needs the "Datos" checkbox), (2) the re-export with data
did NOT land on disk (same filename, stale md5). The RAR (v5) worked; unrar-free
0.3.1 extracts it fine.

**The state it proved (S19's prediction CONFIRMED in production)**:
- `iteminfo` = 4,946 rows INCLUDING 8156 (type 8, Class 63, level 1, shop 2,
  gold 0, cash 4000) — byte-identical shape to the original 8103 row. 4946 is
  EXACTLY the post-import count (pre-restart = 4945) ⇒ **the World WAS
  restarted after v1 and the auto-import ran**. This gives a SECOND catalog
  fingerprint source besides world.log's 3 lines: `SELECT COUNT(*) FROM
  iteminfo` + the 8156 row = the restart happened.
- `useriteminfo` id 2921 = the 8156: userid 1, characterid 0, slot 13, level 1,
  item_sn 8002921, sn_type 3, limittime 0 (permanent) — a healthy panel-add
  (admin_audit #41 at 2026-12-03 03:29:27).
- **The user's LAST login was 00:35–00:42 Dec 3 (loguserconnect #98), i.e.
  BEFORE the 8156 entered the inventory and after v2's .tex landed (00:44).
  They never saw the final state in-game.** Verdict: nothing left to fix —
  just log in and equip.

**useriteminfo layout map (the REAL semantics, read from live data)**:
- `characterid = 0` ⇒ the ACCOUNT BAG ("Almacén"; what the S15 panel reads;
  cells 0..119, AddItemAsync searches the first free cell).
- `characterid = <charId>` ⇒ ON that character. `slot` then means the
  EQUIPMENT cell (matches EquipmentRules exactly):
  | slot | holds | type |
  |---|---|---|
  | 0–5 | gear (weapon/armor pieces) | 0–5 |
  | 6 | necklace | 6 |
  | 7–9 | rings (3 slots) | 7 |
  | 10 | type-17 item | 17 |
  | 11 / 12 / 13 | types 19 / 20 / 21 | 19/20/21 |
  | 14–16 | pets/creatures | 8 |
  | 17–22 | potions (STACKED: many rows share one slot; count = row count) | 12 |
- Evidence in the dump: slots 0–10 exactly 1 item each; pet cells 14/15/16 =
  8147 lv50 / 8150 lv35 / 8115 lv50; potion piles 662×12205@17,
  419×12262@18, 1097×12292@19, 136×12282@21.
- `sn_type` observed: 1 = gold/bought items (8115, 12292), 2 = cash-purchase
  (8103 — matches its logbuycashitem row, 4000 cash Dec 2 19:40), 3 = panel
  adds (S15's AddItemAsync writes 3) and 8052/8056/195xx.

**The 0x31 move handler is a SWAP, not a place (ClientSession.cs
HandleInventoryMoveAsync, ~line 3162)**: it reads BOTH cells, checks
`CanPlaceInActiveZone(destItem, src→)` AND `CanPlaceInActiveZone(srcItem,
dest→)`, then writes dest→src AND src→dest (cell/count/level/rowId), persists
via `SaveInventoryLayoutAsync`, and ROLLS BACK + answers status 2 if the
persist fails. Consequences:
- Equipping onto an OCCUPIED creature cell is LEGAL — the old creature lands
  in the bag cell the new one left. Full pet cells are NEVER a blocker.
- CanPlaceInActiveZone(itemId, type 0, slot) = always true (bag accepts
  everything); for the active zone: FindItemDef + EquipmentRules.CanPlace
  (class bitmask, ComposeGroup ≤ Advance, level, type→slot range).
- Failure statuses: 2 = persist failed, 3 = empty source, 4 = incompatible
  (the "0x31 objeto incompatible" warn), 62 = malformed packet.

**DB-side timeline technique (no world.log needed)**: `loguserconnect`
(id, userid, username, serverid, RealIP, userip, country, **disconnecttime,
connecttime**, note — disconnect comes FIRST), `stage_result_settlement_ledger`
(exp_before/after + level_before/after + created_at),
`logbuycashitem` (itemid/price/cash_prev→cur/createtime), `admin_audit`
(all panel ops with created_at). Cross-reference those with file git-times
BEFORE hunting a new bug — "the user never actually tested it" is a real
outcome (it was, twice: v2 portraits and the 8156 inventory add).

**Observed, NOT verified (do not touch without reading the writer code)**:
characterinfo nolevellimit/bonuspack/creatureexppack hold IEEE754 float bits
in BIGINT columns (1066098505→1.0888, 1066059221→1.0842, 1066098508→1.0888;
exppack=0) — looks like active boost multipliers from the panel's event
system. Also `useriteminfo` rows 2328 with characterid=1 on ONE character =
the potion piles are counted as equipped rows (they are: potions live in
active slots 17–22).

### 6.16 S21 — the CLIENT side of equipping: items.dat parser + equip gates fully decoded (2026-12-03)

**User input**: "the problem is CLIENT-side, not server — the client is what
allows/blocks equipping; the server only checks things like +15; I'd bet it's
the item.dat, not the database" (calm, after the S19/S20 server-side focus).
Toolchain rebuilt (sandbox): `/home/z/my-project/scripts/disas_lib.py`
(capstone+pefile: sections/exports/imports/IAT-xrefs/call-xrefs/disasm with
symbol+string annotation — the S16/S18 dumps did not survive recycling).

**1) The client's items.dat parser** = `?Initialize@CConstItemData@@QAEKXZ`
(EntitiesMP.dll RVA 0x3a59b0; rix.exe reaches it via `?GetItemSetupData` 0x33ceb0,
IAT 0x5fe9f8). Reader family: 0x3ac460 = ReadRaw(buf,n); 0x3ac4a0/0x3ac4c0 =
1 byte; 0x3ac4e0/0x3ac500 = 2 bytes; 0x3ac520/0x3ac540/0x3ac560 = 4 bytes;
0x3ac580 = NUL-terminated string (byte-at-a-time, keeps the NUL). FILE layout
(verified byte-exact AGAINST the server walker — identical 114 B + 5 strings
after the model string for every type):
```
[u16 id][u32 int_id == id][u32 ?][u32 link][name\0][u32 ?][desc\0][model\0]
[bA][bB=CLASS][bC][u32 x5][b x25  -- index 13 = TYPE][u32 x7][b x3]
[u16 x8  (0xA sets / 0xC potions / else SANITIZED)][f32 x3][b x2][f32][b][str x5]
```
**THE STOP RULE (server does NOT have it)**: the u16 at file offset 0 = a
sentinel id; the loop ENDS at the first record with id >= sentinel
(0x3a6acb `cmp ax,[ebp-0x1adc]; jae end`). This file: 42501 = EXACTLY the
last record's id (a Korean-named item @ 0x1765f5) — the format is designed
with a trailing sentinel record. New ids must be < 42501 and inserted BEFORE
the sentinel (the 8156 @ record #1418 qualifies). The server (starts at
offset 2, walks to EOF) never consults it.

**2) Field semantics, client vs server (the custom-item gotcha map)**:
- CLASS = byte bB (first byte after the model string). Client gate: 0x3F (63)
  = all classes → skips the check; else Convert_ItemCharClass_To_ClientCharClass
  (0x3a5160) vs the char's class. Server: iteminfo.Class. SAME byte ✓.
- TYPE = run25[13] (file off = model_end + 3+20+13). Client: the equip-gate
  switch (jump table 0x57ac94 + index bytes 0x57ac9c; raw 8 = creature →
  case 0) and the `[rec+0x59]==8` creature checks. Server: iteminfo.type.
  SAME byte ✓ (run25[13] lands exactly at the server's n10+36 "type").
- LEVEL REQUIREMENT (client) = run25[15] — a byte the SERVER NEVER READS
  (compared vs char level [char+0x12fa]); the server's iteminfo.level = bC
  (the client only uses bC in the level-TIE case vs char class). 8103/8156:
  both 1.
- CREATURE SANITIZATION (ids 8000..9000): the 8 u16s after run25 — clamp
  >20→0 (×4), >10→0, >30→0 (×2), >1500→0.
- link (the "must equip X first" item) = the u32 BEFORE the name (rec+0xC
  in memory); 0 = no prerequisite (both angels = 0).
- GetCellType(u16) = (id % 30000) − 8000 (EntitiesMP 0x33d430, exported;
  rix IAT 0x5fe8f0) = the creature SLOT (8156 → 156, 8103 → 103 — pure
  arithmetic, no table/cap). Creature stats ptr = CConstNPCData +
  slot*0x3710 + level*0x84 (rix 0xa4030 / 0xcdd40 / 0xd3875 = the info
  windows; GetNpcSetupData IAT 0x5fe8f4).

**3) The equip gates (rix.exe, base 0x400000)**:
- DRAG path = gate 0x17a8c0 (callers 0x17eb6b / 0x17f058 / 0x17fb6b):
  expiry pre-check 0xa21a0 (dword [userItem+7] = limittime vs now —
  permanent passes) → GetItemInfo → type switch → link check
  ([rec+0xC]≠0 → 0x2dc70 IsItemEquipped: scans 23 slots, stride 0x38, ids
  at +0xf2 → strings 1686/1687 "You must (un-)equip %s first") →
  0xe200(charCtx, userItem) → switch → the MOVE vt45(0, srcCell, 1, dstCell)
  (singleton [0x685320] vtable+0xB4 = send op 0x31).
- 0xe200 return codes: 0 = OK (→ the move); 1 = char level < run25[15]
  (→ msg 1510); 2 = level tie + no advance + char class < bC (→ msg 558);
  4 = bA ≠ [char+0x1d] (bA=0 skips); 5 = class mismatch (→ msg 445
  "You cant equip this item."); 6 = link not equipped. ret 0 or >5 → the
  5-case table 0x57acb4 defaults to the MOVE.
- USE path = 0x17af6d (same 0xe200 + a potion type-0xC special, msg 0x312).
- LOGIN layout validator (rix 0xa780-0xa858, 23 slots) calls
  `?CheckItemError@CConstItemData` (0x3a56b0, rix IAT 0x5fe9f4): NULL-item,
  slot→type switch (slot 7→7 'ITEM (R)', slot 14→0xE 'ITEM (C)', slot
  17→0x11 'ITEM (P)', default type==slot) via `?GetItemType` 0x3a6e00
  (normalizes raw [rec+0x59] through table 0x353a6e68), and a 6×u16 socket
  loop at userItem+0x10 (raw 0x10 = gem); any error → msg 1672.
- Language strings = language.txt "id\ttext" (both copies); equip family:
  445/1510 "You cant equip this item.", 558, 914 (expired), 1672 (layout),
  1682, 1686/1687.

**4) THE PROOF the repo is clean**: `scripts/replica_parser_cliente.py`
(the exact client parser in Python; the same engine embedded user-side in
`scripts/diagnostico_cliente_8156.py`): BOTH repo items.dat copies →
4575 records, 0 duplicates, consumed-to-EOF EXACT (0x1766a6/0x1766a6),
stop = 42501 = the last record; the 8156 = record #1418, differing from the
8103 ONLY in id / int_id / name; the gate chain traced with the REAL field
values ACCEPTS it (class 63 → skip, level req 1 ≤ 30, link 0, permanent,
type 8, slot 156, no xfs in the client tree). The 6 platform files re-verified
byte-exact (.ecl == npcangelknight1.ecl content, creaturelist 156 line,
creatures.dat block 156 prim+sec == 103, creaturebook 8156, both .tex TVER,
npceffect/156.xml). ⇒ the repo files CANNOT be the blocker; the remaining
suspects: (a) the USER'S GAME-FOLDER copy (their bet — answered by the
diagnostic), (b) the live server's 0x31 answer (answered by world.log's
"0x31" lines after the attempt).

**Shipped (S21)**: scripts/diagnostico_cliente_8156.py (user-side, read-only,
Spanish, PowerShell copy fixes; tested both green on the repo tree and red on
an empty folder), scripts/replica_parser_cliente.py (sandbox), LEEME v5,
memory pack. NO server/client data files touched (rule 2).

## 7. Useful commands (this sandbox)

```bash
# dotnet SDK 9 installed at /home/z/.dotnet (export PATH=/home/z/.dotnet:$PATH
# and export DOTNET_ROOT=/home/z/.dotnet — the ilspycmd apphost needs it)
# ilspycmd install (the tools dir does NOT survive sandbox recycling):
#   dotnet tool install -g ilspycmd --version 8.2.0.7535
#   (latest needs SDK 10; run with DOTNET_ROLL_FORWARD=Major if it targets .NET 6)
# decompile:      ilspycmd -p -o out --nested-directories RakionWorldServer.dll
# run world:      RAKION_ITEMS925=<repo>/client-data/items.dat dotnet RakionWorldServer.dll
# mariadb start:  ( LD_LIBRARY_PATH=work/mdb/root/usr/lib/x86_64-linux-gnu:work/mdb/root/usr/lib/x86_64-linux-gnu/mariadb \
#                   nohup work/mdb/root/usr/sbin/mariadbd --basedir=work/mdb/root \
#                   --datadir=work/mdb/data --socket=work/mariadb_run/mariadb.sock \
#                   --port=3307 --skip-grant-tables --skip-ssl > work/mariadbd.log 2>&1 & )
# mariadb client: work/mdb/root/usr/bin/mariadb --skip-ssl --socket=work/mariadb_run/mariadb.sock -u root rakion
# wire test: send UDP datagram to 127.0.0.1:40709 (see §3.1 layout; route must be 1..4/6..7)
```

## 8. Open TODOs / next ideas

- [ ] **S17 PENDING (the 8156 live validation)**: on the real server: 1) run the
      live-DB INSERT (`INSERT INTO iteminfo ... VALUES (8156,8,63,1,2,0,4000,
      0,0,0,0,0,0,0,0,0);` — see §6.12/CREATURAS-AI.md §8); 2) restart the world
      (the items.dat/creatures.dat changed — expect the usual "4945 items" boot
      line; the new catalog parses: 4575 items.dat records verified); 3) approve
      the changed client fingerprints ONCE with `./servidor.ps1 approve-fingerprint`
      (4 client files changed: items.dat, creatures.dat, creaturelist.txt + the
      new classes/npcangelknight1exp.ecl); 4) give item 8156 to a test account
      (admin panel → add item) and summon it in-game — it must look/fight
      EXACTLY like the 8103 AngelKnight; 5) only then start the experiments
      (first candidates: the +0x78/+0x7c/+0x80 flags of block 156 for air/land
      behavior — the whole reason the copy exists).
- [x] ~~Items/inventory must load at the character selection without the user
      passing through the inventory every login ("no que me mande al puto
      inventario")~~ — DONE in v2.0/v2.1: CharSelectAutoSync925 (see §6.6)
      performs the manual ritual's wire sequence automatically at EVERY
      character selection with the manual flow's pauses and auto-closes the
      panel (~1.3 s flash, zero user action). The old PRIME (panel opens AT
      char-select) and DRESS (client-rejected 0x31s) are off.
- [x] ~~v2.0 STUCK BUG: at lobby entry the client popped the modal "Move Item.
      Not Invenotry" over the storage room and the player could not leave or
      do anything (user screenshot 2026-12-02 11:27)~~ — FIXED in v2.1: the
      0x31 repaint frames were sent ~2 ms after the 0x2C ack, before the
      client's storage scene finished loading (menu state not yet 0x19). v2.1
      waits STEP_MS=900 ms between the ack and the repaint (the manual flow's
      proven window) + CLOSE_MS=150 ms before the 0x2D close (see §6.6).
- [ ] In-game validation of v2.1: login → select the character → the client
      enters the lobby, shows the storage room for ~1.3 s WITHOUT any dialog
      and returns to the lobby on its own; re-select the character (or switch
      characters) → the sync must fire AGAIN; the character shows the equipment
      and the potion quickslots WITHOUT opening the inventory; verify in
      world.log: "[login] [N] auto-sync de inventario en el lobby: cartera=ok,
      ack 0x2C=ok, caja 0xE7=ok, zona activa=ok, cierre 0x2D=ok" after EVERY
      "seleccionó el personaje" line. If "(inventario abierto por el jugador)"
      appears, the player manually opened the inventory first — the auto-sync
      correctly stood down. If the panel ever STAYS open (cierre=no): close it
      manually (the sync already happened) and report it.
- [ ] OPTIONAL (not requested): fire the same sync when returning from a game
      to the lobby (hook ClientSession.BeginFieldExit) — the player's data can
      change during a game (potions/stage drops) and today it re-syncs only on
      the next char selection or manual open. Skipped in v2.1 to keep scope
      tight; the donor design supports adding a second entry point easily.
- [x] ~~If the ~1.3 s inventory flash ever bothers the user, the next step is a
      rix.exe patch~~ — DONE 2026-12-03 (S12): the user REJECTED the flash ("me
      lanza de una al inventario… no es gracioso en lo mas minimo") → CP1
      (rix.exe patch) + v3.0 (server) = flashless sync at char-select (§6.8).
      Lowering v2.1's STEP_MS is now moot — v2.1 is OFF by default.

- [x] ~~v1.2: section-aware LoadSettings + RAKION_WORLD_INI + config/ layout~~
      — DONE (see §6 "How settings are read" + §6.2).
- [x] ~~Bead parry window too short ("solo dura unos instantes") — make it
      always active while Guard+direction is held~~ — DONE in v1.3 on BOTH
      sides: client Lua window 0.2→30 s (everyone) + server-side parry-gated
      reduce/reflect for the configured character (see §6.3).
- [x] ~~Creature speed should scale with level (user request)~~ — DONE in
      v1.4 for the 4 Diablos: creatures.dat series F13 (the
      CNpcBase::CreateNpcWatcher per-level float) ramped 2.0 → 0.9 @ Lv99 (see
      §6.3/§6.4). Pending in-game confirmation that F13 is the attack cadence
      (if not: the .ecl class timing is the next candidate; revert with git).
- [ ] In-game validation of v1.4: AmyRose holds Guard+direction → PvP hit
      → she takes ~25% damage and the ATTACKER's HP drops by the reflect
      (100% default) via the op-87 tunnel frame; after 30 s of parrying the
      buff EXPIRES until she re-holds Guard+direction (ReflectWindowMs);
      PROJECTILES (arrows, bolts, shurikens) must be reduced + reflected to
      the SHOOTER exactly like melee. With plain Guard (no direction) →
      normal damage. Client bead items (16001-16010) with the 30 s Lua window
      → the item's own repel works for everyone. If login logs "huella v925
      no aprobada", run `./servidor.ps1 approve-fingerprint` once (the
      creatures.dat edit changes the client fingerprint too).
- [ ] In-game validation of v1.5 (the gate): another player with the
      distributed client (30 s Lua window) holds his bead stance → hits land
      NORMALLY after his first ~0.2 s (his EBead/ESpawnBead is defanged — no
      repel damage/animation on your side); re-pressing Guard+direction lets
      him parry ONE timed hit again (the original game); AmyRose's own bead
      repel + server guard keep working (exempt). If his repel still works
      after 0.2 s, check [AmyRoseBead] OthersParryLimitMs in worldserver.ini
      (200 = vanilla, 0 = dead bead for others, -1 = gate off).
- [ ] Diablo attack-speed in-game check: summon a low-level and a Lv99 devil
      cell and compare their attack cadence — confirms F13 semantics.
- [ ] Visual "projectile turn-around" (spawn a reflected arrow/shuriken via
      a synthesized ShootWeapon 26279943 event) — the server does not track
      positions today; would need position learning from relayed events
      first. Deferred; the damage reflect already achieves the gameplay
      effect.
- [ ] Pearl (defense gem) 6s version for AmyRose (RECETA B, the STAGE gem —
      different from the beads): clone gem 15199 with `time_ms=6000, terms=1
      (on-hit)` in DB + client XML — needs client .xfs repack + MD5 approval
      (huellas-v925.txt) or EnforceMD5=0.
- [ ] Puppet-grip "teleport" variant (MaximumDistance=999) — one config value
      away; test how the victim anim looks at long range first.
- [x] ~~v1.0 fusion left dead signature references (buff dead in production)~~
      — FIXED in v1.1, see §6.1.

## 9. Reusable test assets (sandbox, not shipped)

> **REALITY CHECK (2026-12-03)**: the sandbox `work/` and `scripts/` trees of
> previous sessions NO LONGER EXIST (sandbox recycled; nothing outside the git
> repo survived). What IS durable: (a) everything committed to this repo, (b) the
> git history — the pristine and v1.5-base DLLs are recoverable with `git show`
> (see §12 lineage map), (c) these docs. The donors/patchers/verifiers below are
> described precisely enough to be REBUILT (dnlib + Roslyn per §5). RULE: any
> asset that must survive goes into the repo or the zip — NEVER trust the
> sandbox to persist it.

v3.0 + CP1 (current — work/s12/ + scripts/, sandbox-side):
- `scripts/rix_patch_cp1.py` — THE reproducible rix.exe CP1 patcher (gate
  retarget + cave stub; asserts original bytes; prints before/after MD5).
- `work/s12/Donor/` — the LoginActiveSync925 donor source + csproj (no async
  state machines / closures / LINQ; reflection-only like the v2.1 donor).
- `work/s12/Patcher/` — the dnlib fusion patcher (two-pass shells-then-bodies,
  constants copied explicitly, IMethod/IField/IType operand re-imports,
  numeric-immediate verbatim pass, prepend-hook at EnterChannelLobby with the
  v2.1-anchor abort check, deepscan before+after write).
- `work/s12/Verify30/` — 30-check structural verifier. `work/s12/FuncTest30/`
  + `run_functest30.sh` — the 10-scenario battery (one process per scenario).
- `work/s12/testlayout/` — the v30 DLL + the World service deps for the
  reflection harness (REQUIRES a recursion-guarded AssemblyResolve — a bare
  LoadFrom resolver SIGABRTs, LEARNING S12).
- `work/s12/dbg/` — the reflection debug harness (the one that found the
  fakes-must-be-properties issue). `work/s11/*` — the rix.exe RE toolkit of
  this session (pe_map/disfn/xref/findptr/findfn2/scanpat/jumptable dumps).

v2.1 (superseded, kept for unpatched-client fallback — work/v20/, sandbox):
- `work/v20/HelperSource/CharSelectAutoSync925.cs` — the v2.1 helper source
  (DONOR: compile Release → CharSelectAutoSyncLib.dll; csproj identical style
  to the v1.x donors; NO async/closures/LINQ — System.Threading.Timer with
  timer.Change re-arm instead). 21 methods / 19 fields + nested SyncSettings(5) /
  RunOwner(11). Multi-step chain: ack+box back-to-back (proven pair) → wait
  STEP_MS → repaint → wait CLOSE_MS → close, with per-step liveness +
  manual-open-takeover guards.
- `work/v20/RakionWorldServer.v15base.dll` — the pristine v1.5 base extracted
  from git history (`git show bce8441:services/World/RakionWorldServer.dll`)
  — ALWAYS rebuild on this base, NOT on the shipped DLL (the patcher aborts
  when the fused type already exists).
- `work/v20/RakionWorldServer.v21.dll` — the shipped patched DLL (installed as
  repo services/World/RakionWorldServer.dll, MD5 f9aa65e6a423503e05a8a5bbe5ea9ea2).
- `work/v20/Patcher/Patcher.cs` — the patcher (logic unchanged from v2.0;
  args-driven `<target> <donor> <out>` fuses the donor root (the type with
  public static Apply(object)) + hooks EnterChannelLobby; `--deepscan <dll>
  <asm>`). Lessons baked in: TypeDef-vs-TypeRef self detection (a donor
  module's OWN sig/type references are TypeDefs, not TypeRefs — check BOTH),
  sig trees rebuilt for Class/ValueType/SZArray/Array/Pinned/ByRef/Ptr/
  GenericInst/CModReqd/CModOpt, ITypeDefOrRef operands (isinst etc.), field
  Constants MUST be copied explicitly (FieldDefUser drops them silently!),
  shells before members (parent fields reference nested types),
  abort-without-write on any anchor mismatch, deepscan before AND after write.
- `work/v20/Verify20/Verify21.cs` — 19-check structural verifier (donor name
  sets incl. SyncSettings/RunOwner, volatile modreq, cloned-nested leaf,
  const All=60 donor-vs-patched, v1.5 hooks = 3, the new hook shape at
  EnterChannelLobby[0..2], 0 donor refs).
- `work/v20/FuncTest20/FuncTest21.cs` + `run_functest21.sh` — 14-scenario
  battery (fakes MUST use PROPERTIES for the liveness checks, not fields;
  the enabled scenario ASSERTS THE TIMING: repaint-gap ≥90 ms with STEP=120 —
  the v2.0 bug had gap ~2 ms; reentry fires a SECOND sequence).
- `work/v20/e2e_v20_udp.py` — UDP E2E probe (grip/PlayerDamage/EBead/noise).
- `work/v20/worldtest/` — smoke-boot layout (DLL + deps on :3307 + worldserver.ini
  COPIED TO THE ROOT — the server reads ./worldserver.ini from the CWD, not
  config/; boot21.sh exports the full v2.1 env set).
- `work/v20/v21test/` — FuncTest target layout (v2.1 DLL + deps).
- `work/mdb/` — the portable MariaDB 11.8.9 root (was work/mariadb10_root in
  the v2.0 session): start with
  `LD_LIBRARY_PATH=work/mdb/root/usr/lib/x86_64-linux-gnu:work/mdb/root/usr/lib/x86_64-linux-gnu/mariadb
  work/mdb/root/usr/sbin/mariadbd --basedir=work/mdb/root --datadir=work/mdb/data
  --socket=work/mariadb_run/mariadb.sock --port=3307 --skip-grant-tables --skip-ssl`
  (the CLI needs --skip-ssl too; WAIT for 'ready for connections' before
  booting the World server — InnoDB recovery can take ~15 s).
- Client RE tooling this session (work/re/): strrefs.py (string→VA→xref),
  disfn.py (fn-start + disasm), sweep.py (capstone sweep that RESTARTS after
  bad bytes — a plain disasm stops at the first data blob!), ins.pkl (743K
  instructions), iat_map.pkl (rix.exe import table names — resolves
  Engine.dll imports like GetGlobalFieldInfo/IsObserver/CPrintF).

v1.5 (current — under work/v15/, scripts in repo scripts/):
- `work/v15/HelperSource/AmyRoseEnhancer.cs` — the v1.5 helper source (DONOR:
  compile Release → AmyRoseEnhancerLib.dll; csproj identical to v13/v14's).
- `work/v15/RakionWorldServer.v15.dll` — the shipped patched DLL (installed
  as repo services/World/RakionWorldServer.dll; built from the SAME pristine
  as v1.2-v1.4, so the 3 hook anchors stay at the same indices).
- `work/v15/Verify15/Program.cs` — v1.5 structural verifier (donor-set
  comparison + the new EBead/ESpawnBead constants + `_guardArmedAt`).
- `work/v15/FuncTest15/Program.cs` + `scripts/run_functest15.sh` — the
  16-scenario battery (v1.4 regressions + gate default/off/dead/ini +
  exemption-follows-CharacterName + [Clan] OthersParryLimitMs leak check).
- `scripts/e2e_v15_udp.py` — live UDP E2E sender incl. EBead/ESpawnBead.
- `scripts/find_table_start.py` — walks the client event registry table
  ([id][factory] pairs in .data; THE source for EBead=0x019A0019=26869785 /
  ESpawnBead=0x019A001A=26869786).

v1.4 (kept for history — under work/v14/, scripts in repo scripts/):
- `work/v14/HelperSource/AmyRoseEnhancer.cs` — the v1.4 helper source (DONOR:
  compile Release → AmyRoseEnhancerLib.dll; csproj identical to v13's).
- `work/v14/RakionWorldServer.v14.dll` — the shipped patched DLL (installed
  as repo services/World/RakionWorldServer.dll, MD5 d49ec6f844cc92e2aa2bca5b9d2f76dc).
- `work/v14/FuncTest14/Program.cs` + `scripts/run_functest14.sh` — the
  12-scenario battery (v1.3 regression + window-arm/wide/off + range-damage
  + INI matrix; FakeSession carries SendMessage/UsesTunneling recorders).
- `scripts/diablo_attackspeed.py` — the creatures.dat F13 editor + validator
  (edits the 4 Diablos in both copies, proves only-F13-changed + server-parse
  still OK; leaves `<file>.orig` backups next to the originals — safe to
  delete, the true original is in git history).
- Patcher/Verify13/DeepScan reused AS-IS from work/v13 (all args-driven and
  donor-agnostic: `dotnet v13/Patcher/.../Patcher.dll <pristine> <donor>
  <out>`, `dotnet v13/Verify13/.../Verify13.dll <patched> <donor>`, DeepScan
  `<patched> AmyRoseEnhancerLib`).
- EntitiesMP.dll RE helpers for creatures.dat (this session):
  `scripts/dis_npcdata.py` (the Creatures.dat loader dump),
  `scripts/find_npcdata_consumers.py` (field→offset map + consumers),
  `scripts/sample_getnpcdata.py`, `scripts/scan_getnpcdata_reads.py`,
  `scripts/dump_statcopy.py` (the stat-copy table),
  `scripts/scan_entity_stat_reads.py`.

v1.3 (kept for history — work/v13/, scripts in repo scripts/):
- `work/v13/HelperSource/AmyRoseEnhancer.cs` — the v1.3 helper source (DONOR:
  compile Release → AmyRoseEnhancerLib.dll; csproj identical to v12's).
- `work/v13/Patcher/Program.cs` — same donor-agnostic patcher as v1.2 (fuse
  from pristine + 3 structural anchors; pristine = commit 3613034 extract).
- `work/v13/Verify13/Program.cs` — v1.3 structural verifier (donor-set
  comparison instead of hardcoded counts — robust against method additions).
- `work/v13/FuncTest13/Program.cs` + `scripts/run_functest13.sh` — the
  8-scenario battery (grip + parry + reflect + INI matrix + AliveMs expiry;
  FakeSession now carries UsesTunneling + a SendMessage recorder).
- `scripts/e2e_v12_udp.py` — synthetic UDP E2E sender (still valid for v1.3).

v1.2 (kept for history): work/verify/v12/ (HelperSource, Patcher, Verify12,
FuncTest12, HookDiff, RakionWorldServer.pristine.dll = the commit-3613034
extract, RakionWorldServer.v12.dll) + scripts/run_functest12.sh.

v1.1 and earlier (kept for history):
- `scripts/verify_grip_patch.cs` — v1.x structural verifier (dnlib): fused type,
  hooks, constants, signature diagnosis, full IL dumps.
- `scripts/repair_grip_patch.cs` — the v1.1 signature-rebind repair patcher
  (`dotnet run -- <src.dll> <dst.dll>`; requires the dnlib project in
  work/verify/RepairPatch).
- `scripts/functest_grip.cs` — v1.1 reflection battery (superseded by
  FuncTest12, kept as reference).
- `scripts/deepscan_assembly.cs` — exhaustive dead-scope reference scanner
  (run it after ANY future dnlib patch; zero [HIT] = clean; v1.2 run:
  `dotnet run -- <dll> AmyRoseEnhancerLib`).
- `scripts/run_world_test*.sh` — detached World launcher for smoke/E2E boots
  (NOTE: do NOT use `setsid` in this sandbox — detached sessions get silently
  reaped ~15-40s in; use the plain `( cmd & )` subshell style instead).
- Portable MariaDB without root (work/mariadb10_root): `apt download` the debs
  → `dpkg -x` → symlink `bin`/`sbin`/`share/mysql` to the tarball layout →
  `mariadb-install-db` → `mariadbd --skip-grant-tables --port=3307` (client
  needs `--skip-ssl`; extract liburing2 + libaio1t64 (symlink
  `libaio.so.1` → `libaio.so.1t64`) + libncurses6 alongside; use the
  glibc-compatible Debian 12 build, not sid/trixie+1 ones).
- EntitiesMP.dll (client) reverse-engineering helpers in scripts/:
  `pe_exports.py` (export RVAs), `dis_*.py` (capstone disassembly),
  `find_factory_table.py` (event-id → factory registry in .data),
  `parse_imports.py` (Engine.dll imports — resolves the bound thunks used by
  EntitiesMP code, e.g. CEntity::SendEvent / ~CEntityEvent).

## 10. Native client binaries — the dictionary (desglosamiento of exe + DLLs)

All four are 32-bit x86, GUI subsystem, no .NET, PE TimeDateStamp 0x57733b5b..95
= **2016-06-29 — the original Rakion v925 client build date**. The client is
Serious Sam engine (Croteam) heredity: exe + game-logic DLLs + the data tree
("datos de rakion" = the client's Data folder, §11.7). MD5s verified 2026-12-03.

| File | Bytes | MD5 (12) | What it is |
|---|---|---|---|
| rix.exe | 3,703,296 | 4388881e23b1 | THE GAME CLIENT exe (lobby, login, menus, net dispatch) |
| entitiesmp.dll | 7,195,648 | 775ac542e99f | THE ENTITY dll — 7,052 C++ exports, all game entities |
| gamemp.dll | 386,560 | 4705a6f83fd5 | Serious Sam GameMP — the CGame session/rules layer |
| gameguimp.dll | 35,840 | cd09e6917f76 | Serious Sam GameGUI — in-game settings/console GUI |

- **rix.exe** (no exports — the shell owns everything): boots the engine, owns
  the lobby protocol (**REAL ROUTER 0x46f850: ops ≤12 special-cased (op-12
  parse 0x46ef70), ops 13..360 via the jump table 0x470930, one trampoline per
  op → the net-object vtable slot 91+N SINK** — the .rdata 0x600800 region
  (436 dwords, vtable base 0x600804) is the NET OBJECT'S VTABLE and the old
  "+92" table reading was an accidental alias of it, §6.8), the menu state
  machine ([menu+4] states: lobby=0x00, char-select≈0x17, Inventory 0x19, Shop
  0x1A, Enchant 0x1B, EventShop 0x1D, 0x1E, LetterBox 0x21, in-game 0x20;
  current screen at [menu+0x1b4]), modals ("Move Item. Not Invenotry" str
  0x5fffbc), login + char-select flow, launcher settings (Bin\launcher.json,
  Bin\RiXLanguage.ini). Corrected RE anchors (S12): op44 sink 0x4272f0 /
  op49 sink 0x4170e0 (sub-op dispatcher) / op45 sink 0x4166e0 / op12 net-parse
  0x46ef70 (UI refresh 0x408860 = a vmethod) / op231 handler 0x46ca60 → SINK
  0x40fa10 (THE state gate) / op227 sink 0x46a810 / op30 ChannelList 0x469080 /
  modal-state fn 0x42fa30 / UI cell chains 0x5798c0/0x579920.
  **CP1-patched rix.exe MD5 17f083ef4aa158299723ca378aaaeba2** (§6.8).
- **entitiesmp.dll** — "the entity" (7,052 exports = the RE map surface; symbol
  names are recoverable straight from the export table):
  - `CPlayer` — grip: HoldAttack @0x3527bd40 / CheckHoldAttack @0x35296880,
    mode [CPlayer+0x2c74], entity states [+0x140]/[+0x144]; Bead button +
    SetBead (EBead 26869785 / ESpawnBead 26869786 — §6.5); ApplyReceiveDamage
    (PlayerDamage 26279947).
  - `CNpcBase` — GetNpcData (per-NPC array from Creatures.dat) and
    CreateNpcWatcher (consumes series F13 = attack/watch speed — §6.4 Diablo
    ramp); ReadNpcDataFromFile @0x3A9410 (opens DataSetup\Creatures.dat,
    8316 B blocks = 21 series × 99 levels × u32).
  - Per-class animators/weapons: CBattleBowAnimator, CBlackSmithAnimator,
    CBlackSmithWeapon, CBattleBowWeapon… (plus per-class Lua in §11.7 scripts).
  - `CConst*Data` loaders — one per client XML dataset: achievement, alphabet
    (collect), clan emblem, creature book, event kill count, item, object
    tooltip, premium pack, quest, rage gauge (mirrors of §11.6 xml/).
  - CBullet, CCannonBall (projectiles), CAbuseStr_Filter, CCharName_Filter
    (chat filters), CBuddyFishingDefense, CCompMessageID, CBeginnersHelpData.
- **gamemp.dll**: exactly 3 exports — `GAME_Create` / `GAME_Destroy` /
  `SE_SetGameMPData`. Classic Serious Sam GameMP.dll pattern: rix.exe
  instantiates the game session via GAME_Create and hands the engine data over
  SE_SetGameMPData. Match rules/session logic layer.
- **gameguimp.dll**: 6 exports — `GAMEGUI_Create` +
  `CGameGUI::OnAudioQuality/OnInvokeConsole/OnPlayerSettings/OnSelectPlayerAndControls/OnVideoQuality`
  (VS_VERSIONINFO "GAME Dynamic Link Library, © 1997" — the Croteam template
  name). Only the engine's settings/console dialogs; ALL Rakion-specific UI
  (lobby, inventory, shop, room) lives inside rix.exe itself.

## 11. Full file dictionary (desglosamiento completo — done ONCE 2026-12-03)

3,278 files / 179.1 MB working tree. The RiXGames custom work = root + config/
+ services/ + Settings/ + database/ + README + the 3 memory files; the two big
folders (client-data/, "datos de rakion"/) are v925 game data the World and the
client read. **Consult this table before re-analyzing anything — observe,
compare, done.**

### 11.1 Root files
| File | What |
|---|---|
| Servidor.exe | .NET 9 x64 GUI control panel (VS: RiXGames LLC 1.0.0.0 "RiXGames-Servidor.exe"). Install (DB provisioning, firewall rules "RiXGames TCP/UDP", scheduled task "RiXGames Server"), Start/Stop all, per-service rows Online/Starting/Offline (3 s refresh), Approve client MD5 button; it shells out to servidor.ps1 |
| servidor.ps1 | PowerShell service controller: start/stop/restart/status [svc], service order Broker→World→Buddy→Authentication→Panel; exports the DB connection string + RAKION_ITEMS925/CREATURES925 + RAKION_BUDDY_PORTS=8600,8604 + the v2.1 sync env block (§6.6); panel-password; approve-fingerprint [MD5] |
| rix.exe / entitiesmp.dll / gamemp.dll / gameguimp.dll | see §10 |
| estado.runtime.json | live status published by the Panel (online, onlinePlayers, capacity 500) — in .gitignore (shipped accidentally? tracked) |
| README.md | operator manual (install, ports, firewall, GM, Chinese, troubleshooting) |
| CACHE.md / LEARNING.md / WORKLOG.md | the 3-file memory pack (this) |
| .gitignore (estado.runtime.json), .gitattributes (LF normalization) | repo hygiene |

### 11.2 config/ (70 files — RiXGames custom, Spanish-named events)
| File | What |
|---|---|
| worldserver.ini | ⭐ MAIN World config — [Server] id/maxuser/maxfield/port/listenIP, [UDP] ports+relay+ForceTunneling+PublicIP, [Gameplay] tick, [AmyRoseGrip] + [AmyRoseBead] (§6), [Broker], [Buddy], [ServerList], [Authentication], [EMail], [MailSender], [Client] EnforceMD5, [GM], [Chat] anti-spam, [Clan], [BotEngine], [Ladder] (off: Port=0), [DB]/[USERDB]/[LOGDB] (MariaDB creds), [Stage] BossBoxChance, [Gacha] prices |
| servidor.json | DB credentials + AdminPasswordHash (pbkdf2-sha256) + AutenticacionUrl + PanelUrl for Servidor.exe/Panel |
| huellas-v925.txt | approved client MD5 fingerprints (23 lines, 2026-10-24 → 12-01; re-read on every login; approve-fingerprint appends) |
| huella-base-v925.txt | the fixed base v925 fingerprint the World signs with |
| language.json | "original" | "zh" (gb2312) — must match every client's Bin\RiXLanguage.ini |
| abusestring.txt | chat abuse-filter word list |
| anuncios-lobby.json | lobby announcements |
| venta-limitada.json | limited-sale config |
| eventos-porcentajes.xml | percentage-based event definitions |
| evento-*.json (24) | the event system (all carry "activo": false ships OFF, hot-reload on save): asistencia, compra-n, consumo-cash, criatura-ronda, descuento-especial, descuento-horario, devolucion-cash, encantar-20, hot-time (global EXP/oro ×N + windows "ventanas"), kill-count, letras, navidad, play-reward, premium-pack, recomendador, sorteo-oro, super-mode, ticket, uno-mas-uno + eventos-horario (shared windows desde/hasta/dias/horas) |
| presets-eventos/letras-*.json (40) | letter-event reward presets (themed: easter/halloween/navidad/san-valentin/thanksgiving/hot-summer/childrens-day/come-back-home…) |
| chaos-dungeon.json | Chaos Dungeon (stage 79+, easy/normal/hard): per-rank exp/oro + weighted "objetos" box drops per stage |
| creature-combo.json | creature-combo bonus (criaturas 8000/8012/8014 → bonos exp/oro + gift item via Post) |

### 11.3 services/ (52 files — the five .NET 9 services)
Every service folder = apphost exe (156,160 B x64 console) + logic dll +
RakionServer.Common.dll (shared: IniFile, Log, PacketReader/Writer, Blowfish925)
+ MySqlConnector 2.3.7 + deps.json/runtimeconfig.json. All target net9.0,
InvariantGlobalization=true.

| Service | Logic DLL | Listens | Role |
|---|---|---|---|
| Broker | BrokenServer.dll (the name is literal) | TCP 40706 + IPC UDP 40708 | world-list broker: hands clients the world IP (wan= from Settings/GameServers.ini), IPC channel with World |
| World | RakionWorldServer.dll ⭐ 3,501,056 B (PATCHED — §6, §12) | TCP+UDP 40708, UDP relay 40709 (+Ladder 40710 if [Ladder] Port>0) | THE GAME SERVER: login, lobby, rooms, shop, enchant, gacha, tunneling (ops 86/87), UDP relay, bot engine, events |
| Buddy | BuddyServer.dll | TCP+UDP 8600/8604 | friends list, messaging, whispers |
| Authentication | RakionLauncherWeb.dll | HTTP 18080 (127.0.0.1 default) | launcher login (launcherlogin.php / auth.asp), account creation, launcher tickets (900 s lifetime) |
| Panel | RakionAdmin.dll | HTTP 18081 (127.0.0.1 ONLY) | web admin panel: service start/stop, approve MD5, event toggles; wwwroot/ (RiXGames logo + css), item_names.tsv (item id → name for logs) |

World.rar + RakionWorldServer.rar = stale backup copies of the service folder
(can drift from the DLL — never ship them; they are NOT loaded by anything).

### 11.4 Settings/ (2 files)
- GameServers.ini — the world list the Broker announces: [SERVERS] count,
  [World1] id/ip(127.0.0.1)/wan(PUBLIC IP)/name/port/ipcport/ladderport(0=off)/
  version=925. **wan= is THE address players receive** (README).
- Settings.ini — Broker listen ip/port (0.0.0.0:40706) + IPC (127.0.0.1:40706)
  + console debug flag.

### 11.5 database/rixgames-base.sql (0.41 MB, 127 tables)
Creates DB `rakion`: full schema + game catalogs (items, NPCs, stages, quests,
achievements, levels, enchantments); NO accounts/chars/inventories/mail/logs.
Table families: accounts (user, usergameinfo, cash, admininfo, ip_ban, cheat_strike),
characters (characterinfo, characterquest_v925, userstageinfo, useriteminfo,
useritemsocket, useritemgrade, userrefine), catalogs (iteminfo 4870 rows,
classinfo, classlevelinfo 594, npcinfo, stageinfo, questdefinition_v925,
enchant_* (3), achievement* (7), stage_equipment_effect_v925, stage_reward_v925,
pu_config, power_pack, premium_pack), per-class rankings (swordman/archer/mage/
ninja/blacksmith/total rankp + clanrankp), social (buddy_* (5), claninfo,
clanrequest, clanschedule, clanactivity, clan_war_ledger, letter_* (3), referral,
chat_block, chat_mute, chat_moderation_log), economy + logging (log* ~40 tables,
*_settlement_ledger (6), buyinfo, cash_event_spend, cash_return_*, couponinfo,
lotto, nth_purchase, special_discount_*, limitedsalesold), events (attendance,
play_reward, event_kill_count_v925, event_display_v925, creaturecombogift,
gachapon via iteminfo 10170-72), ops (localserverstatus, servicestatus, packet,
fetchapp, fetchfile, pcbangiplist, admin_audit (2), launcher_ticket,
country_reference, usercount).

### 11.6 client-data/ (251 files — what the WORLD reads at startup)
Root: items.dat ⭐ (item catalog, env RAKION_ITEMS925, 4945 items loaded),
creatures.dat ⭐ (NPC stat blocks, env RAKION_CREATURES925, F13 = attack speed
— §6.4), players.dat + players2.dat (per-class stat curves), zombie.dat,
creaturelist.txt (NPC id→name; Diablos = blocks 147-150), packagelist.txt,
abusestring.txt, popupinfo.txt, language.txt, unusablecharname.txt,
nationcode.txt, supportnation.txt, locale.ini, buddyfishingdefense.txt,
stage_070.txt, preloadsmc.txt.
- leveldata/ (217 txt): stage_001-070 (PvE stages), battle_200-230 (PvP maps),
  clanwar_2xx, chaosdungeon_01-69 + easy/normal/hard, pk_171/pk_172 (Ladder
  maps!), tutorial_*, eventstage_*, golemmode_stage, levellist.txt (registry).
- xml/ (17): mirrors of the client XML datasets the World also parses:
  achievement, alphabet/collectalphabet, creaturebook, clanemblem,
  eventkillcount, eventnotice, gachaponitemlist, itemcreatueremakedisassemble,
  objecttooltip, premiumpack, quest, ragegauge, seteffectequipment,
  specialdiscountevent, stagerewardtable, stageeffectequipment (⭐ the stage-gem
  doc — §4), tutorialquest.

### 11.7 "datos de rakion"/ (3,372 files — the ORIGINAL v925 client data tree + the user-pushed classes/)
This is the client-side Data folder of the original Rakion v925 (the tree that
gets packed into the client's Rakion.xfs). Edits here = client-side changes →
fingerprint approval needed (README "Clients with edited files"). The v1.3/v1.4
rule: keep client-data/ AND "datos de rakion"/datasetup/ byte-identical.

| Subfolder | Files | What |
|---|---|---|
| classes/ (S16 push + S17 addition) | 494 | the entity-class redirectors the engine loads by name (creaturelist.txt paths `Classes\NpcNak.ecl`): 491 text manifests `Package: TFNM Bin\Entities.dll` + `Class: CNpcXxx` (~47 B each — NOT compiled DLLs; see §6.11 for the redirect mechanic + the 47 dead classes; S17 added npcangelknight1exp.ecl for creature 8156 — §6.12), save.dat (editor state), locale.ini, b0adb4d9….txt (junk). ALL npc*/enemy* .ecl → entitiesmp.dll classes |
| datasetup/ | 257 | the client's copy of the same data family as client-data/ (items.dat, creatures.dat, players.dat, zombie.dat, leveldata/ 217, xml/ 17, creaturelist.txt, language.txt, eventmessage.txt, unusablecharname.txt, popupinfo.txt, buddyfishingdefense.txt, supportnation.txt, packagelist.txt, locale.ini, preloadsmc.txt) |
| scripts/ | 359 | Serious Sam engine scripting tree: item/*.lua (per-item behavior: 16001.lua = the ten beads §6.3; per-class weapons swordman/blacksmith/archer/ninja/battlebow subfolders; setitemeffect/*.xml 1-6, npceffect/*.xml), dedicated/ (Serious Sam dedicated-server match flow: defaultcoop + defaultfragmatchse + defaultscorematchse, init/begin/end .ini per stage), commands/ (kick, rkick, list, rlist), menu/ + glsettings/ (per-GPU render presets: 3dfx, ati, nv, mga, s3, pvr…) + addons/ (safemode/extreme) + netsettings/ (56k/isdn/dsl/lan) + customoptions/ (gfx, net-prediction), worldeditorkeys/ (editor binds), gamevariable.ini, game_startup.ini, dedicated_startup.ini, defaultskin.ini, propertylist.ini, *.lua (7 stage scripts) |
| texturessv/ | 2,262 (131.7 MB) | level textures (.tex) under levels/<levelname>/ (icefield, skyruins, …) — the map texture bank of the v925 data set |
| models/editor/ (S16 push) | 107 | editor placeholder models (.mdl/.tex) for entity markers (camera, copier, collisionbox, effectmarker, worldeditor helpers) — editor-only, unused by gameplay |
| datos de rakion.zip | 1 | 659-entry zip snapshot of the pristine datasetup tree (backup of the original client data before edits) |

### 11.8 logs/ (11 files — runtime output, rewritten each run)
world.log ⭐ = the World's own log (Spanish): login/logout, "huella v925 no
aprobada" fingerprints, "[shop]" inventory lines, "[udp] datagrama 0x830C
descartado de endpoint no autenticado", the v2.1 line "[login] auto-sync de
inventario en el lobby: cartera=ok, ack 0x2C=ok, caja 0xE7=ok, zona activa=ok,
cierre 0x2D=ok". World/Broker/Buddy/Authentication/Panel .err.log/.out.log =
stdout/stderr of each service (see .err.log last lines when a service refuses
to start — README troubleshooting).

## 12. Repo integrity & the DLL lineage map (verified 2026-12-03)

Integrity checks (all PASS):
- services/World/RakionWorldServer.dll MD5 **f9aa65e6a423503e05a8a5bbe5ea9ea2**
  = the documented v2.1 build (§6.6) → HEAD ships v2.1.
- database/rixgames-base.sql = **127 CREATE TABLE** = documented count.
- Docs freshness: CACHE/LEARNING were last touched in commit 5d132c9 (12:02)
  and NO repo file changed between there and HEAD (cd4d308 is a no-diff merge)
  → docs matched reality exactly at session start.
- Production world.log (shipped) shows the v2.1 success line → v2.1 is LIVE.

The RakionWorldServer.dll lineage (`git show <hash>:services/World/RakionWorldServer.dll | md5sum`):

| Commit | When (2026, -0400) | MD5 | Version |
|---|---|---|---|
| 3613034 | 12-01 17:58 | 11fe9d989c9f14cc13eacfd645255f7a | PRISTINE (no patches; 3,497,472 B) |
| eadb844 | 12-01 18:59 | 92e2e6c3cbb4 | v1.0 grip buff (dead-signature bug §6.1) |
| 41e7a70 | 12-01 20:01 | a20ef1c95568 | v1.1 fusion repair |
| 001edcc | 12-01 21:26 | 049744763a07 | v1.2 bead guard + section-aware INI |
| 5a7f72d | 12-01 22:30 | 9bd1c7ddf955 | v1.3 parry guard + reflect |
| dcc1a65 | 12-01 23:47 | d49ec6f844cc | v1.4 reflect window + Diablo ramp |
| bce8441 | 12-02 00:28 | 0dac520383f8 | v1.5 bead exclusivity gate ← **THE REBUILD BASE** (§6.6) |
| d464c30 | 12-02 11:05 | 53112b5e0f35 | v2.0 charsel sync (the stuck-bug build) |
| 5d132c9 | 12-02 12:02 | f9aa65e6a423 | v2.1 timed re-arming sync ← v3.0's build base |
| (not committed yet) | 12-03 | ee65a0e90d30 | v3.1 two-hook active-zone dress + CP1c client fix (§6.9/§6.10) — CURRENT |
| (superseded) | 12-03 | c3a99f750d21 | v3.0 box-only flashless (§6.8) — flawed, never deployed |

(Interlude: commit 5dace3d "ewe" 12-02 13:28 briefly carried v1.5 bytes again
(0dac52…); the merge cd4d308 13:29 resolved back to v2.1 — HEAD is v2.1.)

Recovery commands (the sandbox work/ trees are GONE — git is the ONLY source):
```
git show 3613034:services/World/RakionWorldServer.dll > pristine.dll
git show bce8441:services/World/RakionWorldServer.dll > v15base.dll   # rebuild base
```
Re-verify each extraction against the MD5 column above before patching. The
pristine is also the rollback for any failed future patch (README: revert with
git).

---

## 13. The admin panel (RakionAdmin.dll) — internals + the S15 inventory fix

### 13.1 What the panel IS (desglosamiento, done once)

`services/Panel/RakionAdmin.dll` — a **Blazor Server (InteractiveServer)** app,
.NET 9, ASP.NET shared framework + MySqlConnector 2.3.7 + RakionServer.Common.
No source anywhere — everything below comes from decompiling (ilspycmd, §7).

- `Program._Main`: cookie auth (`/auth/login`, 30-min sliding, "remember" 12 h),
  culture es-VE default / en-US fallback (`Lang.T(es,en)` picks by UI culture),
  rate-limited login (5/min), Razor components mapped with
  `MapRazorComponents<App>().AddInteractiveServerRenderMode()`.
- **Route discovery = `Router` with `AppAssembly = typeof(Program).Assembly`** —
  any component with `[Route]` IN THIS ASSEMBLY is routable. That is how the S15
  fused-in page gets found (§13.3).
- `AdminDb` (scoped): all SQL. Reads open a connection directly; EVERY write
  goes through `ExecuteAuditedAsync(...)` / `ExecuteAuditedBatchAsync(...)`
  (private; permission Demand + before/after snapshot hash + `admin_audit` row,
  one transaction). MySqlConnector allows extra unused params in a command.
- Account page = `Components.Pages.AccountDetail` (`/account/{Id}`): loads
  `GetAccountAsync` → (usergameinfo LEFT JOIN user/cash), `ListBoxAsync`,
  `GetActiveCharAsync`, `ListEquipAsync`, `ListCharactersAsync`...
- The item "levels": **`useriteminfo.level` IS the +N** — enchant level of
  equipment (0..+20; +15 = the blacksmith cap, +20 = the cash item 10165) AND
  the creature level (Nv 1..99 for itemid 8000..8999). `useritemgrade` is a
  DIFFERENT thing (the D/C/B/A/S grade 1..5 + bless + 6×2 options — only created
  by GradeUp; LEFT JOIN means no row = default). Do not confuse them.

### 13.2 The S15 bug (user report, 2026-12-03)

"el panel admin en el apartado account no muestra el inventario del personaje —
muestra lo equipado pero no el inventario; tampoco hay un editor de niveles de
los objetos (+1 +15 etc)."

Root cause (all in the panel):
1. `ListBoxAsync` read the **LEGACY `itembox` table** — but the World server
   MIGRATES itembox → useriteminfo at every boot AND DELETES the migrated rows
   (§ canonica, WorldDatabase). So the panel's "Almacén" was always empty and
   added items only reached the player after a world restart (via migration).
2. `AddItemBoxAsync`/`DeleteBoxItemAsync` wrote itembox (same dead table).
3. The box UI filtered `QSlot==0` (legacy itembox semantics) — even with the
   right table, the grid would show nothing.
4. No level editor existed at all.

### 13.3 The S15 fix (what shipped — MD5 b38c0e71… → 6baaa66063c36c0aab27f3d566d911e9)

New pipeline (NOT the dnlib type-fusion of §5 — Blazor needs properties/
attributes/state machines, so instead): **helper compiled as a normal classlib →
ILRepack-merged into RakionAdmin.dll → dnlib surgery on the merged DLL.**

A. **Helper (fused via ILRepack, namespace RakionServer.Admin):**
   - `AdminBoxItems` (static): `AddItemAsync` (free cell 0..119, creature
     level 1 / other 0, INSERT + `item_sn=8000000+id` two-step in-txn like the
     world server, PLUS a canonical serial repair
     `UPDATE ... SET item_sn=8000000+id WHERE item_sn<>8000000+id` first —
     zero rows on a healthy DB, heals drift so the insert can't collide);
     `DeleteItemAsync` (only `characterid=0` rows — equipped items protected);
     `SetItemLevelAsync` (clamp +0..+20 equip / Nv 1..99 creature, resets
     enchant exp for non-creatures, keeps creature XP); `ListInventoryAsync` /
     `ListEquipRowsAsync` (id/itemid/slot/level/type from useriteminfo +
     iteminfo join); `IsCreature`/`ClampLevel`/`LevelLabel` ("+N" vs "Nv N").
     All writes go through `ExecuteAuditedBatchAsync` **via reflection** (it is
     private) → permissions + audit trail preserved.
   - `Components.Pages.AccountItemsEditor` — a NEW page at
     **`/account/{Id}/items`** written as pure C# (hand-written
     `BuildRenderTree`): equipped table + inventory table with the level column,
     a per-row "Guardar" level editor, per-row remove (×), add-by-ID. Same CSS
     classes as the rest of the panel.

B. **dnlib surgery (scripts/s15_panel/patchpanel.cs):**
   - P1 `ListBoxAsync` SQL → `SELECT ui.id, ui.itemid, ui.slot,
     IFNULL(ii.type,-1) FROM useriteminfo ui LEFT JOIN iteminfo ii ... WHERE
     ui.userid=@id AND ui.characterid=0 ORDER BY ui.slot, ui.id` (same 4
     columns/param shape → zero structural change).
   - P2 the 5 AccountDetail `<>c` lambdas: `QSlot==0` ×3 → `Type!=13` (box grid
     = everything except potions), `QSlot>0` ×2 → `Type==13` (the "Espacio para
     pociones" row = potions, ordered by the real cell). The `orderby QSlot`
     key selector is untouched.
   - P3 `AddItemBoxAsync`/`DeleteBoxItemAsync` stubs → 1-line bodies calling
     `AdminBoxItems.AddItemAsync(this, …)` / `DeleteItemAsync(this, …)` (the
     old async state machines stay as dead code — never invoked).
   - P4 a link `<a href="/account/{Id}/items">Editor de niveles →</a>` injected
     right after the "Inventario del juego" h2 in AccountDetail's render tree
     (seq numbers 4401..4405; CloseElement takes NO sequence argument!).

C. **Verification (this build was LIVE-TESTED, not just decompiled):**
   portable MariaDB 10.5.27 (archive.mariadb.org bintar + libaio/libtinfo5 .debs
   unpacked into its lib/ — see §7 commands), rixgames-base.sql imported, test
   account TestUser/character AmyRose with 8 inventory rows + 3 equipped rows:
   panel booted on the patched DLL, login OK, /account page showed the REAL
   inventory (8 items with names from item_names.tsv), /account/{id}/items
   rendered the levels (+9/+7/Nv 99 equipped; +12/+3/+15/Nv 45/Nv 1 storage),
   and the API test (reflection on the merged DLL) passed **14/14**: level clamp
   25→20 & 150→99, exp reset, add (cell 0, serial 8000000+id, sn_type 3,
   permanent), delete, audit rows in admin_audit, equipped row NOT deletable.
   Structural diff vs original: 344→369 types (25 added = helper + component +
   state machines), 0 missing, all untouched types kept their method counts,
   0 refs to the donor assembly. Pages /, /accounts, /clans, /servidor, /login
   all 200 after the patch.

### 13.4 How to rebuild this (S15 proven workflow)

```
# 1. helper: work/s15/helper (BoxFix31.csproj — classlib net9.0, refs the REAL
#    RakionAdmin.dll + MySqlConnector.dll + <FrameworkReference
#    Microsoft.AspNetCore.App>); dotnet build -c Release
# 2. merge: ILRepack — the nuget global tool install FAILS (broken
#    DotnetToolSettings.xml in the package!) — instead download the nupkg
#    (nuget.org/api/v2/package/ILRepack/2.0.41), unzip, run its tools/ILRepack.exe
#    directly:  dotnet ILRepack.exe /out:merged.dll RakionAdmin.dll BoxFix31.dll
#    (refs to RakionAdmin from the donor get internalized automatically = no
#    satellite problem, §5's satellite ban does NOT apply to a MERGE)
# 3. surgery: work/s15/patcher/patchpanel.cs (dnlib 4.4.0 from nuget,
#    /tmp/dnlibx/lib/net6.0/dnlib.dll) — anchors verified, aborts on mismatch
# 4. verify: decompile (ilspycmd), structural diff (types/methods/donor refs),
#    LIVE boot with MariaDB + curl login + prerendered HTML checks + reflection
#    API test (work/s15/ftest)
```

Blazor render-tree rules learned the hard way (§ LEARNING S15): sequence
numbers are parameters ONLY on OpenElement/AddAttribute/AddContent —
**CloseElement()/CloseComponent() take NONE**; a stray `ldc.i4` before
CloseElement leaves garbage on the eval stack → dnlib refuses to write the
method ("Error calculating max stack") and if forced the JIT would fail. Audit
hand-written trees with an open/close stack simulator BEFORE building.

### 6.17 S22 — the AngelKnightExp class-ID crash: the CTClass record decoded + the BOSS v3 fix (2026-12-03)

**User report**: summoning the 8156 closed the client with `WARNING: two
entity classes share the same class ID! ID is: 1120 — NpcAngelKnight1.ecl vs
NpcAngelKnight1Exp.ecl`.

**1) THE CTClass RECORD — what an `*_DLLClass` export actually is** (this
completes §6.11's map): every `CNpcXxx_DLLClass` export points NOT at code
but at a ~0x50-byte REGISTRATION RECORD in .data (Exp's lives in .exp2 at
RVA 0x9a94c0):
```
+0x00/+0x08  list/module anchors (0x3565bb5c, 0x3565bb60, 0x3565bb80)
+0x10        SELF pointer (the record's own VA)
+0x20        -> class-name string ("NpcAngelKnight1" / "NpcAngelKnight1Exp")
+0x24        0x354c0ea0 (engine global, same in all)
+0x28        THE CLASS ID dword  ← the engine registers classes by THIS
+0x2c        0x35633b20 (engine thunk)
+0x30        CODE: the "New" thunk (operator-new 0x39b0 B entity + ctor +
             installs the class vtable into [esi])
+0x34..      7 more code/data pointers (0x35156200.. = per-class methods)
```
Retail class IDs: CNpcBase=1101, KnightBase=1119 (0x45f), **Knight1=1120
(0x460)**, Knight2=1363 (0x553), the Diablo family 1377-1385, max retail
id below 0x8000 = 0x6c63. The vtable at the "New" thunk's tail ([esi]=...):
156 entries for the Knight family; **vtable[130] = SetDefaultProperties**
(the method that hard-codes the stats slot — `mov [esi+0x38ac], <slot>`:
0x67=103 Knight1, the Exp copy = 0x9c=156).

**2) The three defects in the S21-era "BOSS v2" DLL** (entitiesmp.dll
60898ad4…):
- the Exp record's +0x28 kept the byte-cloned **class ID 1120** → duplicate
  → the warning + client close;
- **24 rel32 CALL/JMP targets** in the copied SetDefaultProperties (22) and
  New thunk (2) were encoded without the image base (`call 0x15e980`
  instead of `0x3515e980`) — a load-time-valid DLL that would crash on the
  first summon;
- the `datos de rakion/classes/npcangelknight1exp.ecl` copy pointed at
  `CNpcAngelKnight1` (wrong class; only the repo-root copy was right).

**3) The fix (S22)**: `scripts/fix_angel_exp_classid.py` — new unique class
ID **0x7D0B (32011)** at record +0x28 (verified absent among all 7052
original records), the 24 calls re-based (+0x35000000), both .ecl copies →
`CNpcAngelKnight1Exp`. entitiesmp.dll v3 = **cd967ec6e02e5c962d765a75d2705101**
(pristine 775ac542… stays the rollback).

**4) Verification = `scripts/verificar_angel_exp_v6.py` (ALL PASS)**: PE
sections; export table 7053 unique names / ordinals 1:1 / addrs resolvable;
Exp export resolves to the record; the class id collides with none of 7048
scanned originals; record name = NpcAngelKnight1Exp; capstone scan = zero
base-less call targets, all targets inside .text; vtable[130] → the Exp
method with the 0x9c immediate; **unicorn EMULATION** of the patched
SetDefaultProperties (fake entity + fake NpcData at slot 156 with
distinctive floats, stubbed engine calls) → runs to `ret` with zero faults,
writes [0x38ac]=156, [0x618]=1, every float field correct. THE verification
recipe for every future native-code patch: disasm scan + emulation.

**Shipped (S22)**: RiXGames-AngelKnightExp-BOSS-v3.zip = entitiesmp.dll +
both npcangelknight1exp.ecl + MANIFIESTO-MD5.txt + LEEME-AngelKnightExp-
BOSS-v3.txt + scripts/fix_angel_exp_classid.py + scripts/verificar_angel_exp_v6.py
+ the memory pack. DataSetup/creatures.dat (Boss-tuned block 156) unchanged
from v2 (NOT in the zip). PENDING live: replace the client DLL (verify the
v2 hash first), copy the fixed .ecl, summon.

### 6.18 S23 — the SILENT crash after the ID fix: class IDs must stay INSIDE the retail range (2026-12-03)

**User report**: with the v3 DLL installed the class-ID warning was GONE, but
summoning the 8156 now closes the client with NO message, "solo una
excepción". The server log shows the true signature of a client death:
`06:04:49.603 spawn -> motor de la partida` then `06:04:55.912 socket: …
ConnectionReset` — 6 seconds in, mid-summon, and the server logs NO error of
its own (the server is a pure UDP relay: `UdpGameplay.ProcessDatagram` →
`RelayToField` → `RelayToUdpPeers`; the AmyRoseEnhancer only rewrites 0x830c
entity events 0x191000b/0x19a0019/0x19a001a — never the 33543 NPC-creation
datagram; the CLIENT creates the entity locally).

**1) What the forensics ruled out (ALL verified byte-by-byte)**:
- The New thunk (RVA 0x9a9420) is instruction-identical to the original
  0x351564e0; the 42 raw byte diffs = exactly the 2 re-based rel32 calls
  (operator new 0x353fe9c0, ctor 0x351777a0 — both resolve), the vtable
  immediate (0x354e4784 → 0x359a9000, intended), and post-ret padding.
- The record's −0x10 zone (the tail of the PREVIOUS .data struct):
  `01 ff ff ff ff / 0x35156430 / 0x354c0ea0` — IDENTICAL to the original's.
  (S22's "zeros there" worry was a misread: that zone is DATA, and the copy
  carried it correctly.)
- vtable diff vs the original = exactly 1 entry ([130] → our
  SetDefaultProperties — intended). .exp2 flags = EXEC|READ|WRITE.
- Record +0x34/+0x38/+0x3c (0x35156200/…10/…20) are plain `ret` stubs in
  every retail class — harmless.
- Both .ecl copies = `Class: CNpcAngelKnight1Exp` (the "Exp1" scare was a
  shell artifact: `head` + `wc -l` concatenation on a no-trailing-newline
  file — check with `repr()`, always).
- The full per-slot client data chain in BOTH trees: creaturebook.xml
  (8156), npceffect/156.xml, charged/uncharged_156.tex, items.dat 8156 =
  byte-clone of 8103 (name-normalized diff = id bytes only), creatures.dat
  block 156 == block 103, creaturelist slot 156 → the .ecl.
- **Full unicorn emulation of the summon path**: whole image mapped, ALL
  1214 IAT slots stubbed (import dir parsed: 1036 Engine.dll + 123 MSVCR100 +
  …; hand-picking slots FAILS at the 3rd nested call — 0x354be934), the
  fs:[0] SEH prologues neutralized IN THE EMULATED COPY ONLY
  (`64 a1/a3 00000000` / `64 8b/89 0d 00000000` — 29,924 sites in .text + 3
  in .exp2; 32-bit unicorn cannot set an FS base: the GDTR tuple writes but
  the FS selector load faults). Result: OUR .exp2 bytes ran 100 % fault-free;
  the emulation can only be driven until the deep ctor (0x351777a0 chain,
  64 k+ instructions) needs real Engine.dll return values.

**2) The diagnosis**: the ONE property separating our class from all 419
retail classes — the v3 class ID **32011 (0x7D0B) is ABOVE the retail
maximum 21174** (full census of all 419 *_DLLClass records: ids 0..21174;
NPC family cluster 1001–1363: KnightBase=1119, Knight1=1120, Knight2=1363;
retail itself tolerates 3 duplicate ids 345/1205/3531 among non-.ecl
classes, so the S22 warning specifically came from both .ecl-LOADED classes
sharing 1120). Engine.dll sizes its class registry after the retail ids it
enumerates at load → an out-of-range id overflows/corrupts silently at
REGISTRATION time → the crash surfaces at FIRST USE (the summon), no
message. This fits the symptom exactly: no warning, no error, exception at
summon.

**3) The fix**: `scripts/fix_angel_exp_id_1216.py` — class ID
**32011 → 1216 (0x4C0)**: free (verified against all 419 records), INSIDE
the retail range, right in the NPC cluster. One dword at .exp2 record +0x28
(file offset 0x6dd0e8). entitiesmp.dll v4 MD5
**9d29238984a36d5d62888aae39f4046c** (pristine 775ac542… stays the
rollback). The v6 verifier battery re-run on the patched file: ALL PASS.

**4) The rule banked**: when inventing an ID for an existing engine, stay
INSIDE the observed range of the family you're joining — uniqueness is
necessary but NOT sufficient. Also: `huella v925 informada (A99CA32C…) !=
configurada (1D112AE2…)` in the world log is the standing client-fingerprint
mismatch (approve with `./servidor.ps1 approve-fingerprint`), NOT related to
this crash.

**Shipped (S23)**: RiXGames-AngelKnightExp-BOSS-v4.zip = entitiesmp.dll +
MANIFIESTO-MD5.txt + LEEME-AngelKnightExp-BOSS-v4.txt +
scripts/fix_angel_exp_id_1216.py + the memory pack (the .ecl copies did not
change since v3 — if the user already installed v3's .ecl files, only the
DLL needs replacing). DataSetup/creatures.dat unchanged from v2. PENDING
live: replace the client DLL, summon the 8156, expect the Boss stats
(vida ~525 Nv1).

## 14. The control dictionaries (S24 — RULE #10, regenerables)

**The rule (user's, 2026-12-03)**: every decompiled/identified fact (hex, IDs,
names, offsets, wire formats) lives in MACHINE-EXTRACTED TXT dictionaries —
nothing hand-typed. `scripts/generar_diccionarios.py` rebuilds them straight
from the artifacts; rerun after ANY DLL/data change (edit → regenerar → zip).
They ship in every zip. Four files at the repo root:

| Archivo | Contenido | Fuente |
|---|---|---|
| `DICCIONARIO-CLASES-DLL.txt` | 419 clases `*_DLLClass`: ID (+0x28), export, clase, registro RVA, New-thunk RVA, vtable VA, IDs duplicados, rango | entitiesmp.dll export table + registros |
| `DICCIONARIO-ECL.txt` | 491 manifests: Package, Class, slots creaturelist, ID de clase resuelto; clases solo-código del engine; slots con .ecl faltante | `datos de rakion/classes/*.ecl` + creaturelist |
| `DICCIONARIO-ENTIDADES.txt` | 124 ítems criatura 8xxx: la cadena completa item → slot → .ecl → clase → ID | items.dat + creaturelist + DLL |
| `DICCIONARIO-HEX.txt` | almanaque de offsets: secciones del DLL, layout del registro CTClass, campos de la entidad (0x38ac etc.), funciones clave, .exp2, protocolo | sesiones S16–S23 |

**Resolución de nombres de clase (3 grafías, aprendido S24)**: el .ecl dice
`CNpcNak1`, el string +0x20 del registro dice `NpcNak`, y el canónico es el
nombre del EXPORT menos `_DLLClass`. Indexar las tres.

**Hallazgos de datos (S24)**: el 8116 WhiteDestroyer (slot 116) NO tiene línea
en creaturelist (ítem existe, criatura nunca invocable tal cual); 6 slots
(42-45 = BlackDragon 1-4, 79 turtlehumandummy2, 83 firebirdhumandummy2)
apuntan a .ecl que NO existen en el árbol del cliente.

**Linux-traps del matching (S24, ver LEARNING S24)**: `os.path.basename` no
corta backslashes en Linux (split manual), las comparaciones de existencia de
archivos van en minúsculas (el FS del sandbox es case-sensitive, el del
usuario no).

## 14b. The Engine.dll map + the ASLR reloc trap (S27 — the crash closed)

**Engine.dll (user-uploaded, commit "que", MD5 ae5791bceb213c43cbde13d3d3dd5261,
3,323,392 B, ts 0x57733B19 = the dump's faulting module)**:
ImageBase 0x36000000, SizeOfImage 0x40f000, sections .text(VA 0x1000,
0x277fb6)/.rdata(0x279000)/.data(0x2fd000)/.tls/.data1/.reloc(0x3f0000),
export dir RVA 0x2c4a40. `CEntityClass::New` = **RVA 0x145570** (crash site
+0x17 = 0x145587: `mov eax,[edx+0x28]` — engine reads vtable slot +0x28
right after our thunk returns the entity); `CWorld::CreateNpc_t` = caller
(engine RVA 0xda0f0 zone). Stack of the crash: EntitiesMP+0x1678db →
0x27ecbf → 0x27efdb → 0x2976db → 0x299f3f → engine!CPlayerSource::ApplyAction
→ CSessionState::SessionStateLoop → CNetworkLibrary::MainLoop → gamemp → rix.

**THE mechanism (why every version v2..v5 crashed at the summon)**: our New
thunk's `mov [esi], <vtable-imm>` (and the SEH `push <handler-imm>`) are raw
immediates with NO .reloc entry; the Windows loader only rebases listed
dwords; with DYNAMICBASE the DLL lands ~0x606b0000, the imm still says
0x359a9000 → entity born with dead vtable → c0000005 at the engine's first
virtual call. Retail's equivalent immediate (RVA 0x156532) HAS its reloc —
clone the plumbing, not just the pattern.

**The v6 fix**: 2 HIGHLOW entries in the page-0x9a9000 block (offsets 0x426,
0x48e), block 364→368 B, dir size 0x93860→0x93864; total diff = 6 bytes;
MD5 61eaae2829c425b2ddbd9bcf3255bfa1. The .reloc anatomy that allowed it:
page-0x9a9000 block is the LAST in the dir and ends exactly at the dir end,
with 9,632 B of section slack after it — grow in place, nothing moves.

**Verification recipe (RULE #12)**: `scripts/verifica_v6_aslr.py` — parse
.reloc, map all sections at a REBASED base (the dump's 0x606b0000), apply
every HIGHLOW with real delta, then unicorn-emulate the thunk tail with a
fake entity: v5 → dead vtable (crash reproduced), v6 → base+0x9a9000 (fixed).
unicorn 2.x notes: constants are UC_X86_REG_*; neutralize fs:[0] prologues in
the emulated copy; map a RET stub over the IAT cells the tail calls.

## 14c. The component system (S28 — CEntityComponent decoded, completes §15)

**The FILE record's component plumbing** (the piece S25 was missing):
- XCU thunks build `CEntityComponent` nodes IN BSS, 0x18 bytes each:
  `{+0x00 type, +0x04 id, +0x08 file-ptr, +0x0c str-ctor-rc, +0x10 0, +0x14 next}`;
  engine ctor `??0CEntityComponent@@QAE@W4EntityComponentType@@KKPAD@Z` (0x7d30),
  called as `push <file>; push 0; push <id>; push <type>; mov ecx,<BSS>; call [IAT]`.
- FILE record: **+0x18 = the node array, +0x1c = node count**, +0x2c = base-class
  record (inheritance chain the lookup follows on miss).
- The HEAP CEntityClass (ctor 0x145ef0 {+0 vtable, +0x14 str, +0x18 NULL,
  +0x1c 0, +0x20 NULL}) gets +0x20 = the FILE record itself: `Read_t`
  (0x146190) GetProcAddress's "<Name>_DLLClass" and calls the desc's vtable
  slot +0x34; ObtainComponents_t (0x1455a0) then walks it.
- `ComponentForTypeAndID(type, id)` (0x145950): match `nodo[i].id` then
  re-verify `nodo[i].type`, ObtainWithCheck, return &nodo[i]; miss →
  +0x2c chain; miss → NULL → the caller crashes (0x1421ea pattern).

**Retail reference thunks**: Knight1 XCU 0x4986e0 registers {5, 0x4600a,
AngelKnight.SMC} @0x3565bb80; AngelKnightBase XCU 0x4987f0 registers
{3, 0x45f01, FreeFall.ecl} + {5, 0x45f0a, SMC} @0x3565bc30/48. The
Initialize (0x156430, shared by Exp via the trailer {1,-1,0x35156430})
asks 0x4600a — so the Exp's node array (donor zone 0x3565d414, now
count=2 with ids 0x4c001/0x4600a) answers it. Lookup is PER-CLASS RECORD:
ids repeating across classes is fine.

**The crash-line so far**: 0x145587 (vtable, S27 closed) → 0x1421ea
(model id, S28 closed) → next? The pattern: every link of the shared
retail code that touches class data we didn't clone faithfully. The
MonitorRix WER offset + this engine map decode each new one in minutes.

### 14d. v8 mechanics map (S29 — lifesteal/fear/stats/anti-swarm)

**The stat series (creatures.dat, serie-major 21x396)**: F1=EXP curve
(server reads slot*8316+396), **F2=(STR,STR+2) u16 pair per level** —
THE "fuerza 55", F5-F12=half-stat pairs (0x41xx mantissas), F13=watcher
speed (2.0/3.0/5.5), F14=damage-per-level multiplier (1.5->5.0);
DamageInfo = stat * 0.65 (double @0x354e5f38, FillDamageInfoParam
0x168980). The loader (0x3a9410) transposes file serie-major ->
NPCData nivel-major (slot*0x3710 + nivel*0x84 + serie*4).

**The v8 hook map** (all in .exp2 @0x9a9512, 2798-B free hole):
- FireOrHit hook: e9 @0x172ee0; passthrough = saved 5 bytes (55 8b ec
  6a ff) + jmp +5; Exp path = trampoline(0x9a9612) -> GetHP(0x16ae70,
  HP property [this+0x270]) -> heal 0.3*[0x56c] -> SetHP(0x16aeb0) ->
  LCG(seed @0x9a96f2) -> 35%: EFearEffect ctor 0x262830 + SendEvent IAT
  0x4be2a0 + dtor IAT 0x4be05c (pattern of UseFearType1 0x26df10).
- AI stub @0x9a9620 (jmp from init-stats tail 0x9a9412, ends pop esi;
  ret): [0x580] melee x0.6, [0x584] detect x1.4.
- Encoding rule (LESSON #16): rel32 -> RVA targets; absolute derefs ->
  BASE+RVA imm32 + HIGHLOW reloc (7 entries: 0x9a9544/558/568/5a2/5ab,
  0x9a9628/63a).

## 15. The class metadata system (S25 — decoded from the XCU thunks)

**Every CTClass record (+0x00/+0x08/+0x18) points at its OWN metadata
objects** (BSS, constructed at DLL load by CRT XCU ctor-thunks):
- +0x00 -> its CTFileName object (constructed with the 4-char tag 'EFNM')
- +0x08 -> its CEntityProperty object(s) — engine ctor
  `CEntityProperty(type, enumType, K, J, str, K, K)` registers ENTITY
  FIELD OFFSETS for network sync (e.g. id 0x45f01 @ entity+0x39a8,
  0x45f02 @ +0x39ac = the two CTStrings the New thunk constructs).
- +0x18 -> its first CEntityComponent — ctor
  `CEntityComponent(id, type, 0, 'EFNM <file>')`:
  - component kind 3 = NESTED ENTITY CLASS (.ecl file reference, e.g.
    Classes\FreeFallModel.ecl — the fall-model behavior),
  - kind 5 = the MODEL file (ModelsSV\NPC\AngelKnight\AngelKnight.SMC).
- **Component type id = (class_id << 8) | kind** (0x4600a = class 0x460
  kind 0x0a; 0x46001 = kind 1). Our Exp (class 1216 = 0x4c0) uses
  0x4c001/0x4c00a.

**The invariant (now part of every record patch's verification)**: all
419 records' (a0,a8,a18) triples must be pairwise DISTINCT (419/419
after v5; 418/419 with the v4 clone = the crash).

**Dead classes = donor organs**: 7 classes have no .ecl anywhere
(CNpcBullBase 1187, CNpcWolfBase + 5 others) — never registered, their
XCU-constructed metadata is unclaimed and can be repurposed by changing
the thunk ctor args (strings + ids) and pointing the new class's record
at the donor zone; de-fang the donor's own record afterward.

**BSS trap**: .data is 0x2ed5c4 VIRTUAL but only 0x23400 raw —
rva > 0x648400 in .data has NO file bytes (zero-built at load). The
metadata zones (0x3565xxxx) are runtime-only; never "read" them from the
file (that reads .reloc through a wrong mapping). Reread the PE section
table from the header; don't trust session-old constant maps.

## 14e. S30 — creatures.dat REAL layout decoded + the v8 regression + the v9 stat fix (2026-12-03)

**THE REAL creatures.dat BLOCK LAYOUT (decoded from the loader disasm
0x3a9482..0x3a9974 — NOT the old "21 series × u32" model, which was WRONG)**:
each slot block (8316 B) = 25 series read SEQUENTIALLY, serie-major, MIXED
widths: 17 series × 4 B + 8 series × 2 B (sum 84 B/level × 99 = 8316 — exact).
The old "F-series" offsets were misaligned; only F2 (STR) and the old F14
matched by luck. THE CORRECT TABLE (series index -> width, NPCData row
offset, consumer):

```
s0  4B row+0x00 ?          s1  4B row+0x04 = EXP curve (server: slot*8316+396)
s2  2B row+0x0c = STR       s3  2B row+0x14 = ? (0)
s4  2B row+0x1c = HP (u16!) retail angel nv1=250, +10/nv to 740 nv50; then
    nv51+ switch to 750..1230 (level cap zone — the "16544" mystery of the
    old model was this u16, NOT a half-float)
s5  4B row+0x24 -> [0x580] melee RANGE (retail 5->20)
s6  4B row+0x28 -> [0x56c] base stat (3.5->8.4; damage = stat*0.65)
s7  4B row+0x2c -> [0x574] (120->169)
s8  4B row+0x30 -> [0x588] (retail const 2.0)
s9  4B row+0x34 -> [0x584] DETECT range (60, 100 since nv40)
s10 4B row+0x38 -> [0x570] (4->8.9)
s11 4B row+0x3c -> [0x578] (140->189)
s12 4B row+0x40 -> [0x58c] (3.0 declining to ~0.5 — per-level curve)
s13 4B row+0x44 -> watcher cone (180, 200 since nv40 — GRAD2 clamp 10°)
s14 2B row+0x48 = 1        s15 4B row+0x4c -> [0x7e0] (3.0)
s16 4B row+0x50 = damage multiplier per level (1.5->4.93->10 cap)
s17 2B row+0x54 (80->315)  s18 2B row+0x5c (1600->6304)
s19 2B row+0x64 (5->2)     s20 4B row+0x6c (100)
s21 4B row+0x70 (=1!)      s22 2B row+0x78 = FLYING flag
s23 4B row+0x7c = ground-attack  s24 4B row+0x80 = sky-attack
```
Readers: ac520=4B-u32, ac500/ac4a0=2B-u16, ae50/72c0=u32/u16-with-conversion,
ac560/ac5e0=4B. Secondary region (11 sub-records × 363 B/slot) read at
0x3394+ slot*0x3710 — same 0x3710 stride as GetNpcData (slot*0x3710 +
level*0x84 + rowoffset).

**THE v8 REGRESSION (why "el resto de stats bajaron")**: the v8 zip's
creatures.dat was built from the `client-data` copy whose block 156 = PLAIN
RETAIL, NOT from the root `DataSetup/creatures.dat` which carried the
BOSS-TUNED block 156 (HP x2.1, stats x1.8, timers /1.8 — the "BOSS v2"
tune that shipped in v2 and WORKED in game). Installing the v8 zip OVERWROTE
the user's boss-tuned DataSetup files => every stat except the (never-applied)
F2 fell back to retail. The v8 F2 x1.5 edit itself was also silently lost the
same way. LESSON: when a file exists in MULTIPLE trees, build patches from
the tree that carries the INTENDED LIVE STATE (here: root DataSetup), and
diff ALL copies before shipping.

**THE v9 FIX (S30)**: block 156 rebuilt from the boss-tuned baseline +
+100% (x2.0) on ALL combat series: s2 STR 55→110, s4 HP 525→1050 nv1
(=4.2× retail; nv50 3108; nv99 5166), s5 melee range 9→18, s6 base stat
6.3→12.6, s7 216→432, s9 detect 108→216, s10 7.2→14.4, s11 252→504,
s16 dmg-mult 1.5→3.0, s17 144→288, s18 2880→5760; s8 1.111→0.556 and
s12 1.667→0.833 (÷2, same direction as the proven boss tune — faster).
Untouched: s0/s1/s3/s13/s14/s15/s19/s20/s21/s22/s23/s24 (EXP curve, cone,
flying=0, sky-attack flag kept). Applied to the THREE repo copies (root
DataSetup + client-data + datos de rakion/datasetup) — all now identical,
MD5 89d579a97c2867686ccdfbbdba64ac58; block 103 byte-identical to retail;
no other block touched; secondary region intact. Verified by
scripts/verifica_v9.py (loader replica + exact expectations): TODO OK.
U16 caps safe: max after x2 = 39628 < 65535.

**Ratios lineage (block 156)**: retail → BOSS v2 (HP x2.1, stats x1.8,
timers ÷1.8) → v9 (boss x2 on stats / ÷2 on timers) = HP 4.2×, stats 3.6×,
timers ÷3.6 vs retail. Rollback chain: v9 → boss-tuned (git history of
DataSetup/creatures.dat) → retail (client-data .orig / git initial).
