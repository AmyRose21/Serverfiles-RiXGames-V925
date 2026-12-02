# CACHE.md — Rakion Server Knowledge Base (RiXGames V925)

> **Purpose**: This file is the persistent memory/cache of how this server works.
> Read this FIRST in any new session before touching anything. Keep it UPDATED
> every time you learn or change something. This file MUST always ship in the zip.

**Repository**: https://github.com/AmyRose21/Serverfiles-RiXGames-V925
**Last updated**: 2026-12-02 (v1.3 — bead PARRY guard + reflect + client Lua parry window, see §6.3)
**Client version**: Rakion v925 (Serious Sam engine, native C++ client)
**Server stack**: .NET 9 (C#), MariaDB/MySQL, TCP+UDP gameplay relay

---

## 1. Repository layout (what each thing is)

```
Serverfiles-RiXGames-V925/
├── Servidor.exe              # .NET launcher/GUI wrapper (Mono/.Net assembly, x64)
├── servidor.ps1              # PowerShell start script
├── estado.runtime.json       # live status published by the panel (online/capacity)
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
└── Settings/                 # GameServers.ini, Settings.ini (launcher-side)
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
sends `EBead` event id 0x019A0019 = 26961497 back TO THE ATTACKER,
`ESpawnBead` = 26961498; both 8-byte objects = EMPTY wire payload — the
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

## 6. The AmyRose enhancer (what was implemented — v1.3)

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
  (0..600000)/DamageFactor (0..1)/ReflectPercent (0..1000)`. Defaults:
  grip 1 / AmyRose / 1.5 / 0.0; bead 1 / AmyRose / RequireDirection=1 /
  AliveMs=2000 / DamageFactor=0.25 / ReflectPercent=100. Floats parse with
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

**Creature speed (user's second request — ANALYZED, not shipped)**:
`client-data/creatures.dat` = 160 creatures × 21 series × 99 u32 (exp curve
= series s01; server reads ONLY s01 via RAKION_CREATURES925 for level
validation). Series s13 = a CONSTANT float per creature (uniq=1 over 99
levels — the user's observation "speed never improves with level"): Nak 4.0,
Panzer 2.0 (faster), CrossBow 5.0, LongBow 5.5 (turrets barely move),
IceWind 3.0, Nak2/3/4 = 2.0/3.0/1.0 (upgrades get faster) — consistent with
a movement PERIOD (lower = faster). NOT shipped blind: unverified whether
the client engine reads s13 for actual movement (could be creature-book UI
data; CConstCreatureBookData exists in EntitiesMP.dll) or whether speed lives
in the compiled Npc* entity classes. NEXT STEP: RE of NpcNak/CEnemyBase
stat application in entitiesmp.dll (the dis_* scripts + exported mangled
names make this tractable), then edit creatures.dat series per level
(server-side parse only validates the exp curve — other series are free).

## 7. Useful commands (this sandbox)

```bash
# dotnet SDK 9 installed at /home/z/.dotnet (export PATH=/home/z/.dotnet:$PATH
# and export DOTNET_ROOT=/home/z/.dotnet — the ilspycmd apphost needs it)
# ilspycmd install (the tools dir does NOT survive sandbox recycling):
#   dotnet tool install -g ilspycmd --version 8.2.0.7535
#   (latest needs SDK 10; run with DOTNET_ROLL_FORWARD=Major if it targets .NET 6)
# decompile:      ilspycmd -p -o out --nested-directories RakionWorldServer.dll
# run world:      RAKION_ITEMS925=<repo>/client-data/items.dat dotnet RakionWorldServer.dll
# mariadb start:  ( LD_LIBRARY_PATH=work/mariadb10_root/usr/lib/x86_64-linux-gnu:work/mariadb10_root/x86_64-linux-gnu \
#                   nohup work/mariadb10_root/usr/sbin/mariadbd --basedir=work/mariadb10_root \
#                   --datadir=work/mariadb_data --socket=work/mariadb_run/mariadb.sock \
#                   --port=3307 --skip-grant-tables --skip-ssl > work/mariadbd.log 2>&1 & )
# mariadb client: work/mariadb10_root/usr/bin/mariadb --socket=work/mariadb_run/mariadb.sock -u root rakion
# wire test: send UDP datagram to 127.0.0.1:40709 (see §3.1 layout; route must be 1..4/6..7)
```

## 8. Open TODOs / next ideas

- [x] ~~v1.2: section-aware LoadSettings + RAKION_WORLD_INI + config/ layout~~
      — DONE (see §6 "How settings are read" + §6.2).
- [x] ~~Bead parry window too short ("solo dura unos instantes") — make it
      always active while Guard+direction is held~~ — DONE in v1.3 on BOTH
      sides: client Lua window 0.2→30 s (everyone) + server-side parry-gated
      reduce/reflect for the configured character (see §6.3).
- [ ] Creature speed should scale with level (user request, analyzed in
      §6.3): RE NpcNak/CEnemyBase in entitiesmp.dll to find where movement
      speed + per-level stats are applied, then decide between editing
      creatures.dat s13 series per level or another data source. Do NOT
      ship blind.
- [ ] In-game validation of v1.3: AmyRose holds Guard+direction → PvP hit
      → she should take ~25% damage and the ATTACKER's HP should drop by the
      reflect (100% default) via the op-87 tunnel frame. With plain Guard (no
      direction) → normal damage. Client bead items (16001-16010) with the
      30 s Lua window → the item's own repel should work for everyone.
      If login logs "huella v925 no aprobada", run `./servidor.ps1
      approve-fingerprint` once.
- [ ] Pearl (defense gem) 6s version for AmyRose (RECETA B, the STAGE gem —
      different from the beads): clone gem 15199 with `time_ms=6000, terms=1
      (on-hit)` in DB + client XML — needs client .xfs repack + MD5 approval
      (huellas-v925.txt) or EnforceMD5=0.
- [ ] Puppet-grip "teleport" variant (MaximumDistance=999) — one config value
      away; test how the victim anim looks at long range first.
- [x] ~~v1.0 fusion left dead signature references (buff dead in production)~~
      — FIXED in v1.1, see §6.1.

## 9. Reusable test assets (sandbox, not shipped)

v1.3 (current — under work/v13/, scripts in repo scripts/):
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
