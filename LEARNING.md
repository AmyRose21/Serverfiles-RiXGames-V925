# LEARNING.md — Session Memory (what worked, what failed, what I now know)

> **Purpose**: my long-term memory across sessions. Every session must APPEND
> what it learned (successes AND mistakes) so I never repeat a failure and I
> keep building on what works. This file MUST always ship in the zip.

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

## v1.6 — /buff chat verification + inventory prime at server entry + a REAL production bug found (2026-12-02)

### WHY
Fresh session (sandbox fully recycled — dotnet, tools, the whole work/ harness and
the portable MariaDB were GONE; only git + the repo survived). The user asked for:
(1) a chat command/signal to verify whether the buffs recognize the character IN
ROUNDS (stage/duel) instead of blind testing; (2) the inventory sync to happen at
server entry (not only when opening the inventory). Golden rules restated by the
user: always fetch, zip = ONLY modified files, re-analyze only recently-edited
files, keep CACHE.md + LEARNING.md (in English) updated and ALWAYS in the zip,
test to the maximum, learn about Rakion.

### WHAT WORKED (keep doing this)
1. **The CACHE.md golden-rule loop**: fresh-clone → read CACHE first → re-extract
   the pristine from `git show 3613034:services/World/...` → decompile the shipped
   v1.5 → rebuild the harness from the documented anchors. The cache alone made a
   from-zero session tractable (the patcher rebuild cost ~2h including all API
   discovery, not a day).
2. **DumpIL (dnlib) diffing pristine vs shipped-v1.5** re-derived every hook
   position empirically (relay insert BEFORE idx 131; TunnelingAll AFTER stloc.2@33
   → insert@34; TunnelingOne AFTER stloc.3@44 → insert@45) — no memory needed,
   the shipped DLL is its own documentation.
3. **Head-of-method gate pattern** for new hooks: `ldarg.0; call
   Gate(object); brfalse.s <original first instr>; ret` inserted at index 0 —
   object-typed gate params make the injected call valid from ANY declaring
   method, and dnlib's instruction-object branch references make insertion-at-0
   automatically safe for existing jumps.
4. **The NEW diagnostic command is itself a debugging tool**: the /buff report
   lines show live seat-table/anim/parry state — in the FuncTest battery the
   report made the missing-seat-table state obvious in one glance.
5. **AppDomain.FirstChanceException** caught the swallowed exception a silent
   try/catch was hiding (the "Method not found: MemoryExtensions.AsSpan" from the
   missing GenParamCount) — attach it EARLY when debugging reflection-invoked
   code with internal catches.
6. **Logging from fused code without compile-time refs**: resolve
   `Type.GetType("RakionServer.Common.Log, RakionServer.Common")` + GetMethod by
   name — keeps the donor free of World/Common references (DeepScan-clean by
   construction).
7. **Fake-type reflection tests must reuse ONE fake class per plan**: the fused
   type caches reflection plans by type — different fake classes per scenario in
   the SAME process would stale the cache. One class, many instances, works.

### WHAT FAILED (never do this again)
1. **Fusion lesson #3 — ALWAYS copy `MethodSig.GenParamCount`**: cloning a
   MethodSig with `new MethodSig(cc)` leaves GenParamCount=0, so every generic
   method reference (e.g. `MemoryExtensions.AsSpan<T>(T[], int)`) fails at JIT
   with "Method not found" — INSIDE silent try/catches it manifests as features
   being selectively dead (dictionary ops worked, ReadU16-based rewrites did
   not). Symptom fingerprint: "works when invoked directly, dead when invoked
   through the wrapper".
2. **A v1.5 production bug was hiding behind a length gate**: `Apply`'s
   `packet.Length < 8` rejected the TUNNELED 785 animation datagrams (5/7 B) —
   in ForceTunneling=1 production the guard ENTRY arming never saw them. The
   old battery tested TrackAnimations directly, bypassing the gate. RULE: test
   every feature THROUGH the top-level entry (Apply/ChatCommand/LoginPrimeGate),
   never only the internals.
3. **dnlib 4.4 API names cost an hour of compile cycles** (again): MethodDef
   has `.MethodSig` (typed) while `.Signature` is the base CallingConventionSig;
   GenericVar/GenericMVar (not ...Sig); MemberRef has `.Class`/`.IsFieldRef`/
   `.MethodSig`/`.FieldSig`; ParameterList is a derived view (add ParamDefs via
   `method.ParamDefs`, map instruction Parameter operands by index); TypeRefUser
   for nested types needs `ResolutionScope` set explicitly with a cast;
   ModuleDef has no `.AssemblyRefs` property (use GetAssemblyRefs() — and the
   WRITER adds new AssemblyRefUser rows automatically on write).
4. **MariaDB in the recycled sandbox**: apt 404'd on the indexed
   mariadb-server-core version — fetch the matching version directly from
   deb.debian.org pool. The share files install under `usr/share/mariadb` (not
   mysql) — symlink bin/sbin/share AND usr/share/mysql→mariadb in the extracted
   rootfs or install-db cannot find fill_help_tables.sql.
5. **Test-assert arithmetic again**: the reflect frame check counted [u16 54]
   +54 B body as "54B" — it is 56 total. Write assertions from the WIRE format
   table, not from a remembered number.

### RAKION-SPECIFIC KNOWLEDGE GAINED (full version in CACHE §6.6)
- Chat: op 34 channel / op 71 field(round) — text is an ASCII C-string,
  commands match at offset 0 OR after "Name:" (TryExtractCommand). Private
  server→player replies: `WorldServer.WhisperSystem` (field chat with own seat
  in-round, lobby ChannelChat otherwise).
- Inventory sync: login prime machinery (ScheduleCharSelectInventoryPrime →
  0x2C ack + 0xE7 snapshot + active-zone repaint incl. potion cells 17-22) was
  designed exactly for "sync without opening the inventory" but the ORIGINAL
  code skips it whenever the char-select dress is active — servidor.ps1 sets
  DRESS_MS=250, so prime never ran. v1.6 sequences them: dress at 250 ms →
  prime at dress+prime = 1450 ms.
- Potion quickslots = active-zone cells 17-22 of 23 (`_potionSlot: int[23]`
  on ClientSession); box = 120 cells; park = 120-148. /buff reports the live
  count — the direct diagnostic for the "1 open slot in client vs 6 in DB"
  mismatch.
- `ScheduleCharSelectInventoryPrime`'s IL starts with the dress check — the
  head-gate hook therefore changes the skip decision with 4 instructions and
  zero body rewriting.

### DELIVERED (v1.6)
- `services/World/RakionWorldServer.dll` — v1.6: AmyRoseEnhancer with
  ChatCommand (op 34 + 71 head gates) + LoginPrimeGate (head gate on
  ScheduleCharSelectInventoryPrime; one-shot Timer at dress+prime → internal
  PrimeCharSelectInventory925 via reflection) + the `<8`→`<5` Apply fix;
  41 methods / 58 fields + 3 nested (EnhancerSettings/PrimeState/UserSnapshot);
  6 hooks total; MD5 6503a5ac1c967d65679701db5f453047.
- No config changes needed (no new INI keys; env vars already set by
  servidor.ps1).
- `CACHE.md` (§5 anchors for all 6 hooks, §6.6, §7 MariaDB recipe, §8, §9) +
  this entry.
- Verification ladder ALL GREEN: Verify16 (donor sets + 6 hooks + 13 constants
  + volatile + no donor refs), DeepScan 0 hits, FuncTest16 9/9 scenarios,
  smoke boot "World listo" 0 exceptions (127-table MariaDB), live UDP E2E
  (grip + PlayerDamage + EBead + ESpawnBead all 0x830C-descartado, process
  alive).
- Zip carries ONLY: the DLL, CACHE.md, LEARNING.md.
