# CACHE.md — Rakion Server Knowledge Base (RiXGames V925)

> **Purpose**: This file is the persistent memory/cache of how this server works.
> Read this FIRST in any new session before touching anything. Keep it UPDATED
> every time you learn or change something. This file MUST always ship in the zip.

**Repository**: https://github.com/AmyRose21/Serverfiles-RiXGames-V925
**Last updated**: 2026-12-02 (v1.6 — /buff chat verification command + inventory prime at server entry + `<8`→`<5` tunnel-anim fix, see §6.6)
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
       created via `op_Implicit` at idx 132 → insert 4 instr (`ldloc.0, ldarg.2,
       call Apply, starg.s packet`) BEFORE pristine idx 131 (the ldarg.2 feeding
       the 2nd op_Implicit → RelayToUdpPeers). Re-verified this session (v1.6).
     * `Op_FieldGameTunnelingAll`: `Bytes()` → stloc.2 (array) at pristine idx
       32/33, user = stloc.0 (from `ldfld HandlerContext::User`) → insert 4
       instr AFTER the stloc.2 (insertion index 34).
     * `Op_FieldGameTunnelingOne`: `Bytes()` → stloc.3 at pristine idx 43/44 →
       insert AFTER the stloc.3 (insertion index 45).
     * `ProcessBotTelemetry`: ReadOnlySpan param passed through, bot-only → NO
       hook (verified).
     * v1.6 GATES (head-of-method insertions, anchor = instruction 0):
       `ClientSession.ScheduleCharSelectInventoryPrime` → `LoginPrimeGate(this)`;
       `WorldHandlers.Op_FieldChat` + `WorldHandlers.Op_ChannelChat` →
       `ChatCommand(ctx)`. Gate IL = `ldarg.0; call <gate>(object); brfalse.s
       <original first instr>; ret; <original body…>` — inserted at index 0;
       original branch operands reference instruction OBJECTS so insertion
       before them keeps every original jump landing correctly.
   - Abort without writing if any anchor mismatches (no half-patches).
4. Verify: reload with dnlib, decompile with ilspycmd, run unit tests against
   the REAL assembly via reflection, then a smoke test with a local MariaDB
   (import `database/rixgames-base.sql`, set `[DB] Port=` to the test instance,
   `export RAKION_ITEMS925=<repo>/client-data/items.dat`, `dotnet RakionWorldServer.dll`).
5. E2E: send a synthetic grip datagram to UDP 40709 → expect
   `[udp] datagrama 0x830C descartado de endpoint no autenticado` (proves the
   hook path executes without exceptions; the drop is the relay's own security).

## 6. The AmyRose enhancer (what was implemented — v1.6)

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

### 6.6 v1.5 → v1.6: /buff chat verification + inventory prime at server entry (2026-12-02)

The user's two asks: (1) "a verification/signal in chat or a command to check whether
the buffs recognize the character IN ROUND (stage/duel) instead of testing blindly";
(2) "make the inventory sync happen from the moment I enter the server — not only
when I open the inventory".

**Feature C — `/buff` CHAT COMMAND (hooks 5+6)**: the fused type grew
`ChatCommand(object ctx)` — a head gate on `WorldHandlers.Op_ChannelChat` (op 34,
lobby/channel chat) AND `WorldHandlers.Op_FieldChat` (op 71, the chat that works
INSIDE rounds/stages/duels). It parses the raw ctx.Raw C-string (ASCII, same as
PacketReader.CString/GameText default) WITHOUT consuming ctx.P, matches the
command names `/buff /buffs /buffcheck /buffstatus /buffinfo` with the server's own
TryExtractCommand semantics ("cmd" or "Name: cmd"), and on a match REPLIES through
`WorldServer.WhisperSystem(session, line)` — the same private-message path
/addbot uses: op 71 FieldChatFrames.Message(ownSeat, text) when in a round, or
LobbyFrames.ChannelChat in the lobby. The report lines (ASCII-safe Spanish, sent
as 6-8 separate chat lines): session/slot/connected; Grip ON/OFF + char + x-mult +
fan + "RECONOCIDO para ti / no aplica a tu personaje"; Bead ON/OFF + full config;
**"Reconocimiento en ronda: SI (seat N -> 'Name')"** (the LIVE `_seatNames`
lookup = exactly the recognition RewriteDamage uses) or "aun no (sin datagramas
releyados; muevete 1 seg y re-testea)"; Guardia line (live `_lastAnim` 17-26 =
guardia, parry ACTIVA/inactiva via the same ParryActive logic, `_reflectUntil`
"ARMADO N ms", last-datagram age from `_lastSeen`); "Pociones activas: X casilla(s)
con objeto en celdas 17-22" (reflects ClientSession's private `int[23]
_potionSlot` — THE diagnostic for the 1-vs-6-slot mismatch); "Inventario al
entrar" (the prime state below). Works for ANY player (open diagnostic on a
private server); unknown/unauthenticated states fall through to the original
handler (gate returns false).

**Feature D — INVENTORY PRIME AT SERVER ENTRY (hook 4)**: the server code already
HAD the machinery — `ClientSession.ScheduleCharSelectInventoryPrime()` skips the
login prime when the char-select "dress" is active (`RAKION_V925_CHARSEL_DRESS_MS`
is set in servidor.ps1 to 250 — the "FIX v2" of the disfraz/pociones round), so
only the 0x2C InventoryEnter (user opens the inventory) ever delivered the full
inventory: `0x2C ack + SendStorageSnapshot925 (0xE7 box) + _activeZonePaintPending
→ RepaintActiveZone925` (equipment cells 0-16 AND potion quickslots 17-22 —
`RAKION_V925_INVENTORY_ACTIVE_SYNC=1` is already set). That is EXACTLY "things
only appear when I open the inventory" + "1 potion slot vs 6 in DB". The new
`LoginPrimeGate(object session)` head gate on `ScheduleCharSelectInventoryPrime`:
when dress >= 0 AND prime >= 0 it CLAIMS the call (original skip branch never
runs) and schedules a one-shot `System.Threading.Timer` at **dress + prime ms**
(250+1200 = 1450 ms with the user's env) whose callback re-checks eligibility
(Connected && Authenticated && ActiveCharId <= 0 && !InField — the user is still
at char-select) and reflection-invokes the internal `PrimeCharSelectInventory925()`
= the full 0x2C ack + 0xE7 storage + active-zone repaint WITHOUT opening the
inventory. Delays are read from the session type's static props
(`CharSelectDressDelayMs`/`CharSelectInventoryPrimeDelayMs`, i.e. the env vars),
env-parsed fallback mirrors both ParseDelay policies. Dress OFF → gate returns
false and the ORIGINAL prime path runs (unchanged). prime < 0 ("off") → original
skip preserved. No new INI keys; no servidor.ps1 change.

**Bug fixed — Apply's `< 8` gate silently dropped TUNNELED animation datagrams
(v1.5 production bug, found by this session's battery)**: tunneled 785 animation
changes are 5 or 7 bytes; in tunnel-mode production (ForceTunneling=1) they were
rejected by `Apply`'s length gate before TrackAnimations ever saw them — guard
ENTRY arming relied only on the 9-byte 783 sync. Lowered to `< 5` (the minimum
useful action shape); grip/bead/gate checks all use >= 14/19 anyway. FuncTest
feeds both wire formats through Apply.

**Where it lives now**: type `RakionServer.World.Network.AmyRoseEnhancer` —
41 methods / 58 fields + nested `EnhancerSettings`/`PrimeState`/`UserSnapshot`,
SIX hooks (3 relay + 3 gates; new gate methods are object-typed so the injected
`call` is type-safe from any declaring method). Settings unchanged (no new INI
keys). WhisperSystem/Log are reached via reflection by NAME (Type.GetType /
GetMethod) so the donor carries no compile-time refs to World/Common types.

**Verification ladder for v1.6 (all green, 2026-12-02)**:
1. Structural (`work/v16/Verify16`): fused type member/field name sets EQUAL the
   donor (41/58 + 3 nested); 13 constants incl. EBead/ESpawnBead/Defanged pinned;
   6 hooks at the documented indices (relay @131-134 semantics; TunnelingAll
   @34-37; TunnelingOne @45-48; three head-gates @0-3 with brfalse→orig0);
   `_settings` keeps the volatile CModReqd wrapper with the LOCAL nested leaf; no
   AmyRoseEnhancerLib AssemblyRef; assembly-ref rows identical to pristine.
2. DeepScan (work/v16/DeepScan): CLEAN (0 hits).
3. Functional battery (`work/v16/FuncTest16` + per-scenario runner, 9 scenarios
   in one process each because settings/reflection plans are cached): ALL PASS —
   grip-default (both wire formats 100→150, fan 0, defensive clone, negatives),
   bead-default (HP/AP x0.25 both formats, reflect frame op-87 [u16 54]+54B=56B
   total, other-victim passthrough), beadgate-default (fresh press passes,
   held-too-long defanged, AmyRose exempt), chat-buff (full report content:
   RECONOCIDO lines, guardia/parry/reflect/potions 6/6, whisper targets the
   asker), chat-negatives (normal text//buffalo boundary/null not claimed),
   prime-default (timer fires at dress+prime, InField skip, dress-off and
   prime-off not claimed, composed-delay timing), ini-repolayout/ini-env/
   real-config (INI matrix unchanged from v1.5).
4. Smoke boot (local MariaDB 11.8 on 3307, 127 tables, 4870 iteminfo):
   "World listo (ServerId=1)", 0 exceptions.
5. Live E2E (scripts/e2e_v16_udp.py): grip + PlayerDamage + EBead + ESpawnBead
   datagrams → 4x "datagrama 0x830C descartado de endpoint no autenticado",
   0 exceptions, process alive (the 5-byte anim + noise get dropped pre-parse by
   the relay's own validation — also without exceptions).

**Chat protocol knowledge (this session)**: client chat arrives as op 34
(channel) / op 71 (field/round); the text is a C-string (ASCII) that may be
"Name: message" — commands match at offset 0 OR after the colon+space
(WorldHandlers.TryExtractCommand). Server→client private replies:
`WhisperSystem(ClientSession, string)` (field chat with own seat if in a round,
else lobby channel chat). Server logging from the fused type:
`Type.GetType("RakionServer.Common.Log, RakionServer.Common")` + `Info/Ok(cat,
fmt, args)` by name (the donor carries no direct Common refs).

**Inventory sync knowledge (this session)**: char-select state sync = login
charlist 0x0C/0x0D + equipment per char (CharacterEquipment925Writer) + DRESS
(RAKION_V925_CHARSEL_DRESS_MS, paints zone cells < 17 at ~250 ms, 0xE7 parqueo +
0x31 moves) XOR PRIME (0x2C ack + 0xE7 snapshot + zone repaint incl. potions —
mutually exclusive in the ORIGINAL code). The v1.6 gate makes them sequential:
dress paints, then prime delivers the full inventory ~1.2 s later. Potion
quickslots = active-zone cells 17-22 (`ActiveZone925Frames`: 23 active cells,
PotionCellFirst=17; box = 120 cells; park cells 120-148). 0x2C/0x2D/0xB2 =
InventoryEnter/Leave/bag-sort ops. `_potionSlot: int[23]` on ClientSession
(private field) = the live quickslot state the /buff report reads.

## 7. Useful commands (this sandbox)

```bash
# dotnet SDK 9 installed at /home/z/.dotnet (export PATH=/home/z/.dotnet:$PATH
# and export DOTNET_ROOT=/home/z/.dotnet — the ilspycmd apphost needs it)
# ilspycmd install (the tools dir does NOT survive sandbox recycling):
#   dotnet tool install -g ilspycmd --version 8.2.0.7535
#   (latest needs SDK 10; run with DOTNET_ROLL_FORWARD=Major if it targets .NET 6)
# decompile:      ilspycmd -p -o out --nested-directories RakionWorldServer.dll
# run world:      RAKION_ITEMS925=<repo>/client-data/items.dat dotnet RakionWorldServer.dll
# mariadb (v1.6 session, Debian 13 sandbox): apt-get download mariadb-server-core
#   mariadb-client-core mariadb-common liburing2 libaio1t64 libncurses6 libtinfo6
#   (fetch the matching mariadb-server-core + mariadb-server from deb.debian.org
#   pool/main/m/mariadb if apt 404s) → dpkg -x all into work/mariadb10_root/rootfs
#   → ln -sfn usr/bin bin; ln -sfn usr/sbin sbin; ln -sfn usr/share share;
#   ln -sfn mariadb rootfs/usr/share/mysql (share files live under mariadb/);
#   ln -sf libaio.so.1t64 …/libaio.so.1
#   rootfs/usr/bin/mariadb-install-db --basedir=$PWD/rootfs
#     --datadir=$PWD/mariadb_data --auth-root-authentication-method=normal
#   start:  ( LD_LIBRARY_PATH=$PWD/rootfs/usr/lib/x86_64-linux-gnu \
#             rootfs/usr/sbin/mariadbd --basedir=$PWD/rootfs --datadir=$PWD/mariadb_data \
#             --socket=$PWD/mariadb_run/mariadb.sock --port=3307 \
#             --skip-grant-tables --skip-ssl > mariadbd.log 2>&1 & )
#   client: rootfs/usr/bin/mariadb --socket=$PWD/mariadb_run/mariadb.sock --skip-ssl -u root rakion
#   NOTE: the sandbox reaps background processes BETWEEN tool calls sometimes —
#   when in doubt, start mariadbd + import + smoke-boot the World in ONE command.
# wire test: send UDP datagram to 127.0.0.1:40709 (see §3.1 layout; route must be 1..4/6..7)
# IL dump:  work/tools/DumpIL (dnlib) — DumpIL <dll> <TypeFilter> <MethodFilter>
```

## 8. Open TODOs / next ideas

- [x] ~~v1.6 user ask: "/buff verification command in chat instead of blind
      testing"~~ — DONE (see §6.6 Feature C; works in channel AND in-round chat).
- [x] ~~v1.6 user ask: "inventory sync from server entry, not only when opening
      the inventory"~~ — DONE (see §6.6 Feature D; dress 250 ms → prime 1450 ms).
- [x] ~~v1.6: Apply's `< 8` gate dropped tunneled 5/7-byte 785 animation
      datagrams (v1.5 production bug)~~ — FIXED (`< 5`, see §6.6).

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
- [ ] In-game validation of v1.6 (both features): (a) after login, stay at
      char-select WITHOUT opening the inventory → world.log must show
      "[prime] inventario al entrar OK" at ~1.45 s and the client should show
      the items/potion slots; then type `/buff` in CHANNEL chat and in a
      ROUND (stage/duel) — the report lines must appear as chat lines (see
      §6.6 for the exact wording; with a moved character "Reconocimiento en
      ronda: SI ..."); (b) the potion count line must show 6/6 when the DB has
      6 quickslots filled. If /buff shows nothing, check that chat op 34/71
      reaches the server (moderation log lines) — the gate consumes ONLY
      /buff* commands.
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

v1.6 (current — under work/v16/; NOTE: the sandbox recycles wiped the v12-v15
harnesses — they were rebuilt this session from the git pristine + this CACHE):
- `work/v16/HelperSource/AmyRoseEnhancer.cs` + csproj — the v1.6 helper source
  (DONOR: compile Release → AmyRoseEnhancerLib.dll; no async/await, no lambdas/
  closures — only static methods + explicit state objects so the fusion stays
  state-machine-free; v1.5 behavior + ChatCommand/LoginPrimeGate/PrimeTimer/
  SnapshotUser/BuildStatusReport/Whisper/ReadCString/CommandNameMatches and the
  `< 8` → `< 5` fix in Apply).
- `work/v16/Patcher/Program.cs` — the REBUILT donor-agnostic fusion patcher
  (type shells FIRST so cross-references rebind, then fields/methods/bodies;
  foreign refs re-owned manually by name+scope identity; CorLibTypeSig mapped by
  element type; **copy MethodSig.GenParamCount — see LEARNING v1.6 lesson**;
  6 hook injections with anchor validation). Usage:
  `dotnet Patcher/bin/Release/net9.0/Patcher.dll <pristine> <donor> <out>`.
- `work/v16/Verify16` — structural verifier (donor-set comparison + 6 hooks +
  constants + volatile + no donor refs).
- `work/v16/DeepScan` — rebuilt exhaustive dead-scope scanner (0 hits = clean).
- `work/v16/FuncTest16/Program.cs` — the 9-scenario battery (one process per
  scenario; includes debug-apply + FirstChanceException tracing).
- `scripts/e2e_v16_udp.py` — live UDP E2E sender (grip/damage/EBead/ESpawnBead/
  5-byte tunneled anim/noise).
- `work/tools/DumpIL` — dnlib IL dumper used to re-derive + re-verify all hook
  anchors against BOTH the pristine and the shipped v1.5 DLL.
- `work/worldtest/` — smoke-boot dir (services/World copies + v1.6 DLL +
  worldserver.ini pointing at the local MariaDB 3307).
- The TRUE pristine (3,497,472 B) = `git show 3613034:services/World/
  RakionWorldServer.dll > RakionWorldServer.pristine.dll` (recoverable from git
  ANY time — never trust "the previous commit's DLL").

v1.5 (lost with the recycled sandbox — recover the donor by decompiling the
shipped v1.5 DLL's AmyRoseEnhancer type, as this session did for v1.6):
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
