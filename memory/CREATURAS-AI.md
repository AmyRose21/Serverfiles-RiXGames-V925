# CREATURAS-AI.md — Registro de la IA de criaturas (Rakion v925, EntitiesMP.dll)

> **Qué es este archivo**: el catálogo de "qué cosa hace cada cosa" en la IA de
> las criaturas del cliente v925, deducido del desensamblado de `entitiesmp.dll`
> (7052 exports analizados; sesión S17, 2026-12-03). Todo lo que sigue tiene
> evidencia en `work/s17/*.txt` (dumps anotados con nombres de import).
> Lee primero `CACHE.md` §6.11 (el mapa de ubicaciones) — este archivo es la
> continuación detallada.
>
> **Convención de nombres**: `H0x044d00XX_Nombre_NN` = manejador del estado
> `0x044d00XX` (nombre dado por los desarrolladores), paso `NN`. Un
> `Jump(estadoViejo, estadoNuevo)` = transición.

---

## 0. Resumen en una página (lo que preguntaste)

| Pregunta | Respuesta corta |
|---|---|
| ¿Cuál es la de patrulla? | `CEnemyBase::DoPatrolling` + `MoveToRandomPatrolPosition` + `MoveThroughMarkers` — SOLO los enemigos de ESCENARIO patrullan (mueven entre marcadores "Enemy Marker"). Las criaturas INVOCABLES (Nak, AngelKnight…) NO patrullan: se quedan en `BeIdle` / `ReturnToStartPosition` junto al invocador. |
| ¿Tipos de objetivo aire/tierra? | Un objetivo "en el aire" = una CRIATURA VOLADORA. No es una altura: es el flag `creatures.dat +0x78` (→ campo `[entidad+0x38d0]==1`). 7 clases base vuelan: Dragon, FireBirdHuman, IceWind, FireBird, Gargoyle, FallinCupid, LoversCupid. |
| ¿Quién puede ATACAR al aire? | La criatura con `creatures.dat +0x80` (sky-attack, → campo `[this+0x808]`) activo: el despachador `Active_01` elige `AttackSkyEnemy` si el ENEMIGO vuela y yo tengo sky-attack; `AttackEnemy` (tierra) si el enemigo no vuela y tengo ground-attack (`+0x7c` → `[0x804]`). |
| ¿La VISIÓN distingue aire? | La percepción es un cono 3D (`IsInFrustum`, con `Cos(ángulo)` de `creatures.dat +0x44`) + línea de vista + rango máximo (`+0x34` → `[0x584]`) — ve igual un objetivo arriba que abajo PERO el ataque cuerpo a cuerpo sí depende de 3D (distancia y cono). |
| ¿Quién prioriza el aire? | `CNpcWatcher::Watch()`: la familia **LongBow** (arqueros) busca PRIMERO `FindClosestFlyingPlayerInSector` (NPC volador) y luego NPC/players; **BombNak** solo ataca NPCs (nunca players); **IceWind** NPC→player; el resto: player+NPC mezclados. |
| ¿Dónde viven los stats? | `creatures.dat`: bloque primario de 8316 B por slot (160 slots, 0..159); columnas por-campo × 99 niveles (stride 0x84 en memoria). La CLASE C++ fija el slot de stats (`[this+0x38ac]`, hard-coded en `SetDefaultProperties`). |

---

## 1. Los tres cerebros (quién hace qué)

```
CNpcBase   (criaturas invocables: Nak, Golem, AngelKnight, Dragon…)  376 métodos
 ├── CNpcWatcher  (el "radar": entidad invisible propia que busca objetivos y
 │                avisa con ENpcWatch (0x44f0001) → SetTarget)
 ├── FSM propio: BeIdle / ReturnToStartPosition / AttackEnemy / AttackSkyEnemy…
 └── per-clase: CNpcXxx1..4 + Base, cada una con SetDefaultProperties
CEnemyBase (enemigos de escenario: los mobs de las salas)         241 métodos
 ├── CWatcher (su radar propio, versión EnemyBase)
 ├── FSM: StandardBehavior → Inactive/Active → DoPatrolling /
 │        MoveThroughMarkers / NewEnemySpotted / LockOnEnemy / AttackEnemy…
 └── tácticas: CTacticsHolder/CTacticsChanger (Tipos 1/2/3 = órbitas de combate)
CEnemyFly / CEnemyDive / CEnemyRunInto (variantes voladoras/dinámicas)
```

**El servidor NO tiene IA de criaturas** — solo retransmite el gameplay (túnel
TCP 86/87 / relay UDP) y calcula la curva de EXP (`CreatureCurve925`,
`creatures.dat` slot*8316+396). Todo lo de esta tarjeta corre EN EL CLIENTE.

---

## 2. CNpcWatcher — el radar y LOS TIPOS DE OBJETIVO (aire vs tierra)

### 2.1 Creación y configuración
`CNpcBase::CreateNpcWatcher` crea la entidad `CNpcWatcher` (id fijo 0x44d01) en
la posición del NPC y le manda `ENpcWatcherInit (0x44f0000)` con:
- owner = el NPC (campo `[watcher+0x124]`),
- **ángulo de visión en grados = `creatures.dat` `NpcData[nivel*0x84 + 0x44]`**
  (guardado en `[watcher+0x134]`; se clampea a 10° si ≤0.1 o ≥179),
- modo de evaluación (0=distancia mínima gana; 1=máximo gana; 2/3=deshabilitado).

El watcher se hace **invisible y sin colisión** (`InitAsVoid`, flags 0).

### 2.2 El ciclo (FSM)
```
Main → Inactive (dormido)
  EStop  → Inactive_01: esperando
  EStart → Active (entra a 0x44f0005 Active_03)
Active_01: espera eventos: 0x50004 (timer) o 0x50009 → Active_02
Active_02 → (paso puente)
Active_03: ★ Watch() ★ + SetTimerAfter([0x12c]) → vuelve a Active_01
```
`SetWatchDelays` adapta la frecuencia de escaneo (`[watcher+0x12c]`):
- 0.2 s si ya tengo un objetivo cercano (`[0x130] < [owner+0x57c]`),
- aleatorio 0–2 s si hay objetivo lejano,
- aleatorio 1–3 s si no hay objetivo.

### 2.3 ★ Watch() — la ESTRATEGIA por familia ★ (esto es lo que decide a quién ve)
```c
if (owner está en sector) {
  if (owner deriva de "NpcLongBowBase")   // arqueros
      objetivo = FindClosestFlyingPlayerInSector()      // 1º NPC VOLADOR
                ?? FindClosestInSector_FirstNpc(0)      // 2º cualquier NPC
                ?? FindClosestPlayerInSector(0);        // 3º players
  else if (owner deriva de "NpcIceWindBase" || "NpcBombNakBase")
      objetivo = FindClosestInSector_FirstNpc(1);      // 1º NPC (anti-criatura)
      if (!objetivo)
          si BombNak → NADIE (no ataca players, jamás);
          si IceWind → FindClosestPlayerInSector(1);
  else  // TODAS las demás criaturas (Nak, Golem, AngelKnight, Taurus…)
      objetivo = FindClosestPlayerInSector(0);         // players + NPCs
} else { // fuera de sector
  BombNak → FindClosestOnlyNPCInWorld();  resto → FindClosestPlayerInWorld();
}
```

### 2.4 Los 7 buscadores (filtros → qué devuelven)

| Función | Candidatos | Filtro clave | Métrica |
|---|---|---|---|
| `FindClosestPlayerInSector(H)` | **players Y NPCs** (RenderType 9/0xA + clase Player o clase NPC) | cono 3D `IsInFrustum(Cos([0x134]))` + LOS `IsVisibleCheckAll` + rango ≤ `[owner+0x584]` + `IsEnemy` + no ser el invocador propio (`[+0x628]` de ambos no puede coincidir) + flags vivo (bit 8) y no-oculto (bit 0x1000); players extra: `[info+7]==0` y `[+0xb9c]==0` | `CalcDist` 3D |
| `FindClosestFlyingPlayerInSector()` | **SOLO NPCs voladores** | todo lo anterior + **`[candidato+0x38d0]==1`** (el flag volador de `creatures.dat +0x78`) | `CalcDist` 3D |
| `FindClosestInSector_FirstNpc(H)` | NPCs (anti-criatura) | similar | — |
| `FindClosestPlayerInWorld()` | players+NPCs del mundo | similar (sin sector) | — |
| `FindClosestOnlyNPCInWorld()` | solo NPCs | similar | — |
| `FindLongDistance/FindShortDistancePlayerInSector(H)` | players+NPCs | umbral de distancia | — |

**Ojo al nombre engañoso**: "Player" aquí = "entidad personaje" (players Y
criaturas). El que distingue el AIRE es solo el filtro `[+0x38d0]==1`.

### 2.5 El aviso al dueño
`SendWatchEvent(entidad)` construye `ENpcWatch (0x44f0001)` con el `CEntityID`
del mejor candidato y se lo manda al NPC dueño. El NPC responde con
`SetTarget(nuevo)` + `ENpcReconsiderBehavior` → el despachador decide el ataque.

---

## 3. CNpcBase — la máquina de estados de la criatura invocable

### 3.1 Estados (0x044d00XX — el registro completo)
| Estado | Pasos | Qué hace |
|---|---|---|
| `MoveToDestination` | 01–04 | caminar a un punto (45 s de límite) |
| `BeIdle` | 01–06 | idle: parado, mirar alrededor (`LookAroundAnim`), FussAnim |
| `ReturnToStartPosition` | 01–04 | volver junto al invocador/posición inicial |
| `RotateToStartDirection` | 01–04 | girar hacia la dirección inicial |
| `AttackSkyEnemy` ★ | 01–04 | **secuencia ANTIAÉREA**: valida enemigo → tick → `PerformSkyAttack` |
| `AttackEnemy` ★ | 01–04 | **secuencia TERRESTRE**: misma estructura → `PerformAttack` |
| `PerformSkyAttack` | 01–04 | coreografía del golpe aéreo (apuntar/tiempo/FireOrHit) |
| `PerformAttack` | 01–04 | coreografía del golpe terrestre |
| `FireOrHit` | 01–13 | el golpe real: rango `CollisionDist ≤ [0x580]` + `CanAttackEnemy(enemigo, Cos(30°))` + StopMoving + anim |
| `AdjustFlyHeight` | — | en CNpcBase es un hook VACÍO; las clases voladoras lo implementan (hover con `CalcHeightToLand`/`CalcHeightLandToSky`: rayos ±1000 en Y) |
| `BeAttacked…` | — | animaciones al recibir daño |
| `Death/Die/DeathSequence` | — | muerte |
| `Active` | 01–04 | **el DESPACHADOR de ataque** (ver 3.2) |
| `Inactive` | 01–02 | sin objetivo (BeIdle) |
| `MainLoop` | 01–21 | el lazo maestro (física, animación, desaparición, watcher…) |

### 3.2 ★ Active_01 — el despachador AIRE vs TIERRA ★ (0x175DE0)
```c
si (enemigo es NPC && [enemigo+0x38d0]==1  // enemigo VOLADOR
    && [yo+0x808]==1)                      // Y yo tengo sky-attack (dat +0x80)
        → Call AttackSkyEnemy (0x44d003a)
si (enemigo es NPC && [enemigo+0x38d0]==0  // enemigo terrestre
    && [yo+0x804]==1)                      // Y yo tengo ground-attack (dat +0x7c)
        → Call AttackEnemy (0x44d003f)
si (enemigo es PLAYER y no está protegido)
        → Call AttackEnemy
sino   → SetTargetNone
```
(`[0x38d0]` viene de `creatures.dat +0x78` WORD; `[0x804]` de `+0x7c`;
`[0x808]` de `+0x80` — leídos por `SetStateData` con stride nivel*0x84.)

### 3.3 Geometría de la visión (los 3 conos)
- **`IsInFrustum(en, M)`** — cono 3D COMPLETO: `cos(ángulo3D(dirección-al-objetivo, mi-frente)) ≥ M`. El frente = −columna-3 de la matriz de rotación. Este es el que usa el WATCHER para adquirir objetivos (con M = Cos(ángulo del .dat).
- **`IsInPlaneFrustum(en, M)`** — cono HORIZONTAL (yaw): primero quita la componente vertical (fila-1 de la rotación) a ambos vectores → un objetivo ARRIBA o ABAJO al mismo rumbo pasa igual. `CanAttackEnemy` lo usa para la legalidad del golpe (cono 30°).
- **`IsInVerticalFrustum(en, M)`** — banda de ELEVACIÓN: `cos(elevación) ≥ M` (solo objetivos a mi altura ±arccos(M)). Exportado pero sin llamantes internos.
- `SeeEntity` = IsInFrustum + LOS; `SeeEntityInPlane` = IsInPlaneFrustum + LOS.

### 3.4 Selección de objetivo en el NPC
- `SetTarget(en)`: si el candidato es NPC y hay prior-target válido (`[0x7f8]`, comprobado con `EntityExists` + `IsValidForEnemy`) se prefiere; valida con `IsValidForEnemy` (no muerto, no mi invocador, enemigo de equipo, no MapItem/BoxItem, player no protegido `[+0xb9c]==0`); guarda en `[0x368]`.
- `CheckEnemyInTheAir()` — ⚠️ NO mide altura: es un test de CLASE contra las 7 bases voladoras (`NpcDragonBase`, `NpcFireBirdHumanBase`, `NpcIceWindBase`, `NpcFireBirdBase`, `NpcGargoyleBase`, `NpcFallinCupidBase`, `NpcLoversCupidBase`). Sin llamantes internos (API exportada); el flujo vivo usa el flag `[+0x38d0]`.
- `InitializeAttack` apaga el watcher durante el golpe (EStop); `StopAttack` lo reenciende (EStart) y limpia el objetivo.

---

## 4. CEnemyBase — el enemigo de escenario (la PATRULLA)

### 4.1 La patrulla (lo que preguntaste "cual es la de patrulla")
```
StandardBehavior (0x1360081) — raíz: enruta todo
  0x50003 (tick IA):
     ¿tengo target [0x374]? → Call Active (ataque)   : Call Inactive
Inactive → BeIdle: manda EStart a su CWatcher ("vigila por mí") y espera
DoPatrolling (0x136000e) — el bucle de patrulla-idle:
  _05: StopMoving + StandingAnim + timer aleatorio 0.5–1.0 s
  _01 → _02 → _03 → _04 → _05 (lazo)
  _03 en tick IA → Call MoveToRandomPatrolPosition
MoveToRandomPatrolPosition (0x136000b):
  necesita un "Enemy Marker" actual ([this+0x53c])
  radio = lerp(marker.f118, marker.f11c, FRnd()) — anillo alrededor del marcador
  ángulo = FRnd()*360° → destino = ancla + dirección*radio; camina con WalkingAnim
MoveThroughMarkers (0x136001b) — la ruta por marcadores:
  _11: punto aleatorio en disco de radio marker.f114; corre si marker.0x124==0
       si no hay marcador → _12: fin de ruta (StopMoving+StandingAnim)
  _01→_02: al llegar aplica los varset del marcador (0x12c/0x130 → flags
       [0x518]/[0x514]) y puede armar tácticas (marker.0x134) / SpawnReminder
  _05: pausa de marker.f110 s (o recordatorio marker.f120)
  _08→_09→_10: tras 0.05 s avanza al siguiente marcador (marker.0x10c) → _11
```
**Traducción**: el mob guarda una cadena de marcadores puestos en el mapa; va
de marcador a marcador (con pausas y puntos aleatorios), y entre marcador y
marcador puede rondar en un anillo aleatorio alrededor del actual. Si el radar
(CWatcher) ve un player → `NewEnemySpotted` (delay de reacción aleatorio
`lerp([0x520],[0x524])` + `SightSound`) → `LockOnEnemy` (gira hacia el
objetivo dentro de un cono de ±5° con su `GetLockRotationSpeed`) → ataque.

### 4.2 El sistema de TÁCTICAS (TacticsHolder — el override por entidad)
`InitializeTactics` sortea parámetros del holder (campo `+0x12c` = TacticType):
| Tipo | Efecto |
|---|---|
| 0 | tácticas desactivadas |
| 1 | "órbita por rango": velocidad y radio sorteados (lerp de f134..f140); cancela si el objetivo se acerca más que f140 |
| 2 | "órbita del lado del ancla": radio lerp(f13c,f140); f594 = 2*f450*90/f454 (mín 2.0); cancela por distancia perpendicular |
| 3 | "rotación temporizada": dura lerp(f138,f13c) s |

`ApplyTactics(Vector& movimiento)` (virtual, llamado por el código de
movimiento) dobla el vector deseado con la rotación de la táctica — el mob
CIRCULA alrededor del objetivo mientras ataca. `CTacticsChanger` escribe el
tiempo de cambio (`+0x144`) para re-sortear a mitad de combate.

---

## 5. La familia AngelKnight (la criatura 8103)

| Nº | slot creaturelist | clase .ecl | clase C++ |
|---|---|---|---|
| **8103** | 103 | npcangelknight1.ecl | **CNpcAngelKnight1** |
| 8115 | 115 | npcangelknight2.ecl | CNpcAngelKnight2 |
| (arch) | 151 | npcarchangel.ecl | CNpcArchangel |

- `CNpcAngelKnight1::SetDefaultProperties` **hard-codea `[this+0x38ac]=0x67` (103)** → sus stats SIEMPRE vienen del bloque 103 de creatures.dat aunque se instancie desde otro slot. Lee por nivel: `+0x28→[0x56c]`, `+0x2c→[0x574]`, `+0x38→[0x570]`, `+0x3c→[0x578]`, `[0x57c]=2.0`, `+0x24→[0x580]` (rango de golpe), `+0x34→[0x584]` (rango de detección), `+0x30→[0x588]`, `+0x40→[0x58c]`, `+0x4c→[0x7e0]`, más el hover-init común (masa, alturas) y `SetStateData` (flying/ground/sky-attack).
- `CNpcAngelKnightBase::SetDefaultProperties` fija dos strings en `[0x39a8]/[0x39ac]` y delega en `CNpcBase`.
- El AngelKnight es un caballero con alas (modelo `ModelsSV\npc\Angelknight\Angelknight.SMC`, ítem "AngelKnight"); usa el radar por defecto de CNpcWatcher → targeting players+NPCs, y su aire/tierra lo deciden sus flags del .dat (ver §7).

---

## 6. Los cuatro caminos para cambiar el comportamiento (rango de prioridad)

| Vía | Qué toca | Granularidad | Esfuerzo |
|---|---|---|---|
| A) `creatures.dat` | columnas por nivel: stats, rangos, ángulo del watcher (+0x44), FLYING (+0x78), ground-attack (+0x7c), sky-attack (+0x80), curva EXP (+396) | por nivel | texto/binario editado con script (ya probado v1.4 + S17) |
| B) `.ecl` redirector | `Class: CNpcX` en el .ecl — cambia la clase COMPLETA (comportamiento+visual) de ese slot | por slot de creaturelist | 1 línea de texto (probado: ver §8 la 8156) |
| C) binario `entitiesmp.dll` | `SetDefaultProperties@CNpcX` (knobs) o los manejadores H0x… (la lógica real) | por clase / por estado | parche x86 con capstone (flujo CP1) |
| D) `leveldata/*.txt` NpcSpawn | QUÉ aparece en cada stage (clase+nivel+destino+varset) | por stage | texto |

---

## 7. El mapa de campos de creatures.dat (lo que controla el aire/tierra)

Bloque primario por slot: 8316 B (160 slots, 0..159). Lectura del CLIENTE:
columnas por campo × 99 niveles (stride 0x84 en memoria). Lectura del SERVER
(`CreatureCurve925`): curva de EXP en `slot*8316+396` (99 × u32).
Campos conocidos (offset dentro del registro de nivel, `[nivel*0x84 + off]`):

| offset | → campo del NPC | significado |
|---|---|---|
| +0x24 | `[0x580]` | rango de GOLPE (FireOrHit: `CollisionDist ≤ 0x580`) |
| +0x28 | `[0x56c]` | stat (daño/HP por nivel — por confirmar nombre) |
| +0x2c | `[0x574]` | stat |
| +0x30 | `[0x588]` | stat |
| +0x34 | `[0x584]` | **rango máximo de DETECCIÓN** (el watcher) |
| +0x38 | `[0x570]` | stat |
| +0x3c | `[0x578]` | stat |
| +0x40 | `[0x58c]` | stat |
| +0x44 | `[watcher+0x134]` | **ángulo del cono de visión en GRADOS** (clamp 10°) |
| +0x4c | `[0x7e0]` | stat misc |
| +0x78 (WORD) | `[0x38d0]` | ★ **FLAG VOLADOR** (1 = criatura del aire) |
| +0x7c (DWORD) | `[0x804]` | ★ **ground-attack** habilitado |
| +0x80 (DWORD) | `[0x808]` | ★ **sky-attack** habilitado (puede atacar al aire) |

⇒ Para que una criatura "vea/ataque en el aire" experimenta con `+0x78/+0x7c/+0x80` (y `+0x44/+0x34` para el cono y el rango). Esos tres flags son EXACTAMENTE la respuesta a "algunas criaturas pueden ver a objetivos en el aire y otras en tierra".

---

## 8. La criatura experimental 8156 (creada en S17 — copia exacta del 8103)

**Por qué**: probar cambios de IA sin romper el AngelKnight original.

| Pieza | Valor | Archivo(s) |
|---|---|---|
| slot | 156 (= 8156 − 8000) | `creaturelist.txt` (AMBAS copias) |
| manifiesto | `npcangelknight1exp.ecl` → `Class: CNpcAngelKnight1` | `datos de rakion/classes/` |
| stats | bloque 103 copiado al 156 (curva EXP incluida) | `creatures.dat` (AMBAS) |
| ítem | 8156 "AngelKnightExp" = clon del registro 8103 | `items.dat` (AMBAS) + `iteminfo` (BD + seed) |
| **retrato** (S18) | `charged_156.tex` + `uncharged_156.tex` = copia de las del 103 | `texturessv/ui/cells/` |
| **libro** (S18) | `<Creature ItemID="8156" />` junto a la del 8103 | `datasetup/xml/creaturebook/creaturebook.xml` |
| **efecto** (S18) | `156.xml` = corona del angel | `scripts/item/npceffect/` |
| **secundaria** (S18) | registro secundario 363 B del 103 copiado al 156 | `creatures.dat` (AMBAS) |

- El comportamiento es EXACTO porque apunta a la MISMA clase (`CNpcAngelKnight1`); el hard-code `[0x38ac]=103` hace que los stats visuales salgan del bloque 103 (idéntico), y la curva de EXP del server usa el 156 (idéntica copia).
- Creada con `scripts/crear_angelknight_exp.py` (v1, S17) y completada con
  `scripts/arreglar_8156_v2.py` (v2, S18 — el fix de "no se puede equipar /
  sin retrato", ver §9). Verificador: `scripts/verificar_8156_v2.py` (25 checks).
- **Cómo modificarla DESPUÉS (sin tocar al 8103)**: (1) edita el bloque 156 de `creatures.dat` (stats/flags aire-tierra propios) + (2) si quieres clase propia → parche del dll o redirigir el `.ecl` a otra clase existente. El 8103 NO se ve afectado porque su creaturelist/slot/stats siguen intactos.
- **Fingerprints del cliente cambian** (items.dat/creatures.dat/creaturelist.txt/nuevo .ecl): aprobar una vez con `./servidor.ps1 approve-fingerprint`.
- BD en vivo: `INSERT INTO iteminfo (id,type,Class,level,shop,gold,cash,hit1,hit2,hit3,hit4,chit,ap,hp,maxcp,power) VALUES (8156,8,63,1,2,0,4000,0,0,0,0,0,0,0,0,0);` — SIN esa fila el SERVER rechaza el equip del ítem (ver §9).

---

## 9. Qué necesita un slot NUEVO de criatura (el checklist S18)

La lección de "la 8156 no se podía equipar y no tenía retrato": un slot nuevo
de creaturelist NO vive solo de creaturelist+creatures.dat+items.dat. El
cliente tiene MÁS archivos por-SLOT. El precedente: el parche de los Diablos
(147-150) envió exactamente estas piezas:

| Pieza por-slot | Dónde | Obligatoria |
|---|---|---|
| `charged_<slot>.tex` + `uncharged_<slot>.tex` | `texturessv/ui/cells/` | SÍ — es el RETRATO de la celda/ítem de criatura (0..155 existían; UIToolKit.dll arma la ruta en runtime) |
| entrada `<Creature ItemID>` | `datasetup/xml/creaturebook/creaturebook.xml` | SÍ para el libro de criaturas |
| `npceffect/<slot>.xml` | `scripts/item/npceffect/` | solo si la criatura lleva efecto de hueso (103 = corona) |
| bloque primario (8316 B) | `creatures.dat` slot*8316 | SÍ — stats/flags por nivel |
| registro secundario (363 B) | `creatures.dat` 1330560+slot*363 | NO bloqueante (los Diablos van en CERO) — floats de escala/efecto |
| línea slot→`.ecl` | `creaturelist.txt` | SÍ |
| ítem 8xxx + fila `iteminfo` | `items.dat` + BD | SÍ — la fila de BD es el gate del server (§10.5) |

El gate del SERVER al equipar: `HandleInventoryMoveAsync` (op 0x31) →
`CanPlaceInActiveZone` → `FindItemDef` **lee la tabla iteminfo de la BD**;
fila nula ⇒ MoveResult(4) + log `"0x31 objeto incompatible con slot activo"`.
Con fila: `EquipmentRules.CanPlace` — Type 8 (criatura) → slots activos 14-16,
`Class` = bitmask de clases (63 = las 6), `Level` requisito. El parser cliente
(`?ReadNpcDataFromFile` → 0x3a9410, entitiesmp) lee 160 slots (0..159) — el
tope REAL del array de criaturas del cliente; `?ReadCreatureListFile`
(0x345FF0) no tiene tope y tolera la última línea sin `\n`.

---

## 10. Metodología / cómo se verificó esto

- `scripts/pe_exports.py` → los 7052 exports; `scripts/batch_dis.py` (con anotación de imports de Engine.dll) → `work/s17/{watcher_fsm,npcbase_target,npcbase_mainloop,enemybase_patrol,angelknight}.txt`.
- La semántica de cada función se confirmó contra las llamadas (Jump/Call/Return de `CRationalEntity`, los strings de clase, las constantes float decodificadas).
- Réplicas Python de los parsers del server (`Catalog925`, `CreatureCurve925`) validan los .dat editados byte a byte.
- S18: `?ReadCreatureListFile` (entitiesmp 0x345FF0), `?ReadNpcDataFromFile` →
  0x3a9410 y `?ReadCreatureBookDataFromFile` desensamblados (`work/s18/`);
  el gate de equip del server leído del decomp (`EquipmentRules.CanPlace`,
  `CanPlaceInActiveZone`); los per-slot assets verificados contra los Diablos
  (147-150) como criaturas de parche.
- Pendiente de verificar EN VIVO (cuando arranques el server): log "World listo" con los items.dat/creatures.dat nuevos (debe seguir diciendo ~4945 items), invocar la 8156 en el juego y el fingerprint.

---

## 11. La familia Diablo (slots 147-150 — desglose completo S65, 24/24 checks)

> Informe narrativo: `LEEME-DIABLO-RESEARCH.txt` (raíz del repo) — chapa de
> direcciones: `memory/DICCIONARIO-DIABLO.txt` + sección [DIABLO FAMILY] del
> `HEXDICT.txt`. Verificador: `scripts/verifica_diablo.py` (24/24 en el DLL v36).

| Pieza | Valor |
|---|---|
| Variantes | 8147 Diablo / 8148 BlackDiablo / 8149 BlueDiablo / 8150 YellowDiablo (slots 147-150) |
| Clases | CNpcDiablo/Black/Blue/Yellow (ids 1382-1385) sobre CNpcDiabloBase (1381, DLLClass 0x565) |
| **Anti-stagger** | **VERIFICADO**: las 5 vtables sobreescriben vt[68]=0x351a31d0 (propio); ese ReceiveDamage NO tiene NINGUNA de las 5 rutas de control (0x72/0x7f/0x70/0x81/0x83) → sin stagger, sin veneno, sin stun, sin weakening. SÍ recibe daño + knockback (KickEntity) + da CP al atacante |
| Daño | tabla en la SECUNDARIA del creatures.dat (11 skills × 33 B): daño = hitN × STR(s2) × 0.01; skill 6 el más fuerte (hit1=100 rojo → 100 nv1 / 590 nv99) |
| Ataques | [0x828] 1=Attack_01, 2=Attack_02, 4/5/6=Range_Attack_01/02/03, 7=Distance_Attack_01 (PROYECTIL DE FUEGO EID 0x56502 desde FIRE_Point), 9=Effect_Attack_01, 10=Overall_Attack_01 (AoE) — el Main vt[73] despacha por BONE FLAGS (HIT/FIRE/R_WEAPON) a vt[156-160] |
| Entidad polimórfica | la clase 1381 sirve de invocación + proyectil (serial 2) + efecto de área (serial 0, ESpawnEffect 0x47) |
| Stats destacados (rojo nv1) | HP 8000 (¡13x el negro!), STR 100, s16 dmg-mult 5.0, s13 cono 300°, s5 melee 1.0 (es caster), s23/s24 tierra+aire=1 |
| Contenido | BOSS del Chaos Dungeon 61-69 (nv 50, "dropitem, marked as boss"); items req. nivel 90; creaturebook.xml SOLO tiene 8149/8150 (8147/8148 FALTAN — gap) |
