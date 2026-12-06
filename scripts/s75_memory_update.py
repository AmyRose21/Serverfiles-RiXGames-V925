#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_memory_update.py — S75: GHOSTFIX memory updates (golden rules 4/5/8/9/10/11).
"""
import os

R = "/home/z/repos/Serverfiles-RiXGames-V925"

def rd(p):
    with open(p, encoding="utf-8") as f: return f.read()

def wr(p, s):
    with open(p, "w", encoding="utf-8") as f: f.write(s)

def ap(p, s, marker):
    cur = rd(p)
    if marker in cur:
        print(f"[skip] {os.path.basename(p)}")
        return
    wr(p, cur.rstrip("\n") + "\n\n" + s.lstrip("\n"))
    print(f"[ok] append {os.path.basename(p)}")

# ---- WORKLOG S75 ----
ap(f"{R}/memory/WORKLOG.md", r"""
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
""", "## S75 — 2026-12-05 — GHOSTFIX")

# ---- CACHE.md ----
C = f"{R}/memory/CACHE.md"
cur = rd(C)
if "| v45 |" not in cur:
    cur = cur.replace(
        "| v44 | TIMERSYNC LOBO+PALADIN |",
        "| v44 | TIMERSYNC LOBO+PALADIN | state timer = GetAnimLength/MULT via CAVE_TIMER caves; attack cadence truly x1.25/x1.35 | delivered 2026-12-05 (S74); user reported GHOST ATTACK (S75) |\n"
        "| v45 | GHOSTFIX LOBO+PALADIN | CAVE_C_NDEDUP @0x359BBC00 (variant C minus IsAnimationPlaying dedup; freeze/stun locks kept) + CAVE_D internal retarget + CAVE_D_ANGEL @0x359BBE00 (gate 0x9C, speed [0x814]×angel MULT, retail tail-jmp); boss D-sites 0x351A96C7/0x351A9940 | delivered 2026-12-05 (S75), pending in-game test |")
    wr(C, cur)
    print("[ok] CACHE.md lineage v45")
ap(C, r"""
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
""", "### 6h. THE GHOST ATTACK")

# ---- LEARNING.md ----
ap(f"{R}/memory/LEARNING.md", r"""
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
""", "## S75 — Ghost attack")

# ---- DICCIONARIO-ANIMACION ----
ap(f"{R}/memory/DICCIONARIO-ANIMACION.txt", r"""

V45 APLICADO (entitiesmp.dll v44 -> v45, MD5 f8a548a862e61599242dd724db34818e):
GHOSTFIX — el pedido de anim de ATAQUE ya nunca se descarta por dedup.
  CAUSA DEL FANTASMA: la variante C (0x3516ab20, ruta by-NAME via wrapper D
  0x35172190, 64 sites en todas las familias) hace IsAnimationPlaying(animID,-1)
  != 0 => BAIL silencioso. Los bloques de golpe (lobo 0x3517fd80/0x3517fec0,
  boss 0x351a96c7/0x351a9940) piden 'Attack_01/02' por nombre + PlaySoundA +
  timers => si la anim previa sigue "playing", suena y NO se ve (y el golpe
  llega tarde/raro via [0x39ac]+[0x39d0]).
  - CAVE_C_NDEDUP @ VA 0x359BBC00 (file 0x6EF800, 160B) = clon de C SIN el
    chequeo IsAnimationPlaying (locks freeze/stun hopGet CONSERVADOS; SEH
    omitido; thunks 0x353FD5CC/0x353FD9B6/0x354BD8B5; 0.05f inmediato).
  - CAVE_D del lobo: call interno (VA 0x359BB4CC) retarget -> C_NDEDUP.
  - CAVE_D_ANGEL @ VA 0x359BBE00 (file 0x6EFA00): gate [esi+0x38ac]==0x9C;
    boss => speed=[0x814]x1.35 (dword compartido 0x6EF268 via truco EIP) +
    C_NDEDUP; no-boss => pop esi; pop ebp; jmp 0x35172190 (retail exacto).
  - Sites del boss retarget: 0x351A96C7 ('Attack_01') + 0x351A9940 ('Attack_02').
  - .exp2 0x12C00 -> 0x13000; EOF 0x6EFC00.
  - INTACTOS: King_Attack del boss (0x351a9807/0x351a9a05), Idle/Run de todos,
    los 20 sites D de knights/resto del zoo, [0x39d0]/[0x39cc] (deadlines de
    golpe — follow-up posible), creatures.dat.
  - Verificado: estatica 38/38 + unicorn 14/14 (prueba A/B: C retail con anim
    'playing' NO llega al vt [el bug]; C_NDEDUP SI [el fix]; locks intactos;
    velocidades 1.25/1.35; retune live; regresion v44 2.0->1.4815/1.6).
  - Pendiente: test in-game (sin fantasmas, back-to-back visibles, retail
    intacto, stun/freeze sigue bloqueando) -> verified entry #8.
""", "V45 APLICADO")

# ---- HEXDICT ----
ap(f"{R}/memory/HEXDICT.txt", r"""
; ===== V45 GHOSTFIX (S75) — hex map =====
; CAUSE: variant C (0x3516AB20, by-NAME path, ONLY caller = D wrapper 0x35172190, 64 sites)
;   bails on IsAnimationPlaying(animID,-1) [IAT 0x354BE5C4, thunk 0x353FD9BC] => ghost attacks
; CAVE_C_NDEDUP @ file 0x6EF800 (VA 0x359BBC00, 160B): variant C clone, NO IsAnimationPlaying
;   call, locks hopGet(npc+0x3920/0x3948) KEPT; thunks: CTString-copy 0x353FD5CC,
;   NewClearState 0x353FD9B6, CTString-dtor 0x354BD8B5; 0.05f = push 0x3D4CCCCD; ret 0x14
; CAVE_D_ANGEL @ file 0x6EFA00 (VA 0x359BBE00, ~108B): 81 BE AC 38 00 00 9C 00 00 00 (gate);
;   EIP trick reads MULT @0x359BB668 (file 0x6EF268, 1.35f); retail path: 5E 5D (pop esi;pop ebp)
;   E9 -> 0x35172190; ret 0xc
; CAVE_D internal C-call @ VA 0x359BB4CC (file 0x6EF0CC): e8 -> CAVE_C_NDEDUP
; Boss sites (E8 5B, same size): 0x351A96C7 'Attack_01' + 0x351A9940 'Attack_02' -> CAVE_D_ANGEL
; Boss Exp-region D sites census: 0x351a9605 Idle00, 0x351a96c7 Attack_01, 0x351a9807 King_Attack_01,
;   0x351a9940 Attack_02, 0x351a9a05 King_Attack_02, 0x351a9b31 Idle00, 0x351aab61 Run, 0x351b60a5 Run;
;   retail knights: 0x351dc135-0x351dd111 (+ King_Attack_01/02 = exp-only anims)
; Wolf giant-Main: 0x3517eae0-0x351812xx, events 0x44D000X, jump table 0x351811D4/0x351811F8;
;   STRIKE1 0x3517fd80 (Attack_01, [0x39a8]=3, [0x39d0] store 0x3517fdfc), STRIKE2 0x3517fec0
;   (Attack_02, [0x39a8]=4, store 0x3517ff34), RUNFN 0x35180a00; hit deadline 0x3518087a/0x3518094f
;   (tick >= [0x39ac]+[0x39d0]); [0x39d0] refs: 0x3517fb1a(r), 0x3517fdfe(w), 0x3517ff36(w),
;   0x3518087c(r), 0x35180951(r), 0x351818a4(r) — hit-timing sync = possible follow-up
; v45 MD5 f8a548a862e61599242dd724db34818e | base v44 ca2a2d8e9a85cfe8078586474273f408
; .exp2 header 0x13000 @0x290/0x298 | EOF 0x6EFC00 | creatures.dat SIN CAMBIOS 6b176e86
""", "; ===== V45 GHOSTFIX")

# ---- DATOS-ENCONTRADOS #8 ----
DV = f"{R}/memory/DATOS-ENCONTRADOS-VERIFICADOS.txt"
cur = rd(DV)
if "ENTRY #8" not in cur:
    cur = cur.replace("[SIGUIENTE ENTRY — reservado]", """[SIGUIENTE ENTRY — reservado]
[ENTRY #8 — PENDIENTE] v45 GHOSTFIX (lobo + paladin)
  QUE PROMETE: (1) el lobo y el paladin ya NO hacen ataques fantasma (cada
  sonido de ataque = un swing visible + golpe de verdad); (2) los ataques
  seguidos (back-to-back) se ven como golpes rapidos reales; (3) TODO lo demas
  retail (knights 8103/8115, archangel, golden/white wolf, diablo, King_Attack
  del boss); (4) stun/freeze SIGUE bloqueando anims (locks conservados);
  (5) slow de icewind se sigue combinando.
  COMO PROBARLO: instalar entitiesmp.dll v45 (raiz del zip) y pelear contra
  el lobo berserker y el Gran Paladin Angel un rato — especialmente dejar que
  ataquen seguido sin moverse de su rango.
  ON CONFIRMATION: registrar el CAVE_C_NDEDUP (variante C sin dedup) como
  verified + cerrar el entry #7 (timersync) si aun estaba pendiente.
""")
    wr(DV, cur)
    print("[ok] DATOS #8")
else:
    print("[skip] DATOS #8")

# ---- PROJECT_MEMORY ----
ap(f"{R}/memory/PROJECT_MEMORY.md", r"""
- S75 (2026-12-05): GHOSTFIX v45 — diagnosed the "sound but walks" ghost attack: variant C's IsAnimationPlaying dedup silently drops by-NAME attack anim plays (strike blocks run sound+timers unconditionally) when the previous instance is still "playing" (back-to-back strikes, no Run frame in between; NOT recovery time). Fix: CAVE_C_NDEDUP (C minus dedup, locks kept) + wolf CAVE_D internal retarget + CAVE_D_ANGEL (gate 0x9C, ×1.35 via shared tuning dword, retail tail-jmp with prologue restored). Static 38/38 + unicorn 14/14 (incl. the A/B ghost proof). Batteries caught 2 real build bugs (throwaway-copy delta patch; tail-jmp stack +8). Delivered, pending in-game test → verified entry #8.
""", "- S75 (2026-12-05)")

print("[DONE] memory updated for v45")
