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
