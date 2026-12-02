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
  DamageType)` (on hit → sends `EBead` id 0x019A0019=26961497 to the ATTACKER),
  `ESpawnBead` =26961498; event registry table in .data pairs (id, factory).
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
