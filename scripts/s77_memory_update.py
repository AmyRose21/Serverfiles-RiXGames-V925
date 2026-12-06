#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s77_memory_update.py — S77: v47 (BETA 1.10, "poquitin antes") memory updates."""
import os

R = "/home/z/repos/Serverfiles-RiXGames-V925"

def rd(p):
    with open(p, encoding="utf-8") as f: return f.read()

def wr(p, s):
    with open(p, "w", encoding="utf-8") as f: f.write(s)

def ap(p, s, marker):
    cur = rd(p)
    if marker in cur:
        print(f"[skip] {os.path.basename(p)}"); return
    wr(p, cur.rstrip("\n") + "\n\n" + s.lstrip("\n"))
    print(f"[ok] append {os.path.basename(p)}")

# ---- WORKLOG S77 ----
ap(f"{R}/memory/WORKLOG.md", r"""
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
""", "## S77 — 2026-12-06 — v47: BETA 1.10")

# ---- CACHE.md ----
C = f"{R}/memory/CACHE.md"
cur = rd(C)
if "| v47 |" not in cur:
    cur = cur.replace(
        "| v46-beta | BETA CLOCK PALADIN",
        "| v46-beta | BETA CLOCK PALADIN (user-tested: state ends EXACTLY at half anim with BETA=2.0 — CONFIRMED the ETimer governs state exit, FSM does NOT wait for anim; also cut the swing at half) |\n"
        "| v47 | BETA 1.10 \"poquitín antes\" | v46 + BETA dword only (4 bytes: 2.0→1.10f): clock = 90.9% of the ×1.35 anim (~3 frames early) — kills the frame-quantization dead window (state alive with anim already done) that likely caused the retail/v44/v45 'traba' | delivered 2026-12-06 (S77), pending user test |")
    wr(C, cur)
    print("[ok] CACHE.md lineage v47")
ap(C, r"""
### 6j. S77 — CONFIRMED: the ETimer governs the attack state end; frame-quantization dead window

- **User's v46-beta test (BETA=2.0): "el ataque termina a mitad del ataque"**
  — the attack state ended at exactly half the anim. This CONFIRMS in-game:
  the FSM attack state exits when the SetTimerAfter ETimer fires; it does NOT
  wait for anim completion. The clock is the governor.
- **Mechanism for the retail/v44/v45 'traba' (strong hypothesis)**: with
  clock == anim exactly (both len/1.35), frame quantization (discrete anim
  frames vs continuous timer seconds) can leave the timer alive 1-3 frames
  past the anim's actual completion → dead window: the state is still
  committed with nothing to show → the boss idles/walks in place → perceived
  as "trabarse". v47 (BETA=1.10 → clock at 90.9% of the anim) removes the
  race: the state frees ~3 frames BEFORE the anim completes, so the next
  decision happens immediately.
- **Attack-speed question (user's)**: no per-stat scaling needed — the clock
  is already proportional to each swing's real length (len read per attack
  from the model) and to the MULT anim speedup; BETA is a constant margin.
  Only edge case: the slow/haste property [0x814] (a slowed boss: anim
  lengthens, clock doesn't) — if that ever matters on the server, make the
  timer cave read [this+0x814] and fold it in. With the clock non-binding,
  cadence control passes to the game's own AI logic/attack speed — which is
  the desired end state.
- **If chaining is STILL limited after v47**: the limiter is AI-side cadence
  (think-timer interval, attack cooldown, creatures.dat stats) — separate
  investigation, don't touch the anim/clock again first.
""", "### 6j. S77 —")

# ---- LEARNING ----
ap(f"{R}/memory/LEARNING.md", r"""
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
""", "## S77 —")

# ---- DICCIONARIO-ANIMACION ----
ap(f"{R}/memory/DICCIONARIO-ANIMACION.txt", r"""

V47 APLICADO (v46 -> v47, MD5 c78a19bc86da49e7d1f4f6ed01073d1e, diff = 4
bytes: solo BETA_CLOCK @ 0x6EF450 de 2.0f a 1.10f):
  CONFIRMADO IN-GAME (test del usuario con v46 BETA=2.0): el estado de ataque
  muere cuando muere el ETimer — la FSM NO espera el fin del anim (el swing
  se corto justo a la mitad). => clock == anim exacto (v44/v45) deja una
  carrera de cuantizacion: el timer puede sobrevivir 1-3 frames al anim ya
  completado = ventana muerta = "traba" percibida.
  v47: clock = len/(1.35 x 1.10) = 90.9% del anim (margen ~3 frames).
  Tabla float LE @0x6EF450: 1.00=00 00 80 3F (v45) | 1.05=66 66 86 3F |
  1.10=CD CC 8C 3F (default) | 1.25=00 00 A0 3F | 2.00=00 00 00 40.
  Respuesta a la pregunta de vel de ataque: el clock YA escala con la
  duracion real de cada swing + el MULT de anim; no requiere escalar por
  stat. Borde unico: slow/haste [0x814] (si el boss es ralentizado, el anim
  se alarga y el clock no lo sigue — hacer que el cave lea [0x814] si llega
  a importar). Con el clock no-bindante, la cadencia la controla el juego.
""", "V47 APLICADO")

# ---- HEXDICT ----
ap(f"{R}/memory/HEXDICT.txt", r"""
; ===== V47 (S77) — hex map =====
; v46 -> v47: SOLO el dword BETA_CLOCK @ file 0x6EF450: 2.0f (00 00 00 40)
;   -> 1.10f (CD CC 8C 3F). 4 bytes. Todo lo demas byte-identico a v46.
; Tabla completa BETA_CLOCK (float LE @ 0x6EF450, editar + reiniciar):
;   1.00 = 00 00 80 3F (v45 exacto) | 1.05 = 66 66 86 3F (margen 4.8%)
;   1.10 = CD CC 8C 3F (DEFAULT v47, margen 9.1% ~ 3 frames a 30fps)
;   1.25 = 00 00 A0 3F (20%) | 1.50 = 00 00 C0 3F (33%) | 2.00 = 00 00 00 40 (mitad)
; v47 MD5 c78a19bc86da49e7d1f4f6ed01073d1e | base v46 24f591da46a078e756bf39bf862e600a
; DATO: con BETA=2.0 el usuario vio el swing cortarse justo a la mitad
;   (confirmado: el ETimer gobierna el fin del estado, no el anim).
""", "; ===== V47")

# ---- DATOS #10 ----
DV = f"{R}/memory/DATOS-ENCONTRADOS-VERIFICADOS.txt"
cur = rd(DV)
if "ENTRY #10" not in cur:
    cur = cur.replace("[SIGUIENTE ENTRY — reservado]", """[SIGUIENTE ENTRY — reservado]
[ENTRY #10 — PENDIENTE] v47 BETA 1.10 (paladin)
  QUE PROMETE: (1) con BETA=1.10 el clock de estado muere al 90.9% del anim
  (margen ~3 frames antes de que acabe el swing) => sin ventana muerta =>
  el paladin deberia encadenar el siguiente golpe apenas termina el swing
  sin trabarse ni caminar atascado; (2) el swing se ve completo (solo se
  corta la cola de recovery); (3) BETA=1.0 = v45 exacto; (4) lobo y retail
  sin cambios.
  COMO PROBARLO: instalar entitiesmp.dll v47; pelear contra el Gran Paladin
  dejandolo atacar seguido: (a) swing completo? (b) encadena sin trabarse?
  (c) el fantasma (audio sin golpe) desaparece? Ajustar 0x6EF450 si hace
  falta (1.05 mas sutil / 1.25 mas agresivo).
  ON CONFIRMATION: marcar verified; evaluar aplicar el mismo margen al lobo
  (su MULT dword @ 0x6EF05C comparte anim+timer — habria que anadirle su
  propio BETA dword o reusar el del angel con gate propio).
  NOTA: si tras v47 el encadenado sigue limitado, el limitador es la
  cadencia de la IA (think timer / cooldowns / stats) — no volver a tocar
  anim/clock primero. Entry #9 (v46-beta) = PARCIALMENTE confirmado: el
  mecanismo del clock quedo verificado (estado obedece al timer), el efecto
  sobre el fantasma queda pendiente del resultado de v47.
""")
    wr(DV, cur)
    print("[ok] DATOS #10")
else:
    print("[skip] DATOS #10")

# ---- PROJECT_MEMORY ----
ap(f"{R}/memory/PROJECT_MEMORY.md", r"""
- S77 (2026-12-06): user's v46-beta test CONFIRMED the ETimer governs the attack state end (swing cut exactly at half with BETA=2.0) — and exposed the v44/v45 flaw: clock==anim exactly + frame quantization = 1-3 frame dead window (state committed, anim done) = the "traba". Built v47 = v46 with only the BETA dword changed (2.0→1.10f, 4 bytes): clock at 90.9% of the anim (~3 frames margin). Answered the attack-speed question: no per-stat scaling needed (clock already ∝ per-swing length + MULT); [0x814] slow-effects the only desync edge case. Static 13/13 + unicorn 10/10. If chaining still limited after v47 → investigate AI-side cadence (think timer/cooldowns), not anim/clock.
""", "- S77 (2026-12-06)")

print("[DONE] memory updated for v47")
