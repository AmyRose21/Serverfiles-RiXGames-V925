# CACHE.md — Rakion Server Knowledge Base (RiXGames V925)

> **Purpose**: This file is the persistent memory/cache of how this server works.
> Read this FIRST in any new session before touching anything. Keep it UPDATED
> every time you learn or change something. This file MUST always ship in the zip.

**Repository**: https://github.com/AmyRose21/Serverfiles-RiXGames-V925
**Last updated**: 2026-12-02 (v1.1 — repaired the incomplete type fusion, see §6.1)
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
1000-5000ms), 15516-20 Counter (type 13). Full doc in the Korean comment of
`client-data/xml/.../StageEffectEquipment.xml`. Client reads the same data via
`ReadStageEffectItemDataFromFile` (EntitiesMP.dll) from the .xfs inside the
client, so BOTH sides must match (DB + client XML).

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

## 6. The AmyRose grip buff (what was implemented — v1.1)

**Feature**: the character named in `[AmyRoseGrip] CharacterName` gets:
- **+50% grip range** (`MaximumDistance *= 1.5`) — attacker-authoritative: the
  victim validates with the boosted value, so the grip connects even under
  desync (this is the "puppet grip" effect: if it looked in range on AmyRose's
  screen, it lands).
- **Wider fan** (`Argument = FanCosine`, default 0.0 = ±90° cone; the default
  client cone is cos(45°)≈0.707). Lower = wider; -1 = 360°.
- **Vertical grip** works because the victim's distance check is already 3D and
  the fan at 0° cos accepts targets above the attacker (jump case).

**Where it lives**:
- Type `RakionServer.World.Network.GripRequestRewriter` FUSED inside
  `services/World/RakionWorldServer.dll` (public static `Apply(sender, packet)`).
- Hooked at: `UdpGameplay.RelayToField` (param rewrite), `WorldHandlers.
  Op_FieldGameTunnelingAll`, `WorldHandlers.Op_FieldGameTunnelingOne`.
- Rewriter internals (verified 2026-12-02 by decompilation + live reflection):
  `Apply` = gatekeeper (null → len≥30 → Enabled → CharName via
  `GetProperty("CharName")` reflection on the sender, compare with
  StringComparison 5 = OrdinalIgnoreCase; whole method wrapped in try/catch
  that returns the original packet on any failure); `Rewrite` = detects BOTH
  wire formats (full UDP: EventId@11/PayloadLen@15/len≥35; tunnel:
  EventId@6/PayloadLen@10), **defensive `Array.Clone()` before writing** (grip
  packets come back as a NEW array; the original buffer is never mutated),
  `IsFinite` + `> 0` guards before and after `MaxDistance *= DistanceMultiplier`,
  then writes `FanCosine` into `Argument`. Non-grip packets and other characters
  pass through with the SAME array reference, zero copies. Never throws.
- Settings: `[AmyRoseGrip]` section of `config/worldserver.ini`
  (`Enabled`, `CharacterName`, `DistanceMultiplier`, `FanCosine`).

**How settings are REALLY read (verified 2026-12-02 — important)**:
- The fused helper parses the INI ITSELF: `Path.Combine(
  Environment.CurrentDirectory, "worldserver.ini")` — **CWD only, no config/
  subfolder, no fallback paths**.
- servidor.ps1 starts every service with `WorkingDirectory = $Here` (repo
  root) → in production the helper does NOT find `config/worldserver.ini` →
  it silently runs on its **hardcoded defaults: Enabled=1, CharacterName=
  "AmyRose", DistanceMultiplier=1.5, FanCosine=0.0** — which today coincide
  with the INI values, so the buff works, but **editing `[AmyRoseGrip]` in
  config/worldserver.ini currently has NO effect** in production.
- The mini-parser is **section-agnostic and LAST-match-wins** (section headers
  `[...]` are skipped, not tracked; a later `Enabled=` in ANY section overrides
  an earlier one). In the shipped INI the last `Enabled=` is [Clan]'s `=1`, so
  the effective values still come out right today — but any later section
  reusing a key name would silently hijack the setting.
- `AllowVerticalGrip` in the INI is **documentation only** — NOT parsed by any
  code; vertical gripping comes from `FanCosine <= 0` (wide fan).
- Workaround today: put a `worldserver.ini` (or a copy with ONLY the
  `[AmyRoseGrip]` keys, to avoid key collisions) in the server's CWD.
  Proper fix (v1.2 TODO §8): section-aware parse + honor `RAKION_WORLD_INI`.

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

## 7. Useful commands (this sandbox)

```bash
# dotnet SDK 9+10 installed at /home/z/.dotnet (export PATH=/home/z/.dotnet:$PATH)
# ilspycmd: /home/z/.dotnet/tools/ilspycmd
# decompile:      ilspycmd -p -o out --nested-directories RakionWorldServer.dll
# run world:      RAKION_ITEMS925=<repo>/client-data/items.dat dotnet RakionWorldServer.dll
# mariadb (socket): work/mariadb_root/usr/bin/mariadb --socket=work/mariadb_run/mariadb.sock -u root rakion
# wire test: send UDP datagram to 127.0.0.1:40709 (see §3.1 layout; route must be 1..4/6..7)
```

## 8. Open TODOs / next ideas

- [ ] **v1.2 (recommended next)**: make `LoadSettings` section-aware
      (`[AmyRoseGrip]` only, first-match-wins) and honor `RAKION_WORLD_INI` /
      the INI-path argument, so `config/worldserver.ini` edits actually take
      effect in production (today the helper runs on hardcoded defaults —
      see §6 "How settings are REALLY read").
- [ ] Pearl (defense gem) 6s version for AmyRose (RECETA B in
      download/investigacion_mecanicas_rakion.sql §9): clone gem 15199 with
      `time_ms=6000, terms=1(on-hit)` in DB + client XML — needs client .xfs
      repack + MD5 approval (huellas-v925.txt) or EnforceMD5=0.
- [ ] Puppet-grip "teleport" variant (MaximumDistance=999) — one config value
      away; test how the victim anim looks at long range first.
- [x] ~~v1.0 fusion left dead signature references (buff dead in production)~~
      — FIXED in v1.1, see §6.1.

## 9. Reusable test assets (sandbox, not shipped)

- `scripts/verify_grip_patch.cs` — structural verifier (dnlib): fused type,
  hooks, constants, signature diagnosis, full IL dumps.
- `scripts/repair_grip_patch.cs` — the v1.1 signature-rebind repair patcher
  (`dotnet run -- <src.dll> <dst.dll>`; requires the dnlib project in
  work/verify/RepairPatch).
- `scripts/functest_grip.cs` — reflection battery: executes the real chain
  (Apply → get_Current → Rewrite) against the real DLL; both wire formats,
  negative cases, defaults-vs-INI scenarios; prints the loaded MD5.
- `scripts/deepscan_assembly.cs` — exhaustive dead-scope reference scanner
  (run it after ANY future dnlib patch; zero [HIT] = clean).
- `scripts/run_world_test*.sh` — detached World launcher for smoke/E2E boots
  (NOTE: do NOT use `setsid` in this sandbox — detached sessions get silently
  reaped ~15-40s in; use the plain `( cmd & )` subshell style instead).
- Portable MariaDB without root (work/mariadb10_root): `apt download` the debs
  → `dpkg -x` → symlink `bin`/`sbin`/`share/mysql` to the tarball layout →
  `mariadb-install-db` → `mariadbd --skip-grant-tables --port=3307` (client
  needs `--skip-ssl`; extract liburing2 + libaio1t64 (symlink
  `libaio.so.1` → `libaio.so.1t64`) + libncurses6 alongside; use the
  glibc-compatible Debian 12 build, not sid/trixie+1 ones).
