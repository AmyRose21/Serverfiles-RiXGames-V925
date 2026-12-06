#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""s78_memory_update.py — S78: v48 (BETA_WOLF aplicado) + #10 CONFIRMADO."""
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

# ---- DATOS #10 -> CONFIRMADO ----
DV = f"{R}/memory/DATOS-ENCONTRADOS-VERIFICADOS.txt"
cur = rd(DV)
if "[ENTRY #10 — CONFIRMADO" not in cur:
    cur = cur.replace("[ENTRY #10 — PENDIENTE] v47 BETA 1.10 (paladin)",
"""[ENTRY #10 — CONFIRMADO 2026-12-06, test in-game del usuario] v47 BETA 1.10 (paladin)
  RESULTADO: "Exitoso. el metodo funciona a la perfeccion" — con BETA=1.10 el
  paladin encadena los golpes sin trabarse. CONFIRMADO: el margen del clock
  (clock = 90.9% del anim, muere ~3 frames antes de que acabe el swing) ES LA
  ESTRATEGIA. La cronologia completa del fix: ghost (v45 no curo) -> hipotesis
  del clock (v46-beta BETA=2.0: el estado murio EXACTAMENTE a la mitad =
  el ETimer gobierna el fin del estado, no el anim) -> carrera de
  cuantizacion de frames identificada (clock==anim exacto = el timer puede
  sobrevivir 1-3 frames al anim = ventana muerta = traba) -> margen 9%
  (v47) = CONFIRMADO.
""", 1)
    wr(DV, cur)
    print("[ok] DATOS #10 CONFIRMADO")
else:
    print("[skip] DATOS #10")

# ---- WORKLOG S78 ----
ap(f"{R}/memory/WORKLOG.md", r"""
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
""", "## S78 — 2026-12-06 — v48: ESTRATEGIA")

# ---- CACHE.md ----
C = f"{R}/memory/CACHE.md"
cur = rd(C)
if "| v48 |" not in cur:
    cur = cur.replace(
        "| v47 | BETA 1.10 \"poquitín antes\"",
        "| v47 | BETA 1.10 \"poquitín antes\" (user-CONFIRMED 2026-12-06: \"exitoso, funciona a la perfección\" — the clock-margin strategy IS the fix; entry #10 verified) |\n"
        "| v48 | BETA_WOLF applied | v47 + CAVE_TIMER_WOLF rewritten (42B→63B, same recipe): wolf timer = len/(1.25×BETA_WOLF), new BETA_WOLF dword @0x6EF650 (default 1.10f = same confirmed ~3-frame margin); paladin untouched | delivered 2026-12-06 (S78), pending user test |")
    wr(C, cur)
    print("[ok] CACHE.md lineage v48")
ap(C, r"""
### 6k. S78 — CONFIRMED strategy extended to the wolf; per-creature BETA dwords

- **v47 user test: SUCCESSFUL ("exitoso, funciona a la perfección").** The
  clock-margin strategy (state clock dies ~9% before the anim completes) is
  THE verified fix for the chaining 'traba'. Entry #10 CONFIRMED. Full arc:
  ghost → v45 no-dedup didn't cure → user's clock hypothesis → v46-beta
  BETA=2.0 proved the ETimer governs state exit → frame-quantization dead
  window identified → v47 margin (BETA=1.10) confirmed.
- **v48 extends it to the BerserkerWolf**: CAVE_TIMER_WOLF rewritten with the
  same 63B recipe (gate 0x6A; timer = len/(1.25×BETA_WOLF); EIP reads → the
  wolf's shared animA+timer MULT @0x359BB45C/file 0x6EF05C + the NEW
  BETA_WOLF dword @0x359BBA50/file 0x6EF650, default 1.10f).
- **Tuning map now (file offsets, float LE, edit+restart):**
  paladin: MULT anim+timer 0x6EF268 (1.35f) + BETA_CLOCK 0x6EF450 (1.10f);
  wolf: MULT animA+timer 0x6EF05C (1.25f) + MULT animD 0x6EF09D (strike
  anims, 1.25f) + BETA_WOLF 0x6EF650 (1.10f). Per-creature BETA dwords keep
  the margins independently tunable. BETA=1.0 on either = pre-margin
  behavior exactly.
""", "### 6k. S78 —")

# ---- LEARNING ----
ap(f"{R}/memory/LEARNING.md", r"""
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
""", "## S78 —")

# ---- DICCIONARIO-ANIMACION ----
ap(f"{R}/memory/DICCIONARIO-ANIMACION.txt", r"""

V48 APLICADO (v47 -> v48, MD5 aaae85aa3b820bea6f2dee361bf915b5, mismo tamano
— solo reescritura del cave de timer del LOBO + dword nuevo):
  ESTRATEGIA CONFIRMADA (paladin, entry #10) EXTENDIDA AL BERSERKER WOLF:
  timer de estado del lobo = len/(1.25 x BETA_WOLF) con BETA_WOLF = dword
  nuevo @ file 0x6EF650 (VA 0x359BBA50) = 1.10f => el clock del lobo muere
  al 90.9% del anim x1.25 (~3 frames antes, el mismo margen confirmado).
  BETA_WOLF=1.0 = v47 exacto para el lobo. El anim del lobo NO cambia
  (sigue a x1.25; el MULT animD de strikes 0x6EF09D intacto).
  PALADIN SIN CAMBIOS (BETA angel 1.10 confirmado @ 0x6EF450).
  Tabla float LE @0x6EF650: 1.00=00 00 80 3F | 1.05=66 66 86 3F |
  1.10=CD CC 8C 3F (default) | 1.25=00 00 A0 3F.
""", "V48 APLICADO")

# ---- HEXDICT ----
ap(f"{R}/memory/HEXDICT.txt", r"""
; ===== V48 (S78) — hex map =====
; v47 -> v48: CAVE_TIMER_WOLF @ file 0x6EF600 (VA 0x359BBA00) reescrito
;   42B -> 63B (misma receta v46/v47, gate 0x6A):
;   81 B9 AC 38 00 00 6A 00 00 00  (gate solo BerserkerWolves)
;   75 xx  D9 44 24 04             (jne retail; fld [esp+4])
;   E8 00000000 58 8B 80 <deltaM>  (EIP read MULT lobo @ VA 0x359BB45C, -0x1465)
;   50 D8 34 24 83 C4 04           (push; fdiv [esp]; add esp,4)
;   E8 00000000 58 8B 80 <deltaB>  (EIP read BETA_WOLF @ VA 0x359BBA50)
;   50 D8 34 24 83 C4 04           (push; fdiv [esp]; add esp,4)
;   D9 5C 24 04  E9 -> thunk SetTimerAfter 0x353FD4FA
; BETA_WOLF dword @ file 0x6EF650 (VA 0x359BBA50) = 1.10f (CD CC 8C 3F)
; Mapa de tuneo COMPLETO (float LE): paladin MULT 0x6EF268 (1.35f) + BETA
;   0x6EF450 (1.10f) | lobo MULT animA+timer 0x6EF05C (1.25f) + MULT animD
;   0x6EF09D (1.25f) + BETA_WOLF 0x6EF650 (1.10f)
; v48 MD5 aaae85aa3b820bea6f2dee361bf915b5 | base v47 c78a19bc86da49e7d1f4f6ed01073d1e
; diff v47->v48: solo 0x6EF60B..0x6EF63F + 0x6EF650..0x6EF654. Header/cero sites.
""", "; ===== V48")

# ---- DATOS #11 ----
cur = rd(DV)
if "ENTRY #11" not in cur:
    cur = cur.replace("[SIGUIENTE ENTRY — reservado]", """[SIGUIENTE ENTRY — reservado]
[ENTRY #11 — PENDIENTE] v48 BETA_WOLF 1.10 (berserker wolf)
  QUE PROMETE: el mismo margen confirmado del paladin (entry #10), aplicado
  al lobo: el clock de estado de ataque del lobo muere al 90.9% del anim
  x1.25 (~3 frames antes de que acabe el swing) => deberia encadenar sus
  golpes sin trabarse igual que el paladin lo hizo con v47.
  COMO PROBARLO: instalar entitiesmp.dll v48; pelear contra el BerserkerWolf
  dejandolo atacar seguido: (a) encadena sin trabarse / sin caminar atascado?
  (b) estabilidad. Ajustar 0x6EF650 si hace falta (1.05 sutil / 1.25 amplio).
  ON CONFIRMATION: marcar verified; la estrategia queda estandarizada para
  cualquier criatura que se trabe (receta: reescribir su cave de timer con
  len/(MULTxBETA) + dword BETA propio).
  NOTA: el anim del lobo no cambia (x1.25 como siempre); solo el clock se
  acorta. El paladin queda exactamente como lo confirmaste (BETA 1.10).
""", 1)
    wr(DV, cur)
    print("[ok] DATOS #11")
else:
    print("[skip] DATOS #11")

# ---- PROJECT_MEMORY ----
ap(f"{R}/memory/PROJECT_MEMORY.md", r"""
- S78 (2026-12-06): v47 user test SUCCESSFUL ("exitoso, funciona a la perfección") — entry #10 CONFIRMED: the clock-margin strategy (state clock dies ~9% before the anim) is THE fix for the chaining traba. Built v48 = the same 63B recipe applied to the BerserkerWolf (CAVE_TIMER_WOLF, gate 0x6A, timer = len/(1.25×BETA_WOLF), new BETA_WOLF dword @0x6EF650 = 1.10f; paladin untouched). Static 18/18 + unicorn 12/12. Pending the wolf's in-game test (entry #11). Per-creature tuning map: paladin MULT 0x6EF268 + BETA 0x6EF450; wolf MULT animA+timer 0x6EF05C + animD 0x6EF09D + BETA_WOLF 0x6EF650.
""", "- S78 (2026-12-06)")

print("[DONE] memory updated for v48")
