// =============================================================================
// RiXGM.dll  —  FASE 1 skeleton (GM-mode add-on for the RiXGames v925 client)
// -----------------------------------------------------------------------------
// Vehicle  : replaces Bin\Buddy2.dll (static import of rix.exe, verified S80).
//            rix.exe imports exactly ONE function from Buddy2.dll: CreateBuddy2.
//            The original is renamed to Buddy2_orig.dll and loaded at runtime.
// Layer    : client-side only. No game file is modified on disk. All patches
//            are VirtualProtect memory patches (same pattern as Raiber), so the
//            client fingerprint (MD5 over XFS files only, verified S80) does
//            NOT change.
// Author   : RiXGames GM tool — session S80.
// Build    : MSVC x86 (see build-msvc.bat). MinGW alternative uses RiXGM.def
//            forwarder mode (see build-mingw.bat).
// Fix S83 : C3865 — MSVC forbids __thiscall on free functions; the FASE 1
//            hook now uses the classic __fastcall trampoline (identical
//            x86 stack ABI: ECX=this, EDX=scratch, callee cleans args).
// Fix S84 : CRASH-ON-STARTUP ("se cierra de una") — root cause found in the
//            rix.exe SELF-INTEGRITY system (CMD5CheckSum): it MD5-hashes the
//            Bin\ DLLs + XFS files and calls MSVCR100!exit(1) SILENTLY when
//            something mismatches (verified call sites 0x426A91, 0x426AA8 +
//            the init/broker paths; the baked-in table even lists
//            Bin\Buddy2.dll with its expected MD5). Replacing Buddy2.dll
//            trips it. FIX: intercept exit(1)/_exit(1) through the SAME IAT
//            slots the checks use (0x5FEE98/0x5FED04), log the hit, and
//            RETURN — the caller's success path continues right after the
//            call. Normal exit(0) is honored (real shutdown). Guard is
//            build-verified (slot must equal GetProcAddress(MSVCR100)) and
//            installed in DllMain, BEFORE the exe entry point can run any
//            check. Kill-switch: RiXGM.ini [integrity] exit_guard=0.
// Fix S85 : user test "me saco apenas entre a la seleccion" — TWO root
//            causes, both RE-verified against the live log + the binary:
//            (1) the second check 0x43F2B0 (verdict 0x43DF00) MD5s 18 Bin
//            files and compares against the BAKED .rdata table — the baked
//            strings are swap-tuples-obfuscated (verified live: swap(
//            "A03A9A44...") == MD5(original Buddy2.dll) 30AA9AC4...). Our
//            DLL trips it -> exit(1). FIX: rewrite the 32 baked chars at
//            rix.exe VA 0x60136C with swap(MD5(our own file)), computed at
//            DllMain time — the check then passes HONESTLY, no exit at all.
//            (2) the S84 guard was __cdecl and RETURNED from a call site
//            compiled as noreturn (caller never cleans `push 1`): every
//            swallow left the stack 4 bytes short. The guards are now
//            __stdcall (ret 4) so a swallowed kill leaves the stack exactly
//            like the pass path. PLUS: buddy_orig is now loaded by FULL PATH
//            derived from our own module (bare-name LoadLibraryA searches
//            the EXE dir/CWD, NOT our folder — "buddy_orig MISSING" in every
//            run meant CreateBuddy2 fell back to the NULL stub -> the buddy
//            system is dead -> crash at the selection/lobby screen).
// FASE 2 (S86): the /rix COMMAND CONSOLE. Lines typed in the IN-MATCH chat
//            that start with the configurable prefix (RiXGM.ini [commands]
//            prefix, default "/rix") are parsed and executed CLIENT-SIDE
//            and swallowed (the original send is never called, the server
//            never sees them). Behaviour-compatible with the server: the
//            v925 world server's Op_FieldChat (opcode 71 — the exact
//            consumer of this chat path) silently DROPS every unknown
//            "/" line (IsSlashCommand), so "/rix ..." was never broadcast
//            anyway. Commands: help ver status echo announce f7 repeat log
//            reload macros m1-m5. Feedback goes through the same verified
//            SendChatDataInGame path as the F7 key, capped at 120 bytes
//            (the server DISCONNECTS code 128 any field chat of 129+
//            bytes — verified in Op_FieldChat). Client-side QoL only: this
//            console does NOT grant GM powers — the real GM commands are
//            validated server-side (user.Authority + [GM] Enabled +
//            AllowedIps; /observer /aviso /servidor /addbot work TODAY
//            from a GM account without any DLL).
// Fix S87 (v1.3-fase2b): "aparece en el log pero no en el juego" - ROOT
//            CAUSE FOUND BY FULL engine.dll RE: CNet::SendChatDataInGame
//            (char*,int) is TRANSMIT-ONLY. It packs [mySlot][flag][len]
//            [text] into a CNetMessage, relays it through the broker comm
//            interface (type 0x30E) when a server link exists, and/or UDP
//            P2P datagrams to every OTHER slot in state 3 - the loop
//            EXPLICITLY SKIPS THE SENDER'S OWN SLOT. Your own typed lines
//            are drawn by the rix.exe chat box itself, never by this
//            function. So the FASE-2 replies ("send-chat ok" in the log)
//            went out on the air and nobody drew them when testing alone.
//            FIX, two halves: (1) console replies are now printed LOCALLY
//            with the engine's own chat printer,
//            CSessionState::PrintChatMessage(mask, CTString&, CTString&)
//            - engine export, 'this' never read (verified), mask=0 = no
//            player-array walk; it fills cmd_strChatSender/cmd_strChat-
//            Message, runs the persistent cmd_cmdOnChat shell command if
//            one is registered, and CPrintF()s "sender: text" (white) to
//            the console - exactly what system messages do. (2) announce /
//            macros / repeat still TRANSMIT (flag=1, the value every real
//            line observed) and ALSO echo locally so the GM sees the TX.
//            /rix test walks every path once for field diagnostics.
//
// FASE 3 (S89, v1.5-fase3): /rix IN THE LOBBY AND ROOM + GM HOTKEYS.
//            Full RE of the rix.exe LOBBY TCP stack (this session):
//   * The lobby/world protocol lives INSIDE rix.exe (CRakionWorldNet):
//     rix.exe does NOT import SendChat@CNetworkLibrary for it. Wires:
//     send(0x477D60-broker) / recv(0x4686D0) / WS2_32 IAT send 0x5FF2A4,
//     recv 0x5FF2D4. The WORLD net object: pointer at 0x685320, vtable
//     0x600804 (installed by ctor 0x426570; the same object is also
//     stored at 0x68B698 as the UI/network handler).
//   * AES key + IV are built ON THE STACK at 0x45F5A1 (mov [ebp-0x24],
//     0x12a52a9f / 0x2aebe6b / 0x7ee8c1fc / 0x7dd52476 = the exact
//     v925 session key 9F 2A A5 12 ... 7D, IV 0xC47F) inside the net-init
//     0x45F570. Crypto: ctx1 at obj+0x22CF0 (both TX and RX), ctx2 at
//     obj+0x22CEC (key 807B0CDD..., IV 0x1A7C9 — set up, never used in
//     .text). Socket at obj+0x22CF4. seq u16 at obj+0x22CEA. Critical
//     sections at obj+0x22CF8 / +0x22D10.
//   * THE SENDER for every lobby op: 0x45F710 SendEncrypted(this, packet
//     [u16 opcode first], plainLen, seqMode, logFlag) ret 0x10 — builds
//     [op:2][seq:2][data], auto-advances seq += 3 saturating at >0xFDE8
//     (EXACTLY the server rule), AES-chunks it, wraps
//     [u16 totalLen=cipherLen+3][u8 H3=logFlag byte][cipher] and queues
//     it into the ring at obj+0xECE6 (0xA000 bytes, wIdx +0x22CE8,
//     rIdx +0x22CE6); the flusher 0x45F320 (send loop) ships it.
//   * 197+ rix.exe call sites of SendEncrypted — the opcode wrappers.
//     OUR TWO: 0x460DF0 SendChannelChat(this, const char* text) — opcode
//     34, called by the CHANNEL chat UI (dispatcher 0x4090AC: CTString
//     copy, truncate 0x80); 0x462090 SendFieldChatTCP(this, text) —
//     opcode 71, the ROOM chat (dispatcher 0x409130). Both thiscall,
//     ret 4, IDENTICAL prologue "55 8B EC B8 04 20 00 00" (push ebp;
//     mov ebp,esp; mov eax,0x2004; call __chkstk).
//   * RX: recv thread 0x4686D0 -> decrypt (0x45DB90, ctx +0x22CF0) ->
//     Huffman decompress (0x45E640, ctx 0x6936D0) -> node {u16 code,
//     u16 len, char data[0x2000], node* next@+0x2004} -> queue head/
//     tail at obj+0xACDC/+0xACE0 under CS obj+0x22CF8. Main-thread pump
//     0x470EA0 dequeues and calls 0x46F850 Dispatch(code, data, len)
//     -> jump table at 0x470930 (codes 0xD..0x267).
//   * DISPLAY handlers (all methods of the SAME handler object 0x68B698,
//     state-gated = they NO-OP outside their screen, so they are safe):
//       code 34 -> 0x463370 -> vt[+0x200]  (u8 channelSlot, u8 flag,
//                   char* text) ret 0xC  = channel chat line (slot 0 =
//                   plain line, NO name lookup — verified at 0x40D500).
//       code 99 -> 0x463EA0 -> vt[+0x300]  (char* prefix, char* text)
//                   = "[GM]"-style notice line.
//       code 71 -> 0x463A50 -> vt[+0x290]  (u8 seat, char* text) ret 8
//                   = room chat line (seat -> player name lookup, state
//                   0x1F = room screen; vt = 0x4246B0).
//   * IMPLEMENTATION, zero new protocol code: we DETOUR the two chat
//     senders (8-byte prologue steal + E9 jmp + trampoline — the exact
//     technique proven in the entitiesmp sessions, now from a DLL):
//     /rix lines are swallowed client-side, everything else passes
//     through untouched. GM hotkeys and /rix announce INJECT by calling
//     the senders ourselves (the game then handles seq/crypto/H3/socket
//     with its own code — no wire crafting at all, no seq desync
//     possible). Lobby/room REPLIES are drawn with the vt display
//     methods (from the UI thread via the detour) or by injecting a
//     fake RX node into the queue (from the hotkey thread — the game
//     thread pumps and displays it, thread-safe by design).
//   * Server cross-check (our decomp): Op_ChannelChat (34) requires
//     Status==2 else SILENT return (safe to call anywhere); Op_FieldChat
//     (71) requires InField && FieldSecondary else Disconnect(126) —
//     the room UI itself sends op 71, so it is valid in-room; we only
//     route it there (auto-detect: IsGamePlaying -> in-match UDP path;
//     last seen chat context otherwise; per-key where= override).
//
// Fix S88 (v1.4-fase2c): the S87 replies still do not show ("aqui esta" log:
//            "local-print ok" 4x, chat box silent). FULL display-path RE:
//            the Rakion in-match chat box IS the SeriousEngine console
//            mirror — gamemp.dll's ChatWindow (a csComponent subclass of
//            UIToolKit) draws CON_GetLastLine(i) lines with CDrawPort::
//            PutText (render 0x1000CAA0 + the fading 0x1000D0A0 + the
//            "Croteam Messenger" MP HUD 0x1001C440). Chat lines reach it
//            through CPrintF -> _pConsole->AddString. CRITICAL FIND:
//            CPrintF is a NO-OP while the engine global _pConsole is NULL
//            (checked at engine+0x2DDE3; the console API functions all
//            null-guard: CON_GetLastLine returns "", NumberOfLinesAfter
//            returns 0), so "no crash + no display" is exactly a NULL
//            console. The engine DOES create the console at init
//            (write to _pConsole at engine+0x920C) — so v1.4 MEASURES the
//            live state instead of guessing: _pConsole (exported global),
//            CON_NumberOfLinesAfter(3600), CON_GetLastLine(0..1) content,
//            and the shell symbol cmd_cmdOnChat (engine+0x33184C, the
//            persistent OnChat command PCM executes — if the UIToolKit
//            chat registered one, we SEE it in the log). Every local print
//            now VERIFIES itself: after PCM we read the console back and
//            log whether our line landed ("local-print verify"). /rix test
//            adds TWO more visible routes: direct CPrintF and the engine's
//            own InfoMessage() — RE'd as CPrintF + MessageBoxA(NULL, text,
//            Translate("ETRSInformation"), 0x12040) — a real WINDOWS POPUP
//            that cannot hide behind the renderer. New /rix con dumps the
//            last 6 console lines. The hook now also logs the RETURN
//            ADDRESS of every ingame-chat caller (the chat-box send site
//            vs the golem-mode strategy sites in rix.exe — tells us who
//            is really talking).
//
// -----------------------------------------------------------------------------
// FASE 4 (S90, v1.6-fase4): THE GM PANEL - a trainer-style GUI.
//
// WHAT: an always-on-top Win32 window owned by our own thread (no D3D hook,
// zero renderer risk: it does not touch the game surface at all). Toggle
// with INSERT (configurable, [panel] toggle_key) or /rix panel. Every
// button routes a text through RixSendTextWhere(line, "auto") - the SAME
// proven injection the FASE 3 GM hotkeys use (the game's own sender
// builds seq/AES/H3/socket: seq desync impossible by construction).
//
// SERVER TRUTH (v925 decomp, cross-checked this session - do not guess
// above it): the world server's chat parser ONLY knows these "/"
// commands: /observer /observador /spectator (IsGm), /avanzar (class
// advance), /aviso <t> (Authority>=2), /servidor <t> (Authority>=3),
// /roominfo <id>, /addbot [n][facil|normal|dificil]. There is NO
// /kick, /ban, /mute or "no creatures" command by chat: kick is the
// room-MASTER op 64 (the room UI's own button, by seat), ban is a
// web-panel/DB operation. The moderation buttons therefore ship with
// EMPTY templates ([panel] kick=, ban=, ... - %s = the target field)
// so the panel is READY for them the day the server grows them; every
// template is user-editable so any button can send any command today.
//
// ARCHITECTURE (answers the user's doubt, 2026-12-07): negative-effect
// commands (ban/kick/restrict) are executed by the SERVER against the
// target's connection - the target needs NO DLL of any kind. Our DLL
// is only the remote control that types the order. The real gate is
// the GM authority of YOUR account (user.Authority + [GM] Enabled +
// AllowedIPs, server-side, unchanged). No client DLL can ever force
// another player's client directly - everything goes through the
// server. (What WOULD need code on the other clients: purely local
// visual effects. What needs SERVER work: any restriction that does
// not exist as a command yet - e.g. "cannot summon creatures".)
//
// THREAD MODEL: the panel thread never paints game UI (same rule as
// the hotkey thread); sends go through the original sender entries
// (SEH-guarded, socket-gated) exactly like FASE 3 gmkeys. Display
// feedback stays in the panel itself (status line) + RiXGM.log.
// -----------------------------------------------------------------------------

// -----------------------------------------------------------------------------
// FASE 5 (S91, v1.7-fase5): CREATURES FROM THE PANEL + the announce fix.
//
// CREATURE ENGINE (all RE'd this session, see the s91 scripts + the
// memory notes):
//   * The retail summon render path (rix.exe 0x4127D0/0x412B10, the
//     vt[166]/vt[167] field-state handlers) proves the full recipe:
//       CSessionState* session = *(CNetworkLibrary* + 0x24)   // via _pNetwork
//       CTString cls   = GetCreatureStr(slot)                 // entitiesmp
//       CEntity*  ent  = CreateEventCreature(session,         // engine
//                                           CPlacement3D&, cls&)
//       if (ent) { CNetMessage m; ent->vt[1](&m);              // serialize
//                  SendToOtherClientReliable(CNet, 0x309, &m); }
//     ...which is EXACTLY what entitiesmp's master-golem spawner runs
//     (0x3513032D..0x351303C5): we mirror retail byte for byte, so the
//     peers re-create the creature with the game's own code.
//   * Broadcast transport: SendToOtherClientReliable@CNet (0x36117910) is
//     dual-mode (server relay via the broker, or P2P UDP per slot) and
//     opcode 0x309 is in the special set {0x306..0x309} that is ALWAYS
//     delivered (even without direct P2P connections). The v925 server
//     relay (UdpGameplay.RelayToField) validates ONLY the source seat
//     and a rate limit - NO creature payload validation. => a client-side
//     summon is replicated to every client, no server change needed.
//   * Creature id semantics: the wire carries the ITEM id (0x1F40+slot);
//     GetCreatureStr takes the SLOT (fn1: sub ecx,0x1F40 before the call).
//     CNetMessage = 0x3F0 bytes (ctor only zeroes [this+0x3EA], dtor is a
//     no-op - we heap-allocate 0x400 and free it, no leak, no guess).
//   * This bypasses EVERY summon gate (no-cell rounds, cell points,
//     creature count limit) because we never touch the summon key path -
//     we speak the spawn event itself. "Limit 3" becomes a config cap
//     ([creatures] max, default 3) instead of an engine limit.
//   * THREAD RULE: entity creation must run on the GAME thread. Three
//     entry funnels, all game-thread by construction:
//       1. "/rix spawn <slot> [n]" typed in any game chat (the S89
//          detours run on the game thread);
//       2. the panel button / F10 hotkey queue a request and the RX-PUMP
//          DETOUR (0x470EA0, called once per frame from the main loop at
//          rix.exe:0x59924B - S89-verified main thread) drains it on the
//          next frame. The pump detour uses the same 8-byte-steal +
//          sig-gate + restore discipline as the chat detours; the stolen
//          bytes (mov eax,[0x685320]; push edi; xor edi,edi) are position
//          independent, so the trampoline is safe exactly like S89.
//       3. The result text travels back to the panel through a CS-guarded
//          buffer polled by WM_TIMER (no cross-thread UI calls).
//
// THE ANNOUNCE FIX (user report S91: "anuncio y m1-4 no funcionan"): root
// causes found: (a) plain-text panel sends are INVISIBLE to the sender
// (in-match chat is transmit-only per S87; in channel/room your own line
// only comes back through the server echo) and (b) the v925 world server
// runs a ChatModerationEngine over every NON-slash line (defaults:
// Burst=5/5s, RepeatLimit=3/10s, AutoMute=30s - WorldConfig.ChatConfig;
// slash commands are intercepted BEFORE moderation, which is why the GM
// buttons visibly worked while the plain-text macros vanished during
// repeated testing). Fixes shipped:
//   * "Anuncio" is now a real announcement: template [panel] anuncio=
//     /aviso %s by default (the [GM] notice the user already validated).
//   * Every panel plain-text send queues a code-99 RX notice node
//     ("[GM] <line>") - the vt[192] notice path is state-GATE-FREE (only
//     checks the handler object exists), so the GM sees what went out in
//     ANY context; that display route is thread-safe by design (same RX
//     queue the hotkey thread already uses).
//   * Repeat guard: re-sending the identical line within 10s warns in the
//     panel status ("[Chat] RepeatLimit puede comerla").
//   * m4/m5 ship with real texts (they were empty = "dead buttons").
//   * LEEME documents the worldserver.ini [Chat] knobs for the user's
//     own server (Enabled/Burst/RepeatLimit/...).
// -----------------------------------------------------------------------------

// VERIFIED FACTS BAKED INTO THIS FILE (session S80, client rix.exe MD5
// BAE5928C657CC4BC2A41E88FFC85C94F, engine.dll AE5791BC..., entitiesmp v48
// AAAE85AA...):
//   * rix.exe image base      = 0x00400000 (32-bit, .text RVA 0x1000)
//   * rix.exe IAT slots (absolute VAs):
//       CreateBuddy2            (buddy2.dll)     @ 0x5FE010
//       RecvData@CNet           (engine.dll)     @ 0x5FE060
//       SendChatDataInGame@CNet (engine.dll)     @ 0x5FE094   <-- FASE1 hook
//       CreateEventCreature@CSessionState        @ 0x5FE4E8   (FASE 4)
//       SendToOtherClientReliable@CNet           @ 0x5FE4EC   (FASE 4)
//       IsObserver@FieldInfo    (engine.dll)     @ 0x5FE5A0
//       _pNetwork global         (engine.dll)    @ 0x5FE57C   (IAT slot of the
//                                    imported DATA symbol ?_pNetwork@@3...)
//   * engine.dll exports by NAME (version-safe, use GetProcAddress):
//       ?SendChatDataInGame@CNet@@QAEXPADH@Z        (void thiscall (char*,int))
//       ?SendChat@CNetworkLibrary@@QAEXKKABVCTString@@@Z   (FASE 3, lobby)
//       ??0CTString@@QAE@PBD@Z                     (CTString(const char*))
//       ??1CTString@@QAE@XZ?                        (dtor, if exported)
//       ?_pNetwork@@3PAVCNetworkLibrary@@A          (CNetworkLibrary* global)
//       ?g_Field_Info@@3VFieldInfo@@A               (FieldInfo global)
//       ?CreateEventCreature@CSessionState@@QAEPAVCEntity@@AAVCPlacement3D@@VCTString@@@Z
//   * CNet instance = *(CNetworkLibrary*)_pNetwork + 0x119C (embedded member;
//     verified at the SendChatDataInGame call site rix.exe:0x59739C).
// =============================================================================

// silence CRT deprecation noise at /W4 (fopen/strncpy) — warnings, not
// errors, but a clean build makes REAL warnings visible
#define _CRT_SECURE_NO_WARNINGS 1

#include <windows.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstdlib>       // strtol (FASE 2 /rix repeat)

// linker-provided module base (works in MSVC and MinGW)
extern "C" IMAGE_DOS_HEADER __ImageBase;

// vs2010-era CRT has no C99 snprintf/vsnprintf
#if defined(_MSC_VER) && _MSC_VER < 1900
#define snprintf  _snprintf
#define vsnprintf _vsnprintf
#endif

// Calling conventions for the CNet thiscall API (x86):
//  * RIX_THISCALL — FUNCTION POINTER TYPES ONLY (resolved originals).
//    MSVC forbids __thiscall on free function DEFINITIONS (error C3865:
//    "'__thiscall': can only be used on native member functions" — found
//    by the user's VS 2026 v145, S83), but it is LEGAL on function
//    pointers since VS2015. Line 91 compiles clean for exactly that reason.
//  * RIX_HOOKCC — our HOOK (free) functions: the classic __fastcall
//    trampoline with a dummy 2nd parameter. ABI identical to __thiscall
//    on x86: ECX = this (fastcall arg 1), EDX = scratch (fastcall arg 2,
//    thiscall callers never set it — dummy), real args on the stack, and
//    the CALLEE cleans them (thiscall AND fastcall are both callee-cleanup
//    of stack args, e.g. "ret 8" here). Works the same on MSVC and MinGW.
#if defined(_MSC_VER)
#define RIX_THISCALL __thiscall
#define RIX_HOOKCC   __fastcall
#else
#define RIX_THISCALL __attribute__((thiscall))
#define RIX_HOOKCC   __attribute__((fastcall))
#endif

// S88: return-address capture for the chat hook (caller-site diagnostics —
// the rix.exe chat-box send site vs the golem-mode strategy sites).
#if defined(_MSC_VER)
#include <intrin.h>
#pragma intrinsic(_ReturnAddress)
#define RIX_RETADDR() _ReturnAddress()
#else
#define RIX_RETADDR() __builtin_return_address(0)
#endif

// -----------------------------------------------------------------------------
// Module identity
// -----------------------------------------------------------------------------
#define RIXGM_NAME     "RiXGM"
#define RIXGM_VERSION  "2.3-fase10"
#define RIXGM_INI      "RiXGM.ini"
#define RIXGM_LOG      "RiXGM.log"
#define BUDDY_ORIG_DLL "Buddy2_orig.dll"

// --- rix.exe facts (see header comment). RVAs are VA - 0x400000. -------------
static const DWORD kRixImageBase = 0x00400000;
static const DWORD kIAT_SendChatDataInGame = 0x5FE094;  // absolute VA
static const DWORD kIAT_RecvData            = 0x5FE060;
static const DWORD kIAT_CreateEventCreature = 0x5FE4E8;
static const DWORD kIAT_IsObserverFieldInfo  = 0x5FE5A0;
static const DWORD kIAT_pNetworkSlot         = 0x5FE57C;
// S84: the silent-kill slots (imported from MSVCR100.dll by rix.exe).
static const DWORD kIAT_exit                = 0x5FEE98;   // exit
static const DWORD kIAT_uexit               = 0x5FED04;   // _exit

// --- FASE 3 (S89): the rix.exe LOBBY chat internals (all RE'd this session,
// see the FASE 3 header block). Absolute VAs, base 0x400000 like the rest. ---
// The two chat senders we detour. Both thiscall(this, const char* text)
// ret 4, identical 8-byte prologue (push ebp; mov ebp,esp; mov eax,0x2004;
// [call __chkstk stays in place]). The stolen bytes are position-
// independent, so the trampoline is a verbatim copy + jmp back.
static const DWORD kRixFn_SendChannelChat  = 0x460DF0;  // op 34, channel
static const DWORD kRixFn_SendFieldChatTCP = 0x462090;  // op 71, room
static const BYTE  kSigChatSender[8] = { 0x55, 0x8B, 0xEC, 0xB8,
                                         0x04, 0x20, 0x00, 0x00 };
// The world-net object (CRakionWorldNet). 0x685320 holds the pointer; the
// net-init 0x45F570 also stores the SAME object into 0x68B698 (the
// UI/network handler). obj+0x22CF4 = socket, obj+0x22CEA = seq,
// obj+0x22CF8 = RX critical section, obj+0xACDC/+0xACE0 = RX frame queue.
static const DWORD kRixWorldNetPtr   = 0x685320;
static const DWORD kRixHandlerObjPtr  = 0x68B698;
static const DWORD kRixVtableVA       = 0x600804;  // vtable the ctor installs
// vtable slots of the handler object (state-gated display methods):
static const DWORD kVtOff_ChannelLine = 0x200;    // (u8 slot, u8 flag, char* text) ret 0xC
static const DWORD kVtOff_RoomLine    = 0x290;    // (u8 seat, char* text) ret 8
// RX frame node the recv thread allocates (0x2008 bytes) and the main-
// thread pump 0x470EA0 dequeues: {u16 code; u16 len; char data[0x2000];
// node* next;} — next at +0x2004, queue head/tail obj+0xACDC/+0xACE0.
static const DWORD kWorldOff_RxHead   = 0xACDC;
static const DWORD kWorldOff_RxTail   = 0xACE0;
static const DWORD kWorldOff_CryptoCs = 0x22CF8;
static const DWORD kWorldOff_Socket   = 0x22CF4;
// FASE 3 server-chat codes (LobbyFrames.cs, our server decomp):
//   34 = ChannelChat broadcast [u8 channelSlot][u8 0][text][0]
static const WORD  kLobbyCode_ChannelChat = 34;
// S85: the baked integrity table slot for Bin\Buddy2.dll (rix.exe .rdata).
// Layout (verified by disassembly): 32 obfuscated hex chars at 0x60136C,
// 4 pad zeros, then the path string "Bin\Buddy2.dll" at 0x601390. The
// checker's expected value = swapTuples(baked) — verified live against the
// user's original DLL (swap("A03A9A44...") == 30AA9AC4468CC32F756593470A5D4A5C).
static const DWORD kRixBuddy2HashVA = 0x60136C;   // absolute VA (base 0x400000)
static const DWORD kRixBuddy2PathVA = 0x601390;   // "Bin\Buddy2.dll" + NUL
static const char* kRixBakedBuddy2  = "A03A9A44CC8623C57F9567435A0A4D5C";

// Mangled export names (engine.dll) resolved by name at runtime.
static const char* kSymSendChatDataInGame =
    "?SendChatDataInGame@CNet@@QAEXPADH@Z";
static const char* kSymSendChat =
    "?SendChat@CNetworkLibrary@@QAEXKKABVCTString@@@Z";
static const char* kSymCTStringFromChar = "??0CTString@@QAE@PBD@Z";
static const char* kSymCTStringDtor      = "??1CTString@@QAE@XZ";
static const char* kSym_pNetwork         = "?_pNetwork@@3PAVCNetworkLibrary@@A";
static const char* kSym_g_FieldInfo       = "?g_Field_Info@@3VFieldInfo@@A";
static const char* kSymCreateEventCreature =
    "?CreateEventCreature@CSessionState@@QAEPAVCEntity@@AAVCPlacement3D@@VCTString@@@Z";
static const char* kSymIsObserverFieldInfo = "?IsObserver@FieldInfo@@QAEHE@Z";
// S87: the LOCAL display pair (see the S87 header note).
static const char* kSymPrintChatMessage =
    "?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z";
static const char* kSymCPrintF = "?CPrintF@@YAXPBDZZ";
// S88: the console/display diagnostics (see the S88 header note).
static const char* kSym_pConsole          = "?_pConsole@@3PAVCConsole@@A";
static const char* kSymCONGetLastLine     = "?CON_GetLastLine@@YA?AVCTString@@J@Z";
static const char* kSymCONNumberOfLinesAfter =
    "?CON_NumberOfLinesAfter@@YAJM@Z";
static const char* kSymInfoMessage        = "?InfoMessage@@YAXPBDZZ";
static const char* kSymWarningMessage     = "?WarningMessage@@YAXPBDZZ";
// FASE 3 (S89): in-match auto-detection for the GM hotkeys (both exported
// by engine.dll; rix.exe imports them at 0x5FE598/0x5FE18C — names from
// its import table, resolved here by GetProcAddress as always).
static const char* kSymGetGlobalFieldInfo = "?GetGlobalFieldInfo@@YAPAVFieldInfo@@XZ";
static const char* kSymIsGamePlaying     = "?IsGamePlaying@FieldInfo@@QAEHXZ";
static const char* kSymGetMySlotNumber   = "?GetMySlotNumber@FieldInfo@@QAEEXZ";
// FASE 5 (S91): the creature engine API. Engine symbols + the one
// entitiesmp symbol (GetCreatureStr: cdecl, CTString by value -> the
// hidden sret pointer is the first parameter, exactly like
// CON_GetLastLine; it CTString-constructs into our buffer and we dtor it).
static const char* kSymSendOtherReliable =
    "?SendToOtherClientReliable@CNet@@QAEXGAAVCNetMessage@@@Z";
static const char* kSymNetMsgCtor = "??0CNetMessage@@QAE@XZ";
static const char* kSymNetMsgDtor = "??1CNetMessage@@QAE@XZ";
static const char* kSymGetPlacement =
    "?GetPlacement@CEntity@@QBEABVCPlacement3D@@XZ";
static const char* kSymGetPlayerField =
    "?GetPlayer@FieldInfo@@QAEPAVCEntity@@E@Z";
static const char* kSymGetCreatureStr = "?GetCreatureStr@@YA?AVCTString@@K@Z";
// FASE 5 (S91): the RX pump we detour as the game-thread heartbeat.
// Called once per frame from the main loop (rix.exe:0x59924B), plain
// cdecl void(void), 8-byte prologue that is position independent:
//   A1 20 85 68 00   mov eax, [0x685320]   (the world-net object ptr)
//   57               push edi              (part of the original prologue)
//   33 FF            xor edi, edi
// The trampoline re-executes those 8 bytes and tail-jumps to fn+8, so the
// original epilogue's `pop edi` still finds its dword - identical stack
// discipline to the S89 chat detours (hook -> call tramp -> fn+8 -> ret).
static const DWORD kRixFn_RxPump = 0x470EA0;
static const BYTE  kSigRxPump[8] = { 0xA1, 0x20, 0x53, 0x68, 0x00,
                                     0x57, 0x33, 0xFF };
// FASE 5: the creature-event broadcast opcode (the retail golem spawner
// sends exactly this; 0x309 is in the engine's always-delivered set
// {0x306..0x309} - server relay OR P2P UDP, both handled by the game).
static const WORD  kNetCode_CreatureEvent = 0x309;
// S92: the client's own op-64 ROOM-KICK sender (rix.exe 0x461D90, mapped
// this session): thiscall(this=world-net obj, u8 seat) ret 4. It builds
// the [word 0x40][seat] frame and hands it to the shared frame sender
// 0x45F710 - the SAME path the vanilla room UI walks when the master
// kicks a seat (0x461DC7: mov ecx,0x40; push 3; word store; byte
// [ebp-0x2002]=seat; call 0x45F710). Server side (WorldServer decomp,
// ClientSession.cs): opcode 64 -> HandleRoomKick(data), data[0]=seat,
// TryKickFieldMember = MASTER-ONLY, Status==2 (in room). Same 8-byte
// prologue family as the chat senders -> kSigChatSender gates it too.
static const DWORD kRixFn_SendRoomKick = 0x461D90;
// FASE 5: CNetMessage is 0x3F0 bytes (ctor writes only [this+0x3EA]; the
// dtor is a no-op `ret`). We allocate 0x400 for alignment safety.
static const DWORD kCbNetMessage = 0x3F0;
// FASE 5: CSessionState lives at *(CNetworkLibrary + 0x24) - proven by
// BOTH retail CreateEventCreature call sites (rix.exe 0x412A0C, 0x412D75
// and entitiesmp 0x35130365).
static const DWORD kNetOff_SessionState = 0x24;
// FASE 5: my own FieldInfo slot byte (S87-proven offset of mySlot).
static const DWORD kFieldOff_MySlot = 0x75E6;
// S95 (fase 7a): FieldInfo room-state offsets, proven against the binaries
// this session (see memory/DICCIONARIO-SUMMON §12 for the full derivation):
//   +0x131 GAMETYPE  (room MODE: 1 Golem 2 DM 3 TDM 4 Boss 7 STAGE 9 Zombie;
//                     writers rix 0x42BD01 stage / 0x42C819 join / parser
//                     0x417BD0 record[256]; every engine writer pairs it
//                     with [+0x138]=1)
//   +0x139 byte 0   = room KIND (op-65 record[257], the first byte of the
//                     flags dword; server enum RoomRuleOptions925:
//                     1 basic, 2 super (Super Mode), 3 friendship)
//   +0x132 Rounds   (op-65 record[252])
static const DWORD kFieldOff_GameType = 0x131;
static const DWORD kFieldOff_Rounds   = 0x132;
static const DWORD kFieldOff_Kind     = 0x139;
static const DWORD kFieldOff_FlagsHi  = 0x138;
// S95: the room-UI state object global in rix.exe (the [0x6AA49C] singleton
// the join/create handlers and the S93 dialog-reset site all use) and the
// creature-limit byte inside it (dlg+0x45A9, lang 2039 "Creature Limit(0~3)").
// Host-base gated like room_limit3 (absolute VA embedded).
static const DWORD kRixGlobal_RoomUi  = 0x6AA49C;
static const DWORD kRoomUiOff_Limit   = 0x45A9;
//
// S96 (fase 7b): the FULL room record lives INSIDE the room-UI object at
// +0x44A4 (proven: the start-game path rix.exe 0x42AB5F does
// `esi = [0x6AA49C]+0x44A4; rep movsd 0x41 dwords` into FieldInfo+0x34 and
// the OK/apply handler 0x55A1A8 copies the same area into the CreateRoom
// packet). record[i] = roomUI+0x44A4+i:
//   [254] Rounds, [255:2] Duration, [257] Frag,
//   [258] MinLevel, [259] MaxLevel (level limit! the join gate reads the
//         browser copy of exactly these two),
//   [260] Kind (byte 0 of the dword at +0x45A8),
//   [261] Creature limit   = +0x45A9 (lang 2039),
//   [262] "No Summon"      = +0x45AA (the forbid-creature checkbox packed
//         in the same dword; FI mirror +0x13B),
//   [263] "No Potion"      = +0x45AB (lang 1181; FI mirror +0x13C),
//   [264] "No Adv Weapons" = +0x45AC (lang 2044; FI mirror +0x13D),
//   [265] "No Random Potion" = +0x45AD (lang 1680; FI mirror +0x13E).
// The start-game copy (0x42AB81..0x42ABA6) mirrors the dwords into FI:
// FI+0x139..0x13C = records[260..263], FI+0x13D..0x140 = records[264..267],
// FI+0x136/+0x137 = MinLevel/MaxLevel (the 260-byte rep movsd).
// NOTE (honest, RE'd): the RiX server's TryParseV925 stops at record[260] -
// the tail [261..265] is stored locally and sent in the CreateRoom packet
// but the server never models it; these switches change the GM's own room
// UI state + FieldInfo (and whatever a future server build reads).
static const DWORD kRoomUiOff_Record  = 0x44A4;
static const DWORD kRoomRec_Rounds    = 0x45A2 - 0x44A4;  // [254]
static const DWORD kRoomRec_MinLevel  = 0x45A6 - 0x44A4;  // [258]
static const DWORD kRoomRec_MaxLevel  = 0x45A7 - 0x44A4;  // [259]
static const DWORD kRoomRec_Kind      = 0x45A8 - 0x44A4;  // [260]
static const DWORD kRoomRec_NoSummon  = 0x45AA - 0x44A4;  // [262]
static const DWORD kRoomRec_NoPotion  = 0x45AB - 0x44A4;  // [263]
static const DWORD kRoomRec_NoAdvW    = 0x45AC - 0x44A4;  // [264]
static const DWORD kRoomRec_NoRandom  = 0x45AD - 0x44A4;  // [265]
// FI mirrors of the option bytes (start-game copy 0x42AB7C..0x42ABA6):
static const DWORD kFieldOff_MinLevel = 0x136;   // = record[258]
static const DWORD kFieldOff_MaxLevel = 0x137;   // = record[259]
static const DWORD kFieldOff_LimitFi  = 0x13A;   // = record[261]
static const DWORD kFieldOff_NoSummon = 0x13B;   // = record[262]
static const DWORD kFieldOff_NoPotion = 0x13C;   // = record[263]
static const DWORD kFieldOff_NoAdvW   = 0x13D;   // = record[264]
static const DWORD kFieldOff_NoRandom = 0x13E;   // = record[265]

// --- thiscall helpers (x86) ----------------------------------------------------
typedef void (RIX_THISCALL *PFN_SendChatDataInGame)(void* self, char* text, int flag);

// FASE 5 (S91) creature engine signatures (all thiscall except
// GetCreatureStr which is cdecl-with-sret like CON_GetLastLine):
//   CreateEventCreature@CSessionState: thiscall(this, CPlacement3D&,
//   CTString&) -> CEntity*, ret 0xC (callee cleans the two refs).
typedef void* (RIX_THISCALL *PFN_CreateEventCreature)(void* session,
                                                      void* placement,
                                                      void* className);
//   SendToOtherClientReliable@CNet: thiscall(this, WORD type,
//   CNetMessage&) ret 8.
typedef void  (RIX_THISCALL *PFN_SendOtherReliable)(void* cnet, WORD type,
                                                    void* msg);
//   CNetMessage ctor/dtor (thiscall, ctor returns this - unused).
typedef void* (RIX_THISCALL *PFN_NetMsgCtor)(void* self);
typedef void  (RIX_THISCALL *PFN_NetMsgDtor)(void* self);
//   GetPlacement@CEntity: const thiscall -> const CPlacement3D& (the
//   reference comes back as a plain pointer in EAX, ret 0).
typedef void* (RIX_THISCALL *PFN_GetPlacement)(void* entity);
//   GetPlayer@FieldInfo: thiscall(this, u8 slot) -> CEntity*, ret 4.
typedef void* (RIX_THISCALL *PFN_GetPlayerField)(void* fieldInfo,
                                                 unsigned char slot);
// S92: the op-64 room-kick sender entry: thiscall(this, u8 seat) ret 4.
typedef void  (RIX_THISCALL *PFN_RixRoomKick)(void* self, unsigned char seat);
//   GetCreatureStr (entitiesmp): cdecl, CTString by value -> the hidden
//   sret pointer is the first parameter: (CTString* out, unsigned long id).
typedef void  (__cdecl *PFN_GetCreatureStr)(void** sretOut,
                                            unsigned long id);
//   the entity serialize virtual (vtable slot 1: exactly what the retail
//   golem code calls after CreateEventCreature: thiscall(this, CNetMessage&).
typedef void  (RIX_THISCALL *PFN_EntitySerialize)(void* entity, void* msg);

// S87: LOCAL chat display. PrintChatMessage is a __thiscall member by
// mangling, but the disassembly shows 'this' is NEVER read (no ecx save,
// no member access) - any non-null pointer works. ret 0xC: (DWORD mask,
// CTString& sender, CTString& text). mask==0 -> the sender line is used
// verbatim and the player-array walk is skipped entirely.
typedef void (RIX_THISCALL *PFN_PrintChatMessage)(void* self, DWORD mask,
                                                   void* pSender, void* pText);
// CTString is one char* wide. The ctor/dtor pair is __thiscall (the ctor
// returns this in EAX, which we do not need).
typedef void* (RIX_THISCALL *PFN_CTStringCtor)(void* self, const char* src);
typedef void  (RIX_THISCALL *PFN_CTStringDtor)(void* self);
// cdecl varargs console printer - the S87 fallback display path.
typedef void  (__cdecl *PFN_CPrintfVararg)(const char* fmt, ...);
// S88: CON_GetLastLine is cdecl returning CTString BY VALUE — the hidden
// sret pointer is the first parameter: (CTString* out, long iLine).
// iLine 0 = newest complete line. The returned char* is a StringDuplicate
// owned by the caller -> destroy with the CTString dtor (StringFree).
typedef void  (__cdecl *PFN_CONGetLastLine)(void** sretOut, long iLine);
// long cdecl CON_NumberOfLinesAfter(float seconds) — lines added in window.
typedef long  (__cdecl *PFN_CONLinesAfter)(float fSeconds);
// cdecl varargs, engine system-message popup (RE: CPrintF + MessageBoxA).
typedef void  (__cdecl *PFN_InfoMessage)(const char* fmt, ...);
// FASE 3: thiscall chat senders inside rix.exe (detour trampolines and the
// raw entry both match this signature — thiscall(this, const char*) ret 4).
typedef void  (RIX_THISCALL *PFN_RixChatSend)(void* self, const char* text);
// FASE 3: display methods of the handler object (thiscall, see kVtOff_*).
typedef void  (RIX_THISCALL *PFN_VtChannelLine)(void* self, unsigned char slot,
                                                 unsigned char flag, const char* text);
typedef void  (RIX_THISCALL *PFN_VtRoomLine)(void* self, unsigned char seat,
                                             const char* text);
// FASE 3: engine in-match probes (cdecl / thiscall).
typedef void* (__cdecl  *PFN_GetGlobalFieldInfo)();
typedef int   (RIX_THISCALL *PFN_IsGamePlaying)(void* fieldInfo);
typedef unsigned char (RIX_THISCALL *PFN_GetMySlotNumber)(void* fieldInfo);

// -----------------------------------------------------------------------------
// Globals
// -----------------------------------------------------------------------------
static HMODULE g_hEngineDll     = NULL;
static HMODULE g_hEntitiesDll   = NULL;
static HMODULE g_hBuddyOrig     = NULL;
static FARPROC g_pfnOrigCreateBuddy2 = NULL;
static PFN_SendChatDataInGame g_pfnSendChatDataInGame = NULL;
static PFN_PrintChatMessage g_pfnPrintChatMessage = NULL;  // S87 local chat
static PFN_CTStringCtor   g_pfnCTStringCtor   = NULL;      // S87
static PFN_CTStringDtor   g_pfnCTStringDtor   = NULL;      // S87
static PFN_CPrintfVararg  g_pfnCPrintF        = NULL;      // S87 fallback
// S88 console/display diagnostics
static void** g_ppConsole         = NULL;   // &_pConsole (engine data sym)
static PFN_CONGetLastLine  g_pfnCONGetLastLine     = NULL;
static PFN_CONLinesAfter   g_pfnCONLinesAfter      = NULL;
static PFN_InfoMessage     g_pfnInfoMessage       = NULL;
static PFN_InfoMessage     g_pfnWarningMessage    = NULL;
// S88: engine .data offsets (RVA from the engine base — engine rebases at
// runtime, so everything is computed from g_dwEngineBase).
static const DWORD kEngOff_cmd_strChatSender = 0x331844; // CTString global
static const DWORD kEngOff_cmd_strChatMessage= 0x331848; // CTString global
static const DWORD kEngOff_cmd_cmdOnChat     = 0x33184C; // CTString global
static const DWORD kEngOff_chatCounter       = 0x33173C; // DWORD counter
static DWORD g_dwChatFlag = 1;   // S87: flag REAL chat lines use (observed 1)
static void*    g_pCNetInstance = NULL;       // captured CNet (base+0x119C)
static DWORD    g_dwEngineBase = 0, g_dwEngineSize = 0;
static bool     g_bHookInstalled = false;
static FARPROC  g_pfnOrigIatChat = NULL;      // original IAT content
static CRITICAL_SECTION g_csLog;
static bool     g_bCsLogInit = false;

// S84 integrity-guard state
static FARPROC  g_pfnRealExit  = NULL;        // MSVCR100!exit
static FARPROC  g_pfnRealUExit = NULL;        // MSVCR100!_exit
static bool     g_bExitGuardOn = false;

// Configuration (RiXGM.ini)
static bool  cfg_enabled      = true;
static bool  cfg_log          = true;
static bool  cfg_hookInGame   = true;   // hook SendChatDataInGame
static bool  cfg_exitGuard    = true;   // S84: swallow exit(1) self-checks
static bool  cfg_patchHash    = true;   // S85: patch the baked Buddy2 MD5
static bool  cfg_announceOnLoad = false;
static DWORD cfg_keyAnnounce  = VK_F7;   // announce/test key
static char  cfg_announceText[128] = "[RiXGM] modo GM activo";

// FASE 2 (S86): /rix console configuration
static const int kMaxMacros = 5;         // m1..m5 in RiXGM.ini [macros]
static const int kMaxRepeat = 5;         // /rix repeat <n> hard cap
static bool  cfg_commandsOn = true;      // [commands] enabled
static char  cfg_prefix[24] = "/rix";    // [commands] prefix
static char  g_macros[kMaxMacros][96] = { "", "", "", "", "" };
static char  g_szIniPath[MAX_PATH] = ""; // full ini path (reload, /rix f7)
static char  g_szIniDir[MAX_PATH]  = ".";// ini directory (LoadConfig arg)
static bool  g_bHashPatched  = false;    // S85 hash-patch result (status)
// S87 display configuration ([commands] local_print / echo_local)
static bool  cfg_localPrint = true;      // replies via PrintChatMessage
static bool  cfg_echoLocal  = true;      // local copy of transmitted lines

// FASE 3 (S89) configuration
static bool  cfg_hookChannel  = true;    // [lobby] hook_channel (op 34 detour)
static bool  cfg_hookRoom     = true;    // [lobby] hook_room (op 71 detour)
static const int kMaxGmKeys = 6;         // [gmkeys] key1..key6/cmd1..cmd6
static DWORD cfg_gmKey[kMaxGmKeys]   = { 0, 0, 0, 0, 0, 0 };
static char  cfg_gmCmd[kMaxGmKeys][96] = { "", "", "", "", "", "" };
static char  cfg_gmWhere[kMaxGmKeys][8] = { "auto", "auto", "auto",
                                            "auto", "auto", "auto" };

// FASE 4 (S90): the GM panel configuration ([panel] in RiXGM.ini).
// Templates: "%s" is replaced with the field the button uses (the
// target name for moderation, the free text for notices). EMPTY
// template = the button reports "sin plantilla" and sends NOTHING
// (safe default: the v925 server has no /kick //ban by chat - fill
// them only when your server actually has those commands).
static bool  cfg_panelOn   = true;           // [panel] enabled
static DWORD cfg_panelKey  = 45;             // [panel] toggle_key (45=INSERT)
static bool  cfg_panelShow = false;          // [panel] show_on_start
static char  cfg_pTmplKick[96]      = "";    // [panel] kick      (%s=jugador)
static char  cfg_pTmplBan[96]       = "";    // [panel] ban       (%s=jugador)
static char  cfg_pTmplMute[96]      = "";    // [panel] mute      (%s=jugador)
static char  cfg_pTmplNoCell[96]    = "";    // [panel] nocell    (%s=jugador)
static char  cfg_pTmplAllowCell[96] = "";    // [panel] allowcell (%s=jugador)
static char  cfg_pCmdObserver[96]  = "/observer";  // [panel] cmd_observer
static char  cfg_pCmdAvanzar[96]   = "/avanzar";   // [panel] cmd_avanzar
static char  cfg_pCmdAviso[96]     = "/aviso %s";  // [panel] cmd_aviso (%s=texto)
static char  cfg_pCmdSrvAviso[96]  = "/servidor %s"; // [panel] cmd_srvaviso
static char  cfg_pCmdRoomInfo[96]  = "/roominfo";  // [panel] cmd_roominfo
static char  cfg_pCmdAddBot[96]    = "/addbot";    // [panel] cmd_addbot
// S91 announce fix: "Anuncio" is a REAL announcement by default. The
// template works like every other button (%s = the Texto field). Set it
// to "%s" for a plain chat broadcast instead (then the code-99 local
// echo shows you what went out - see RixpSendPlain).
static char  cfg_pCmdAnuncio[96]  = "/aviso %s";  // [panel] anuncio

// FASE 5 (S91): creature spawning ([creatures] in RiXGM.ini).
static bool  cfg_creaturesOn   = true;     // [creatures] enabled
static DWORD cfg_creatureKey   = VK_F10;   // [creatures] spawn_key (121)
static int   cfg_creatureSlot  = 156;      // [creatures] default (slot OR item id)
static int   cfg_creatureCount= 1;        // [creatures] count (per press/button)
static int   cfg_creatureMax   = 3;        // [creatures] max (the "limit 3")
static bool  cfg_creatureEternal = true; // [creatures] eternal (S98: write a
                                         //  huge lifetime so the creature
                                         //  never "se sale" - see the S98
                                         //  notes at RixSpawnCreatureExecute)

// S99 (fase 9): THE TEAM SELECTOR - "que podamos elegir si es del equipo
// aliado o salvaje (crias de stage) o crias enemigas". The creature's team
// lives at CMovableEntity+0x26C (binary truth, engine+entitiesmp S99):
//   0x00..0x09 = RED side seats     0x0A..0x13 = BLUE side seats
//   0x14 (20)   = GRAY = wild/stage/map-npc (what CreateEventCreature
//                 assigns via CreateMapNpc H=1 -> SetEntityIdIndex(0x14,slot))
// IsEnemy(a,b) 0x3533D9F0 = different +0x26C (zombie mode special-cased);
// TestSkaModel 0x360EE520 same-side = UNHITTABLE (retail team protection:
// an ALLY creature cannot be hit by you or your team - only by enemies).
// The value travels to peers inside the 0x309 payload (GetInitData writes
// +0x26C for kind-3 map npcs; peers' ApplyInitData reads it back), so the
// team replicates with the SAME broadcast we already send. Modes:
//   0 = WILD/salvaje (0x14, retail stage-creature behavior - attacks all)
//   1 = ALLY/aliado  (my own seat -> my side, follows team protection)
//   2 = ENEMY/enemigo (mirror seat mySeat^0x0A -> opposite side)
static int   cfg_creatureTeam  = 0;       // [creatures] team 0|1|2
static const DWORD kNpcOff_TeamSlot  = 0x26C;  // uchar: team/seat byte
static const DWORD kNpcOff_TeamSub   = 0x26D;  // uchar: sub-index (registry)
static const BYTE  kRixTeamWild     = 0x14;    // gray = stage/map-npc team
static const char* RixTeamName(int m)
{
    switch (m) {
    case 1:  return "aliado";
    case 2:  return "enemigo";
    default: return "salvaje";
    }
}

// S98: CNpcBase offsets of the LIFETIME system (binary truth, entitiesmp
// v48): the owner-side NPC tick 0x35259600 does
//   IsLocalEntity(npc) && ((now - [npc+0x39B4]) >= [npc+0x7E0])
//     -> ENpcDisappear (ctor 0x3515DCF0) -> SendEvent -> the creature
//        vanishes ("nace pero al rato se bug y se sale").
// The lifetime +0x7E0 comes from the creature's class stats (the
// `fld [stat+0x4C]; fstp [npc+0x7E0]` pattern in ~40 class functions):
// player CELL creatures (Golem/Taurus/Nak...) ship SHORT retail lifetimes
// (summon duration), so a GM-spawned Golem expires just like a retail
// summon. Only the OWNER's copy runs the check (IsLocalEntity) and the
// ENpcDisappear event is what removes it everywhere.
static const DWORD kNpcOff_SpawnTime = 0x39B4;  // float: spawn timestamp
static const DWORD kNpcOff_LifeTime  = 0x7E0;   // float: lifetime seconds
static const float  kRixEternalLife  = 100000.0f;  // ~27.7 h of game time

// S97 (fase 8): panel quick-favorites (page Criaturas, one click =
// fill the field + spawn). Defaults: the two crash-fixed bulls + two
// classics - all four overridable in [creatures] of RiXGM.ini.
static int  cfg_favId[4]         = { 142, 143, 7, 4 };
static char cfg_favName[4][32]   = { "Alistar", "Blackstar", "Taurus",
                                     "Golem" };

// FASE 6c (S94): RUNTIME GM-ONLY PATCHES ([runtime] in RiXGM.ini).
// The S92/S93 binary fixes applied IN MEMORY, only in the client that has
// RiXGM installed (the GM). Distributing patched FILES (entitiesmp v49/v50,
// rix-v93-LIMITE3) gives the function to ANYONE you share them with -
// a public hack. RiXGM is the "hack but only for the GM" vehicle: stock
// files for everyone, these patches live and die with our DLL.
static bool  cfg_rtSummonGate = true;   // [runtime] patch_summon_gate (S92)
static bool  cfg_rtStageClear = true;   // [runtime] patch_stage_cellclear (S93)
static bool  cfg_rtRoomLimit3 = true;   // [runtime] patch_room_limit3 (S93)
static bool  cfg_rtBullBase   = true;   // [runtime] fix_bullbase (S96: the
                                        //  Alistar/Blackstar/Bull crash fix)
static bool  cfg_rtJoinGate   = false;  // [runtime] join_gate (S96: enter any
                                        //  room - level bypass, OFF default)
static bool  cfg_rtStageSolo  = true;   // [runtime] patch_stage_solo (S98: start
                                         // a stage even when it requires 1/2/3/4
                                         // players - the START-button gate)
static bool  cfg_rtJoinAdv    = false;  // [runtime] join_gate_adv (S96: the
                                        //  advanced-character beginner block)
static bool  cfg_rtRestore    = true;   // [runtime] restore_on_detach
static bool  cfg_rtAutoLimit3= true;   // [runtime] auto_limit3 (S95: force 3 on match enter)
static bool  g_bWasInMatch   = false;  // S95: rising-edge detector (pump)

// FASE 4 (S90): panel state (referenced from the /rix dispatcher above,
// owned by the GUI thread). RIXP_WM_TOGGLE travels through PostMessage:
// 0 = hide, 1 = show, 2 = toggle.
#define RIXP_ID_TARGET    2101   // EDIT: target player name (moderation %s)
#define RIXP_ID_TEXT      2102   // EDIT: free text (notices / announce)
#define RIXP_ID_CUSTOM    2103   // EDIT: free command line (sent verbatim)
#define RIXP_BTN_OBSERVER 2110   // the six commands the v925 server HAS
#define RIXP_BTN_ADVANCE  2111
#define RIXP_BTN_ADDBOT   2112
#define RIXP_BTN_ROOMINFO 2113
#define RIXP_BTN_AVISO    2114
#define RIXP_BTN_SRVAVISO 2115
#define RIXP_BTN_KICK     2120   // moderation: configurable templates
#define RIXP_BTN_BAN      2121
#define RIXP_BTN_MUTE     2122
#define RIXP_BTN_NOCELL   2123
#define RIXP_BTN_ALLOWCELL 2124
#define RIXP_BTN_ANNOUNCE 2130   // real announcement ([panel] anuncio template)
#define RIXP_BTN_MBASE    2131   // m1..m5 macros = 2131..2135
#define RIXP_ID_CREATURE  2104   // EDIT: creature slot / item id (FASE 5)
#define RIXP_BTN_SPAWN    2144   // FASE 5: invoke cfg count
#define RIXP_BTN_SPAWN3   2145   // FASE 5: invoke cfg_creatureMax
// S95 (fase 7a): live GM options - "todo en opciones separadas".
// (2170+ - 2150/2151 are STATUS/CTX, 2101..2164 are taken above)
#define RIXP_BTN_RTGATE   2170   // toggle: summon in ANY room (S92 gate)
#define RIXP_BTN_RTCLEAR  2171   // toggle: stage effects keep cells (S93)
#define RIXP_BTN_RTLIMIT  2172   // toggle: create-dialog default limit 3
#define RIXP_BTN_FORCEL3  2173   // one-shot: force limit 3 on current room
#define RIXP_BTN_KIND0    2174   // room KIND: Normal (0)
#define RIXP_BTN_KIND1    2175   //   Basico (1)
#define RIXP_BTN_KIND2    2176   //   SUPER "Super Mode" (2)
#define RIXP_BTN_KIND3    2177   //   Amistad (3)
#define RIXP_BTN_GT1      2178   // GAMETYPE: Golem (1)
#define RIXP_BTN_GT2      2179   //   Deathmatch (2)
#define RIXP_BTN_GT3      2180   //   Team DM (3)
#define RIXP_BTN_GT4      2181   //   Boss (4)
#define RIXP_BTN_GT7      2182   //   STAGE (7)
#define RIXP_BTN_GT9      2183   //   Zombie (9)
#define RIXP_ID_ROOMSTATE 2184   // STATIC: live mode/kind/patch readout
// S96 (fase 7b): room-option switches + level limit + join gate + bull fix
#define RIXP_BTN_ROLIMIT  2190   // toggle: creature limit 3 <-> 0 (record [261])
#define RIXP_BTN_ROSUMMON 2191   // toggle: "No Summon" [262]
#define RIXP_BTN_ROPOTION 2192   // toggle: "No Potion" [263]
#define RIXP_BTN_ROADVW   2193   // toggle: "No Adv Weapons" [264]
#define RIXP_BTN_RORANDOM 2194   // toggle: "No Random Potion" [265]
#define RIXP_BTN_LVL150   2195   // preset MinLevel/MaxLevel = 1-50 (Beginner)
#define RIXP_BTN_LVL199   2196   // preset 1-99 (Free)
#define RIXP_BTN_LVL5199  2197   // preset 51-99 (Advance)
#define RIXP_BTN_JOIN     2198   // toggle: enter ANY room (join_gate patches)
#define RIXP_BTN_BULLS    2199   // toggle: bullbase_fix (Alistar/Blackstar)
#define RIXP_ID_ROOMOPTS  2200   // STATIC: live room-options readout
// S97 (fase 8): panel v2 - nav rail, quick favorites, one-click presets
#define RIXP_BTN_FREEROOM 2205   // SALA: limit 3 + no restrictions + 1-99
#define RIXP_BTN_LVL9999  2206   // SALA: level preset 99-99 (GM-only room)
#define RIXP_BTN_NAV      2210   // nav rail COMANDOS/CRIATURAS/SALA/PARCHES/CHAT
#define RIXP_BTN_FAV      2220   // quick favorites (fav1..fav4)
#define RIXP_BTN_STAGESOLO 2230  // S98: SALA page - start stage w/o min players
#define RIXP_BTN_RTSTAGE  2231   // S98: PARCHES page - same patch, row toggle
#define RIXP_BTN_TEAM     2240   // S99: CRIATURAS - team selector 2240..2242
                                 //  (salvaje / aliado / enemigo)
#define RIXP_WM_STATUS    (WM_APP + 2)   // result text ready (polls the buffer)
#define RIXP_BTN_CUSTOM   2140   // send the free command line
#define RIXP_BTN_RELOAD   2141
#define RIXP_BTN_TEST     2142
#define RIXP_BTN_HIDE     2143
#define RIXP_ID_STATUS    2150
#define RIXP_ID_CTX       2151
#define RIXP_WM_TOGGLE    (WM_APP + 1)
static HWND   g_hPanel        = NULL;   // the panel window (GUI thread owns)
static HWND   g_hPanelStatus  = NULL;   // status line control
static HWND   g_hPanelCtx     = NULL;   // context line control
static HWND   g_hPanelRoomState = NULL; // S95: live mode/kind/patch readout
static HFONT  g_fntPanel      = NULL;
static HFONT  g_fntPanelTitle = NULL;
static HFONT  g_fntPanelBig   = NULL;   // S97: the painted header title
static HFONT  g_fntPanelSmall = NULL;   // S97: labels / status lines
static HFONT  g_fntPanelSect  = NULL;   // S97: section headers (bold)
static HBRUSH g_hbrPanelBg    = NULL;
static HBRUSH g_hbrPanelEditBg= NULL;
static HBRUSH g_hbrUiDeep     = NULL;   // S97: header/status band brush
static HBRUSH g_hbrUiRail     = NULL;   // S97: nav rail brush
static HBRUSH g_hbrUiGold     = NULL;   // S97: accent (header line, nav bar)
static HBRUSH g_hbrUiBrd      = NULL;   // S97: flat borders (edits, bands)
static int    g_iLiveGt      = -1;      // S97: live GAMETYPE (SALA highlight)
static int    g_iLiveKind    = -1;      // S97: live room KIND
static HANDLE g_hPanelThread  = NULL;
static DWORD  g_dwPanelThreadId = 0;
static bool   g_bPanelKeyLatch  = false;  // toggle-key edge detector
static const COLORREF kPanelClrBg     = RGB(22, 26, 35);    // #161A23
static const COLORREF kPanelClrText   = RGB(232, 234, 240);  // #E8EAF0
static const COLORREF kPanelClrEditBg = RGB(30, 36, 48);     // #1E2430
// S97 (fase 8): the v2 flat theme (dark blue-gray + Rakion gold)
static const COLORREF kUiDeep       = RGB(13, 16, 23);     // header/status
static const COLORREF kUiRail       = RGB(16, 19, 26);     // nav rail
static const COLORREF kUiCard       = RGB(42, 50, 66);     // button normal
static const COLORREF kUiCardBrd    = RGB(64, 74, 94);     // borders
static const COLORREF kUiPrimary    = RGB(176, 118, 34);   // primary fill
static const COLORREF kUiPrimaryHi  = RGB(232, 163, 61);   // gold accent
static const COLORREF kUiDanger     = RGB(148, 52, 66);    // danger fill
static const COLORREF kUiDangerBrd  = RGB(184, 78, 96);
static const COLORREF kUiOn         = RGB(38, 110, 70);    // toggle ON
static const COLORREF kUiOnBrd      = RGB(56, 150, 95);
static const COLORREF kUiOff        = RGB(52, 58, 70);     // toggle OFF
static const COLORREF kUiErr        = RGB(150, 60, 60);    // toggle ERR
static const COLORREF kUiErrBrd     = RGB(190, 82, 82);
static const COLORREF kUiMuted      = RGB(150, 158, 175);  // labels
static const COLORREF kUiGold       = RGB(232, 163, 61);   // accent text
static const COLORREF kUiInfo       = RGB(165, 180, 205);  // status lines
static const COLORREF kUiText       = RGB(232, 234, 240);  // = kPanelClrText

// FASE 3 (S89) runtime state
enum RixChatCtx { RIX_CTX_NONE = 0, RIX_CTX_MATCH = 1, RIX_CTX_LOBBY = 2,
                  RIX_CTX_ROOM = 3 };
static int   g_eChatCtx   = RIX_CTX_NONE;  // set by whichever hook dispatches
static int   g_eLastChatCtx = RIX_CTX_NONE; // last REAL chat context seen
// The detour descriptor gains the hook pointer so the remover can prove
// the live patch is still OURS before restoring.
struct RixDetour {
    DWORD fnVA;          // absolute VA of the original function
    const void* hookFn;  // our hook (identity check on remove)
    BYTE  orig[8];       // the stolen prologue (restored on detach)
    BYTE* tramp;         // trampoline: [8 stolen bytes][E9 -> fn+8]
    bool  installed;
};
static RixDetour g_detLobby;             // 0x460DF0 SendChannelChat
static RixDetour g_detRoom;              // 0x462090 SendFieldChatTCP
static RixDetour g_detPump;              // 0x470EA0 RX pump (FASE 5 heartbeat)
static bool  g_bLobbyFnVerified = false; // raw entry bytes matched the sig
static bool  g_bRoomFnVerified  = false;
static bool  g_bKickFnVerified  = false; // S92: op64 kick entry matched
static PFN_GetGlobalFieldInfo g_pfnGetGlobalFieldInfo = NULL;
static PFN_IsGamePlaying      g_pfnIsGamePlaying      = NULL;
static PFN_GetMySlotNumber    g_pfnGetMySlotNumber    = NULL;

// FASE 5 (S91) creature engine runtime state.
static PFN_CreateEventCreature g_pfnCreateEventCreature = NULL;
static PFN_SendOtherReliable   g_pfnSendOtherReliable   = NULL;
static PFN_NetMsgCtor          g_pfnNetMsgCtor          = NULL;
static PFN_NetMsgDtor          g_pfnNetMsgDtor          = NULL;
static PFN_GetPlacement        g_pfnGetPlacement        = NULL;
static PFN_GetPlayerField      g_pfnGetPlayerField      = NULL;
static PFN_GetCreatureStr      g_pfnGetCreatureStr      = NULL; // entitiesmp
static void** g_ppEngineNetwork = NULL;   // &_pNetwork export (engine global)
static bool  g_bCreatureApiReady = false; // every pointer resolved + live
// S92: the api gate is now RE-EVALUATED ON DEMAND (RixRefreshCreatureApi).
// At DLL-load time *(_pNetwork) is still NULL because the engine creates
// the network AFTER our boot init - the v1.7 gate was computed ONCE at
// that dead moment, so every spawn path reported "api de criaturas no
// lista" forever even with ALL 10 symbols resolved (all verified present
// in the real engine.dll/entitiesmp.dll this session).
static DWORD g_dwLastApiRefreshTick = 0;
// The spawn request queue: ONE pending request (the panel button and the
// F10 hotkey rarely overlap, and a second press while one is pending is a
// user error worth reporting, not queueing). Packed as
// (slot + 1) | (count << 16) so 0 means "empty" and slot 0 is encodable.
static volatile LONG g_lSpawnPending = 0;
// The result buffer (written by the game thread after each spawn, read by
// the panel's WM_TIMER). CS-guarded because the string write is not atomic.
static CRITICAL_SECTION g_csSpawnResult;
static bool  g_bCsSpawnInit = false;
static char  g_szSpawnResult[160] = "";
static volatile LONG g_lSpawnResultSeq = 0;   // bumped per result (poll hint)

// -----------------------------------------------------------------------------
// Logging (append, flushed per line; located next to our DLL)
// -----------------------------------------------------------------------------
static char g_szLogPath[MAX_PATH] = "";

static void LogLine(const char* fmt, ...)
{
    if (!cfg_log || !g_szLogPath[0]) return;
    if (g_bCsLogInit) EnterCriticalSection(&g_csLog);
    FILE* f = fopen(g_szLogPath, "a");
    if (f) {
        SYSTEMTIME st; GetLocalTime(&st);
        va_list ap; va_start(ap, fmt);
        fprintf(f, "[%02d:%02d:%02d] ", st.wHour, st.wMinute, st.wSecond);
        vfprintf(f, fmt, ap);
        fputc('\n', f);
        fclose(f);
        va_end(ap);
    }
    if (g_bCsLogInit) LeaveCriticalSection(&g_csLog);
}

// -----------------------------------------------------------------------------
// Buddy2 forwarding
//
// rix.exe calls CreateBuddy2 with ONE argument (verified at rix.exe:0x4907B9:
// "push esi; call thunk; mov [esi+1Ch], eax"). The naked thunk forwards the
// stack untouched, so the calling convention of the original is preserved
// whatever it is. If Buddy2_orig.dll is missing the stub returns 0 (the buddy
// UI dies, the game itself and RiXGM keep running, and the log says why).
// -----------------------------------------------------------------------------
static int __cdecl NullStub_CreateBuddy2() { return 0; }

// S85: the game calls CreateBuddy2 (NULL stub active => buddy system dead)
// at selection/lobby time — make that visible in the log instead of dying
// as an unexplained crash on a NULL buddy object.
static void __cdecl RixOnCreateBuddy2NoOrig()
{
    LogLine("CreateBuddy2 called WITHOUT Buddy2_orig -> returning NULL "
            "(buddy UI dead - game may crash at buddy init; see the "
            "buddy_orig load lines above)");
}

// linker keep-alive: the logger is only called from inline asm (MSVC) or the
// non-MSVC fallback, so give the optimizer a C++ reference it cannot drop.
static void (__cdecl* const volatile s_pfnKeepNoOrigLogger)() =
    RixOnCreateBuddy2NoOrig;

#if defined(_MSC_VER) && defined(_M_IX86)
extern "C" __declspec(naked) void CreateBuddy2()
{
    __asm {
        mov  eax, dword ptr [g_pfnOrigCreateBuddy2]
        cmp  eax, offset NullStub_CreateBuddy2
        jne  rix_fwd
        pushad                      ; C logger call from the thunk (stack stays balanced)
        call RixOnCreateBuddy2NoOrig
        popad
        xor  eax, eax               ; cdecl 1-arg: caller cleans (0x4907D2)
        ret
    rix_fwd:
        jmp  eax                    ; pure forwarding, stack untouched
    }
}
#elif !defined(RIXGM_NO_CODE_CREATEBUDDY2)
// Non-MSVC build path WITHOUT the forwarder .def: a code fallback that
// forwards the ONE argument rix.exe pushes (call site 0x4907B9, caller
// cleans at 0x4907D2 — both sides cdecl). When building with RiXGM-fwd.def
// (loader-native forwarder), define RIXGM_NO_CODE_CREATEBUDDY2 to avoid a
// duplicate export.
extern "C" void CreateBuddy2(void* arg)
{
    typedef void* (__cdecl *PFN1)(void*);
    if (g_pfnOrigCreateBuddy2 &&
        g_pfnOrigCreateBuddy2 != (FARPROC)NullStub_CreateBuddy2) {
        ((PFN1)g_pfnOrigCreateBuddy2)(arg);
    } else {
        RixOnCreateBuddy2NoOrig();
    }
}
#endif

// -----------------------------------------------------------------------------
// IAT hooking (rix.exe import table slots)
// -----------------------------------------------------------------------------
static bool GetModuleRange(HMODULE h, DWORD* base, DWORD* size)
{
    if (!h) return false;
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery(h, &mbi, sizeof(mbi)) == 0) return false;
    IMAGE_DOS_HEADER* dos = (IMAGE_DOS_HEADER*)h;
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)((BYTE*)h + dos->e_lfanew);
    *base = (DWORD)h;
    *size = nt->OptionalHeader.SizeOfImage;
    return true;
}

// Verify that an IAT slot of rix.exe currently points into engine.dll.
static bool IatSlotPointsIntoEngine(DWORD iatAbsVA)
{
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    void** slot = (void**)(rixBase + (iatAbsVA - kRixImageBase));
    DWORD p = (DWORD)*slot;
    return (p >= g_dwEngineBase && p < g_dwEngineBase + g_dwEngineSize);
}

static bool HookRixIat(DWORD iatAbsVA, FARPROC hookFn, FARPROC* outOrig)
{
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    void** slot = (void**)(rixBase + (iatAbsVA - kRixImageBase));
    if (!IatSlotPointsIntoEngine(iatAbsVA)) return false;
    DWORD oldProt = 0;
    if (!VirtualProtect(slot, sizeof(void*), PAGE_READWRITE, &oldProt))
        return false;
    *outOrig = (FARPROC)*slot;
    *slot = (void*)hookFn;
    VirtualProtect(slot, sizeof(void*), oldProt, &oldProt);
    FlushInstructionCache(GetCurrentProcess(), slot, sizeof(void*));
    return true;
}

static void UnhookRixIat(DWORD iatAbsVA, FARPROC origFn)
{
    if (!origFn) return;
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    void** slot = (void**)(rixBase + (iatAbsVA - kRixImageBase));
    DWORD oldProt = 0;
    if (VirtualProtect(slot, sizeof(void*), PAGE_READWRITE, &oldProt)) {
        *slot = (void*)origFn;
        VirtualProtect(slot, sizeof(void*), oldProt, &oldProt);
        FlushInstructionCache(GetCurrentProcess(), slot, sizeof(void*));
    }
}

// -----------------------------------------------------------------------------
// FASE 3 (S89): INLINE DETOURS on the two rix.exe lobby chat senders.
//
// Both SendChannelChat (0x460DF0, op 34) and SendFieldChatTCP (0x462090,
// op 71) are thiscall(this, const char* text) ret 4 and start with the
// SAME 8 position-independent bytes:
//     55 8B EC B8 04 20 00 00    push ebp; mov ebp,esp; mov eax,0x2004
// The 9th byte is `call __chkstk` (E8 rel32) — we do NOT steal it, so no
// relocation is needed: the trampoline is a verbatim copy of the 8 bytes
// plus an E9 back to fn+8, and the chkstk call keeps running inside the
// original body. Patch = E9 hook + 3 NOP over the first 8 bytes.
//
// Safety (same discipline as every S84-S88 patch):
//   * install only when the host base is the mapped 0x400000 build;
//   * install only when the live prologue equals kSigChatSender byte for
//     byte (client build mismatch -> SKIPPED, nothing touched);
//   * the write is VirtualProtect + FlushInstructionCache, exactly the
//     Raiber pattern (rix.exe .text has no CRC over itself: the S84 map
//     showed the integrity system hashes FILES, never .text pages);
//   * restore the stolen bytes on DLL_PROCESS_DETACH.
// The hooks are RIX_HOOKCC fastcall (the S83 ABI trick): entry stack is
// [ret][text] with ECX=self, exactly what __fastcall(self, dummy, text)
// receives; __fastcall cleans its stack args (ret 4) like the thiscall
// original. Pass-through calls the trampoline through a __thiscall
// pointer: its own ret 4 cleans OUR pushed copy of text, and our hook's
// ret 4 cleans the ORIGINAL caller's argument — the stack stays balanced
// on both the swallow and the pass-through path.
// -----------------------------------------------------------------------------
static bool RixInstallDetour(RixDetour* d, DWORD fnVA, const void* hookFn,
                             const char* tag, const BYTE* sig /* 8 bytes */)
{
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    if ((DWORD)rixBase != kRixImageBase) {
        LogLine("detour %s SKIPPED: host base 0x%08X != mapped 0x%08X",
                tag, (DWORD)rixBase, kRixImageBase);
        return false;
    }
    BYTE* target = rixBase + (fnVA - kRixImageBase);
    if (memcmp(target, sig, 8) != 0) {
        LogLine("detour %s SKIPPED: prologue at 0x%08X is not the mapped "
                "build (got %02X %02X %02X %02X...)",
                tag, fnVA, target[0], target[1], target[2], target[3]);
        return false;
    }
    d->tramp = (BYTE*)VirtualAlloc(NULL, 32, MEM_COMMIT | MEM_RESERVE,
                                   PAGE_EXECUTE_READWRITE);
    if (!d->tramp) {
        LogLine("detour %s FAIL: VirtualAlloc trampoline", tag);
        return false;
    }
    memcpy(d->tramp, sig, 8);
    d->tramp[8] = 0xE9;                       // jmp fn+8
    *(DWORD*)(d->tramp + 9) = (DWORD)(target + 8) - (DWORD)(d->tramp + 13);
    FlushInstructionCache(GetCurrentProcess(), d->tramp, 16);

    memcpy(d->orig, sig, 8);
    DWORD oldProt = 0;
    if (!VirtualProtect(target, 8, PAGE_EXECUTE_READWRITE, &oldProt)) {
        LogLine("detour %s FAIL: VirtualProtect on 0x%08X", tag, fnVA);
        VirtualFree(d->tramp, 0, MEM_RELEASE); d->tramp = NULL;
        return false;
    }
    target[0] = 0xE9;                          // jmp hookFn
    *(DWORD*)(target + 1) = (DWORD)hookFn - (DWORD)target - 5;
    target[5] = target[6] = target[7] = 0x90;  // pad the stolen 8 bytes
    VirtualProtect(target, 8, oldProt, &oldProt);
    FlushInstructionCache(GetCurrentProcess(), target, 8);

    d->fnVA = fnVA;
    d->hookFn = hookFn;
    d->installed = true;
    LogLine("detour %s OK: 0x%08X -> 0x%08X (tramp 0x%08X)",
            tag, fnVA, (DWORD)hookFn, (DWORD)d->tramp);
    return true;
}

static void RixRemoveDetour(RixDetour* d, const char* tag)
{
    if (!d->installed) return;
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    if ((DWORD)rixBase == kRixImageBase) {
        BYTE* target = rixBase + (d->fnVA - kRixImageBase);
        // only restore if the patch is still OURS (identity: the jmp must
        // still land exactly on our hook — nobody re-patched underneath)
        __try {
            if (target[0] == 0xE9 && d->hookFn &&
                (const void*)((DWORD)target + 5 +
                              *(DWORD*)(target + 1)) == d->hookFn) {
                DWORD oldProt = 0;
                if (VirtualProtect(target, 8, PAGE_EXECUTE_READWRITE,
                                   &oldProt)) {
                    memcpy(target, d->orig, 8);
                    VirtualProtect(target, 8, oldProt, &oldProt);
                    FlushInstructionCache(GetCurrentProcess(), target, 8);
                }
            } else {
                LogLine("detour %s NOT ours anymore (left untouched)", tag);
            }
        } __except(EXCEPTION_EXECUTE_HANDLER) { }
    }
    d->installed = false;
    // the trampoline stays allocated until process death on purpose: a
    // thread may be executing it right now during shutdown.
    LogLine("detour %s removed", tag);
}

// -----------------------------------------------------------------------------
// FASE 6c (S94): RUNTIME GM-ONLY PATCHES - "como un hack, pero para el GM".
//
// WHY: the S92/S93 fixes shipped as FILE patches (entitiesmp-v49-SUMMON.dll,
// entitiesmp-v50-STAGE.dll, rix-v93-LIMITE3.exe). A patched FILE works for
// ANYONE you give it to - handing them out is handing out a public hack.
// RiXGM exists precisely so these functions can be applied like a hack but
// ONLY in the GM's client: the GM drops Buddy2.dll (us) into Bin\, everyone
// else keeps the stock client, and the three patches below write the SAME
// proven bytes into memory while the GM plays:
//
//   summon_gate (S92) - EntitiesMP.dll RVA 0x27EE85 (VA 0x3527EE85), the
//     `je` in ?ButtonsActions@CPlayer that aborts the summon dispatch when
//     GetGameType()==9 (the "sin criaturas" mode = the spawn-aborted bug).
//     74 2D -> 90 90: keys 1/2/3 summon in ANY room; the other 21 zombie-mode
//     gates stay stock (radar/respawn/round flow untouched).
//
//   stage_cellclear (S93) - EntitiesMP.dll RVA 0x2E8B90 (VA 0x352E8B90), the
//     CQstTrigger 'set cell' executor (the ONLY writer the 64 stage scripts
//     use to blank your cell slots ~3 s after the room starts; "class=none"
//     = delete the creature of that slot). 55 8B EC -> C2 0C 00 (ret 0xC,
//     its own epilogue contract): stages can never clear your slots, so your
//     equipped creatures persist and "reappear" through the WHOLE stage.
//     Battle rooms never clear cells anyway; BoxItem creature-gifts untouched.
//
//   room_limit3 (S93) - rix.exe RVA 0x15B823 (VA 0x55B823), the room-creation
//     dialog reset code. 17-byte rewrite: default creature limit 0 -> 3 and
//     eax still = the handler for the following [eax+0x45AA] store. Host-base
//     gated (the rewrite embeds the absolute VA 0x6AA49C).
//
// Discipline (same as every patch in this file):
//   * install ONLY when the live bytes equal the expected STOCK signature
//     (client update / wrong build -> SKIPPED, nothing is touched);
//   * if the bytes already equal the PATCHED pattern (the GM still has the
//     v49/v50/LIMITE3 files installed) -> detected, left untouched, and the
//     log says to go back to the stock files;
//   * VirtualProtect + FlushInstructionCache; restore the stock bytes on
//     DLL_PROCESS_DETACH ([runtime] restore_on_detach), only what is still
//     ours (identity check, same as the detours);
//   * RVA arithmetic is base-relative, so a rebased EntitiesMP.dll is still
//     correct (our bytes carry no absolute addresses).
// -----------------------------------------------------------------------------
enum { RT_OFF = 0, RT_APPLIED = 1, RT_ALREADY = 2, RT_SIGSKIP = 3, RT_FAIL = 4 };

typedef struct RixRtPatch {
    const char* tag;      // log/status name
    const char* iniKey;   // [runtime] key that toggles it
    bool        onHost;   // true = rix.exe (host), false = EntitiesMP.dll
    DWORD       rva;      // offset from the module base
    const BYTE* sig;      // expected STOCK bytes (sigLen - the identity gate)
    const BYTE* to;       // bytes we write (toLen <= sigLen)
    BYTE        sigLen;
    BYTE        toLen;
    int         state;    // RT_* (0 = off/not run)
} RixRtPatch;

static const BYTE kRtSigSummonGate[10] = {
    0x74, 0x2D, 0x8D, 0x4D, 0xE4, 0xE8, 0xA1, 0x23, 0xFE, 0xFF };
static const BYTE kRtToSummonGate[2]  = { 0x90, 0x90 };

static const BYTE kRtSigStageClear[11] = {
    0x55, 0x8B, 0xEC, 0x53, 0xE8, 0xD7, 0xEA, 0xFF, 0xFF, 0x8B, 0xD8 };
static const BYTE kRtToStageClear[3]  = { 0xC2, 0x0C, 0x00 };

static const BYTE kRtSigRoomLimit[17] = {
    0x8B, 0x15, 0x9C, 0xA4, 0x6A, 0x00,        // mov edx,[0x6AA49C]
    0x88, 0x82, 0xA9, 0x45, 0x00, 0x00,        // mov [edx+0x45A9],al  (al=0)
    0xA1, 0x9C, 0xA4, 0x6A, 0x00 };            // mov eax,[0x6AA49C]
static const BYTE kRtToRoomLimit[17] = {
    0x8B, 0x15, 0x9C, 0xA4, 0x6A, 0x00,        // mov edx,[0x6AA49C]
    0xC6, 0x82, 0xA9, 0x45, 0x00, 0x00, 0x03,  // mov byte [edx+0x45A9],3
    0x8B, 0xC2, 0x90, 0x90 };                  // mov eax,edx; nop; nop

// S96 (fase 7b) THE ALISTAR/BLACKSTAR CRASH FIX. entitiesmp.dll's
// CNpcBullBase_DLLClass (VA 0x35635AC0, RVA 0x635AC0) is the ONLY class
// in the whole DLL with a BROKEN component table: comps array pointer
// (+0x18) = NULL while count (+0x1C) = 2. Alistar/Blackstar (and the
// Bull1-4 stage bulls) subclass CNpcBullBase, and the engine's
// ?ComponentForTypeAndID@CDLLEntityClass (0x36145950, the WER crash
// Engine.dll+0x145970) walks the parent chain on every component miss:
//   mov edx,[esi+0x1c]  (count=2 -> enters the loop)
//   mov ecx,[esi+0x18]  (array=NULL)
//   add ecx,4; cmp [ecx],edi   <<< ACCESS VIOLATION at address 0x00000004
// Any component request that misses the creature's own 1-node array
// (e.g. the NpcWatcher.ecl class component every CNpcBase Initialize
// asks for, the Summon.wav sound, ...) walks to BullBase and dies.
// Taurus/IceWind work because they subclass OTHER bases with intact
// arrays. The fix: count 2 -> 0 - the walk then skips BullBase and
// resolves in CNpcBase (21 nodes) exactly like Taurus's chain does.
// Patched bytes = the count dword at DLLClass+0x1C (RVA 0x635ADC); the
// signature ALSO pins the NULL array dword at +0x18 (RVA 0x635AD8), so
// we only ever touch a class that is broken EXACTLY this way.
static const BYTE kRtSigBullBase[8] = {
    0x00, 0x00, 0x00, 0x00,        // +0x18 components array = NULL
    0x02, 0x00, 0x00, 0x00 };      // +0x1C component count   = 2
static const BYTE kRtToBullBase[8] = {
    0x00, 0x00, 0x00, 0x00,        // array stays NULL (skipped)
    0x00, 0x00, 0x00, 0x00 };      // count 2 -> 0: skip BullBase in walks

// S96: JOIN ANY ROOM (level-limit bypass). rix.exe 0x574F58..0x574F6C
// (the join gate, RE'd this session):
//   mov al,[ebp-0x9B2D]           ; my level
//   cmp al,[edi+9]                ; room MinLevel
//   jb  block(lang 430)           ; 0x574F61: 72 09
//   cmp al,[edi+0xA]              ; room MaxLevel
//   jbe join_continue(0x5753CE)   ; 0x574F66: 0F 86 62 04 00 00
//   block(lang 430 "Your characters level does not match...")
// Bypass: jb -> nop nop (never block on below-min) and jbe -> jmp + nop
// (out-of-range also continues to the join). 11 bytes at RVA 0x174F61
// (= VA 0x574F61; S97 FIX: v1.11 shipped 0x14F61 - a dropped 7 - so the
// sig never matched and the toggle silently SKIPped).
static const BYTE kRtSigJoinGate[11] = {
    0x72, 0x09,                          // jb +9 (block)
    0x3A, 0x47, 0x0A,                    // cmp al,[edi+0xA]
    0x0F, 0x86, 0x62, 0x04, 0x00, 0x00 };// jbe 0x5753CE (join)
static const BYTE kRtToJoinGate[11] = {
    0x90, 0x90,                          // nop nop (never below-min block)
    0x3A, 0x47, 0x0A,                    // cmp al,[edi+0xA]
    0xE9, 0x63, 0x04, 0x00, 0x00,        // jmp 0x5753CE (always join)
    0x90 };                              // nop (jbe was 6 bytes, jmp is 5)

// S96: the companion gate - "Advanced character can't enter the
// beginner's room" (lang 1499): rix.exe 0x574F29 `cmp byte [eax+0x12FA],0`
// (the advanced-character flag) + `je 0x574F58` (74 26: not advanced ->
// go to the level check; advanced -> fall into the lang-1499 block).
// Bypass: je -> jmp (EB 26): EVERYONE goes to the level check, and with
// join_gate on, the level check always passes.
// S97 FIX: RVA is 0x174F29 (= VA 0x574F29); v1.11 shipped 0x14F29 (typo).
static const BYTE kRtSigJoinAdv[9] = {
    0x80, 0xB8, 0xFA, 0x12, 0x00, 0x00, 0x00,    // cmp [eax+0x12FA],0
    0x74, 0x26 };                                // je +0x26
static const BYTE kRtToJoinAdv[9] = {
    0x80, 0xB8, 0xFA, 0x12, 0x00, 0x00, 0x00,    // cmp (kept - sig context)
    0xEB, 0x26 };                                // jmp +0x26 (always pass)

// S98: the STAGE MIN-PLAYER gate. rix.exe START-button handler, gate at
// VA 0x578E02 (RVA 0x178E02 - the S97 B4 rule: host RVAs are VA-0x400000):
//   ebx = GetSelectLevelInfo()            (_s_stage* - the selected stage)
//   al  = GetClientCount@FieldInfo()      (players in the room)
//   cmp byte [ebx+0x116], al              (stage required players vs count)
//   jbe 0x578E3B                          (enough -> proceed to START)
//   ... else popup lang 1756 "Not enough party members" -> BLOCKED.
// Bypass: jbe -> jmp (EB): ALWAYS proceed - start the stage even when it
// requires 2/3/4 players ("de obligacion 1 2 3 4 personas"). The sig is
// byte-UNIQUE in rix.exe (verified) and keeps the cmp as context.
static const BYTE kRtSigStageSolo[8] = {
    0x38, 0x83, 0x16, 0x01, 0x00, 0x00,    // cmp byte [ebx+0x116], al
    0x76, 0x31 };                          // jbe +0x31 (0x578E3B)
static const BYTE kRtToStageSolo[8] = {
    0x38, 0x83, 0x16, 0x01, 0x00, 0x00,    // cmp (kept - sig context)
    0xEB, 0x31 };                          // jmp +0x31 (always start)

#define kRtPatchCount 7
static RixRtPatch g_rtPatches[kRtPatchCount] = {
    { "summon_gate",    "patch_summon_gate",    false, 0x27EE85,
      kRtSigSummonGate, kRtToSummonGate, 10,  2, RT_OFF },
    { "stage_cellclear", "patch_stage_cellclear", false, 0x2E8B90,
      kRtSigStageClear, kRtToStageClear, 11,  3, RT_OFF },
    { "room_limit3",    "patch_room_limit3",    true,  0x15B823,
      kRtSigRoomLimit,  kRtToRoomLimit,  17, 17, RT_OFF },
    { "bullbase_fix",   "fix_bullbase",         false, 0x635AD8,
      kRtSigBullBase,   kRtToBullBase,    8,  8, RT_OFF },
    { "join_gate",      "join_gate",            true,  0x174F61,
      kRtSigJoinGate,   kRtToJoinGate,   11, 11, RT_OFF },
    { "join_gate_adv",  "join_gate_adv",        true,  0x174F29,
      kRtSigJoinAdv,    kRtToJoinAdv,     9,  9, RT_OFF },
    { "stage_solo",     "patch_stage_solo",     true,  0x178E02,
      kRtSigStageSolo,  kRtToStageSolo,   8,  8, RT_OFF },
};

static const char* RixRtStateName(int st)
{
    switch (st) {
    case RT_APPLIED: return "ACTIVO (memoria, GM-only)";
    case RT_ALREADY: return "ya activo ARCHIVO (v49/v50/LIMITE3/v51-BULLFIX)";
    case RT_SIGSKIP: return "SKIP (firma: otro build?)";
    case RT_FAIL:    return "FALLO";
    default:         return "off (ini)";
    }
}

static bool RixRtApplyOne(RixRtPatch* p)
{
    HMODULE hMod = p->onHost ? GetModuleHandle(NULL) : g_hEntitiesDll;
    const char* modName = p->onHost ? "rix.exe" : "EntitiesMP.dll";
    if (!hMod) {
        p->state = RT_FAIL;
        LogLine("rt %s FAIL: %s no esta cargado", p->tag, modName);
        return false;
    }
    if (p->onHost && (DWORD)hMod != kRixImageBase) {
        p->state = RT_SIGSKIP;
        LogLine("rt %s SKIP: host base 0x%08X != mapeado 0x%08X "
                "(el rewrite lleva VA absoluta)", p->tag,
                (DWORD)hMod, kRixImageBase);
        return false;
    }
    BYTE* target = (BYTE*)hMod + p->rva;
    BYTE cur[24];
    __try {
        memcpy(cur, target, p->sigLen);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        p->state = RT_FAIL;
        LogLine("rt %s FAIL: SEH leyendo 0x%08X", p->tag, (DWORD)target);
        return false;
    }
    // already patched at FILE level? (v49/v50/rix-v93-LIMITE3 still in Bin\)
    if (memcmp(cur, p->to, p->toLen) == 0) {
        p->state = RT_ALREADY;
        LogLine("rt %s YA ACTIVO a nivel de ARCHIVO en %s+0x%X: tienes un "
                "parche de archivo puesto (v49/v50/LIMITE3 o el v51-BULLFIX). "
                "Para los parches GM vuelve al archivo ORIGINAL y deja que "
                "RiXGM los aplique en memoria (solo para ti); el v51-BULLFIX "
                "puede quedarse: es un fix de crash, no una funcion GM",
                p->tag, modName, p->rva);
        return true;    // the effect is live; we simply did not write it
    }
    if (memcmp(cur, p->sig, p->sigLen) != 0) {
        p->state = RT_SIGSKIP;
        LogLine("rt %s SKIP: firma en %s+0x%X no es la del build mapeado "
                "(%02X %02X %02X...) - NADA tocado",
                p->tag, modName, p->rva, cur[0], cur[1], cur[2]);
        return false;
    }
    DWORD oldProt = 0;
    if (!VirtualProtect(target, p->toLen, PAGE_EXECUTE_READWRITE, &oldProt)) {
        p->state = RT_FAIL;
        LogLine("rt %s FAIL: VirtualProtect en 0x%08X", p->tag, (DWORD)target);
        return false;
    }
    memcpy(target, p->to, p->toLen);
    VirtualProtect(target, p->toLen, oldProt, &oldProt);
    FlushInstructionCache(GetCurrentProcess(), target, p->toLen);
    p->state = RT_APPLIED;
    LogLine("rt %s OK: %s+0x%X %02X..->%02X.. SOLO en este cliente (GM): "
            "todos los demas siguen stock",
            p->tag, modName, p->rva, p->sig[0], p->to[0]);
    return true;
}

static int RixRuntimePatchesApply()
{
    const bool on[kRtPatchCount] = {
        cfg_rtSummonGate, cfg_rtStageClear, cfg_rtRoomLimit3,
        cfg_rtBullBase, cfg_rtJoinGate, cfg_rtJoinAdv, cfg_rtStageSolo };
    int nLive = 0;
    LogLine("fase6c runtime: parches GM-only (stock para todos los demas)");
    for (int i = 0; i < kRtPatchCount; ++i) {
        RixRtPatch* p = &g_rtPatches[i];
        if (!on[i]) {
            p->state = RT_OFF;
            LogLine("rt %s OFF por ini ([runtime] %s=0)", p->tag, p->iniKey);
            continue;
        }
        if (RixRtApplyOne(p)) ++nLive;   // APPLIED or ALREADY both = live
    }
    LogLine("fase6c runtime: %d/%d vivos (ver %s parches)", nLive,
            kRtPatchCount, cfg_prefix);
    return nLive;
}

static void RixRuntimePatchesRestore()
{
    if (!cfg_rtRestore) {
        LogLine("fase6c restore: SKIP por ini ([runtime] restore_on_detach=0)");
        return;
    }
    for (int i = 0; i < kRtPatchCount; ++i) {
        RixRtPatch* p = &g_rtPatches[i];
        if (p->state != RT_APPLIED) continue;   // only undo OUR writes
        HMODULE hMod = p->onHost ? GetModuleHandle(NULL) : g_hEntitiesDll;
        if (!hMod) continue;
        BYTE* target = (BYTE*)hMod + p->rva;
        __try {
            if (memcmp(target, p->to, p->toLen) == 0) {
                DWORD oldProt = 0;
                if (VirtualProtect(target, p->toLen, PAGE_EXECUTE_READWRITE,
                                   &oldProt)) {
                    memcpy(target, p->sig, p->toLen);   // sig prefix = stock
                    VirtualProtect(target, p->toLen, oldProt, &oldProt);
                    FlushInstructionCache(GetCurrentProcess(), target,
                                          p->toLen);
                    LogLine("rt %s restaurado (bytes stock devueltos)", p->tag);
                }
            } else {
                LogLine("rt %s NOT ours anymore (left untouched)", p->tag);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { }
        p->state = RT_OFF;
    }
}

// -----------------------------------------------------------------------------
// S95 (fase 7a): LIVE GM OPTIONS - "todo en opciones separadas".
//
// The S94 patches were boot-only ([runtime] ini, applied once, restored at
// detach). The user asked for PANEL control with every restriction as its
// own switch, plus room-mode switching and a forced creature limit. All of
// it is executed ON THE GAME THREAD (the pump detour drains a tiny op
// queue, exactly like the spawn queue): patching bytes or writing FieldInfo
// from any other thread races the engine's own execution of those very
// bytes - from the pump we are the only runner.
//
// Ops (packed in g_lRtOpPending, one per frame):
//   RTOP_TOGGLE_GATE / _CLEAR / _LIMIT : flip one runtime patch live
//        (apply = the same signature-gated RixRtApplyOne; off = write the
//        stock bytes back, identity-checked like the detach restore)
//   RTOP_KIND(n)     : FieldInfo+0x139 = n   (room KIND: 0 normal, 1 basic,
//                    2 super "Super Mode", 3 friendship - server enum
//                    RoomRuleOptions925; the op-65 parser stores the record
//                    dword at +0x139 so the kind is its byte 0)
//   RTOP_GAMETYPE(n) : FieldInfo+0x131 = n + [+0x138]=1 (the exact pair
//                    every engine writer uses: rix 0x42BD01 stage=7,
//                    0x42C819 join, parser 0x417BD0; 1 Golem 2 DM 3 TDM
//                    4 Boss 7 Stage 9 Zombie)
//   RTOP_FORCEL3     : room-UI dlg+0x45A9 = 3 (lang 2039 "Creature
//                    Limit(0~3)"; the S93 dialog default made 3 the create
//                    value, this enforces 3 on the CURRENT room UI state -
//                    "cambiando la restriccion si alguien puso 0/1/2").
//                    Binary truth: the limit byte has ZERO readers in
//                    engine/entitiesmp/rix (census S95) and the RiX server
//                    never models it (TryParseV925 stops at [260]) - it is
//                    UI display state; the REAL "always 3 creatures" come
//                    from the summon gate + stage-clear patches + this
//                    panel's capped spawns. We still set it so the room the
//                    GM sees is honest: limit 3.
// -----------------------------------------------------------------------------
enum {
    RTOP_NONE = 0,
    RTOP_TOGGLE_GATE = 1,   // +0 patch idx packed in bits 8..15
    RTOP_TOGGLE_CLEAR = 2,
    RTOP_TOGGLE_LIMIT = 3,
    RTOP_KIND        = 4,   // +8: kind value (0..3)
    RTOP_GAMETYPE    = 5,   // +8: gametype value (1,2,3,4,7,9)
    RTOP_FORCEL3     = 6,
    RTOP_ROOMBYTE    = 7,   // S96: +8: which byte (0..4), +16: value
    RTOP_LEVELLIMIT  = 8,   // S96: +8: minLevel, +16: maxLevel
    RTOP_TOGGLE_BULL = 9,   // S96: toggle g_rtPatches[3] live
    RTOP_TOGGLE_JOIN = 10,  // S96: toggle g_rtPatches[4]+[5] live together
    RTOP_FREEROOM    = 11,  // S97: limit 3 + all restrictions off + lvl 1-99
    RTOP_TOGGLE_STAGE = 12, // S98: toggle g_rtPatches[6] (stage_solo) live
};
static volatile LONG g_lRtOpPending = 0;     // packed op, drained by the pump

static bool RixQueueRtOp(LONG op)
{
    LONG prev = InterlockedExchange(&g_lRtOpPending, op);
    if (prev != 0) {
        InterlockedExchange(&g_lRtOpPending, prev);   // restore, not ours
        return false;
    }
    return true;
}

// Restore one patch to stock bytes. GAME THREAD.
static void RixRtRestoreOne(RixRtPatch* p)
{
    HMODULE hMod = p->onHost ? GetModuleHandle(NULL) : g_hEntitiesDll;
    if (!hMod) return;
    if (p->onHost && (DWORD)hMod != kRixImageBase) return;  // never ours
    BYTE* target = (BYTE*)hMod + p->rva;
    __try {
        if (memcmp(target, p->to, p->toLen) != 0) {
            LogLine("rt %s OFF: bytes ya no son nuestros (intacto)", p->tag);
            p->state = RT_OFF;
            return;
        }
        DWORD oldProt = 0;
        if (VirtualProtect(target, p->toLen, PAGE_EXECUTE_READWRITE,
                           &oldProt)) {
            memcpy(target, p->sig, p->toLen);
            VirtualProtect(target, p->toLen, oldProt, &oldProt);
            FlushInstructionCache(GetCurrentProcess(), target, p->toLen);
            LogLine("rt %s OFF: bytes stock devueltos (solo este cliente)",
                    p->tag);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) { }
    p->state = RT_OFF;
}

// Toggle one patch live. GAME THREAD (pump). idx 0..kRtPatchCount-1.
static void RixRtToggleLive(int idx)
{
    if (idx < 0 || idx >= kRtPatchCount) return;
    RixRtPatch* p = &g_rtPatches[idx];
    if (p->state == RT_APPLIED) {
        RixRtRestoreOne(p);                       // -> RT_OFF
        return;
    }
    if (p->state == RT_ALREADY) {
        LogLine("rt %s: activo a nivel ARCHIVO (v49/v50/LIMITE3/v51) - "
                "para apagarlo restaura el archivo original", p->tag);
        return;
    }
    RixRtApplyOne(p);     // OFF/SIGSKIP/FAIL -> retry the sig-gated apply
}

// FieldInfo room-state writes. GAME THREAD (pump), SEH end to end.
static const char* RixKindName(int k)
{
    switch (k) {
    case 1: return "BASICO";
    case 2: return "SUPER";
    case 3: return "AMISTAD";
    default: return "NORMAL";
    }
}
static const char* RixGameTypeName(int g)
{
    switch (g) {
    case 1: return "GOLEM";
    case 2: return "DEATHMATCH";
    case 3: return "TEAM DM";
    case 4: return "BOSS";
    case 7: return "STAGE";
    case 9: return "ZOMBIE (sin criaturas)";
    default: return "?";
    }
}

static void RixOpApplyKind(int kind)
{
    if (!g_pfnGetGlobalFieldInfo) {
        LogLine("modo sala: FieldInfo probe no resuelta");
        return;
    }
    if (kind < 0) kind = 0;
    if (kind > 3) kind = 3;
    __try {
        void* fi = g_pfnGetGlobalFieldInfo();
        if (!fi) { LogLine("modo sala: FieldInfo NULL (conectate)"); return; }
        // S96: BYTE write only. FI+0x139 is byte 0 of the dword the
        // op-65 parser stores there (record[260..263] = kind, limit,
        // nosummon, nopotion) - the S95 dword write clobbered the other
        // three bytes with zeros; a byte write leaves them intact.
        unsigned char old = *(unsigned char*)((BYTE*)fi + kFieldOff_Kind);
        *(unsigned char*)((BYTE*)fi + kFieldOff_Kind) = (unsigned char)kind;
        LogLine("modo sala: KIND %d (%s) -> %d (%s) en FI+0x139 byte "
                "(solo este cliente)", (int)old, RixKindName(old), kind,
                RixKindName(kind));
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        LogLine("modo sala: SEH escribiendo FI+0x139 (intacto)");
    }
}

static void RixOpApplyGameType(int gt)
{
    if (!g_pfnGetGlobalFieldInfo) {
        LogLine("modo juego: FieldInfo probe no resuelta");
        return;
    }
    if (gt != 1 && gt != 2 && gt != 3 && gt != 4 && gt != 7 && gt != 9) {
        LogLine("modo juego: valor %d no valido (1 2 3 4 7 9)", gt);
        return;
    }
    __try {
        void* fi = g_pfnGetGlobalFieldInfo();
        if (!fi) { LogLine("modo juego: FieldInfo NULL (conectate)"); return; }
        unsigned char old = *(unsigned char*)((BYTE*)fi + kFieldOff_GameType);
        *(unsigned char*)((BYTE*)fi + kFieldOff_GameType) = (unsigned char)gt;
        // every engine writer pairs the MODE byte with [+0x138]=1 (rix
        // 0x42BD01/0x42C819 and the op-65 parser 0x42C3F5) - same pair.
        *(unsigned char*)((BYTE*)fi + kFieldOff_FlagsHi) = 1;
        LogLine("modo juego: GAMETYPE %d (%s) -> %d (%s) en FI+0x131 "
                "(+0x138=1) - solo este cliente", (int)old,
                RixGameTypeName(old), gt, RixGameTypeName(gt));
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        LogLine("modo juego: SEH escribiendo FI+0x131 (intacto)");
    }
}

static void RixOpForceLimit3()
{
    // the room-UI state object pointer lives at rix.exe VA 0x6AA49C
    // (host-base gated: absolute VA, same rule as room_limit3).
    __try {
        HMODULE hHost = GetModuleHandle(NULL);
        if ((DWORD)hHost != kRixImageBase) {
            LogLine("limite3: host base != mapeado (SKIP, nada tocado)");
            return;
        }
        void* ui = *(void**)kRixGlobal_RoomUi;
        if (!ui) { LogLine("limite3: room-UI NULL (el juego no la creo)"); return; }
        unsigned char old = *(unsigned char*)((BYTE*)ui + kRoomUiOff_Limit);
        *(unsigned char*)((BYTE*)ui + kRoomUiOff_Limit) = 3;
        LogLine("limite3: room-UI +0x45A9 %d -> 3 (solo este cliente; "
                "funcionalmente tus 3 criaturas vienen de los parches "
                "salas+efectos y del cap [creatures] max)", (int)old);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        LogLine("limite3: SEH (intacto)");
    }
}

// S96: write ONE room-option byte of the room record (inside the room-UI
// object at +0x44A4) AND its FieldInfo mirror, so the GM's own room state
// and the engine-side copy stay consistent. GAME THREAD (pump), SEH end
// to end, host-base gated (the record lives in rix.exe's object).
// which: 0 = creature limit [261], 1 = "No Summon" [262],
//        2 = "No Potion" [263], 3 = "No Adv Weapons" [264],
//        4 = "No Random Potion" [265].
static const char* RixRoomByteName(int which)
{
    switch (which) {
    case 0: return "limite criaturas";
    case 1: return "No Summon";
    case 2: return "No Potion";
    case 3: return "No Adv Weapons";
    case 4: return "No Random Potion";
    default: return "?";
    }
}

static void RixOpApplyRoomByte(int which, int val)
{
    static const DWORD kRecOff[5] = {
        kRoomUiOff_Limit, kRoomRec_NoSummon, kRoomRec_NoPotion,
        kRoomRec_NoAdvW,  kRoomRec_NoRandom };
    static const DWORD kFiOff[5] = {
        kFieldOff_LimitFi, kFieldOff_NoSummon, kFieldOff_NoPotion,
        kFieldOff_NoAdvW,  kFieldOff_NoRandom };
    if (which < 0 || which > 4) return;
    if (val < 0) val = 0;
    if (val > 3 && which == 0) val = 3;      // the limit edit is 0..3
    if (val > 1 && which != 0) val = 1;      // the checkboxes are 0/1
    __try {
        HMODULE hHost = GetModuleHandle(NULL);
        if ((DWORD)hHost != kRixImageBase) {
            LogLine("sala %s: host base != mapeado (SKIP)",
                    RixRoomByteName(which));
            return;
        }
        void* ui = *(void**)kRixGlobal_RoomUi;
        if (!ui) {
            LogLine("sala %s: room-UI NULL (abre una sala primero)",
                    RixRoomByteName(which));
            return;
        }
        unsigned char* rec = (unsigned char*)ui + kRoomUiOff_Record;
        unsigned char old = rec[kRecOff[which]];
        rec[kRecOff[which]] = (unsigned char)val;
        LogLine("sala %s: record[%d] %d -> %d (room-UI +0x%X)",
                RixRoomByteName(which),
                which == 0 ? 261 : 262 + which - 1, (int)old, val,
                (int)(kRoomUiOff_Record + kRecOff[which]));
        // FieldInfo mirror (the engine-side copy the start-game path
        // makes of exactly these bytes)
        if (g_pfnGetGlobalFieldInfo) {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi) {
                unsigned char oldFi =
                    *(unsigned char*)((BYTE*)fi + kFiOff[which]);
                *(unsigned char*)((BYTE*)fi + kFiOff[which]) =
                    (unsigned char)val;
                LogLine("sala %s: espejo FI+0x%X %d -> %d",
                        RixRoomByteName(which), (int)kFiOff[which],
                        (int)oldFi, val);
            }
        }
        LogLine("sala %s: listo (visual-local: el server RiX no guarda "
                "el tail [261..265] - ver LEEME)", RixRoomByteName(which));
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        LogLine("sala %s: SEH (intacto)", RixRoomByteName(which));
    }
}

// S96: set the room LEVEL LIMIT (MinLevel/MaxLevel, records [258]/[259]).
// These two ARE modeled server-side (TryParseV925 parses them and the
// room LIST shows them), so a host who sets them BEFORE creating the
// room changes what everyone sees. GAME THREAD (pump), SEH, host-gated.
static void RixOpApplyLevelLimit(int minL, int maxL)
{
    if (minL < 1) minL = 1;
    if (minL > 99) minL = 99;
    if (maxL < 1) maxL = 1;
    if (maxL > 99) maxL = 99;
    if (maxL < minL) maxL = minL;
    __try {
        HMODULE hHost = GetModuleHandle(NULL);
        if ((DWORD)hHost != kRixImageBase) {
            LogLine("nivel sala: host base != mapeado (SKIP)");
            return;
        }
        void* ui = *(void**)kRixGlobal_RoomUi;
        if (!ui) {
            LogLine("nivel sala: room-UI NULL (abre una sala primero)");
            return;
        }
        unsigned char* rec = (unsigned char*)ui + kRoomUiOff_Record;
        unsigned char oldMin = rec[kRoomRec_MinLevel];
        unsigned char oldMax = rec[kRoomRec_MaxLevel];
        rec[kRoomRec_MinLevel] = (unsigned char)minL;
        rec[kRoomRec_MaxLevel] = (unsigned char)maxL;
        LogLine("nivel sala: MinLevel %d -> %d, MaxLevel %d -> %d "
                "(records [258]/[259])", (int)oldMin, minL, (int)oldMax,
                maxL);
        if (g_pfnGetGlobalFieldInfo) {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi) {
                *(unsigned char*)((BYTE*)fi + kFieldOff_MinLevel) =
                    (unsigned char)minL;
                *(unsigned char*)((BYTE*)fi + kFieldOff_MaxLevel) =
                    (unsigned char)maxL;
                LogLine("nivel sala: espejos FI+0x136/FI+0x137 = %d/%d",
                        minL, maxL);
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        LogLine("nivel sala: SEH (intacto)");
    }
}

// Drain one queued op. GAME THREAD (called from the pump hook).
static void RixRtDrainOp()
{
    LONG v = InterlockedExchange(&g_lRtOpPending, 0);
    if (v == 0) return;
    int op  = v & 0xFF;
    int arg = (v >> 8) & 0xFF;
    int arg2 = (v >> 16) & 0xFF;
    switch (op) {
    case RTOP_TOGGLE_GATE: RixRtToggleLive(0); break;
    case RTOP_TOGGLE_CLEAR: RixRtToggleLive(1); break;
    case RTOP_TOGGLE_LIMIT: RixRtToggleLive(2); break;
    case RTOP_KIND:        RixOpApplyKind(arg); break;
    case RTOP_GAMETYPE:    RixOpApplyGameType(arg); break;
    case RTOP_FORCEL3:     RixOpForceLimit3(); break;
    case RTOP_ROOMBYTE:    RixOpApplyRoomByte(arg, arg2); break;
    case RTOP_LEVELLIMIT:  RixOpApplyLevelLimit(arg, arg2); break;
    case RTOP_TOGGLE_BULL: RixRtToggleLive(3); break;
    case RTOP_TOGGLE_JOIN: RixRtToggleLive(4);
                           RixRtToggleLive(5); break;
    case RTOP_TOGGLE_STAGE: RixRtToggleLive(6); break;
    case RTOP_FREEROOM:   // S97: the "Sala libre" one-click preset
        RixOpForceLimit3();               // creature limit -> 3
        RixOpApplyRoomByte(1, 0);         // NoSummon  -> off
        RixOpApplyRoomByte(2, 0);         // NoPotion  -> off
        RixOpApplyRoomByte(3, 0);         // NoAdvWeap -> off
        RixOpApplyRoomByte(4, 0);         // NoRandom  -> off
        RixOpApplyLevelLimit(1, 99);      // level     -> 1-99
        LogLine("sala libre: limite 3, sin NoSummon/NoPotion/NoAdvWeap/"
                "NoRandom, nivel 1-99 (todo local, ver LEEME)");
        break;
    default: break;
    }
}

// The hooks (forward decls — defined with the FASE 3 code below).
static void RIX_HOOKCC Hook_SendChannelChat(void* self, void* edx,
                                            const char* text);
static void RIX_HOOKCC Hook_SendFieldChatTCP(void* self, void* edx,
                                             const char* text);

// -----------------------------------------------------------------------------
// S85 INTEGRITY HASH PATCH — the REAL fix for "game closes at selection"
//
// Reversed (verified against repo rix.exe + the user's RiXGM.log):
//   * 0x43F2B0 ("second check", called at all 4 broker-login connect sites
//     0x426A9D/0x42753C/0x42A24C/0x42A857) builds a list of 18 {full-path,
//     expected} pairs from the baked .rdata table and hands it to the
//     verdict 0x43DF00.
//   * 0x43DF00: for each pair, 0x43DCD0 MD5s the file ON DISK
//     (CreateFileA/GetFileSize/ReadFile) and compares with the expected
//     string: strncmp + length equality. ANY mismatch -> verdict FALSE ->
//     the caller kills with SILENT exit(1) (0x426AA6/0x426AA8).
//   * The expected strings are OBFUSCATED: expected = swapTuples(baked).
//     Verified live: swapTuples("A03A9A44CC8623C57F9567435A0A4D5C") ==
//     MD5(original Buddy2.dll) — that is why the ORIGINAL file always
//     passed and OUR compiled DLL never did.
// FIX: at DllMain time (long before any check can run) we rewrite the 32
// baked chars at rix.exe VA 0x60136C with swapTuples(MD5(our own file)),
// computed from our own DLL on disk (build-agnostic: works after every
// rebuild). The check then passes HONESTLY: no exit(1) is ever called and
// the connect flow is byte-identical to the original-DLL state.
// Memory-only (no disk modification): the server huella is untouched — it
// hashes the 9 name-only DLLs + XFS files, NOT this 18-entry table.
// Gate: RiXGM.ini [integrity] patch_buddy2_hash=0 to disable.
// -----------------------------------------------------------------------------

// --- compact MD5 (RFC 1321, no external dependencies) ------------------------
#define RIX_F(x, y, z) (((x) & (y)) | (~(x) & (z)))
#define RIX_G(x, y, z) (((x) & (z)) | ((y) & ~(z)))
#define RIX_H(x, y, z) ((x) ^ (y) ^ (z))
#define RIX_I(x, y, z) ((y) ^ ((x) | ~(z)))
#define RIX_ROT(x, c)  (((x) << (c)) | ((x) >> (32 - (c))))

struct MD5Ctx
{
    DWORD a, b, c, d;
    DWORD lo, hi;             // total byte count (64-bit, split)
    size_t used;              // bytes buffered in buf (< 64)
    unsigned char buf[64];
};

static void MD5Transform(MD5Ctx* x, const unsigned char* p)
{
    static const DWORD K[64] = {
        0xd76aa478,0xe8c7b756,0x242070db,0xc1bdceee,0xf57c0faf,0x4787c62a,
        0xa8304613,0xfd469501,0x698098d8,0x8b44f7af,0xffff5bb1,0x895cd7be,
        0x6b901122,0xfd987193,0xa679438e,0x49b40821,0xf61e2562,0xc040b340,
        0x265e5a51,0xe9b6c7aa,0xd62f105d,0x02441453,0xd8a1e681,0xe7d3fbc8,
        0x21e1cde6,0xc33707d6,0xf4d50d87,0x455a14ed,0xa9e3e905,0xfcefa3f8,
        0x676f02d9,0x8d2a4c8a,0xfffa3942,0x8771f681,0x6d9d6122,0xfde5380c,
        0xa4beea44,0x4bdecfa9,0xf6bb4b60,0xbebfbc70,0x289b7ec6,0xeaa127fa,
        0xd4ef3085,0x04881d05,0xd9d4d039,0xe6db99e5,0x1fa27cf8,0xc4ac5665,
        0xf4292244,0x432aff97,0xab9423a7,0xfc93a039,0x655b59c3,0x8f0ccc92,
        0xffeff47d,0x85845dd1,0x6fa87e4f,0xfe2ce6e0,0xa3014314,0x4e0811a1,
        0xf7537e82,0xbd3af235,0x2ad7d2bb,0xeb86d391 };
    static const int R[64] = {
        7,12,17,22, 7,12,17,22, 7,12,17,22, 7,12,17,22,
        5, 9,14,20, 5, 9,14,20, 5, 9,14,20, 5, 9,14,20,
        4,11,16,23, 4,11,16,23, 4,11,16,23, 4,11,16,23,
        6,10,15,21, 6,10,15,21, 6,10,15,21, 6,10,15,21 };

    DWORD m[16];
    for (int i = 0; i < 16; ++i)
        m[i] = p[4*i] | ((DWORD)p[4*i+1] << 8) | ((DWORD)p[4*i+2] << 16)
             | ((DWORD)p[4*i+3] << 24);

    DWORD a = x->a, b = x->b, c = x->c, d = x->d;
    for (int i = 0; i < 16; ++i) {          // round 1: m[i]
        DWORD t = RIX_ROT(a + RIX_F(b,c,d) + m[i] + K[i], R[i]) + b;
        a = d; d = c; c = b; b = t;
    }
    for (int i = 0; i < 16; ++i) {          // round 2: m[(5i + 1) & 15]
        DWORD t = RIX_ROT(a + RIX_G(b,c,d) + m[(5*i + 1) & 15] + K[16+i], R[16+i]) + b;
        a = d; d = c; c = b; b = t;
    }
    for (int i = 0; i < 16; ++i) {          // round 3: m[(3i + 5) & 15]
        DWORD t = RIX_ROT(a + RIX_H(b,c,d) + m[(3*i + 5) & 15] + K[32+i], R[32+i]) + b;
        a = d; d = c; c = b; b = t;
    }
    for (int i = 0; i < 16; ++i) {          // round 4: m[(7i) & 15]
        DWORD t = RIX_ROT(a + RIX_I(b,c,d) + m[(7*i) & 15] + K[48+i], R[48+i]) + b;
        a = d; d = c; c = b; b = t;
    }
    x->a += a; x->b += b; x->c += c; x->d += d;
}

static void MD5Init(MD5Ctx* x)
{
    x->a = 0x67452301; x->b = 0xefcdab89; x->c = 0x98badcfe; x->d = 0x10325476;
    x->lo = 0; x->hi = 0; x->used = 0;
}

static void MD5Update(MD5Ctx* x, const void* data, size_t n)
{
    const unsigned char* p = (const unsigned char*)data;
    if (!n) return;
    x->lo += (DWORD)n;
    if (x->lo < (DWORD)n) x->hi++;
    if (x->used) {
        size_t need = 64 - x->used;
        if (n < need) { memcpy(x->buf + x->used, p, n); x->used += n; return; }
        memcpy(x->buf + x->used, p, need);
        MD5Transform(x, x->buf);
        p += need; n -= need; x->used = 0;
    }
    while (n >= 64) { MD5Transform(x, p); p += 64; n -= 64; }
    if (n) { memcpy(x->buf, p, n); x->used = n; }
}

static void MD5Final(unsigned char digest[16], MD5Ctx* x)
{
    unsigned long long bits =
        (((unsigned long long)x->hi << 32) | x->lo) << 3;   // bit length
    size_t padLen = (x->used < 56) ? (56 - x->used) : (120 - x->used);
    unsigned char pad[72];
    memset(pad, 0, sizeof(pad));
    pad[0] = 0x80;
    for (int i = 0; i < 8; ++i) pad[padLen + i] = (unsigned char)(bits >> (8*i));
    MD5Update(x, pad, padLen + 8);
    DWORD w[4] = { x->a, x->b, x->c, x->d };
    for (int i = 0; i < 16; ++i)
        digest[i] = (unsigned char)(w[i >> 2] >> (8 * (i & 3)));
}

// The .rdata obfuscation (verified: it is an INVOLUTION — swap(swap(x))==x).
// Loop exactly as rix.exe 0x43E4B0 does it: i = 2, 5, 8, ... < len(32):
// swap s[i] <-> s[i-2].
static void SwapTuples(char* s)
{
    for (size_t i = 2; i < 32; i += 3) {
        char t = s[i]; s[i] = s[i-2]; s[i-2] = t;
    }
}

// MD5 of OUR OWN FILE on disk, UPPERCASE hex — the exact format the checker
// compares against (verified: the game's formatter is uppercase, because the
// original file passes with the uppercase transformed baked value).
static bool ComputeSelfMD5Upper(char out[33])
{
    char path[MAX_PATH] = "";
    if (!GetModuleFileNameA((HMODULE)&__ImageBase, path, MAX_PATH)) return false;
    HANDLE f = CreateFileA(path, GENERIC_READ,
                           FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                           NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return false;
    MD5Ctx ctx; MD5Init(&ctx);
    unsigned char buf[4096]; DWORD n = 0;
    while (ReadFile(f, buf, sizeof(buf), &n, NULL) && n) MD5Update(&ctx, buf, n);
    CloseHandle(f);
    unsigned char dg[16]; MD5Final(dg, &ctx);
    for (int i = 0; i < 16; ++i) sprintf(out + 2*i, "%02X", dg[i]);
    out[32] = 0;
    return true;
}

static bool PatchBuddy2ExpectedHash()
{
    BYTE* rix = (BYTE*)GetModuleHandle(NULL);
    if ((DWORD)rix != kRixImageBase) {
        LogLine("hash-patch SKIPPED: host base 0x%08X != mapped 0x%08X",
                (DWORD)rix, kRixImageBase);
        return false;
    }
    char* slot = (char*)(rix + (kRixBuddy2HashVA - kRixImageBase));
    if (memcmp(slot, kRixBakedBuddy2, 32) != 0) {
        LogLine("hash-patch SKIPPED: baked slot @0x%08X is not the retail "
                "A03A9A44.. (client build mismatch) - exit-guard still on",
                kRixBuddy2HashVA);
        return false;
    }
    if (memcmp((void*)(rix + (kRixBuddy2PathVA - kRixImageBase)),
               "Bin\\Buddy2.dll", 15) != 0) {
        LogLine("hash-patch SKIPPED: table layout unexpected (path str)");
        return false;
    }
    char self[33];
    if (!ComputeSelfMD5Upper(self)) {
        LogLine("hash-patch SKIPPED: cannot MD5 our own file (gle=%u)",
                (unsigned)GetLastError());
        return false;
    }
    SwapTuples(self);                        // bake it in the obfuscated form
    DWORD oldProt = 0;
    if (!VirtualProtect(slot, 32, PAGE_READWRITE, &oldProt)) {
        LogLine("hash-patch FAIL: VirtualProtect on 0x%08X", kRixBuddy2HashVA);
        return false;
    }
    memcpy(slot, self, 32);
    VirtualProtect(slot, 32, oldProt, &oldProt);
    FlushInstructionCache(GetCurrentProcess(), slot, 32);
    LogLine("integrity-hash: Bin\\Buddy2.dll expected patched - the check "
            "now passes honestly (self-hash)");
    return true;
}

// -----------------------------------------------------------------------------
// FASE 1 hook: CNet::SendChatDataInGame(char* text, int flag)
// In-match room chat. Pass-through + logging + CNet 'this' capture.
// The captured instance lets later phases call the ORIGINAL function for
// synthesized GM chat (hotkeys), exactly like the game itself does.
//
// NOTE (S83): this is a FREE function, so it cannot be __thiscall in MSVC
// (C3865). It is declared RIX_HOOKCC = __fastcall(self, edx, ...) instead:
// the game still calls this IAT slot with the thiscall protocol, which the
// fastcall signature receives exactly (see the RIX_HOOKCC comment above).
// -----------------------------------------------------------------------------
// FASE 2 (S86): RixTryCommand is defined with the other FASE 2 code below —
// forward-declared here because the hook comes first in the file.
static bool RixTryCommand(const char* text);

static void RIX_HOOKCC Hook_SendChatDataInGame(void* self, void* /*edx*/,
                                               char* text, int flag)
{
    if (self) g_pCNetInstance = self;     // keep the freshest CNet (learn)
    if (flag) g_dwChatFlag = (DWORD)flag; // S87: mirror the REAL chat flag
    if (text && text[0]) {
        // FASE 3: remember the context — replies and hotkeys route by it
        g_eChatCtx = RIX_CTX_MATCH;
        g_eLastChatCtx = RIX_CTX_MATCH;
        // FASE 2: try the /rix console FIRST. A consumed line is executed
        // client-side and NEVER reaches the server — which mirrors the
        // server's own Op_FieldChat behaviour (unknown "/" lines are
        // silently dropped there anyway, IsSlashCommand).
        if (RixTryCommand(text)) return;

        // log plain ASCII chat, clip long strings. S88: also log the RETURN
        // ADDRESS (rix.exe call site) — typed chat comes from the chat-box
        // send site, engine events ("Let's move to our territory...") come
        // from the golem-mode sites; one glance at the log now tells them
        // apart.
        char buf[160]; size_t i = 0;
        for (; text[i] && i < sizeof(buf)-1; ++i) {
            buf[i] = (text[i] >= 0x20 && text[i] < 0x7F) ? text[i] : '?';
        }
        buf[i] = 0;
        LogLine("ingame-chat flag=%d len=%d caller=0x%08X text=\"%s\" "
                "cnet=0x%08X",
                flag, (int)strlen(text), (DWORD)(size_t)RIX_RETADDR(),
                buf, (DWORD)self);
    }
    // pass-through — resolve the original defensively: the captured IAT
    // content is the same engine function GetProcAddress gave us. If both
    // are somehow missing, drop the line and log — NEVER crash the chat.
    PFN_SendChatDataInGame pfn = g_pfnSendChatDataInGame;
    if (!pfn && g_pfnOrigIatChat)
        pfn = (PFN_SendChatDataInGame)g_pfnOrigIatChat;
    if (!pfn) {
        LogLine("chat dropped: original SendChatDataInGame unresolved");
        return;
    }
    pfn(self, text, flag);                                   // pass-through
}

// -----------------------------------------------------------------------------
// Synthesized GM chat (FASE 3 target: lobby path; FASE 1 uses in-game path)
//
// S87 TRUTH (full engine RE): this call ONLY TRANSMITS. It never draws
// anything on the sender's screen and the P2P loop inside the engine skips
// YOUR OWN slot - the rix.exe chat box draws your own typed lines itself.
// Every call here is "on the air": other players see it, you alone do not.
// (That is why FASE-2 replies logged "send-chat ok" while the chat window
// stayed silent. The DISPLAY half now lives in RixPrintLocal below.)
// -----------------------------------------------------------------------------
static void SendInGameChat(const char* msg)
{
    if (!g_pfnSendChatDataInGame || !g_pCNetInstance) {
        LogLine("send-chat skipped: cnet/func not ready yet");
        return;
    }
    if (!msg || !msg[0]) return;
    if (strlen(msg) > 120) {
        // S86: the v925 server DISCONNECTS (code 128) any field-chat line
        // of 129+ bytes (Op_FieldChat, GameText.ByteCount >= 129) — the
        // chat box itself keeps typed lines short, but our SYNTHESIZED
        // sends bypass the box, so we enforce the cap here.
        LogLine("send-chat dropped: len %d > 120 cap", (int)strlen(msg));
        return;
    }
    __try {
        // S87: flag=1 in every REAL chat line observed (player text AND the
        // golem event notice). The flag travels INSIDE the datagram, so we
        // transmit with exactly what the game itself uses, never a guess.
        g_pfnSendChatDataInGame(g_pCNetInstance, (char*)msg, (int)g_dwChatFlag);
        LogLine("send-chat TX ok (flag=%d): \"%s\"", (int)g_dwChatFlag, msg);
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("send-chat SEH exception (ignored)");
    }
}

// -----------------------------------------------------------------------------
// FASE 3 (S89): the LOBBY / ROOM halves.
//
// Hooks: the game calls SendChannelChat(0x460DF0) when a line is typed in
// the CHANNEL chat box and SendFieldChatTCP(0x462090) for the ROOM chat
// box (both pre-match; in-match chat is the FASE 1-2 UDP path). Our detour
// runs on the game/UI thread: /rix lines are parsed+executed+swallowed,
// anything else passes through to the trampoline untouched.
// -----------------------------------------------------------------------------
// forward decls (definitions live with the FASE 2 / S87 code below)
static void RixPrintLocal(const char* sender, const char* text);
static bool RixEqI(const char* a, const char* b);

// rix.exe absolute VA -> runtime pointer (rebase-checked, NULL on any doubt)
static BYTE* RixVa(DWORD absVA)
{
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    if (!rixBase || (DWORD)rixBase != kRixImageBase) return NULL;
    return rixBase + (absVA - kRixImageBase);
}

// The handler object (== the world-net object). NULL until the world
// connection is initialized; read LAZILY every time.
static void* RixHandlerObj()
{
    DWORD* pp = (DWORD*)RixVa(kRixHandlerObjPtr);
    if (!pp) return NULL;
    DWORD obj = 0;
    __try { obj = *pp; } __except(EXCEPTION_EXECUTE_HANDLER) { obj = 0; }
    if (!obj) return NULL;
    // vtable sanity: the ctor 0x426570 stores 0x600804 into [obj]
    DWORD vt = 0;
    __try { vt = *(DWORD*)obj; } __except(EXCEPTION_EXECUTE_HANDLER) { vt = 0; }
    DWORD wantVt = (DWORD)RixVa(kRixVtableVA);
    if (!vt || !wantVt || vt != wantVt) return NULL;
    return (void*)obj;
}

static void* RixWorldNetObj()
{
    DWORD* pp = (DWORD*)RixVa(kRixWorldNetPtr);
    if (!pp) return NULL;
    DWORD obj = 0;
    __try { obj = *pp; } __except(EXCEPTION_EXECUTE_HANDLER) { obj = 0; }
    return obj ? (void*)obj : NULL;
}

// ---- LOCAL DISPLAY (lobby/room chat box) -----------------------------------
// Both vt methods are STATE-GATED inside the game (channel line checks
// screen state 0x17, room line checks 0x1F): calling them on the wrong
// screen is a silent no-op, and both are SEH-guarded here as well.
// slot=0 on the channel line is the "plain line, no name lookup" branch
// (verified at 0x40D536: CTString(text) -> chatbox add 0x572470).
static bool RixPrintChannelLine(const char* text)
{
    void* obj = RixHandlerObj();
    if (!obj) return false;
    PFN_VtChannelLine fn =
        *(PFN_VtChannelLine*)((BYTE*)*(DWORD*)obj + kVtOff_ChannelLine);
    if (!fn) return false;
    __try {
        fn(obj, 0, 0, text);
        LogLine("lobby-print ok (vt+0x200)");
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("lobby-print SEH (vt+0x200)");
        return false;
    }
}

// Room line: (our own seat -> "MyName: text" like a typed line). Seat comes
// from engine GetMySlotNumber(GetGlobalFieldInfo()); 0 if unavailable.
static bool RixPrintRoomLine(const char* text)
{
    void* obj = RixHandlerObj();
    if (!obj) return false;
    unsigned char seat = 0;
    if (g_pfnGetGlobalFieldInfo && g_pfnGetMySlotNumber) {
        __try {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi) seat = g_pfnGetMySlotNumber(fi);
        } __except(EXCEPTION_EXECUTE_HANDLER) { seat = 0; }
    }
    PFN_VtRoomLine fn =
        *(PFN_VtRoomLine*)((BYTE*)*(DWORD*)obj + kVtOff_RoomLine);
    if (!fn) return false;
    __try {
        fn(obj, seat, text);
        LogLine("room-print ok (vt+0x290 seat=%d)", (int)seat);
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("room-print SEH (vt+0x290)");
        return false;
    }
}

// ---- FAKE RX FRAME (thread-safe display from OUR hotkey thread) ------------
// The game's main thread pumps the RX queue (0x470EA0) and dispatches every
// node through 0x46F850; a code-34 node with [slot=0][flag=0][text] draws
// exactly like a real received channel chat line, and a code-71 node with
// [seat][text] draws like a room line. We allocate the node with the game's
// own layout {u16 code; u16 len; char data[0x2000]; node* next} and link it
// at the tail under the game's RX critical section — the display then
// happens ON the game thread, so this is safe to call from ANY thread
// (this is the ONLY display route the hotkey thread may use).
static bool RixQueueChatLine(WORD code, const void* data, WORD dataLen)
{
    void* obj = RixWorldNetObj();
    if (!obj) return false;
    if (!data || !dataLen) return false;
    if (dataLen > 0x2000) return false;
    BYTE* node = (BYTE*)calloc(1, 0x2008);    // zeroed: next=NULL
    if (!node) return false;
    *(WORD*)(node + 0) = code;
    *(WORD*)(node + 2) = dataLen;
    memcpy(node + 4, data, dataLen);
    __try {
        EnterCriticalSection((CRITICAL_SECTION*)((BYTE*)obj +
                                                kWorldOff_CryptoCs));
        DWORD* pHead = (DWORD*)((BYTE*)obj + kWorldOff_RxHead);
        DWORD* pTail = (DWORD*)((BYTE*)obj + kWorldOff_RxTail);
        if (*pTail) *(DWORD*)(*pTail + 0x2004) = (DWORD)node;
        else        *pHead = (DWORD)node;
        *pTail = (DWORD)node;
        LeaveCriticalSection((CRITICAL_SECTION*)((BYTE*)obj +
                                                 kWorldOff_CryptoCs));
        LogLine("rx-queue ok (code=%d len=%d)", (int)code, (int)dataLen);
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("rx-queue SEH (node dropped)");
        free(node);
        return false;
    }
}

// Queue a channel line (code 34, slot 0 = plain line, no name lookup).
static bool RixQueueChannelLine(const char* text)
{
    if (!text) return false;
    size_t n = strlen(text);
    if (n > 120) n = 120;
    char data[128];
    data[0] = 0;                              // channelSlot 0
    data[1] = 0;                              // flag 0
    memcpy(data + 2, text, n);
    data[2 + n] = 0;                          // CString terminator
    return RixQueueChatLine(kLobbyCode_ChannelChat, data, (WORD)(2 + n + 1));
}

// Queue a room line (code 71, [own seat][text] — the 0x463A50 handler reads
// data[0]=seat and data+1=text). Own seat via engine GetMySlotNumber.
static bool RixQueueRoomLine(const char* text)
{
    if (!text) return false;
    unsigned char seat = 0;
    if (g_pfnGetGlobalFieldInfo && g_pfnGetMySlotNumber) {
        __try {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi) seat = g_pfnGetMySlotNumber(fi);
        } __except(EXCEPTION_EXECUTE_HANDLER) { seat = 0; }
    }
    size_t n = strlen(text);
    if (n > 120) n = 120;
    char data[128];
    data[0] = (char)seat;
    memcpy(data + 1, text, n);
    data[1 + n] = 0;
    return RixQueueChatLine(71, data, (WORD)(1 + n + 1));
}

// ASYNC echo for the hotkey thread ONLY (never touches the UI directly):
// channel line in lobby context, room line in room context, nothing
// elsewhere (the game state-gates the handlers anyway).
static void RixEchoAsync(const char* text)
{
    char line[140];
    snprintf(line, sizeof(line), "[RiXGM] %s", text);
    line[sizeof(line) - 1] = 0;
    if (g_eLastChatCtx == RIX_CTX_ROOM) RixQueueRoomLine(line);
    else                                RixQueueChannelLine(line);
}

// ---- FASE 5 (S91): THE CREATURE ENGINE --------------------------------------
//
// Everything below mirrors the retail master-golem spawn code
// (entitiesmp 0x3513032D..0x351303C5) instruction for instruction:
//   placement from a live entity (we use OUR player instead of the
//   "Player Start - EVENTMONSTER" marker), GetCreatureStr(slot) for the
//   class name, CreateEventCreature(session, pl, cls), then the created
//   entity serializes itself into a CNetMessage (vtable slot 1) and the
//   message goes out as opcode 0x309 through SendToOtherClientReliable.
// The receiving clients re-create the creature with the game's own code,
// exactly like they re-create the golem every round.

static bool RixIsInMatch();      // defined with the context probes below
// Queue a NOTICE line (code 99): draws "[GM] <text>" through vt[192].
// Unlike the channel (state 0x17) and room (state 0x1F) chat handlers,
// the notice handler ONLY checks that the handler object exists - it
// renders in EVERY context (that is how real /aviso notices reach you in
// a match). Payload = [text][0] (the case-99 thunk lstrcpyA's it into a
// 0x88 stack buffer - we cap at 120). Thread-safe by design: this uses
// the SAME RX-queue-under-CS route as the channel/room lines.
static bool RixQueueNoticeLine(const char* text)
{
    if (!text) return false;
    size_t n = strlen(text);
    if (n > 120) n = 120;
    char data[128];
    memcpy(data, text, n);
    data[n] = 0;
    return RixQueueChatLine(99, data, (WORD)(n + 1));
}

// Normalize a user-supplied creature id: the game's own wire format
// carries the ITEM id (0x1F40 + slot) but GetCreatureStr takes the SLOT.
// We accept both (>= 0x1F40 = item id, else slot) exactly like /rix spawn.
static int RixCreatureSlotFromId(int id)
{
    if (id >= 0x1F40) id -= 0x1F40;
    if (id < 0) id = 0;
    if (id > 250) id = 250;                   // creatures.dat sanity bound
    return id;
}

// S92 FIX (the "api de criaturas no lista" bug): re-evaluate the creature
// api gate ON DEMAND. Cheap + idempotent: re-reads the _pNetwork global
// (the engine fills it once the network comes up), recomputes g_pCNet-
// Instance and the readiness flag. Called from every spawn entry point
// and from a ~1 Hz self-heal inside the pump heartbeat, so the api turns
// READY by itself the moment the engine is alive.
static bool RixRefreshCreatureApi(bool bForce)
{
    if (g_bCreatureApiReady && !bForce) {
        DWORD now = GetTickCount();
        if (now - g_dwLastApiRefreshTick < 1000) return true;
    }
    g_dwLastApiRefreshTick = GetTickCount();
    if (g_ppEngineNetwork) {
        void* pNet = NULL;
        __try { pNet = *g_ppEngineNetwork; }
        __except(EXCEPTION_EXECUTE_HANDLER) { pNet = NULL; }
        void* pCNet = pNet ? (void*)((BYTE*)pNet + 0x119C) : NULL;
        if (pCNet && pCNet != g_pCNetInstance) {
            g_pCNetInstance = pCNet;
            LogLine("api: _pNetwork vivo (CNet=0x%08X)", (DWORD)pCNet);
        } else if (!pCNet && g_pCNetInstance) {
            g_pCNetInstance = NULL;             // engine tore it down
        }
    }
    g_bCreatureApiReady =
        g_pfnCreateEventCreature && g_pfnSendOtherReliable &&
        g_pfnNetMsgCtor && g_pfnNetMsgDtor && g_pfnGetPlacement &&
        g_pfnGetPlayerField && g_pfnGetCreatureStr &&
        g_pfnGetGlobalFieldInfo && g_pfnIsGamePlaying &&
        g_ppEngineNetwork && g_pCNetInstance;
    return g_bCreatureApiReady;
}

// S92: name the ONE thing that is missing (status lines get precise).
static const char* RixCreatureApiMissing()
{
    if (!g_pfnCreateEventCreature) return "CreateEventCreature (engine)";
    if (!g_pfnSendOtherReliable)   return "SendToOtherClientReliable (engine)";
    if (!g_pfnNetMsgCtor || !g_pfnNetMsgDtor) return "CNetMessage ctor/dtor";
    if (!g_pfnGetPlacement)        return "GetPlacement (engine)";
    if (!g_pfnGetPlayerField)      return "GetPlayer@FieldInfo (engine)";
    if (!g_pfnGetCreatureStr)      return "GetCreatureStr (entitiesmp)";
    if (!g_pfnGetGlobalFieldInfo || !g_pfnIsGamePlaying)
                                   return "sondas FieldInfo (engine)";
    if (!g_ppEngineNetwork)        return "_pNetwork (engine)";
    if (!g_pCNetInstance)          return "CNet NULL (conectate primero)";
    return "";
}

// Publish a spawn result (game thread writes; the panel polls). Also
// logged. Called after every execute attempt.
static void RixSpawnReport(const char* fmt, ...)
{
    char buf[160];
    va_list ap; va_start(ap, fmt);
    vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    buf[sizeof(buf) - 1] = 0;
    if (g_bCsSpawnInit) EnterCriticalSection(&g_csSpawnResult);
    strncpy(g_szSpawnResult, buf, sizeof(g_szSpawnResult) - 1);
    g_szSpawnResult[sizeof(g_szSpawnResult) - 1] = 0;
    if (g_bCsSpawnInit) LeaveCriticalSection(&g_csSpawnResult);
    InterlockedIncrement(&g_lSpawnResultSeq);
    LogLine("spawn: %s", buf);
}

// THE EXECUTOR - GAME THREAD ONLY (called from the /rix chat console
// directly, or from the pump drain below). SEH-guarded end to end: any
// surprise inside the engine simply reports and returns false.
static bool RixSpawnCreatureExecute(int slot, int count, bool broadcast)
{
    char rep[160];
    if (!RixRefreshCreatureApi(true)) {          // S92: live re-check
        RixSpawnReport("api incompleta: falta %s",
                       RixCreatureApiMissing());
        return false;
    }
    if (!RixIsInMatch()) {
        RixSpawnReport("solo dentro de una PARTIDA (en partida se invoca)");
        return false;
    }
    // S95: "siempre max 3 en salas" - the panel/hotkey/commands honor the
    // configured per-action cap ([creatures] max, default 3) instead of the
    // engine pool's 9. The 3 equipped-cell keys can never exceed 3 anyway.
    if (count < 1) count = 1;
    if (count > cfg_creatureMax) {
        RixSpawnReport("count %d > limite %d ([creatures] max) - recortado",
                       count, cfg_creatureMax);
        count = cfg_creatureMax;
    }
    slot = RixCreatureSlotFromId(slot);

    int made = 0;
    __try {
        void* fi = g_pfnGetGlobalFieldInfo();
        if (!fi) { RixSpawnReport("FieldInfo no disponible"); return false; }
        unsigned char mySlot = 0;
        __try { mySlot = *(unsigned char*)((BYTE*)fi + kFieldOff_MySlot); }
        __except(EXCEPTION_EXECUTE_HANDLER) { mySlot = 0; }
        void* me = g_pfnGetPlayerField(fi, mySlot);
        if (!me) { RixSpawnReport("jugador propio no encontrado (slot %d)",
                                  (int)mySlot); return false; }
        void* pNet = NULL;
        __try { pNet = *g_ppEngineNetwork; }
        __except(EXCEPTION_EXECUTE_HANDLER) { pNet = NULL; }
        if (!pNet) { RixSpawnReport("_pNetwork sin instancia"); return false; }
        void* session = *(void**)((BYTE*)pNet + kNetOff_SessionState);
        if (!session) { RixSpawnReport("CSessionState no disponible");
                        return false; }

        // S95 FIX (the "SEH dentro del motor / spawn abortado" bug):
        // CreateEventCreature@CSessionState takes the CTString BY VALUE =
        // its single char* member pushed as ONE dword (proven at BOTH retail
        // call sites: entitiesmp 0x35130359 and rix.exe 0x4129FE leave the
        // 4-byte sret temp on the stack as the argument). The old code passed
        // the ARRAY (=&cls[0]) - the engine then StringDuplicate'd the raw
        // pointer bytes as a "filename", CStock_CEntityClass::Obtain_t threw
        // on the garbage name and our SEH reported "spawn abortado".
        //
        // OWNERSHIP (proven in engine 0x36122180..0x36122216): the function
        // StringDuplicate()s the name, spawns, then StringFree()s BOTH the
        // copy AND OUR string ([ebp+0xc]) - it CONSUMES the CTString. That is
        // why the retail sites never dtor it after the call. So:
        //   * GetCreatureStr FRESH for every creature (a freed string must
        //     never be reused for the next iteration);
        //   * NEVER g_pfnCTStringDtor after a handed-off call (double free);
        //   * dtor only on the pre-check path where we still own it.
        for (int i = 0; i < count; ++i) {
            void* cls[1] = { NULL };
            g_pfnGetCreatureStr(cls, (unsigned long)slot);
            const char* clsName = (const char*)cls[0];
            LogLine("spawn: slot=%d cls=\"%s\" session=0x%08X (intento %d/%d)",
                    slot, clsName ? clsName : "(null)", (DWORD)session,
                    i + 1, count);
            if (!clsName || !clsName[0]) {
                if (cls[0]) g_pfnCTStringDtor(cls);   // ours: nobody consumed it
                RixSpawnReport("slot %d no mapea a clase (criatura inexistente?)",
                               slot);
                break;
            }
            // my placement, copied out of the player entity, with a small
            // x-offset so multi spawns do not stack inside each other
            // (CPlacement3D = 3 floats pos + 3 floats rotation = 24 bytes)
            BYTE pl[24];
            void* ppl = g_pfnGetPlacement(me);
            if (!ppl) {
                g_pfnCTStringDtor(cls);               // ours again
                break;
            }
            memcpy(pl, ppl, sizeof(pl));
            *(float*)(pl + 0) += 2.0f * (float)i;

            // the retail convention: pass cls[0] (the char* VALUE), the
            // engine consumes and frees it - even when it returns NULL.
            void* ent = g_pfnCreateEventCreature(session, pl, cls[0]);
            if (!ent) {
                RixSpawnReport("CreateEventCreature devolvio NULL (slot %d, "
                               "intento %d/%d)", slot, i + 1, count);
                break;
            }
            ++made;
            // S98 FIX ("la criatura nace pero al rato se bug y se sale"):
            // every NPC carries a class-default LIFETIME. The owner-side
            // tick (entitiesmp 0x35259600, gated by IsLocalEntity) fires
            // ENpcDisappear when (now - [ent+0x39B4]) >= [ent+0x7E0] and the
            // event removes the creature EVERYWHERE. Cell creatures
            // (Golem/Taurus/...) ship short retail lifetimes, so our spawns
            // expired exactly like retail summons. Fix: zero the spawn
            // stamp and write a huge lifetime BEFORE the serialize/broadcast
            // (if the serializer carries the fields, receivers benefit too;
            // if not, their replicas are not IsLocalEntity there and never
            // expire on their own). Kill-switch: [creatures] eternal=0.
            if (cfg_creatureEternal) {
                __try {
                    *(float*)((BYTE*)ent + kNpcOff_SpawnTime) = 0.0f;
                    *(float*)((BYTE*)ent + kNpcOff_LifeTime)  = kRixEternalLife;
                } __except (EXCEPTION_EXECUTE_HANDLER) {
                    LogLine("spawn: vida perpetua omitida (SEH - sigue "
                            "la vida de fabrica)");
                }
            }
            // S99 (fase 9): THE TEAM WRITE. The engine already assigns the
            // retail map-npc team (CreateEventCreature -> CreateMapNpc H=1
            // -> SetEntityIdIndex(0x14, regSlot) = GRAY wild); here we make
            // the CHOSEN team real by overwriting +0x26C AFTER the create
            // and BEFORE the serialize/broadcast (GetInitData copies +0x26C
            // into the inner payload for kind-3 npcs, so peers receive the
            // same team through the very same 0x309 packet - no wire change).
            // +0x26D is NEVER touched: it stays the map-registry slot that
            // AddRemoteMapNpc/GetEntity/ClearNpcID use to find/dereg the
            // creature (kind-3 lookups only ever read +0x26D).
            //   team 0 WILD    -> 0x14 (gray: attacks everyone, stage style)
            //   team 1 ALLY   -> my seat (my side: team-protected from me)
            //   team 2 ENEMY  -> mirror seat mySeat^0x0A (opposite side)
            {
                BYTE teamByte = kRixTeamWild;
                const char* why = "salvaje 0x14";
                if (cfg_creatureTeam == 1) {
                    teamByte = (BYTE)mySlot;
                    why = "aliado (mi asiento)";
                    if (mySlot > 0x13) {          // observer/weird slot: stay
                        teamByte = kRixTeamWild;  // gray rather than invent
                        why = "aliado imposible (asiento>19) -> salvaje";
                    }
                } else if (cfg_creatureTeam == 2) {
                    // mirror seat: red 0..9 <-> blue 10..19 (always valid)
                    BYTE ms = (mySlot > 0x13) ? 0 : (BYTE)mySlot;
                    teamByte = (ms < 0x0A) ? (BYTE)(ms + 0x0A) : (BYTE)(ms - 0x0A);
                    why = "enemigo (asiento espejo)";
                }
                __try {
                    *(BYTE*)((BYTE*)ent + kNpcOff_TeamSlot) = teamByte;
                    LogLine("spawn: equipo %s -> [+0x26C]=0x%02X "
                            "(+0x26D=0x%02X intacto)",
                            why, (unsigned)teamByte,
                            (unsigned)*(BYTE*)((BYTE*)ent + kNpcOff_TeamSub));
                } __except (EXCEPTION_EXECUTE_HANDLER) {
                    LogLine("spawn: escritura de equipo omitida (SEH)");
                }
            }
            if (broadcast) {
                // retail serialize + broadcast: entity->vt[1](msg) then
                // SendToOtherClientReliable(CNet, 0x309, &msg)
                void* msg = calloc(1, kCbNetMessage + 0x10);
                if (msg) {
                    __try {
                        g_pfnNetMsgCtor(msg);
                        void** vt = *(void***)ent;
                        if (vt && vt[1])
                            ((PFN_EntitySerialize)vt[1])(ent, msg);
                        if (g_pCNetInstance)
                            g_pfnSendOtherReliable(g_pCNetInstance,
                                                   kNetCode_CreatureEvent, msg);
                        LogLine("spawn: ent=0x%08X TX 0x309 ok",
                                (DWORD)ent);
                    } __except(EXCEPTION_EXECUTE_HANDLER) {
                        LogLine("spawn: TX SEH (ent local creada, broadcast "
                                "fallido)");
                    }
                    g_pfnNetMsgDtor(msg);
                    free(msg);
                }
            }
        }
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        RixSpawnReport("SEH dentro del motor (spawn abortado)");
        return false;
    }
    if (made > 0) {
        snprintf(rep, sizeof(rep), "OK: %d x slot %d [item %d] [%s]%s%s",
                 made, slot, slot + 0x1F40,
                 RixTeamName(cfg_creatureTeam),
                 cfg_creatureEternal ? " vida perpetua" : "",
                 broadcast ? " (TX 0x309)" : " (local)");
        RixSpawnReport("%s", rep);
        return true;
    }
    return false;
}

// Queue a spawn from ANY thread (panel button / hotkey). The request is
// drained ON THE GAME THREAD by the pump detour below - entity creation
// never runs on our threads. Returns false when a request is already
// pending (the caller reports it).
static bool RixQueueSpawn(int slot, int count)
{
    if (!RixRefreshCreatureApi(false)) return false;  // S92: live gate
    if (count < 1) count = 1;
    if (count > cfg_creatureMax) count = cfg_creatureMax;  // S95: cap 3
    LONG packed = (LONG)((slot + 1) | (count << 16));
    LONG prev = InterlockedExchange(&g_lSpawnPending, packed);
    if (prev != 0) {                            // something still queued
        InterlockedExchange(&g_lSpawnPending, prev);   // restore, not ours
        return false;
    }
    return true;
}

// =============================================================================
// FASE 10 (S100): THE STREAM GUARD - "crash despues de invocar" FIXED.
//
// (RixReply is defined later in the file; forward-declared here so the
// guard/diag block can live next to the engine facts it documents.)
static void RixReply(const char* fmt, ...);
//
// THE CRASH (Windows Event 1000, 12/07/2026 20:21:36, user's client):
//   rix.exe -> Engine.dll, exception 0xC0000005, offset 0x0004CA13.
//   0x4CA13 = CTStream::ExpectID_t+0x53: `mov ecx, dword ptr [eax]` with
//   eax = [stream+0x14] = the READ CURSOR of a CTStream. The cursor was
//   invalid (unopened/failed/freed stream) and the 4-byte chunk-ID read
//   faulted. A second event (20:19:43, KERNELBASE 0x119632, 0xC0000005)
//   matches the same broken-load class (a Win32 string/memcpy on the
//   garbage the bad stream produced).
//
// WHO CALLS ExpectID_t: the WHOLE model/anim/mesh/skeleton/texture loader
// family (all verified in Engine.dll this session, see DICCIONARIO-
// STREAMS.txt): the ReadModelInstance_t family (0x41CA0 "MICB/AFBB",
// 0x41E80 "MSHI/MESH/MITS/TITX", 0x421A0 "MIOF", 0x422F0 "SKMI",
// 0x42920 "MIAQ/AQAL/ALPA/PASP", 0x42B90 "MI3A/MI03/MISF"), the ANIM
// loader (0x2B610 "ADAT" - .ba files), the ANIM OBJECT loader (0x2BD30
// "ANOB"), the mesh/texture loaders (0x40B00 "MTEX", 0x412B0 "BRSI/MESH",
// 0x413F0 "SKEL", 0x414B0 "MTEX/ATCH") plus ReadFullChunk_t /
// ReadDictionary_t / DictionaryReadBegin_t. I.e. THE CRASH IS INSIDE THE
// CLIENT'S MODEL-FILE LOADING PIPELINE - exactly what runs when the
// summoned AngelKnight boss starts its sword-rain attack and lazily loads
// Modelssv\npc\AngelKnight\Angelknight_Sword_Fire\* (the only hand-edited
// model assets in this install - v25 edited the two .smc collision boxes).
//
// CTStream LAYOUT (verified: GetPos_t 0x4C2F0, UpdateMaxPos 0x2CB0,
// GetDescription 0x2CE0, ExpectID_t 0x4C9C0, Read_t 0x2F20):
//   +0x00 vtable | +0x0C buffer BASE | +0x14 READ CURSOR | +0x1C max pos
//   +0x20 CTString description (char* = the FILENAME we log)
// The 4 chunk functions read [this+0x14] DIRECTLY, NO bounds check -
// a broken stream = guaranteed 0xC0000005, no exception handler in
// between (the SEH frames in these functions are stack-unwind scopes,
// they do NOT catch the AV).
//
// THE FIX (runtime, zero files patched on disk, MD5s untouched):
// detour the four chunk-boundary functions IN ENGINE.DLL at runtime and
// PRE-VALIDATE the cursor. If it is unreadable we point it at a 16-byte
// dummy buffer holding "RiX!" - a chunk ID that matches NOTHING - so the
// ORIGINAL code executes its own `throw` ("Chunk ID validation failed"),
// the engine's stock exception machinery unwinds the load cleanly and the
// game keeps running (the model just fails to load, like any corrupt
// file). Read_t additionally ZERO-FILLS the destination so the following
// chunk-ID compares can never accidentally match garbage.
//
// Every deflection is LOGGED with the stream's description (the FILENAME
// being loaded) - so the next run names the exact broken asset. The
// counters show in /rix status; /rix diag checks the whole sword-fire
// file chain on disk without loading it.
//
// ABI (thiscall originals, S83 fastcall trick, same as the chat detours):
//   ExpectID_t(this, const CChunkID&)            ret 4
//   GetID_t(this, CChunkID* sret) -> returns sret ret 4   [sret verified:
//     0x4C905 mov esi,[ebp+8]; writes 5 bytes through it; eax=esi; ret 4]
//   ReadFullChunk_t(this, cid, void*, long)       ret 0xC
//   Read_t(this, void* dst, long len)             ret 8
// Prologue steals are on CLEAN instruction boundaries (verified with
// capstone: fn+steal must BE an instruction start), position-independent,
// patch = E9 rel32 + NOP padding to the steal length, trampoline = the
// stolen bytes verbatim + E9 back to fn+stealLen:
//   ExpectID_t      0x4C9C0: 5 bytes 55 8B EC 6A FF  (push ebp;mov ebp,esp;push -1)
//   GetID_t         0x4C8E0: 6 bytes 55 8B EC 83 EC 0C  (push ebp;mov ebp,esp;
//     sub esp,0xC - 6 NOT 5: the sub is a 3-byte instruction ending at
//     fn+5, a 5-byte steal would SPLIT it and desync the trampoline)
//   ReadFullChunk_t 0x4CC60: 5 bytes 55 8B EC 6A FF
//   Read_t          0x2F20: 5 bytes 55 8B EC 56 57 (push ebp;mov ebp,esp;push esi;push edi)
// Install gates: Engine.dll loaded + PE TimeDateStamp 0x57733B19 (the
// client build, matches the repo engine.dll byte for byte) + live prologue
// == signature. Install runs ON THE GAME THREAD (pump tick, same
// discipline as the S89 chat detours: no stream read can be in flight on
// the installing thread). Restore on DLL_PROCESS_DETACH with the same
// identity check (the E9 must still land on our hook).
// =============================================================================

// --- Engine.dll facts (RVAs = VA - 0x36000000, verified this session) --------
static const DWORD kEngImageBase    = 0x36000000;
static const DWORD kEngTimeStamp    = 0x57733B19;   // client Engine.dll build
static const DWORD kEngRva_ExpectID = 0x0004C9C0;
static const DWORD kEngRva_GetID    = 0x0004C8E0;
static const DWORD kEngRva_ReadFull = 0x0004CC60;
static const DWORD kEngRva_ReadT    = 0x00002F20;
static const DWORD kEngOff_Cursor   = 0x14;         // read cursor
static const DWORD kEngOff_Desc     = 0x20;         // CTString description

typedef void  (RIX_THISCALL *PFN_EngExpectID)(void* self, const void* cid);
typedef void* (RIX_THISCALL *PFN_EngGetID)(void* self, void* retBuf);
typedef void  (RIX_THISCALL *PFN_EngReadFull)(void* self, const void* cid,
                                              void* buf, long len);
typedef void  (RIX_THISCALL *PFN_EngReadT)(void* self, void* dst, long len);

struct RixEngDetour {
    BYTE*        fn;         // absolute VA of the target
    BYTE*        tramp;      // stolen bytes + jmp fn+stealLen
    BYTE         orig[8];    // stock bytes for the detach restore
    int          len;        // steal length in bytes (5 or 6)
    bool         installed;
    const char*  tag;
};
static RixEngDetour g_sgDet[4];        // 0=ExpectID 1=GetID 2=ReadFull 3=ReadT
static volatile LONG g_lSgDeflects = 0;// total deflections since load
static bool cfg_sgEnabled = true;      // [guard] enabled (install+enforce)
static bool cfg_sgLog     = true;      // [guard] log (deflection lines)
// the dummy chunk: 4 printable bytes that are never a legal chunk ID, so
// the original compare/throw path always fires. 16 bytes so even several
// consecutive unhooked reads stay inside it.
static BYTE g_abSgDummy[16] = { 'R','i','X','!', 0,0,0,0,
                                0,0,0,0, 0,0,0,0 };

// SEH read probe (no IsBadReadPtr: zero API dependency, works everywhere;
// zero cost while the page is readable - the handler only runs on a fault)
static bool RixSgBadRead4(const void* p)
{
    __try {
        volatile DWORD v = *(volatile const DWORD*)p;
        (void)v;
        return false;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return true;
    }
}

// fetch stream+0x14 and validate it can host a 4-byte read.
// returns false + the raw value through pCur when the stream is broken.
static bool RixSgCursorOk(void* stream, DWORD* pCur)
{
    *pCur = 0;
    __try {
        *pCur = *(DWORD*)((BYTE*)stream + kEngOff_Cursor);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;                       // the stream object itself is bad
    }
    if (*pCur == 0) return false;           // NULL cursor (never opened)
    if (RixSgBadRead4((const void*)*pCur)) return false;   // wild/freed
    return true;
}

// the deflection: cursor -> dummy (+ log the stream's filename).
// After this the ORIGINAL function runs its own mismatch -> ThrowF_t ->
// the engine unwinds the load exactly like a corrupt file. No crash.
static void RixSgDeflect(void* stream, DWORD cur, const char* fnName)
{
    __try {
        *(DWORD*)((BYTE*)stream + kEngOff_Cursor) = (DWORD)g_abSgDummy;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return;   // stream unwritable: nothing more we can do here; the
                  // original will still AV - but we tried, and it is logged
    }
    InterlockedIncrement(&g_lSgDeflects);
    if (cfg_sgLog) {
        char desc[80];
        desc[0] = 0;
        __try {
            const char* p = *(const char**)((BYTE*)stream + kEngOff_Desc);
            if (p) {                        // CTString: char* to the chars
                size_t i = 0;
                while (i < sizeof(desc) - 1) {
                    char c = p[i];
                    if (c == 0) break;
                    // probe each page-crossing chunk lazily: cheap because
                    // the SEH only faults at the boundary
                    if ((i & 15) == 0 && RixSgBadRead4(p + i)) break;
                    desc[i++] = c;
                }
                desc[i] = 0;
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { desc[0] = 0; }
        LogLine("stream-guard: %s cursor invalido 0x%08X (stream 0x%08X "
                "\"%s\") -> fallo limpio, SIN crash",
                fnName, cur, (DWORD)stream,
                desc[0] ? desc : "(sin descripcion)");
    }
}

// ---- the four hooks ---------------------------------------------------------
// ExpectID_t: bad cursor -> deflect -> original reads "RiX!" != expected ->
// its own ThrowF_t("Chunk ID validation failed") unwinds the load.
static void RIX_HOOKCC Hook_EngExpectID(void* self, void* edx,
                                        const void* cid)
{
    (void)edx;
    if (cfg_sgEnabled) {
        DWORD cur;
        if (!RixSgCursorOk(self, &cur))
            RixSgDeflect(self, cur, "ExpectID_t");
    }
    ((PFN_EngExpectID)g_sgDet[0].tramp)(self, cid);
}

// GetID_t (sret): same deflection; the caller compares the returned "RiX!"
// against its expected ID and throws/skips on its own.
static void* RIX_HOOKCC Hook_EngGetID(void* self, void* edx, void* retBuf)
{
    (void)edx;
    if (cfg_sgEnabled) {
        DWORD cur;
        if (!RixSgCursorOk(self, &cur))
            RixSgDeflect(self, cur, "GetID_t");
    }
    return ((PFN_EngGetID)g_sgDet[1].tramp)(self, retBuf);
}

// ReadFullChunk_t: its first act is ExpectID_t (0x4CCA5) - the deflection
// makes THAT throw before any length/data read happens.
static void RIX_HOOKCC Hook_EngReadFull(void* self, void* edx,
                                        const void* cid, void* buf, long len)
{
    (void)edx;
    if (cfg_sgEnabled) {
        DWORD cur;
        if (!RixSgCursorOk(self, &cur))
            RixSgDeflect(self, cur, "ReadFullChunk_t");
    }
    ((PFN_EngReadFull)g_sgDet[2].tramp)(self, cid, buf, len);
}

// Read_t: the raw memcpy reader (cursor is the SOURCE). A bad cursor would
// AV inside the engine's memcpy (the KERNELBASE-class crash). We can not
// throw from here, so: ZERO-FILL the destination (deterministic garbage -
// every later chunk-ID compare mismatches -> the loader throws at the next
// chunk boundary), deflect the cursor, and SKIP the original call.
static void RIX_HOOKCC Hook_EngReadT(void* self, void* edx,
                                     void* dst, long len)
{
    (void)edx;
    if (cfg_sgEnabled) {
        DWORD cur;
        if (!RixSgCursorOk(self, &cur)) {
            __try {
                if (dst && len > 0) {
                    // cap: a garbage length must not walk megabytes of an
                    // unrelated buffer - the first 4 KB of zeros already
                    // guarantee the next chunk-ID mismatch
                    size_t n = (len > 0x1000) ? 0x1000 : (size_t)len;
                    memset(dst, 0, n);
                }
            } __except (EXCEPTION_EXECUTE_HANDLER) { }
            RixSgDeflect(self, cur, "Read_t");
            return;                          // original NOT called: no AV
        }
    }
    ((PFN_EngReadT)g_sgDet[3].tramp)(self, dst, len);
}

// ---- install / remove (game thread only) ------------------------------------
static BYTE* RixSgEngineBase()
{
    return (BYTE*)GetModuleHandleA("Engine.dll");
}

// hard build gate: the client's Engine.dll is the 0x57733B19 build (same
// bytes as the repo copy). A different engine -> SKIPPED, nothing touched.
static bool RixSgEngineBuildOk(BYTE* base)
{
    __try {
        IMAGE_DOS_HEADER* dos = (IMAGE_DOS_HEADER*)base;
        if (dos->e_magic != 0x5A4D) return false;
        BYTE* nth = base + dos->e_lfanew;
        if (*(DWORD*)nth != 0x00004550) return false;     // "PE\0\0"
        return *(DWORD*)(nth + 8) == kEngTimeStamp;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return false;
    }
}

static bool RixSgInstallOne(RixEngDetour* d, DWORD rva, const void* hookFn,
                            const BYTE* sig5, int sigLen, const char* tag)
{
    BYTE* base = RixSgEngineBase();
    if (!base) return false;                 // engine not loaded (yet)
    BYTE* fn = base + rva;
    if (memcmp(fn, sig5, sigLen) != 0) {
        LogLine("stream-guard %s SKIPPED: prologo en 0x%08X no es el "
                "build mapeado", tag, (DWORD)fn);
        return false;
    }
    d->tramp = (BYTE*)VirtualAlloc(NULL, 32, MEM_COMMIT | MEM_RESERVE,
                                   PAGE_EXECUTE_READWRITE);
    if (!d->tramp) {
        LogLine("stream-guard %s FAIL: VirtualAlloc", tag);
        return false;
    }
    memcpy(d->tramp, sig5, sigLen);            // the stolen prologue, verbatim
    d->tramp[sigLen] = 0xE9;                   // jmp fn+sigLen
    *(DWORD*)(d->tramp + sigLen + 1) =
        (DWORD)(fn + sigLen) - (DWORD)(d->tramp + sigLen + 5);
    FlushInstructionCache(GetCurrentProcess(), d->tramp, 16);

    memcpy(d->orig, sig5, sigLen);
    DWORD oldProt = 0;
    if (!VirtualProtect(fn, sigLen, PAGE_EXECUTE_READWRITE, &oldProt)) {
        LogLine("stream-guard %s FAIL: VirtualProtect 0x%08X", tag, (DWORD)fn);
        VirtualFree(d->tramp, 0, MEM_RELEASE);
        d->tramp = NULL;
        return false;
    }
    fn[0] = 0xE9;                            // jmp hookFn (5 bytes)
    *(DWORD*)(fn + 1) = (DWORD)hookFn - (DWORD)fn - 5;
    for (int i = 5; i < sigLen; ++i) fn[i] = 0x90;   // NOP pad the rest
    VirtualProtect(fn, sigLen, oldProt, &oldProt);
    FlushInstructionCache(GetCurrentProcess(), fn, sigLen);

    d->fn = fn;
    d->len = sigLen;
    d->tag = tag;
    d->installed = true;
    LogLine("stream-guard %s OK: 0x%08X (base 0x%08X, tramp 0x%08X, %dB)",
            tag, (DWORD)fn, (DWORD)base, (DWORD)d->tramp, sigLen);
    return true;
}

static int RixSgInstalledCount()
{
    int n = 0;
    for (int i = 0; i < 4; ++i) if (g_sgDet[i].installed) ++n;
    return n;
}

// called from the pump detour (GAME THREAD) ~1 Hz until all four are in.
static void RixSgPumpTick()
{
    if (!cfg_sgEnabled || RixSgInstalledCount() == 4) return;
    static DWORD s_dwLastTry = 0;
    DWORD now = GetTickCount();
    if (now - s_dwLastTry < 1000) return;
    s_dwLastTry = now;
    BYTE* base = RixSgEngineBase();
    if (!base) return;
    if (!RixSgEngineBuildOk(base)) {
        static bool s_bWarned = false;
        if (!s_bWarned) {
            s_bWarned = true;
            LogLine("stream-guard SKIPPED: Engine.dll no es el build "
                    "0x57733B19 (cliente actualizado?)");
        }
        return;
    }
    // NOTE: the C-style cast is intentional (function pointer -> data
    // pointer is legal via reinterpret_cast in MSVC and g++ alike).
    static const BYTE sigExpect[5] = { 0x55,0x8B,0xEC,0x6A,0xFF };
    static const BYTE sigGetID [6] = { 0x55,0x8B,0xEC,0x83,0xEC,0x0C };
    static const BYTE sigReadF [5] = { 0x55,0x8B,0xEC,0x6A,0xFF };
    static const BYTE sigReadT [5] = { 0x55,0x8B,0xEC,0x56,0x57 };
    if (!g_sgDet[0].installed)
        RixSgInstallOne(&g_sgDet[0], kEngRva_ExpectID,
                        (const void*)Hook_EngExpectID,
                        sigExpect, 5, "ExpectID_t");
    if (!g_sgDet[1].installed)
        RixSgInstallOne(&g_sgDet[1], kEngRva_GetID,
                        (const void*)Hook_EngGetID,
                        sigGetID, 6, "GetID_t");
    if (!g_sgDet[2].installed)
        RixSgInstallOne(&g_sgDet[2], kEngRva_ReadFull,
                        (const void*)Hook_EngReadFull,
                        sigReadF, 5, "ReadFullChunk_t");
    if (!g_sgDet[3].installed)
        RixSgInstallOne(&g_sgDet[3], kEngRva_ReadT,
                        (const void*)Hook_EngReadT,
                        sigReadT, 5, "Read_t");
}

// detach: stock bytes back (identity check like every other detour)
static void RixSgRemoveAll()
{
    for (int i = 0; i < 4; ++i) {
        RixEngDetour* d = &g_sgDet[i];
        if (!d->installed) continue;
        __try {
            if (d->fn && d->fn[0] == 0xE9) {
                const void* land = (const void*)((DWORD)d->fn + 5 +
                                                 *(DWORD*)(d->fn + 1));
                // the exact hook differs per slot; identity = the jmp is a
                // 5-byte E9 whose landing is one of OUR hooks
                bool ours = (land == (const void*)Hook_EngExpectID ||
                             land == (const void*)Hook_EngGetID   ||
                             land == (const void*)Hook_EngReadFull||
                             land == (const void*)Hook_EngReadT);
                if (ours) {
                    DWORD oldProt = 0;
                    if (VirtualProtect(d->fn, d->len, PAGE_EXECUTE_READWRITE,
                                       &oldProt)) {
                        memcpy(d->fn, d->orig, d->len);
                        VirtualProtect(d->fn, d->len, oldProt, &oldProt);
                        FlushInstructionCache(GetCurrentProcess(), d->fn,
                                              d->len);
                    }
                } else {
                    LogLine("stream-guard %s NOT ours anymore (left as-is)",
                            d->tag);
                }
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { }
        d->installed = false;    // trampoline intentionally stays alive
    }
}

// ---- /rix guard - status / on / off / log on|off ----------------------------
static void RixCmdGuard(const char* rest)
{
    char arg[32] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' &&
                       i < sizeof(arg) - 1; ++i) arg[i] = p[i];
    if (!arg[0]) {
        RixReply("stream-guard: %s | %d/4 hooks | %d desviaciones",
                 cfg_sgEnabled ? "ON" : "OFF", RixSgInstalledCount(),
                 (int)g_lSgDeflects);
        RixReply("uso: %s guard on|off | %s guard log on|off | %s diag "
                 "(revisa los archivos del angel)", cfg_prefix, cfg_prefix,
                 cfg_prefix);
        return;
    }
    if (RixEqI(arg, "on") || RixEqI(arg, "1")) {
        cfg_sgEnabled = true;
        RixReply("stream-guard ON: activo ya (los hooks viven mientras "
                 "corre; instala en el proximo tick)");
    } else if (RixEqI(arg, "off") || RixEqI(arg, "0")) {
        cfg_sgEnabled = false;
        RixReply("stream-guard OFF: los hooks pasan todo sin validar "
                 "(NO recomendado)");
    } else if (RixEqI(arg, "log")) {
        char a2[16] = "";
        const char* q = p + strlen(arg);
        while (*q == ' ' || *q == '\t') ++q;
        for (size_t i = 0; q[i] && q[i] != ' ' && q[i] != '\t' &&
                           i < sizeof(a2) - 1; ++i) a2[i] = q[i];
        cfg_sgLog = RixEqI(a2, "on") || RixEqI(a2, "1");
        RixReply("stream-guard log -> %s", cfg_sgLog ? "ON" : "OFF");
    } else {
        RixReply("guard: usa on|off|log on|off");
    }
}

// ---- /rix diag - verify the AngelKnight asset chain ON DISK -----------------
// Checks every file the boss's model + sword-rain actually load (the .smc
// TFNM chain), plus the class file, WITHOUT loading anything. Reports
// exists/size/first-chunk per file and prints the sword .smc COLISION box
// verbatim - so we see exactly what the v25 edit left installed.
static void RixDiagOneFile(const char* root, const char* rel,
                           const char* what)
{
    char path[MAX_PATH];
    snprintf(path, sizeof(path), "%s\\%s", root, rel);
    path[sizeof(path) - 1] = 0;
    WIN32_FILE_ATTRIBUTE_DATA fa;
    if (!GetFileAttributesExA(path, GetFileExInfoStandard, &fa)) {
        RixReply("diag: FALTA %s: %s", what, rel);
        return;
    }
    if (fa.nFileSizeLow == 0) {
        RixReply("diag: VACIO (0 bytes!) %s: %s", what, rel);
        return;
    }
    // first 4 bytes = the chunk ID the loader will ExpectID_t on
    char id[8] = "????";
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL,
                           OPEN_EXISTING, 0, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        DWORD rd = 0;
        ReadFile(h, id, 4, &rd, NULL);
        if (rd < 4) id[0] = 0;
        CloseHandle(h);
    }
    RixReply("diag: OK %lu B [%c%c%c%c] %s",
             (unsigned long)fa.nFileSizeLow,
             id[0] ? id[0] : '?', id[1] ? id[1] : '?',
             id[2] ? id[2] : '?', id[3] ? id[3] : '?',
             rel);
}

// pull every `TFNM "..."` reference out of a text .smc (the real load chain)
static int RixDiagSmcRefs(const char* root, const char* rel, char out[][128],
                          int maxOut)
{
    char path[MAX_PATH];
    snprintf(path, sizeof(path), "%s\\%s", root, rel);
    path[sizeof(path) - 1] = 0;
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL,
                           OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return -1;
    char buf[4096];
    DWORD rd = 0;
    ReadFile(h, buf, sizeof(buf) - 1, &rd, NULL);
    CloseHandle(h);
    buf[rd] = 0;
    int n = 0;
    char* q = buf;
    while (n < maxOut) {
        char* t = strstr(q, "TFNM \"");
        if (!t) break;
        t += 6;
        char* e = strchr(t, '"');
        if (!e) break;
        size_t len = (size_t)(e - t);
        if (len > 127) len = 127;
        memcpy(out[n], t, len);
        out[n][len] = 0;
        ++n;
        q = e + 1;
    }
    // also print the COLISION line verbatim (the v25 edit state)
    char* c = strstr(buf, "COLISION");
    if (c) {
        char line[96];
        size_t i = 0;
        while (c[i] && c[i] != '\n' && c[i] != '\r' && i < sizeof(line) - 1) {
            // the box lives on the NEXT line usually; take up to '{...}'
            line[i] = c[i];
            ++i;
        }
        char* brace = strchr(c, '{');
        if (brace && strchr(brace, '}')) {
            char* b2 = brace;
            while (*b2 && *b2 != '}' && i < sizeof(line) - 2) line[i++] = *b2++;
            if (*b2 == '}') line[i++] = '}';
        }
        line[i] = 0;
        RixReply("diag: %s COLISION: %s", rel, line);
    } else {
        RixReply("diag: %s sin bloque COLISION (revisar sintaxis!)", rel);
    }
    return n;
}

static void RixCmdDiag(const char* /*rest*/)
{
    // 1) locate the data root: the folder that owns creaturelist.txt
    const char* cands[4];
    char exeDir[MAX_PATH]; exeDir[0] = 0;
    GetModuleFileNameA(NULL, exeDir, MAX_PATH);
    char* slash = strrchr(exeDir, '\\');
    if (slash) *slash = 0;                       // ...\Bin
    static char c1[MAX_PATH], c2[MAX_PATH], c3[MAX_PATH];
    snprintf(c1, MAX_PATH, ".");                 // the process CWD
    snprintf(c2, MAX_PATH, "%s\\..", exeDir);     // ...\Client root
    snprintf(c3, MAX_PATH, "%s", exeDir);         // ...\Bin itself
    cands[0] = c1; cands[1] = c2; cands[2] = c3; cands[3] = "..";
    const char* root = NULL;
    for (int i = 0; i < 4 && !root; ++i) {
        char probe[MAX_PATH];
        snprintf(probe, MAX_PATH, "%s\\creaturelist.txt", cands[i]);
        if (GetFileAttributesA(probe) != INVALID_FILE_ATTRIBUTES)
            root = cands[i];
    }
    if (!root) {
        RixReply("diag: no encontre la raiz de datos (creaturelist.txt) "
                 "- revisa a mano");
        return;
    }
    RixReply("diag: raiz de datos = %s", root);
    // 2) the class + main model chain
    RixDiagOneFile(root, "classes\\npcangelknight1exp.ecl", "clase Exp");
    RixDiagOneFile(root, "classes\\npcangelknight1.ecl",    "clase retail");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight.smc",
                   "modelo angel");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight.bmc",
                   "bin angel");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight.bm",
                   "mesh angel");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight.bs",
                   "skel angel");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight.ba",
                   "anim angel");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight1.tex",
                   "tex angel1");
    RixDiagOneFile(root, "modelssv\\npc\\angelknight\\angelknight2.tex",
                   "tex angel2");
    // 3) the sword-fire chain (the lazy-loaded rain model - the crash site)
    RixDiagOneFile(root,
        "modelssv\\npc\\angelknight\\angelknight_sword_fire\\"
        "angelknight_sword_fire.smc", "espada lluvia");
    RixDiagOneFile(root,
        "modelssv\\npc\\angelknight\\angelknight_sword_fire\\"
        "angelknight_sword_fire_b.smc", "espada lluvia _B");
    // 4) parse both .smc for their TFNM chain + COLISION box
    char refs[8][128];
    int n = RixDiagSmcRefs(root,
        "modelssv\\npc\\angelknight\\angelknight_sword_fire\\"
        "angelknight_sword_fire.smc", refs, 8);
    for (int i = 0; i < n && i < 8; ++i)
        RixDiagOneFile(root, refs[i], "ref .smc");
    n = RixDiagSmcRefs(root,
        "modelssv\\npc\\angelknight\\angelknight_sword_fire\\"
        "angelknight_sword_fire_b.smc", refs, 8);
    for (int i = 0; i < n && i < 8; ++i)
        RixDiagOneFile(root, refs[i], "ref .smc _B");
    RixReply("diag: listo. FALTA/VACIO/sin COLISION = el archivo roto que "
             "crasheaba; con el guard ya no crashea, solo no carga ese "
             "modelo. Mandame estas lineas.");
}

// The pump detour hook (GAME THREAD, every frame). Drains the queue, then
// calls the trampoline - the stack discipline is identical to the S89
// chat detours: our hook is a plain cdecl void(void); the trampoline
// re-executes the stolen prologue bytes (mov eax,[0x685320]; push edi;
// xor edi,edi) and tail-jumps to fn+8, the pump's own epilogue pops the
// edi the trampoline pushed and returns into our hook, and our ret hands
// control back to the main loop. Balanced on every path.
static void RixHookRxPump()
{
    // FASE 10 (S100): stream-guard install (idempotent, ~1 Hz, game thread
    // - the only thread that executes stream reads, so the patch is race
    // free by construction).
    RixSgPumpTick();
    // S92 self-heal: while the api is not ready, re-check ~1 Hz (the
    // engine fills _pNetwork AFTER our boot init - the exact bug that
    // kept "api de criaturas no lista" stuck in v1.7).
    if (!g_bCreatureApiReady &&
        GetTickCount() - g_dwLastApiRefreshTick > 1000)
        RixRefreshCreatureApi(false);
    // S95: auto "limite 3" when entering a match (cfg [runtime]
    // auto_limit3): the room UI state resets the moment you enter, so we
    // re-apply right after the rising edge. Queued BEFORE the drain so it
    // executes this very frame.
    {
        bool inMatch = false;
        __try { inMatch = RixIsInMatch(); }
        __except (EXCEPTION_EXECUTE_HANDLER) { inMatch = false; }
        if (cfg_rtAutoLimit3 && inMatch && !g_bWasInMatch)
            RixQueueRtOp(RTOP_FORCEL3);
        g_bWasInMatch = inMatch;
    }
    // S95: live GM options (patch toggles / room mode / forced limit) run
    // HERE, on the game thread - the only thread that executes the bytes
    // we rewrite, so there is no race with the engine.
    RixRtDrainOp();
    LONG v = InterlockedExchange(&g_lSpawnPending, 0);
    if (v != 0) {
        int slot = (int)(v & 0xFFFF) - 1;
        int count = (int)(v >> 16);
        if (count < 1 || count > 9) count = 1;
        if (slot >= 0) RixSpawnCreatureExecute(slot, count, true);
    }
    if (g_detPump.tramp) {
        ((void(*)())g_detPump.tramp)();
    }
    // tramp missing = cannot happen (detour only fires when installed),
    // but NEVER crash the main loop: falling through returns to the
    // original caller with the pump skipped for this frame only.
}

// ---- CONTEXT-AWARE REPLY (RixReply calls this first in lobby/room) ---------
// From the detour we are on the game thread -> direct vt call (instant).
// From the hotkey thread -> the RX queue (next-frame display). We cannot
// know the caller here, so try the direct call first (it is state-gated
// anyway) and queue a fallback line if it did not land. The "[RiXGM] "
// prefix is part of the text in the lobby/room (the game draws the raw
// line; the PCM path adds its own "sender:" formatting).
static void RixPrintCtx(const char* text)
{
    char line[140];
    snprintf(line, sizeof(line), "[RiXGM] %s", text);
    line[sizeof(line) - 1] = 0;
    if (g_eChatCtx == RIX_CTX_LOBBY) {
        if (RixPrintChannelLine(line)) return;
        RixQueueChannelLine(line);            // fallback (async, any thread)
        return;
    }
    if (g_eChatCtx == RIX_CTX_ROOM) {
        if (RixPrintRoomLine(line)) return;
        RixQueueRoomLine(line);               // fallback (async)
        return;
    }
    RixPrintLocal("[RiXGM]", text);           // in-match / default (S87)
}

// ---- INJECTION (GM hotkeys, /rix announce, macros, F7) ---------------------
// Calling the ORIGINAL sender entry is the safest possible injection: the
// game builds the opcode packet, advances the seq, AES-chunks, frames and
// flushes it with its OWN code — zero wire crafting on our side, so a seq
// desync is impossible by construction. Entry verified against the
// signature at install time (g_bLobbyFnVerified/g_bRoomFnVerified).
static void RixCallLobbyChat(const char* msg)
{
    if (!msg || !msg[0]) return;
    if (strlen(msg) > 120) {                  // same cap discipline as S86
        LogLine("lobby-send dropped: len %d > 120 cap", (int)strlen(msg));
        return;
    }
    BYTE* fn = RixVa(kRixFn_SendChannelChat);
    void* self = RixWorldNetObj();
    if (!fn || !g_bLobbyFnVerified || !self) {
        LogLine("lobby-send skipped: fn=%p verified=%d world=0x%08X "
                "(no world connection yet?)", fn, (int)g_bLobbyFnVerified,
                (DWORD)self);
        return;
    }
    // skip our own socket-validity gate: the sender itself is harmless when
    // the link is down, but we avoid pointless queued frames when clearly
    // disconnected (socket field readable and zero).
    __try {
        DWORD sock = *(DWORD*)((BYTE*)self + kWorldOff_Socket);
        if (sock == 0) { LogLine("lobby-send skipped: socket down"); return; }
    } __except(EXCEPTION_EXECUTE_HANDLER) { }
    __try {
        ((PFN_RixChatSend)fn)(self, msg);
        LogLine("lobby-send TX ok (op34): \"%s\"", msg);
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("lobby-send SEH (ignored)");
    }
}

static void RixCallRoomChat(const char* msg)
{
    if (!msg || !msg[0]) return;
    if (strlen(msg) > 120) {
        LogLine("room-send dropped: len %d > 120 cap", (int)strlen(msg));
        return;
    }
    BYTE* fn = RixVa(kRixFn_SendFieldChatTCP);
    void* self = RixWorldNetObj();
    if (!fn || !g_bRoomFnVerified || !self) {
        LogLine("room-send skipped: fn=%p verified=%d world=0x%08X",
                fn, (int)g_bRoomFnVerified, (DWORD)self);
        return;
    }
    __try {
        DWORD sock = *(DWORD*)((BYTE*)self + kWorldOff_Socket);
        if (sock == 0) { LogLine("room-send skipped: socket down"); return; }
    } __except(EXCEPTION_EXECUTE_HANDLER) { }
    __try {
        ((PFN_RixChatSend)fn)(self, msg);
        LogLine("room-send TX ok (op71): \"%s\"", msg);
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("room-send SEH (ignored)");
    }
}

// S92: the REAL room kick. Calls the client's own op-64 sender
// (kRixFn_SendRoomKick - the exact function the vanilla room UI uses
// when the master kicks a seat): the game itself builds the frame,
// advances the seq, AES-chunks and flushes - zero wire crafting. Server
// side: opcode 64, data[0]=seat, TryKickFieldMember = master-only.
// Thread discipline identical to every other send (SEH + socket gated).
static bool RixSendRoomKick(int seat)
{
    if (seat < 0 || seat > 15) {
        LogLine("kick-send dropped: asiento %d fuera de rango (0..15)", seat);
        return false;
    }
    BYTE* fn = RixVa(kRixFn_SendRoomKick);
    void* self = RixWorldNetObj();
    if (!fn || !g_bKickFnVerified || !self) {
        LogLine("kick-send skipped: fn=%p sig=%d world=0x%08X "
                "(todavia no conectado?)", fn, (int)g_bKickFnVerified,
                (DWORD)self);
        return false;
    }
    __try {
        DWORD sock = *(DWORD*)((BYTE*)self + kWorldOff_Socket);
        if (sock == 0) { LogLine("kick-send skipped: socket down"); return false; }
    } __except(EXCEPTION_EXECUTE_HANDLER) { }
    __try {
        ((PFN_RixRoomKick)fn)(self, (unsigned char)seat);
        LogLine("kick-send TX ok (op64 asiento=%d)", seat);
        return true;
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("kick-send SEH (ignorado)");
        return false;
    }
}

// Is a match running right now (engine FieldInfo probe)?
static bool RixIsInMatch()
{
    if (g_pfnGetGlobalFieldInfo && g_pfnIsGamePlaying) {
        __try {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi && g_pfnIsGamePlaying(fi)) return true;
        } __except(EXCEPTION_EXECUTE_HANDLER) { }
    }
    return false;
}

// Route a text through the right wire for the CURRENT context.
static void RixSendText(const char* msg)
{
    if (g_eChatCtx == RIX_CTX_LOBBY)      RixCallLobbyChat(msg);
    else if (g_eChatCtx == RIX_CTX_ROOM)  RixCallRoomChat(msg);
    else                                  SendInGameChat(msg);
}

// Route a text with an explicit destination ("auto" decides with the engine
// probe + the last chat context the hooks saw — what the user would have
// typed into). Used by the GM hotkeys.
static void RixSendTextWhere(const char* msg, const char* where)
{
    if (where && RixEqI(where, "lobby"))      RixCallLobbyChat(msg);
    else if (where && RixEqI(where, "room"))  RixCallRoomChat(msg);
    else if (where && RixEqI(where, "match")) SendInGameChat(msg);
    else if (RixIsInMatch())                  SendInGameChat(msg);
    else if (g_eLastChatCtx == RIX_CTX_ROOM)  RixCallRoomChat(msg);
    else                                      RixCallLobbyChat(msg);
}

// ---- THE HOOKS --------------------------------------------------------------
// Channel lines may carry the DISPLAY prefix the chat box prepends
// ("CharName: text" — the server's own command parser accepts both
// formats, cf. TryExtractCommand positions [0] and [colon+1]). We mirror
// that: try the raw line first, then the part after the first ':'.
static bool RixTryCommandRelay(const char* text)
{
    if (!text) return false;
    if (RixTryCommand(text)) return true;
    const char* c = strchr(text, ':');
    if (c) {
        ++c;
        while (*c == ' ' || *c == '\t') ++c;
        if (*c) return RixTryCommand(c);
    }
    return false;
}

static void RIX_HOOKCC Hook_SendChannelChat(void* self, void* /*edx*/,
                                            const char* text)
{
    if (text && text[0]) {
        g_eChatCtx = RIX_CTX_LOBBY;
        g_eLastChatCtx = RIX_CTX_LOBBY;
        if (RixTryCommandRelay(text)) return;   // swallowed: never leaves
        char buf[160]; size_t i = 0;
        for (; text[i] && i < sizeof(buf)-1; ++i) {
            buf[i] = (text[i] >= 0x20 && text[i] < 0x7F) ? text[i] : '?';
        }
        buf[i] = 0;
        LogLine("lobby-chat (op34) self=0x%08X text=\"%s\"",
                (DWORD)self, buf);
    }
    if (g_detLobby.tramp) {
        ((PFN_RixChatSend)(void*)g_detLobby.tramp)(self, text);
    } else {
        // cannot happen (the detour only fires when the tramp exists), but
        // never crash the chat: drop + log.
        LogLine("lobby-chat DROPPED: trampoline missing");
    }
}

static void RIX_HOOKCC Hook_SendFieldChatTCP(void* self, void* /*edx*/,
                                             const char* text)
{
    if (text && text[0]) {
        g_eChatCtx = RIX_CTX_ROOM;
        g_eLastChatCtx = RIX_CTX_ROOM;
        if (RixTryCommandRelay(text)) return;   // swallowed: never leaves
        char buf[160]; size_t i = 0;
        for (; text[i] && i < sizeof(buf)-1; ++i) {
            buf[i] = (text[i] >= 0x20 && text[i] < 0x7F) ? text[i] : '?';
        }
        buf[i] = 0;
        LogLine("room-chat (op71) self=0x%08X text=\"%s\"",
                (DWORD)self, buf);
    }
    if (g_detRoom.tramp) {
        ((PFN_RixChatSend)(void*)g_detRoom.tramp)(self, text);
    } else {
        LogLine("room-chat DROPPED: trampoline missing");
    }
}

// -----------------------------------------------------------------------------
// FASE 2 (S86): the /rix command console (client-side, in-match chat only)
//
// Lines typed in the IN-MATCH chat box that start with the configurable
// prefix (RiXGM.ini [commands] prefix, default "/rix") are parsed and
// executed HERE, and swallowed — the original SendChatDataInGame is never
// called, so the server never receives them. Behaviour-compatible with
// the server: the v925 world server's Op_FieldChat (opcode 71, the exact
// consumer of this chat path) silently drops every unknown "/" line
// (WorldHandlers.cs IsSlashCommand) — with or without us, "/rix ..." is
// never broadcast to the room.
//
// S87: replies are drawn LOCALLY (RixPrintLocal -> the engine chat
// printer: cmd_strChatSender/cmd_strChatMessage + cmd_cmdOnChat + CPrintF)
// - only YOUR screen, nothing transmitted, no server round trip. The
// announce / macros / repeat commands still TRANSMIT through SendInGame-
// Chat (each line capped at 120 bytes - server Disconnect(128) on 129+
// byte field chat) and additionally echo locally. All reply strings are
// pure ASCII on purpose: chat bytes travel in the client codepage, so
// accents stay reserved for the user's own macros.
//
// Scope: IN-MATCH chat only (SendChatDataInGame is the in-field send);
// lobby/channel chat is FASE 3 (SendChat). The /rix console is a
// client-side QoL layer — it does NOT grant GM powers; the real GM
// commands are validated server-side (user.Authority + [GM] Enabled +
// AllowedIps in worldserver.ini).
// -----------------------------------------------------------------------------
static void LoadConfig(const char* dir);   // defined below (RixCmdReload)

// ==== RIX_CMD_PURE_BEGIN ====================================================
// PURE string logic — no Win32, no globals, no side effects. This block is
// extracted VERBATIM by scripts/s86_verify.py and unit-tested on Linux
// with g++. Keep the markers and the purity; handlers live below.
struct RixCmdLine
{
    char cmd[24];    // subcommand token (compare with RixEqI)
    char rest[224];  // RAW remainder (arguments), byte-preserved
};

static char RixLowerAscii(char c)
{
    return (c >= 'A' && c <= 'Z') ? (char)(c + ('a' - 'A')) : c;
}

// case-insensitive ASCII equality (null-safe)
static bool RixEqI(const char* a, const char* b)
{
    if (!a || !b) return false;
    while (*a && *b) {
        if (RixLowerAscii(*a) != RixLowerAscii(*b)) return false;
        ++a; ++b;
    }
    return *a == 0 && *b == 0;
}

// Parse a console line. Returns true (and fills `out`) when the line is
// addressed to the console — the caller then OWNS the line (swallow it).
// Rules: case-insensitive prefix; the prefix must match as a WHOLE token
// ("/rixfoo" is NOT ours); leading blanks tolerated; `rest` keeps the raw
// argument bytes (accents survive for echo/announce/macros).
static bool RixParseLine(const char* text, const char* prefix, RixCmdLine* out)
{
    if (!text || !prefix || !out) return false;
    out->cmd[0] = 0;
    out->rest[0] = 0;

    size_t i = 0;
    while (text[i] == ' ' || text[i] == '\t') ++i;
    size_t n = 0;
    while (prefix[n]) {
        if (!text[i + n] ||
            RixLowerAscii(text[i + n]) != RixLowerAscii(prefix[n]))
            return false;                     // not our prefix
        ++n;
    }
    if (text[i + n] != 0 && text[i + n] != ' ' && text[i + n] != '\t')
        return false;                         // "/rixfoo" is not ours
    i += n;
    while (text[i] == ' ' || text[i] == '\t') ++i;

    // subcommand token — the WHOLE token is consumed even if it overflows
    // cmd (a 30-char "command" arrives truncated, rest starts clean)
    size_t c = 0;
    while (text[i] && text[i] != ' ' && text[i] != '\t') {
        if (c < sizeof(out->cmd) - 1) out->cmd[c++] = text[i];
        ++i;
    }
    out->cmd[c] = 0;
    while (text[i] == ' ' || text[i] == '\t') ++i;

    // RAW remainder — arguments, byte-preserved, bounded copy
    size_t r = 0;
    while (text[i] && r < sizeof(out->rest) - 1) out->rest[r++] = text[i++];
    out->rest[r] = 0;
    return true;
}
// ==== RIX_CMD_PURE_END ======================================================

// S87 - console printer fallback (cdecl varargs, engine console).
static void RixCPrintf(const char* fmt, ...)
{
    if (!g_pfnCPrintF) return;
    char line[200];
    va_list ap; va_start(ap, fmt);
    vsnprintf(line, sizeof(line), fmt, ap);
    va_end(ap);
    line[sizeof(line) - 1] = 0;
    g_pfnCPrintF("%s", line);       // single %s: no re-processing of the body
}

// ---------------------------------------------------------------------------
// S88 - LIVE CONSOLE STATE (the display source of the in-match chat box)
//
// RE facts (engine.dll, session S88):
//   * ?_pConsole@@3PAVCConsole@@A (engine RVA 0x31DC9C) — the console
//     instance pointer. CPrintF checks it: NULL -> CPrintF is a NO-OP and
//     CON_GetLastLine returns "" (the null paths are IN the disassembly).
//     The engine init writes it at engine+0x920C; shutdown nulls it.
//   * ?CON_GetLastLine@@YA?AVCTString@@J@Z — cdecl, CTString by value
//     (sret first arg), iLine 0 = newest line. Caller frees the char* with
//     the CTString dtor.
//   * ?CON_NumberOfLinesAfter@@YAJM@Z — cdecl, float seconds -> line count.
//   * cmd_cmdOnChat (engine RVA 0x33184C) — a CTString holding a persistent
//     shell command; PrintChatMessage Execute()s it on every chat line when
//     non-empty. If the UIToolKit chat box registers one, this is the REAL
//     UI feed — logging its value is the key UI-side diagnostic.
// ---------------------------------------------------------------------------

// One console line fetched safely; returns false on SEH/no-api.
// The caller must NOT free anything: the dtor runs inside (SEH frames
// without C++ unwinding).
static bool RixConsoleGetLine(long iLine, char* out, size_t cap)
{
    out[0] = 0;
    if (!g_pfnCONGetLastLine || !g_pfnCTStringDtor) return false;
    void* slot = NULL;                    // CTString = { char* str }
    __try {
        g_pfnCONGetLastLine(&slot, iLine);
        const char* s = (const char*)slot;
        if (s && s[0]) {
            size_t i = 0;
            for (; s[i] && i < cap - 1; ++i) {
                out[i] = (s[i] >= 0x20 && s[i] < 0x7F) ? s[i] : '?';
            }
            out[i] = 0;
        }
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        out[0] = 0;
        g_pfnCTStringDtor(&slot);
        return false;
    }
    g_pfnCTStringDtor(&slot);             // owns the StringDuplicate buffer
    return true;
}

// Dump _pConsole, line counts, the last lines and cmd_cmdOnChat. Every
// /rix test and status run records this — one log line per fact.
static void RixLogConsoleState(const char* tag)
{
    if (!g_ppConsole) {
        LogLine("con[%s]: _pConsole unresolved (api missing)", tag);
        return;
    }
    void* pCon = NULL;
    __try { pCon = *(void**)g_ppConsole; }
    __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("con[%s]: _pConsole read SEH", tag);
        return;
    }
    if (!pCon) {
        // THE S87 SYMPTOM: a NULL console makes CPrintF (and every reply)
        // silently invisible while everything else keeps working.
        LogLine("con[%s]: _pConsole=NULL -> CPrintF NO-OP (display dead)",
                tag);
        return;
    }
    long n1h = g_pfnCONLinesAfter ? g_pfnCONLinesAfter(3600.0f) : -1;
    long n5s = g_pfnCONLinesAfter ? g_pfnCONLinesAfter(5.0f) : -1;
    LogLine("con[%s]: _pConsole=0x%08X lines(1h)=%d lines(5s)=%d",
            tag, (DWORD)pCon, (int)n1h, (int)n5s);
    char line[160];
    for (long i = 0; i < 2; ++i) {
        if (RixConsoleGetLine(i, line, sizeof(line)))
            LogLine("con[%s]: last[%d]=\"%s\"", tag, (int)i, line);
        else
            LogLine("con[%s]: last[%d]=<unavailable>", tag, (int)i);
    }
    // cmd_cmdOnChat — the shell command PCM executes per chat line
    if (g_dwEngineBase) {
        char onChat[96]; onChat[0] = 0;
        __try {
            const char* s =
                *(const char**)(g_dwEngineBase + kEngOff_cmd_cmdOnChat);
            if (s && s[0]) {
                size_t i = 0;
                for (; s[i] && i < sizeof(onChat)-1; ++i)
                    onChat[i] = (s[i] >= 0x20 && s[i] < 0x7F) ? s[i] : '?';
                onChat[i] = 0;
            }
        } __except(EXCEPTION_EXECUTE_HANDLER) { onChat[0] = 0; }
        if (onChat[0])
            LogLine("con[%s]: cmd_cmdOnChat=\"%s\" (UI feed ACTIVE)",
                    tag, onChat);
        else
            LogLine("con[%s]: cmd_cmdOnChat=(empty - no UI feed registered)",
                    tag);
    }
}

// S88: did OUR text land in the console? Checks the two newest lines for a
// marker substring. Returns 1 = landed, 0 = not found, -1 = cannot tell.
static int RixConsoleHasText(const char* marker)
{
    if (!g_pfnCONGetLastLine || !g_ppConsole) return -1;
    void* pCon = NULL;
    __try { pCon = *(void**)g_ppConsole; }
    __except(EXCEPTION_EXECUTE_HANDLER) { return -1; }
    if (!pCon) return 0;
    char line[160];
    for (long i = 0; i < 2; ++i) {
        if (!RixConsoleGetLine(i, line, sizeof(line))) return -1;
        if (line[0] && strstr(line, marker)) return 1;
    }
    return 0;
}

// S87 - the missing DISPLAY half of the console. Mirrors the engine's own
// chat printer: CSessionState::PrintChatMessage(mask, sender, text) fills
// the shell symbols cmd_strChatSender / cmd_strChatMessage, executes the
// persistent cmd_cmdOnChat command if one is registered, and CPrintF()s
// "sender: text" to the console - the same route system messages take.
// NOTHING is transmitted: the line exists only on THIS client.
// RE facts baked in: 'this' is never read by the function (no ecx save,
// no member access - full disassembly); ret 0xC = (DWORD, CTString&,
// CTString&); mask==0 uses the sender string verbatim and skips the
// player-array walk; CTString is one char* wide, built with the exported
// ctor/dtor pair so the engine owns the buffers exactly like its callers.
static void RixPrintLocal(const char* sender, const char* text)
{
    if (!text || !text[0]) return;
    if (!sender || !sender[0]) sender = "RiXGM";
    LogLine("local-print: \"%s: %s\"", sender, text);
    if (cfg_localPrint && g_pfnPrintChatMessage && g_pfnCTStringCtor) {
        void* sSender[1] = { NULL };          // CTString = { char* str; }
        void* sText[1]   = { NULL };
        g_pfnCTStringCtor(sSender, sender);
        g_pfnCTStringCtor(sText,   text);
        __try {
            // 'this' is never dereferenced; pass the live CNet pointer so
            // even a hypothetical member read hits valid engine memory.
            g_pfnPrintChatMessage(
                g_pCNetInstance ? g_pCNetInstance : (void*)sSender,
                0, sSender, sText);
            LogLine("local-print ok (PrintChatMessage)");
        } __except(EXCEPTION_EXECUTE_HANDLER) {
            LogLine("local-print SEH -> CPrintF fallback");
            RixCPrintf("[RiXGM] %s\n", text);
        }
        if (g_pfnCTStringDtor) {
            g_pfnCTStringDtor(sText);
            g_pfnCTStringDtor(sSender);
        }
        // S88: SELF-VERIFICATION — read the console back and see whether
        // the line actually landed (PCM ends in CPrintF -> _pConsole->
        // AddString; a NULL _pConsole makes it a silent no-op).
        int v = RixConsoleHasText(text);
        if (v == 1)
            LogLine("local-print VERIFY: line IS in the engine console "
                    "(chat box should draw it)");
        else if (v == 0)
            LogLine("local-print VERIFY: line NOT in console "
                    "(_pConsole dead or PCM dropped it) - see /rix test");
        else
            LogLine("local-print VERIFY: console API unavailable");
    } else {
        RixCPrintf("[RiXGM] %s\n", text);   // S87 fallback: console only
    }
}

// One console reply line - LOCAL ONLY since S87 (the GM sees the answers,
// nothing is broadcast, nothing hits the server).
static void RixReply(const char* fmt, ...)
{
    char body[112];
    va_list ap; va_start(ap, fmt);
    vsnprintf(body, sizeof(body), fmt, ap);
    va_end(ap);
    body[sizeof(body) - 1] = 0;
    // FASE 3: in the lobby/room the console replies are drawn in the
    // CORRESPONDING chat box (vt display / RX queue); in-match (and as a
    // universal fallback) the S87 local PCM printer is used.
    RixPrintCtx(body);
}

static int RixMacrosInUse()
{
    int n = 0;
    for (int i = 0; i < kMaxMacros; ++i) if (g_macros[i][0]) ++n;
    return n;
}

static void RixCmdHelp()
{
    RixReply("consola RiXGM - comandos (prefijo %s):", cfg_prefix);
    RixReply("help ver status echo test con announce f7 repeat log reload macros m1-m5");
    RixReply("panel [on|off] - ventana GM v2: 5 paginas (tecla INSERT)");
    RixReply("spawn <slot|id> [n] | criaturas - criaturas FASE 5 (en partida)");
    RixReply("equipo <salvaje|aliado|enemigo> - de que lado salen tus criaturas (S99)");
    RixReply("guard [on|off|log on|off] - escudo anti-crash de carga (S100)");
    RixReply("diag - revisa los archivos del angel (espada lluvia) sin cargar");
    RixReply("ids: slot 4 = item 8004 (base 8000) - el campo y /rix spawn aceptan AMBOS");
    RixReply("parches [salas|efectos|limite|bulls|entrar|stage [on|off]] - estado y toggle EN VIVO");
    RixReply("modo sala <normal|basico|super|amistad> | modo juego <golem|dm|tdm|boss|stage|zombie>");
    RixReply("limite3 - fuerza limite de criaturas 3 en la sala actual");
    RixReply("sala [limite|nosummon|nopotion|noadvw|norandom <on|off|0..3>] - opciones");
    RixReply("nivel <min> <max> - limite de nivel de la sala (1 50/1 99/51 99)");
    RixReply("entrar on|off - entrar a salas de cualquier nivel (S96)");
    RixReply("bulls on|off - fix del crash Alistar/Blackstar/Bull (S96)");
    RixReply("stage on|off - iniciar stages aunque exijan 2/3/4 jugadores (S98)");
    RixReply("spawn: ids en DOS formatos - slot 4 o item 8004 (base 8000: 8001=Panzer, 8142=Alistar)");
    RixReply("kick <asiento> - kick REAL op64 (master de sala, en SALA)");
    RixReply("respuestas LOCALES (solo tu pantalla); announce/macros SI se envian");
    RixReply("ej: %s echo hola | %s spawn 156 3 | %s sala limite 3",
             cfg_prefix, cfg_prefix, cfg_prefix);
    RixReply("fase 3: funciona en PARTIDA, SALA y CANAL; gmkeys en [gmkeys]");
}

static void RixCmdVersion()
{
    RixReply("%s - hook=%s buddy_orig=%s cnet=0x%08X", RIXGM_VERSION,
             g_bHookInstalled ? "ON" : "OFF",
             g_hBuddyOrig ? "OK" : "off", (DWORD)g_pCNetInstance);
}

static void RixCmdStatus()
{
    RixReply("hook=%d guard=%d hash=%d log=%d cnet=0x%08X",
             (int)g_bHookInstalled, (int)g_bExitGuardOn, (int)g_bHashPatched,
             (int)cfg_log, (DWORD)g_pCNetInstance);
    RixReply("detours: canal=%d sala=%d (op34/op71) ctx=%s",
             (int)g_detLobby.installed, (int)g_detRoom.installed,
             g_eChatCtx == RIX_CTX_LOBBY ? "LOBBY" :
             g_eChatCtx == RIX_CTX_ROOM  ? "ROOM"  :
             g_eChatCtx == RIX_CTX_MATCH ? "MATCH" : "-");
    {
        void* world = RixWorldNetObj();
        void* hand  = RixHandlerObj();
        DWORD sock  = 0;
        if (world) {
            __try { sock = *(DWORD*)((BYTE*)world + kWorldOff_Socket); }
            __except(EXCEPTION_EXECUTE_HANDLER) { sock = 0; }
        }
        RixReply("world=0x%08X handler=0x%08X socket=%d",
                 (DWORD)world, (DWORD)hand, (int)(sock != 0));
    }
    RixReply("prefijo=%s macros=%d/%d f7=VK%02d (%s)", cfg_prefix,
             RixMacrosInUse(), kMaxMacros, cfg_keyAnnounce,
             cfg_announceText);
    {
        int nGm = 0;
        for (int i = 0; i < kMaxGmKeys; ++i)
            if (cfg_gmKey[i] && cfg_gmCmd[i][0]) ++nGm;
        RixReply("gmkeys=%d/%d activos (vk+cmd en [gmkeys])", nGm, kMaxGmKeys);
    }
    // FASE 4: the panel state
    RixReply("panel=%s ventana=%s tecla=VK%02d",
             cfg_panelOn ? "ON" : "off",
             g_hPanel ? (IsWindowVisible(g_hPanel) ? "visible" : "oculta") : "sin hilo",
             (int)cfg_panelKey);
    // FASE 5: the creature engine state (S92: live refresh + what misses)
    RixRefreshCreatureApi(true);
    RixReply("criaturas: api=%d (%s) heartbeat=%d default=%d (item %d) "
             "x%d max=%d tecla=VK%02d equipo=%s",
             (int)g_bCreatureApiReady,
             g_bCreatureApiReady ? "LISTA" : RixCreatureApiMissing(),
             (int)g_detPump.installed,
             RixCreatureSlotFromId(cfg_creatureSlot),
             RixCreatureSlotFromId(cfg_creatureSlot) + 0x1F40,
             cfg_creatureCount, cfg_creatureMax, (int)cfg_creatureKey,
             RixTeamName(cfg_creatureTeam));
    // FASE 6c (S94): the runtime GM-only patch state
    {
        int nRt = 0;
        for (int i = 0; i < kRtPatchCount; ++i)
            if (g_rtPatches[i].state == RT_APPLIED ||
                g_rtPatches[i].state == RT_ALREADY) ++nRt;
        RixReply("runtime: %d/%d parches GM-only vivos (detalle: %s parches; "
                 "toggle en vivo: %s parches salas on|off)",
                 nRt, kRtPatchCount, cfg_prefix, cfg_prefix);
    }
    // S95: the live room state (mode/kind readout the panel also shows)
    if (g_pfnGetGlobalFieldInfo) {
        __try {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi) {
                int gt = *(unsigned char*)((BYTE*)fi + kFieldOff_GameType);
                int kd = *(unsigned char*)((BYTE*)fi + kFieldOff_Kind);
                RixReply("sala actual: juego=%d (%s) sala=%d (%s) "
                         "auto_limit3=%d",
                         gt, RixGameTypeName(gt), kd, RixKindName(kd),
                         (int)cfg_rtAutoLimit3);
            }
        } __except(EXCEPTION_EXECUTE_HANDLER) { }
    }
    // S88: the display-source health
    void* pCon = NULL;
    if (g_ppConsole) {
        __try { pCon = *(void**)g_ppConsole; }
        __except(EXCEPTION_EXECUTE_HANDLER) { pCon = (void*)-1; }
    }
    RixReply("consola motor: _pConsole=%s (display %s)",
             (pCon == (void*)-1) ? "SEH" :
             (pCon ? "OK" : "NULL"),
             (pCon && pCon != (void*)-1) ? "vivo" : "MUERTO (CPrintF no-op)");
    LogLine("status: _pConsole=0x%08X pcm=0x%08X conget=0x%08X linesafter=0x%08X",
            (DWORD)pCon, (DWORD)g_pfnPrintChatMessage,
            (DWORD)g_pfnCONGetLastLine, (DWORD)g_pfnCONLinesAfter);
}

static void RixCmdEcho(const char* rest)
{
    if (!rest[0]) { RixReply("uso: %s echo <texto>", cfg_prefix); return; }
    RixReply("echo: %s", rest);
}

// S88 - field diagnostics: one line through EACH display/transport path so
// the user can SEE which route works in their client (and the log records
// all of them): T0 = the engine chat printer (local console), T1 = CPrintF
// direct (local console), T2 = the engine InfoMessage (console + a real
// WINDOWS POPUP - cannot hide), T3 = the field transmit (everyone else,
// not you). The console state is dumped before and after every step.
static void RixCmdTest()
{
    RixLogConsoleState("test-before");

    RixReply("[T0] PrintChatMessage local: si ves T0 el chat box dibuja consola");

    RixCPrintf("[RiXGM] [T1] CPrintF directo: si ves T1 la consola vive\n");
    LogLine("test T1: CPrintF directo enviado");

    if (g_pfnInfoMessage) {
        __try {
            g_pfnInfoMessage("%s",
                "[RiXGM] [T2] InfoMessage: ventana emergente de diagnostico "
                "- si lees ESTE cuadro el display del motor funciona");
            LogLine("test T2: InfoMessage enviado (popup + consola)");
        } __except(EXCEPTION_EXECUTE_HANDLER) {
            LogLine("test T2: InfoMessage SEH (ignorado)");
        }
    } else {
        LogLine("test T2: InfoMessage NO resuelto (api missing)");
    }

    RixLogConsoleState("test-after");

    // T3: transmit through the CURRENT context's wire (FASE 3: lobby op34
    // / room op71 / in-match UDP) — the OTHER players see this one.
    if (g_eChatCtx == RIX_CTX_LOBBY)
        RixCallLobbyChat("[RiXGM] [T3] TRANSMITIDA al canal (la ven todos)");
    else if (g_eChatCtx == RIX_CTX_ROOM)
        RixCallRoomChat("[RiXGM] [T3] TRANSMITIDA a la sala (la ven todos)");
    else
        SendInGameChat("[RiXGM] [T3] TRANSMITIDA al campo (solo la ven los demas)");
    RixReply("[test] T3 TX enviada (contexto=%s) - el echo lo dibuja el server",
             g_eChatCtx == RIX_CTX_LOBBY ? "LOBBY" :
             g_eChatCtx == RIX_CTX_ROOM  ? "ROOM"  : "MATCH");
}

// S88 - dump the engine console (the chat box's data source).
static void RixCmdCon()
{
    RixLogConsoleState("con");
    char line[160];
    for (long i = 0; i < 6; ++i) {
        if (RixConsoleGetLine(i, line, sizeof(line)))
            RixReply("con[%d] %.80s", (int)i, line);
        else
            RixReply("con[%d] <no disponible>", (int)i);
    }
}

static void RixCmdAnnounce(const char* rest)
{
    if (!rest[0]) { RixReply("uso: %s announce <texto>", cfg_prefix); return; }
    RixSendText(rest);         // FASE 3: routes by the current chat context
    if (cfg_echoLocal) {
        // S87: GM sees the TX; FASE 3: draw the echo in the active box too
        if (g_eChatCtx == RIX_CTX_LOBBY || g_eChatCtx == RIX_CTX_ROOM)
            RixPrintCtx(rest);
        else
            RixPrintLocal("anuncio", rest);
    }
    LogLine("rix announce: \"%s\"", rest);
}

static void RixCmdSetF7(const char* rest)
{
    if (!rest[0]) {
        RixReply("texto F7 actual: %s", cfg_announceText);
        return;
    }
    strncpy(cfg_announceText, rest, sizeof(cfg_announceText) - 1);
    cfg_announceText[sizeof(cfg_announceText) - 1] = 0;
    if (g_szIniPath[0]) {
        WritePrivateProfileStringA("messages", "announce_text",
                                   cfg_announceText, g_szIniPath);
    }
    LogLine("rix f7-text set: \"%s\"%s", cfg_announceText,
            g_szIniPath[0] ? " (guardado en ini)" : " (ini no disponible)");
    RixReply("texto F7 actualizado - prueba la tecla");
}

static void RixCmdRepeat(const char* rest)
{
    if (!rest[0]) { RixReply("uso: %s repeat <1-%d> <texto>",
                             cfg_prefix, kMaxRepeat); return; }
    char* pEnd = NULL;
    long n = strtol(rest, &pEnd, 10);
    if (n < 1 || n > kMaxRepeat) {
        RixReply("uso: %s repeat <1-%d> <texto>", cfg_prefix, kMaxRepeat);
        return;
    }
    while (*pEnd == ' ' || *pEnd == '\t') ++pEnd;
    if (!*pEnd) { RixReply("uso: %s repeat <1-%d> <texto>",
                           cfg_prefix, kMaxRepeat); return; }
    for (long k = 0; k < n; ++k) RixSendText(pEnd);
    if (cfg_echoLocal) RixPrintLocal("repeat", pEnd);    // S87: GM sees the TX
    LogLine("rix repeat x%d: \"%s\"", (int)n, pEnd);
}

static void RixCmdLog(const char* rest)
{
    bool on  = (RixEqI(rest, "on")  || RixEqI(rest, "1") || RixEqI(rest, "si"));
    bool off = (RixEqI(rest, "off") || RixEqI(rest, "0") || RixEqI(rest, "no"));
    if (!on && !off) {
        RixReply("uso: %s log on|off (ahora: %s)", cfg_prefix,
                 cfg_log ? "ON" : "OFF");
        return;
    }
    LogLine("rix log -> %s", on ? "ON" : "OFF");   // log BEFORE flipping
    cfg_log = on;
    RixReply("log=%s", on ? "ON" : "OFF");
}

static void RixCmdReload()
{
    if (g_szIniDir[0]) LoadConfig(g_szIniDir);
    LogLine("rix reload: config re-read from %s", g_szIniPath);
    RixReply("RiXGM.ini recargado (enabled aplica al reiniciar)");
}

static void RixCmdMacros()
{
    RixReply("macros %d/%d - se definen en RiXGM.ini [macros] m1..m%d",
             RixMacrosInUse(), kMaxMacros, kMaxMacros);
    for (int i = 0; i < kMaxMacros; ++i) {
        if (g_macros[i][0]) RixReply("m%d: %.70s", i + 1, g_macros[i]);
    }
}

static void RixCmdMacro(int idx)
{
    if (idx < 0 || idx >= kMaxMacros) {
        RixReply("uso: %s m1..m%d", cfg_prefix, kMaxMacros);
        return;
    }
    if (!g_macros[idx][0]) {
        RixReply("m%d no definido en el ini", idx + 1);
        return;
    }
    LogLine("rix macro m%d: \"%s\"", idx + 1, g_macros[idx]);
    RixSendText(g_macros[idx]);          // FASE 3: context-routed
    if (cfg_echoLocal) RixPrintLocal("macro", g_macros[idx]);  // S87 TX echo
}

// FASE 4 (S90): /rix panel [on|off] - show/hide the GM panel window.
// PostMessage only: the chat hook runs on the game thread, the window is
// owned by the GUI thread - cross-thread ShowWindow is exactly what the
// message queue is for (the hotkey thread discipline, same rule).
static void RixCmdPanel(const char* rest)
{
    if (!cfg_panelOn) { RixReply("panel desactivado ([panel] enabled=0)"); return; }
    if (!g_hPanel)    { RixReply("panel no activo (hilo GUI no arranco - mira RiXGM.log)"); return; }
    int show = 2;                              // default: toggle
    if (RixEqI(rest, "on") || RixEqI(rest, "ver") || RixEqI(rest, "1")) show = 1;
    if (RixEqI(rest, "off") || RixEqI(rest, "ocultar") || RixEqI(rest, "0")) show = 0;
    PostMessageA(g_hPanel, RIXP_WM_TOGGLE, (WPARAM)show, 0);
    RixReply("panel %s (tecla INSERT=%d tambien)",
             show == 1 ? "mostrado" : show == 0 ? "oculto" : "alternado",
             (int)cfg_panelKey);
    LogLine("rix panel -> %d", show);
}

// FASE 5 (S91): /rix spawn <slot|itemid> [count] - invoke creatures.
// Runs from the chat hooks = GAME THREAD, so the executor can run
// directly (no queue needed). Accepts the creatures.dat slot (0..165)
// or the item id (8000+); count defaults to [creatures] count and is
// capped by [creatures] max (the user's "limite 3").
static void RixCmdSpawn(const char* rest)
{
    if (!cfg_creaturesOn) {
        RixReply("criaturas desactivadas ([creatures] enabled=0)");
        return;
    }
    if (!RixRefreshCreatureApi(true)) {          // S92: live re-check
        RixReply("api incompleta: falta %s", RixCreatureApiMissing());
        return;
    }
    char arg1[32] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(arg1)-1; ++i)
        arg1[i] = p[i];
    if (!arg1[0]) {
        RixReply("uso: %s spawn <slot|id-item> [n] - ej: spawn 156 3 "
                 "(156=AngelKnight boss, 106=lobo, 147-150=diablos)",
                 cfg_prefix);
        RixReply("el default del ini es slot %d (item %d)",
                 RixCreatureSlotFromId(cfg_creatureSlot),
                 RixCreatureSlotFromId(cfg_creatureSlot) + 0x1F40);
        return;
    }
    int id = atoi(arg1);
    if (id < 0) { RixReply("id invalido"); return; }
    int count = cfg_creatureCount;
    const char* p2 = p + strlen(arg1);      // p already skipped the spaces
    while (*p2 == ' ' || *p2 == '\t') ++p2;
    if (*p2) {
        int n = atoi(p2);
        if (n >= 1 && n <= 9) count = n;
    }
    if (count > cfg_creatureMax) {
        RixReply("count %d > limite %d ([creatures] max) - recortado",
                 count, cfg_creatureMax);
        count = cfg_creatureMax;
    }
    RixSpawnCreatureExecute(id, count, true);
    // the executor reported to the panel buffer + log; mirror it here so
    // the CHAT reply shows it too (RixReply is safe: game thread)
    if (g_bCsSpawnInit) EnterCriticalSection(&g_csSpawnResult);
    RixReply("spawn: %s", g_szSpawnResult);
    if (g_bCsSpawnInit) LeaveCriticalSection(&g_csSpawnResult);
}

// S99 (fase 9): /rix equipo - the team selector for summoned creatures.
// Usage: /rix equipo            -> show the current mode
//        /rix equipo salvaje    -> wild/stage creatures (gray 0x14, default)
//        /rix equipo aliado     -> my side (my seat in +0x26C)
//        /rix equipo enemigo    -> opposite side (mirror seat)
// Aliases: wild|gray|stage / ally|aliadas / enemy|enemigas. The panel
// buttons (page CRIATURAS) set the same variable.
static void RixCmdEquipo(const char* rest)
{
    char arg[32] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(arg)-1; ++i)
        arg[i] = p[i];
    if (!arg[0]) {
        RixReply("equipo de invocacion: %s ([creatures] team=%d)",
                 RixTeamName(cfg_creatureTeam), cfg_creatureTeam);
        RixReply("uso: %s equipo <salvaje|aliado|enemigo> - aplica a las "
                 "NUEVAS criaturas", cfg_prefix);
        RixReply("salvaje = cria de stage (gris, ataca a todos) | aliado = "
                 "tu lado (protegido de tu equipo) | enemigo = otro lado");
        return;
    }
    int tm = -1;
    if      (RixEqI(arg, "salvaje") || RixEqI(arg, "wild") ||
             RixEqI(arg, "stage")  || RixEqI(arg, "gray"))  tm = 0;
    else if (RixEqI(arg, "aliado")  || RixEqI(arg, "ally") ||
             RixEqI(arg, "aliada")  || RixEqI(arg, "aliadas")) tm = 1;
    else if (RixEqI(arg, "enemigo") || RixEqI(arg, "enemy") ||
             RixEqI(arg, "enemiga") || RixEqI(arg, "enemigas")) tm = 2;
    if (tm < 0) {
        RixReply("equipo invalido \"%s\" - usa salvaje|aliado|enemigo", arg);
        return;
    }
    cfg_creatureTeam = tm;
    if (g_hPanel) InvalidateRect(g_hPanel, NULL, FALSE);  // repaint gold ring
    RixReply("equipo de invocacion -> %s (0x26C = %s; aplica a las NUEVAS "
             "criaturas, viaja en el 0x309)",
             RixTeamName(tm),
             tm == 0 ? "0x14 gris" : tm == 1 ? "mi asiento" : "asiento espejo");
}

// FASE 5 (S91): /rix criaturas - the slot cheat sheet (verified slots from
// the repo's creatures.dat work; ANY slot in the dat is valid).
static void RixCmdCreatures()
{
    RixReply("slots verificados: 9=dragon 106=loco berserker "
             "147-150=diablos 156=AngelKnight boss");
    RixReply("id-item = slot+8000 (ej 8156); /rix spawn <slot> [n]");
    RixReply("F10 invoca el default %d (x%d), tecla configurable "
             "en [creatures] spawn_key",
             RixCreatureSlotFromId(cfg_creatureSlot), cfg_creatureCount);
    RixReply("equipo=%s (/rix equipo salvaje|aliado|enemigo; [creatures] team)",
             RixTeamName(cfg_creatureTeam));
    RixReply("stream-guard=%s %d/4 hooks, %d desviaciones (/rix guard, /rix diag)",
             cfg_sgEnabled ? "ON" : "OFF", RixSgInstalledCount(),
             (int)g_lSgDeflects);
    RixReply("base 8000: 8001=Panzer 8002=CrossBow 8004=Golem "
             "8007=Taurus 8142=Alistar (items.dat)");
    RixReply("vida perpetua=%d ([creatures] eternal; 1 = nunca se sale)",
             (int)cfg_creatureEternal);
    RixReply("api=%d (%s) heartbeat=%d (0 = usa /rix spawn en el chat)",
             (int)g_bCreatureApiReady,
             g_bCreatureApiReady ? "LISTA" : RixCreatureApiMissing(),
             (int)g_detPump.installed);
}

// FASE 6c (S94): /rix parches - the runtime GM-only patch states. The
// whole point of FASE 6c: these functions live in RiXGM (only the GM has
// it), NOT in distributed files that would work for anyone.
static void RixCmdPatches(const char* rest)
{
    // S95: "/rix parches" alone = the state list; "/rix parches <tag> on|off"
    // flips one LIVE (the op queue -> the pump applies/reverts on the game
    // thread next frame - the same path the panel buttons use).
    char tag[32] = "", onoff[16] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(tag)-1; ++i)
        tag[i] = p[i];
    const char* p2 = p + strlen(tag);
    while (*p2 == ' ' || *p2 == '\t') ++p2;
    for (size_t i = 0; p2[i] && p2[i] != ' ' && p2[i] != '\t' && i < sizeof(onoff)-1; ++i)
        onoff[i] = p2[i];
    if (tag[0]) {
        static const char* kTags[6] = {
            "salas", "efectos", "limite", "bulls", "entrar", "stage" };
        static const LONG kOps[6] = {
            RTOP_TOGGLE_GATE, RTOP_TOGGLE_CLEAR, RTOP_TOGGLE_LIMIT,
            RTOP_TOGGLE_BULL, RTOP_TOGGLE_JOIN, RTOP_TOGGLE_STAGE };
        int hit = -1;
        for (int i = 0; i < 6; ++i)
            if (RixEqI(tag, kTags[i]) || RixEqI(tag, g_rtPatches[i].tag))
                hit = i;
        if (hit < 0) {
            RixReply("uso: %s parches [salas|efectos|limite|bulls|entrar|"
                     "stage [on|off]]", cfg_prefix);
            return;
        }
        if (onoff[0]) {
            // explicit on/off: make sure the current state matches first
            bool wantOn = RixEqI(onoff, "on") || RixEqI(onoff, "1");
            bool isOn = (g_rtPatches[hit].state == RT_APPLIED ||
                         g_rtPatches[hit].state == RT_ALREADY);
            if (wantOn == isOn) {
                RixReply("%s ya esta %s", g_rtPatches[hit].tag,
                         isOn ? "ON" : "OFF");
                return;
            }
        }
        if (RixQueueRtOp(kOps[hit]))
            RixReply("%s: cambio en cola (1 frame, hilo del juego)",
                     g_rtPatches[hit].tag);
        else
            RixReply("espera: hay una operacion pendiente");
        return;
    }
    RixReply("parches runtime FASE 6c/7a/7b - SOLO este cliente (GM):");
    for (int i = 0; i < kRtPatchCount; ++i) {
        RixRtPatch* p = &g_rtPatches[i];
        RixReply("%-15s [%s] %s", p->tag, p->iniKey,
                 RixRtStateName(p->state));
    }
    RixReply("todos los demas clientes siguen STOCK; restore_on_detach=%d "
             "auto_limit3=%d ([runtime] en RiXGM.ini)",
             (int)cfg_rtRestore, (int)cfg_rtAutoLimit3);
    RixReply("toggle en vivo: %s parches <salas|efectos|limite|bulls|"
             "entrar|stage> on|off", cfg_prefix);
    RixReply("stage_solo = iniciar stages aunque exijan 2/3/4 jugadores");
}

// S95: /rix modo sala <0..3|normal|basico|super|amistad>
//          modo juego <1|2|3|4|7|9|golem|dm|tdm|boss|stage|zombie>
//     /rix limite3 - force the room-UI creature limit to 3.
// Runs on the GAME THREAD (chat detour) but goes through the SAME op
// queue for one uniform code path.
static void RixCmdModo(const char* rest)
{
    char a1[32] = "", a2[32] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(a1)-1; ++i)
        a1[i] = p[i];
    const char* p2 = p + strlen(a1);
    while (*p2 == ' ' || *p2 == '\t') ++p2;
    for (size_t i = 0; p2[i] && p2[i] != ' ' && p2[i] != '\t' && i < sizeof(a2)-1; ++i)
        a2[i] = p2[i];
    if (RixEqI(a1, "sala") || RixEqI(a1, "kind")) {
        int kind = -1;
        if      (RixEqI(a2, "normal"))   kind = 0;
        else if (RixEqI(a2, "basico") || RixEqI(a2, "basic"))  kind = 1;
        else if (RixEqI(a2, "super"))   kind = 2;
        else if (RixEqI(a2, "amistad") || RixEqI(a2, "friendship")) kind = 3;
        else if (a2[0] >= '0' && a2[0] <= '3' && a2[1] == 0) kind = a2[0] - '0';
        if (kind < 0) {
            RixReply("uso: %s modo sala <normal|basico|super|amistad|0..3>",
                     cfg_prefix);
            return;
        }
        if (RixQueueRtOp(RTOP_KIND | (kind << 8)))
            RixReply("modo sala -> %s (%d): en cola (FI+0x139, solo este "
                     "cliente)", RixKindName(kind), kind);
        else RixReply("espera: hay una operacion pendiente");
        return;
    }
    if (RixEqI(a1, "juego") || RixEqI(a1, "gametype")) {
        int gt = -1;
        if      (RixEqI(a2, "golem"))        gt = 1;
        else if (RixEqI(a2, "dm"))          gt = 2;
        else if (RixEqI(a2, "tdm") || RixEqI(a2, "x2")) gt = 3;
        else if (RixEqI(a2, "boss"))        gt = 4;
        else if (RixEqI(a2, "stage"))       gt = 7;
        else if (RixEqI(a2, "zombie"))      gt = 9;
        else if (a2[0] && a2[1] == 0 && a2[0] >= '1' && a2[0] <= '9')
            gt = a2[0] - '0';
        if (gt != 1 && gt != 2 && gt != 3 && gt != 4 && gt != 7 && gt != 9) {
            RixReply("uso: %s modo juego <golem|dm|tdm|boss|stage|zombie|1|2|3|4|7|9>",
                     cfg_prefix);
            return;
        }
        if (RixQueueRtOp(RTOP_GAMETYPE | (gt << 8)))
            RixReply("modo juego -> %s (%d): en cola (FI+0x131, solo este "
                     "cliente)", RixGameTypeName(gt), gt);
        else RixReply("espera: hay una operacion pendiente");
        return;
    }
    RixReply("uso: %s modo sala <normal|basico|super|amistad> | "
             "modo juego <golem|dm|tdm|boss|stage|zombie>", cfg_prefix);
}

// S95: /rix limite3 - force the current room-UI limit to 3.
static void RixCmdLimite3()
{
    if (RixQueueRtOp(RTOP_FORCEL3))
        RixReply("limite 3: en cola (room-UI 0x45A9=3; tus criaturas las "
                 "garantizan salas+efectos+cap %d)", cfg_creatureMax);
    else
        RixReply("espera: hay una operacion pendiente");
}

// S96: "/rix sala <opcion> [on|off|N]" - every room option its own switch
// (the user's rule). Options: limite (0..3), nosummon, nopotion, noadvw,
// norandom. Without args = show the live values.
static void RixCmdSala(const char* rest)
{
    char opt[24] = "", val[16] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(opt)-1; ++i)
        opt[i] = p[i];
    const char* p2 = p + strlen(opt);
    while (*p2 == ' ' || *p2 == '\t') ++p2;
    for (size_t i = 0; p2[i] && p2[i] != ' ' && p2[i] != '\t' && i < sizeof(val)-1; ++i)
        val[i] = p2[i];
    if (!opt[0]) {
        // show the live record bytes
        int lim = -1, nS = -1, nP = -1, nW = -1, nR = -1, mnL = -1, mxL = -1;
        __try {
            HMODULE hHost = GetModuleHandle(NULL);
            if ((DWORD)hHost == kRixImageBase) {
                void* ui = *(void**)kRixGlobal_RoomUi;
                if (ui) {
                    unsigned char* rec =
                        (unsigned char*)ui + kRoomUiOff_Record;
                    lim = rec[kRoomUiOff_Limit - kRoomUiOff_Record];
                    nS  = rec[kRoomRec_NoSummon];
                    nP  = rec[kRoomRec_NoPotion];
                    nW  = rec[kRoomRec_NoAdvW];
                    nR  = rec[kRoomRec_NoRandom];
                    mnL = rec[kRoomRec_MinLevel];
                    mxL = rec[kRoomRec_MaxLevel];
                }
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { }
        if (lim < 0) {
            RixReply("sala: room-UI no disponible (abre una sala primero)");
            return;
        }
        RixReply("sala: nivel %d-%d | limite %d | noS=%d noP=%d noW=%d "
                 "noR=%d", mnL, mxL, lim, nS, nP, nW, nR);
        RixReply("uso: %s sala <limite|nosummon|nopotion|noadvw|norandom> "
                 "<on|off|0..3> | %s sala nivel <min> <max>",
                 cfg_prefix, cfg_prefix);
        return;
    }
    static const char* kOpts[5] = {
        "limite", "nosummon", "nopotion", "noadvw", "norandom" };
    int which = -1;
    for (int i = 0; i < 5; ++i)
        if (RixEqI(opt, kOpts[i])) which = i;
    if (which < 0) {
        RixReply("opcion '%s' desconocida (limite nosummon nopotion "
                 "noadvw norandom nivel)", opt);
        return;
    }
    int newVal = -1;
    if (which == 0) {
        newVal = val[0] ? atoi(val) : -1;
        if (newVal < 0 || newVal > 3) {
            RixReply("uso: %s sala limite <0..3>", cfg_prefix);
            return;
        }
    } else {
        if (!val[0]) {
            RixReply("uso: %s sala %s <on|off>", cfg_prefix, kOpts[which]);
            return;
        }
        newVal = (RixEqI(val, "on") || RixEqI(val, "1")) ? 1 : 0;
    }
    if (RixQueueRtOp(RTOP_ROOMBYTE | (which << 8) | (newVal << 16)))
        RixReply("sala %s = %d: en cola (record + espejo FI; visual en tu "
                 "sala - el server no guarda el tail [261..265])",
                 RixRoomByteName(which), newVal);
    else
        RixReply("espera: hay una operacion pendiente");
}

// S96: "/rix sala nivel <min> <max>" is folded into RixCmdSala via the
// "nivel" pseudo-option -> handled here to keep the arg parsing simple.
static void RixCmdNivel(const char* rest)
{
    char a[16] = "", b[16] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(a)-1; ++i)
        a[i] = p[i];
    const char* p2 = p + strlen(a);
    while (*p2 == ' ' || *p2 == '\t') ++p2;
    for (size_t i = 0; p2[i] && p2[i] != ' ' && p2[i] != '\t' && i < sizeof(b)-1; ++i)
        b[i] = p2[i];
    if (!a[0] || !b[0]) {
        RixReply("uso: %s nivel <min> <max> (1..99; ej. 1 50 = Beginner, "
                 "1 99 = Free, 51 99 = Advance)", cfg_prefix);
        return;
    }
    int minL = atoi(a), maxL = atoi(b);
    if (minL < 1 || minL > 99 || maxL < 1 || maxL > 99 || maxL < minL) {
        RixReply("nivel: rango invalido (1..99, min <= max)");
        return;
    }
    if (RixQueueRtOp(RTOP_LEVELLIMIT | (minL << 8) | (maxL << 16)))
        RixReply("nivel sala = %d-%d: en cola (records [258]/[259] + FI; "
                 "si creas la sala despues, la lista lo muestra)", minL,
                 maxL);
    else
        RixReply("espera: hay una operacion pendiente");
}

// S96: "/rix entrar on|off" - the join-any-room level bypass (both
// join_gate patches toggled together), "/rix bulls on|off" - the
// Alistar/Blackstar crash fix.
static void RixCmdTogglePair(const char* rest, LONG op, const char* name)
{
    char onoff[16] = "";
    const char* p = rest;
    while (*p == ' ' || *p == '\t') ++p;
    for (size_t i = 0; p[i] && p[i] != ' ' && p[i] != '\t' && i < sizeof(onoff)-1; ++i)
        onoff[i] = p[i];
    if (onoff[0] && (RixEqI(onoff, "on") || RixEqI(onoff, "off") ||
                     RixEqI(onoff, "1") || RixEqI(onoff, "0"))) {
        bool wantOn = RixEqI(onoff, "on") || RixEqI(onoff, "1");
        int idx = (op == RTOP_TOGGLE_JOIN) ? 4 :
                  (op == RTOP_TOGGLE_STAGE) ? 6 : 3;
        bool isOn = (g_rtPatches[idx].state == RT_APPLIED ||
                     g_rtPatches[idx].state == RT_ALREADY);
        if (wantOn == isOn) {
            RixReply("%s ya esta %s", name, isOn ? "ON" : "OFF");
            return;
        }
    }
    if (RixQueueRtOp(op))
        RixReply("%s: cambio en cola (solo este cliente)", name);
    else
        RixReply("espera: hay una operacion pendiente");
}

// S92: /rix kick <asiento> - the REAL op-64 room kick (no template, no
// new server command needed: the v925 server already handles opcode 64).
// Master of the room only, works in the room (before the match starts).
static void RixCmdKick(const char* rest)
{
    while (rest && (*rest == ' ' || *rest == '\t')) ++rest;
    if (!rest || !*rest) {
        RixReply("uso: %s kick <asiento 0..15>", cfg_prefix);
        RixReply("kick REAL op64: solo el MASTER de la sala, en SALA. "
                 "Es el NUMERO de asiento, no el nombre.");
        return;
    }
    char a1[32] = "";
    for (size_t i = 0; rest[i] && rest[i] != ' ' && rest[i] != '\t' &&
                       i < sizeof(a1) - 1; ++i) a1[i] = rest[i];
    bool bNum = a1[0] != 0;
    for (const char* q = a1; *q; ++q)
        if (*q < '0' || *q > '9') { bNum = false; break; }
    if (!bNum) {
        RixReply("kick: \"%s\" no es un asiento - pon el numero (0..15)", a1);
        return;
    }
    int seat = atoi(a1);
    if (RixSendRoomKick(seat))
        RixReply("kick TX ok: asiento %d (op64, solo master)", seat);
    else
        RixReply("kick NO enviado (sig/socket/mundo - mira RiXGM.log)");
}

// Dispatch: parse, run, report. Returns true when the line was consumed
// (the hook then skips the original send — the server never sees it).
static bool RixTryCommand(const char* text)
{
    if (!cfg_commandsOn) return false;

    RixCmdLine cl;
    if (!RixParseLine(text, cfg_prefix, &cl)) return false;

    LogLine("rix-cmd: \"%s\"", text);

    if (!cl.cmd[0] || RixEqI(cl.cmd, "help") || RixEqI(cl.cmd, "ayuda"))
        RixCmdHelp();
    else if (RixEqI(cl.cmd, "ver") || RixEqI(cl.cmd, "version"))
        RixCmdVersion();
    else if (RixEqI(cl.cmd, "status") || RixEqI(cl.cmd, "estado"))
        RixCmdStatus();
    else if (RixEqI(cl.cmd, "echo"))
        RixCmdEcho(cl.rest);
    else if (RixEqI(cl.cmd, "test"))
        RixCmdTest();
    else if (RixEqI(cl.cmd, "con") || RixEqI(cl.cmd, "consola"))
        RixCmdCon();
    else if (RixEqI(cl.cmd, "announce") || RixEqI(cl.cmd, "anuncio"))
        RixCmdAnnounce(cl.rest);
    else if (RixEqI(cl.cmd, "spawn") || RixEqI(cl.cmd, "invocar"))
        RixCmdSpawn(cl.rest);
    else if (RixEqI(cl.cmd, "equipo") || RixEqI(cl.cmd, "team"))
        RixCmdEquipo(cl.rest);
    else if (RixEqI(cl.cmd, "guard") || RixEqI(cl.cmd, "guarda"))
        RixCmdGuard(cl.rest);
    else if (RixEqI(cl.cmd, "diag") || RixEqI(cl.cmd, "diagnostico"))
        RixCmdDiag(cl.rest);
    else if (RixEqI(cl.cmd, "kick") || RixEqI(cl.cmd, "expulsar"))
        RixCmdKick(cl.rest);
    else if (RixEqI(cl.cmd, "criaturas") || RixEqI(cl.cmd, "creatures"))
        RixCmdCreatures();
    else if (RixEqI(cl.cmd, "parches") || RixEqI(cl.cmd, "patches") ||
             RixEqI(cl.cmd, "runtime"))
        RixCmdPatches(cl.rest);
    else if (RixEqI(cl.cmd, "modo") || RixEqI(cl.cmd, "mode"))
        RixCmdModo(cl.rest);
    else if (RixEqI(cl.cmd, "limite3"))
        RixCmdLimite3();
    else if (RixEqI(cl.cmd, "sala") || RixEqI(cl.cmd, "room"))
        RixCmdSala(cl.rest);
    else if (RixEqI(cl.cmd, "nivel") || RixEqI(cl.cmd, "level"))
        RixCmdNivel(cl.rest);
    else if (RixEqI(cl.cmd, "entrar") || RixEqI(cl.cmd, "join"))
        RixCmdTogglePair(cl.rest, RTOP_TOGGLE_JOIN, "entrar sin limite");
    else if (RixEqI(cl.cmd, "bulls") || RixEqI(cl.cmd, "bull"))
        RixCmdTogglePair(cl.rest, RTOP_TOGGLE_BULL, "FixBulls");
    else if (RixEqI(cl.cmd, "stage") || RixEqI(cl.cmd, "solo"))
        RixCmdTogglePair(cl.rest, RTOP_TOGGLE_STAGE, "Stage solo");
    else if (RixEqI(cl.cmd, "f7"))
        RixCmdSetF7(cl.rest);
    else if (RixEqI(cl.cmd, "repeat") || RixEqI(cl.cmd, "repetir"))
        RixCmdRepeat(cl.rest);
    else if (RixEqI(cl.cmd, "log"))
        RixCmdLog(cl.rest);
    else if (RixEqI(cl.cmd, "reload") || RixEqI(cl.cmd, "recargar"))
        RixCmdReload();
    else if (RixEqI(cl.cmd, "macros"))
        RixCmdMacros();
    else if (RixEqI(cl.cmd, "panel") || RixEqI(cl.cmd, "gui"))
        RixCmdPanel(cl.rest);
    else if (cl.cmd[0] == 'm' && cl.cmd[1] >= '1' && cl.cmd[1] <= '9'
             && cl.cmd[2] == 0)
        RixCmdMacro((int)(cl.cmd[1] - '1'));
    else
        RixReply("comando desconocido \"%s\" - usa %s help", cl.cmd, cfg_prefix);

    return true;    // consumed: never forwarded, never broadcast
}

// -----------------------------------------------------------------------------
// Hotkey loop
// FASE 3: the F7 announce now routes by context (lobby op34 / room op71 /
// in-match UDP), and up to 6 GM quick keys from RiXGM.ini [gmkeys] send
// their command lines the same way (server-validated GM commands such as
// /observer /avanzar /aviso /roominfo /addbot — the DLL only types them
// for you; the Authority/[GM]/AllowedIps checks are unchanged server-side).
// -----------------------------------------------------------------------------
static bool KeyPressedOnce(DWORD vk, bool* latch)
{
    SHORT s = GetAsyncKeyState((int)vk);
    bool down = (s & 0x8000) != 0;
    bool was = *latch; *latch = down;
    return down && !was;
}

static void HotkeyLoop()
{
    bool latchAnnounce = false;
    bool latchGm[kMaxGmKeys] = { false, false, false, false, false, false };
    bool latchCreature = false;                  // FASE 5 spawn key
    for (;;) {
        if (cfg_keyAnnounce && KeyPressedOnce(cfg_keyAnnounce, &latchAnnounce)) {
            LogLine("hotkey announce pressed (ctx=%s)",
                    g_eLastChatCtx == RIX_CTX_LOBBY ? "LOBBY" :
                    g_eLastChatCtx == RIX_CTX_ROOM  ? "ROOM"  :
                    g_eLastChatCtx == RIX_CTX_MATCH ? "MATCH" : "-");
            RixSendTextWhere(cfg_announceText, "auto");
            if (cfg_echoLocal) {
                // HOTKEY THREAD: never touch the UI directly — async queue
                // in lobby/room, the (locked) console printer in match.
                if (g_eLastChatCtx == RIX_CTX_LOBBY ||
                    g_eLastChatCtx == RIX_CTX_ROOM)
                    RixEchoAsync(cfg_announceText);
                else
                    RixPrintLocal("anuncio", cfg_announceText);
            }
        }
        // FASE 5 (S91): the creature spawn key. The hotkey thread only
        // QUEUES the request - the pump detour drains it on the game
        // thread next frame. Feedback: a code-99 "[GM]" notice (draws in
        // every context, thread-safe RX queue) + the panel result buffer.
        if (cfg_creaturesOn && cfg_creatureKey &&
            KeyPressedOnce(cfg_creatureKey, &latchCreature)) {
            int hkSlot = RixCreatureSlotFromId(cfg_creatureSlot);
            LogLine("hotkey creature pressed (slot=%d x%d)",
                    hkSlot, cfg_creatureCount);
            char hk[128];
            if (!RixRefreshCreatureApi(false)) {  // S92: live re-check
                char hkmiss[128];
                snprintf(hkmiss, sizeof(hkmiss),
                         "RiXGM: api incompleta: falta %s",
                         RixCreatureApiMissing());
                hkmiss[sizeof(hkmiss) - 1] = 0;
                RixQueueNoticeLine(hkmiss);
            } else if (RixQueueSpawn(hkSlot, cfg_creatureCount)) {
                snprintf(hk, sizeof(hk), "RiXGM: criatura en cola (slot %d)",
                         hkSlot);
                hk[sizeof(hk) - 1] = 0;
                RixQueueNoticeLine(hk);
            } else {
                RixQueueNoticeLine("RiXGM: ya hay una invocacion en cola");
            }
        }
        // FASE 3: GM quick keys
        for (int i = 0; i < kMaxGmKeys; ++i) {
            if (cfg_gmKey[i] && cfg_gmCmd[i][0] &&
                KeyPressedOnce(cfg_gmKey[i], &latchGm[i])) {
                LogLine("gmkey%d pressed (vk=%d where=%s): \"%s\"", i + 1,
                        (int)cfg_gmKey[i], cfg_gmWhere[i], cfg_gmCmd[i]);
                RixSendTextWhere(cfg_gmCmd[i], cfg_gmWhere[i]);
                if (cfg_echoLocal) {
                    char line[120];
                    snprintf(line, sizeof(line), "gmkey%d: %s",
                             i + 1, cfg_gmCmd[i]);
                    line[sizeof(line) - 1] = 0;
                    RixEchoAsync(line);   // async queue only (game thread
                                          // draws it; state-gated no-op
                                          // outside lobby/room)
                }
            }
        }
        Sleep(30);
    }
}

// =============================================================================
// FASE 4 (S90): THE GM PANEL — implementation.
//
// A trainer-style always-on-top window on OUR OWN thread. It never hooks
// the renderer and never touches game UI directly: the only things that
// cross threads are (a) PostMessage into our own window (the queue is
// thread-safe by definition) and (b) chat lines handed to RixSendTextWhere
// — the exact call the FASE 3 GM hotkeys already make from a non-game
// thread (user-accepted in FASE 3: the game's own senders are reentrant
// enough, SEH-guarded, socket-gated, seq-safe by construction).
//
// Why an external window instead of an in-game ImGui overlay: the game's
// DirectX surface is never touched (zero crash risk against a renderer we
// have not RE'd), it works identically in the lobby (rix.exe), the room and
// the match (engine.dll), and the only thing the user must remember is one
// key. Trade-off: in EXCLUSIVE fullscreen the game window loses focus when
// the panel is used (device-lost) — run the game windowed/borderless like
// every private-server player does, or press INSERT to hide the panel
// before clicking back into the game.
// =============================================================================

// --- small helpers ----------------------------------------------------------

// Panel status line + log (one call, two outputs).
static void RixpStatus(const char* fmt, ...)
{
    if (!g_hPanelStatus) return;
    char buf[168];
    va_list ap; va_start(ap, fmt);
    vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    buf[sizeof(buf) - 1] = 0;
    SetWindowTextA(g_hPanelStatus, buf);
    LogLine("panel: %s", buf);
}

static void RixpGetEdit(int id, char* out, size_t cap)
{
    out[0] = 0;
    if (!g_hPanel) return;
    HWND h = GetDlgItem(g_hPanel, id);
    if (h) GetWindowTextA(h, out, (int)cap);
}

// Replace the FIRST "%s" of a template with val (MANUAL splice - a template
// coming from an ini file is data, never a printf format string, so printf
// injection is impossible by construction). No "%s" -> verbatim copy.
static void RixpTemplate(const char* tmpl, const char* val,
                         char* out, size_t cap)
{
    out[0] = 0;
    if (!tmpl || cap < 2) return;
    const char* p = strstr(tmpl, "%s");
    if (!p) {
        size_t n = 0;
        for (; tmpl[n] && n < cap - 1; ++n) out[n] = tmpl[n];
        out[n] = 0;
        return;
    }
    size_t n = 0;
    for (size_t i = 0; i < (size_t)(p - tmpl) && n < cap - 1; ++i) out[n++] = tmpl[i];
    for (size_t i = 0; val && val[i] && n < cap - 1; ++i)      out[n++] = val[i];
    for (size_t i = 2; p[i] && n < cap - 1; ++i)               out[n++] = p[i];
    out[n] = 0;
}

// Build the line and hand it to the FASE 3 router (auto: match/room/channel).
// S91 announce fix: every PLAIN-text line (no leading '/') now ALSO gets a
// local "[GM]" notice echo (code-99 RX node: draws in every context, so
// the GM sees what went out even in-match or when the server moderation
// silently eats the line) plus the repeat warning - the v925 ChatModera-
// tionEngine drops identical lines repeated within 10s (RepeatLimit 3) and
// mutes 30s on burst (5 lines/5s); slash commands bypass moderation, which
// is exactly why the GM buttons visibly worked while the macros "failed".
static DWORD g_dwPanelLastSendTick = 0;
static char  g_szPanelLastLine[160] = "";

static void RixpNotePlain(const char* line)
{
    if (!line || !line[0]) return;
    if (line[0] == '/') return;                 // commands: server replies
    RixQueueNoticeLine(line);                   // "[GM] <line>" echo
    DWORD now = GetTickCount();
    if (g_szPanelLastLine[0] && strcmp(g_szPanelLastLine, line) == 0 &&
        now - g_dwPanelLastSendTick < 10000) {
        RixpStatus("[Chat] RepeatLimit 3/10s: el server puede comer esta "
                   "linea repetida (AutoMute 30s)");
    }
    strncpy(g_szPanelLastLine, line, sizeof(g_szPanelLastLine) - 1);
    g_szPanelLastLine[sizeof(g_szPanelLastLine) - 1] = 0;
    g_dwPanelLastSendTick = now;
}

static void RixpSendTemplate(const char* tmpl, const char* val, const char* tag)
{
    if (!tmpl || !tmpl[0]) {
        RixpStatus("%s: sin plantilla en RiXGM.ini [panel] - nada enviado "
                   "(llenala cuando tu server tenga el comando)", tag);
        return;
    }
    if (strstr(tmpl, "%s") && (!val || !val[0])) {
        RixpStatus("%s: la plantilla usa %%s y el campo esta vacio", tag);
        return;
    }
    char line[160];
    RixpTemplate(tmpl, val, line, sizeof(line));
    if (!line[0]) { RixpStatus("%s: plantilla resulto vacia", tag); return; }
    if (strlen(line) > 120) {             // S86 cap: server Disconnect(128)
        RixpStatus("%s: linea de %d bytes > 120 - NO enviada", tag,
                   (int)strlen(line));
        return;
    }
    RixSendTextWhere(line, "auto");
    LogLine("panel-send %s: \"%s\"", tag, line);
    RixpStatus("TX %s: %s", tag, line);
    RixpNotePlain(line);                   // S91: echo + moderation warning
}

static void RixpRefreshCtx()
{
    if (!g_hPanelCtx) return;
    const char* s = RixIsInMatch()                    ? "PARTIDA (chat de campo)"
                  : (g_eLastChatCtx == RIX_CTX_ROOM)  ? "SALA (op 71)"
                  : (g_eLastChatCtx == RIX_CTX_LOBBY) ? "CANAL (op 34)"
                  : "sin chat todavia (auto = canal)";
    char buf[96];
    snprintf(buf, sizeof(buf), "Contexto de envio: %s", s);
    buf[sizeof(buf) - 1] = 0;
    SetWindowTextA(g_hPanelCtx, buf);
}

// S95: refresh the live-option buttons + the room-state line. GUI thread
// (WM_TIMER). Reads engine state the SAME way RixpRefreshCtx does: via the
// exported probes with SEH guards - never a raw pointer chase.
static void RixpRefreshRt()
{
    if (!g_hPanel) return;
    // toggle captions mirror g_rtPatches[].state (written by the game
    // thread; plain int reads are atomic enough for a caption)
    static const int kBtnIds[3] = {
        RIXP_BTN_RTGATE, RIXP_BTN_RTCLEAR, RIXP_BTN_RTLIMIT };
    for (int i = 0; i < 3; ++i) {
        HWND hb = GetDlgItem(g_hPanel, kBtnIds[i]);
        if (!hb) continue;
        const char* mark = (g_rtPatches[i].state == RT_APPLIED ||
                            g_rtPatches[i].state == RT_ALREADY) ? "ON" :
                           (g_rtPatches[i].state == RT_SIGSKIP ||
                            g_rtPatches[i].state == RT_FAIL)    ? "ERR" : "OFF";
        char cap[32];
        snprintf(cap, sizeof(cap), "%s: %s",
                 i == 0 ? "Salas" : i == 1 ? "Efectos" : "Limite3", mark);
        cap[sizeof(cap) - 1] = 0;
        SetWindowTextA(hb, cap);
    }
    // S96: the join-gate + bull-fix toggle captions (patches 3..5)
    {
        const char* joinMark =
            (g_rtPatches[4].state == RT_APPLIED ||
             g_rtPatches[4].state == RT_ALREADY) ? "ON" :
            (g_rtPatches[4].state == RT_SIGSKIP ||
             g_rtPatches[4].state == RT_FAIL)    ? "ERR" : "OFF";
        const char* bullMark =
            (g_rtPatches[3].state == RT_APPLIED ||
             g_rtPatches[3].state == RT_ALREADY) ? "OK" :
            (g_rtPatches[3].state == RT_SIGSKIP ||
             g_rtPatches[3].state == RT_FAIL)    ? "ERR" : "OFF";
        char cap[48];
        snprintf(cap, sizeof(cap), "Entrar sin limite nivel: %s", joinMark);
        cap[sizeof(cap) - 1] = 0;
        HWND hj = GetDlgItem(g_hPanel, RIXP_BTN_JOIN);
        if (hj) SetWindowTextA(hj, cap);
        snprintf(cap, sizeof(cap), "FixBulls: %s", bullMark);
        cap[sizeof(cap) - 1] = 0;
        HWND hb2 = GetDlgItem(g_hPanel, RIXP_BTN_BULLS);
        if (hb2) SetWindowTextA(hb2, cap);
        // S98: the stage min-player toggle captions (SALA + PARCHES pages)
        const char* stMark =
            (g_rtPatches[6].state == RT_APPLIED ||
             g_rtPatches[6].state == RT_ALREADY) ? "ON" :
            (g_rtPatches[6].state == RT_SIGSKIP ||
             g_rtPatches[6].state == RT_FAIL)    ? "ERR" : "OFF";
        snprintf(cap, sizeof(cap), "Iniciar stage solo: %s", stMark);
        cap[sizeof(cap) - 1] = 0;
        HWND hs1 = GetDlgItem(g_hPanel, RIXP_BTN_STAGESOLO);
        if (hs1) SetWindowTextA(hs1, cap);
        snprintf(cap, sizeof(cap), "Stage: %s", stMark);
        cap[sizeof(cap) - 1] = 0;
        HWND hs2 = GetDlgItem(g_hPanel, RIXP_BTN_RTSTAGE);
        if (hs2) SetWindowTextA(hs2, cap);
    }
    // room state line: mode + kind + live patch count
    int gt = -1, kind = -1;
    if (g_pfnGetGlobalFieldInfo) {
        __try {
            void* fi = g_pfnGetGlobalFieldInfo();
            if (fi) {
                gt   = *(unsigned char*)((BYTE*)fi + kFieldOff_GameType);
                kind = *(unsigned char*)((BYTE*)fi + kFieldOff_Kind);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { gt = -1; kind = -1; }
    }
    int nLive = 0;
    for (int i = 0; i < kRtPatchCount; ++i)
        if (g_rtPatches[i].state == RT_APPLIED ||
            g_rtPatches[i].state == RT_ALREADY) ++nLive;
    char rs[128];
    if (gt >= 0)
        snprintf(rs, sizeof(rs),
                 "sala: juego=%d sala=%d | parches %d/%d %s",
                 gt, kind, nLive, kRtPatchCount,
                 cfg_rtAutoLimit3 ? "(auto limite3)" : "");
    else
        snprintf(rs, sizeof(rs), "sala: - (conectate) | parches %d/%d",
                 nLive, kRtPatchCount);
    rs[sizeof(rs) - 1] = 0;
    if (g_hPanelRoomState) SetWindowTextA(g_hPanelRoomState, rs);

    // S96: the room-OPTIONS line: read the live record bytes (limit,
    // nosummon, nopotion, noadvw, norandom, min/max level) from the
    // room-UI object, host-gated + SEH, and refresh the toggle captions
    // so the buttons always show the true current value.
    {
        int lim = -1, nS = -1, nP = -1, nW = -1, nR = -1, mnL = -1, mxL = -1;
        __try {
            HMODULE hHost = GetModuleHandle(NULL);
            if ((DWORD)hHost == kRixImageBase) {
                void* ui = *(void**)kRixGlobal_RoomUi;
                if (ui) {
                    unsigned char* rec = (unsigned char*)ui + kRoomUiOff_Record;
                    lim = rec[kRoomUiOff_Limit - kRoomUiOff_Record];
                    nS  = rec[kRoomRec_NoSummon];
                    nP  = rec[kRoomRec_NoPotion];
                    nW  = rec[kRoomRec_NoAdvW];
                    nR  = rec[kRoomRec_NoRandom];
                    mnL = rec[kRoomRec_MinLevel];
                    mxL = rec[kRoomRec_MaxLevel];
                }
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { }
        static const int kRoIds[5] = {
            RIXP_BTN_ROLIMIT, RIXP_BTN_ROSUMMON, RIXP_BTN_ROPOTION,
            RIXP_BTN_ROADVW,  RIXP_BTN_RORANDOM };
        static const char* kRoNames[5] = {
            "Limite", "NoSummon", "NoPotion", "NoAdvWeap", "NoRandom" };
        const int kRoVal[5] = { lim, nS, nP, nW, nR };
        for (int i = 0; i < 5; ++i) {
            HWND hb = GetDlgItem(g_hPanel, kRoIds[i]);
            if (!hb) continue;
            char cap[40];
            if (kRoVal[i] < 0)
                snprintf(cap, sizeof(cap), "%s: ?", kRoNames[i]);
            else if (i == 0)
                snprintf(cap, sizeof(cap), "%s: %d", kRoNames[i], kRoVal[i]);
            else
                snprintf(cap, sizeof(cap), "%s: %s", kRoNames[i],
                         kRoVal[i] ? "ON" : "off");
            cap[sizeof(cap) - 1] = 0;
            SetWindowTextA(hb, cap);
        }
        char ro[160];
        if (lim >= 0)
            snprintf(ro, sizeof(ro),
                     "sala-opts: nivel %d-%d | limite %d | noS=%d noP=%d "
                     "noW=%d noR=%d (visual-local, ver LEEME)",
                     mnL, mxL, lim, nS, nP, nW, nR);
        else
            snprintf(ro, sizeof(ro),
                     "sala-opts: - (abre el dialogo de sala / conectate)");
        ro[sizeof(ro) - 1] = 0;
        HWND ho = GetDlgItem(g_hPanel, RIXP_ID_ROOMOPTS);
        if (ho) SetWindowTextA(ho, ro);
    }
    // S97: feed the SALA-page live highlight (gold ring on the current
    // kind/gametype). Repaint the mode buttons ONLY on value change.
    g_iLiveGt = gt; g_iLiveKind = kind;
    static int s_lastGt = -2, s_lastKind = -2;
    if (gt != s_lastGt || kind != s_lastKind) {
        s_lastGt = gt; s_lastKind = kind;
        static const int kModeIds[10] = {
            RIXP_BTN_KIND0, RIXP_BTN_KIND1, RIXP_BTN_KIND2, RIXP_BTN_KIND3,
            RIXP_BTN_GT1, RIXP_BTN_GT2, RIXP_BTN_GT3, RIXP_BTN_GT4,
            RIXP_BTN_GT7, RIXP_BTN_GT9 };
        for (int i = 0; i < 10; ++i) {
            HWND hm = GetDlgItem(g_hPanel, kModeIds[i]);
            if (hm) InvalidateRect(hm, NULL, FALSE);
        }
    }
}

// --- S97 (fase 8): PANEL v2 - nav rail + pages + owner-draw flat theme ------
//
// The v1 panel was one 352x796 column of 70+ controls ("simplona"). v2 is a
// real menu: a painted header band, a LEFT NAV RAIL with 5 sections, a
// content area with per-page groups, a sticky Jugador/Texto bar (the fields
// every template needs, visible on all pages) and a live status band at the
// bottom. Every button is BS_OWNERDRAW: flat rounded rect, category colors
// (normal/primary/danger/toggle-state/nav), pressed state, focus dots, and
// the LIVE mode buttons (Sala/Juego) highlight the current value.
//
// Layout constants (client area 660 x 600):
//   header  y 0..56   | rail x 0..132, y 56..510 | content x 140..652
//   status  y 510..600 (4 live lines)
// Pages: 1 Comandos, 2 Criaturas, 3 Sala, 4 Parches, 5 Chat y avisos.
// Page 0 = always visible (sticky bar + status band).
struct RixpCtrl
{
    const char* cls;      // "STATIC" | "EDIT" | "BUTTON"
    const char* text;
    DWORD ex;             // CreateWindowEx style
    DWORD style;          // class style (WS_CHILD|WS_VISIBLE added in code)
    int   x, y, w, h;
    int   id;
    char  page;           // 0 = sticky/status (always), 1..5 = nav pages
    char  kind;           // buttons 0 normal 1 primary 2 danger 3 toggle 4 nav
                          // statics 5 section 6 label 7 note; edit 0
};

#define kRixpW      660     // client width
#define kRixpH      600     // client height
#define kRixpHdrH   56      // header band height
#define kRixpRailW  132     // nav rail width
#define kRixpStatY  510     // status band top

static const RixpCtrl kPanelCtrls[] = {
    // ---- sticky bar (page 0): the two fields every template uses --------
    { "STATIC", "JUGADOR  ·  objetivo de moderacion (asiento 0-15 o nombre)",
      0, 0, 152, 64, 248, 14, 3020, 0, 6 },
    { "EDIT",   "", 0, ES_AUTOHSCROLL, 152, 80, 248, 24, RIXP_ID_TARGET, 0, 0 },
    { "STATIC", "TEXTO  ·  avisos, anuncios y plantillas %s",
      0, 0, 420, 64, 224, 14, 3021, 0, 6 },
    { "EDIT",   "", 0, ES_AUTOHSCROLL, 420, 80, 224, 24, RIXP_ID_TEXT, 0, 0 },
    // ---- status band (page 0): the 4 live lines ------------------------
    { "STATIC", "listo",                       0, 0, 148, 516, 496, 18, RIXP_ID_STATUS,     0, 7 },
    { "STATIC", "Contexto de envio: -",        0, 0, 148, 538, 496, 18, RIXP_ID_CTX,        0, 7 },
    { "STATIC", "sala: -",                     0, 0, 148, 560, 496, 18, RIXP_ID_ROOMSTATE,  0, 7 },
    { "STATIC", "sala-opts: -",                0, 0, 148, 582, 496, 18, RIXP_ID_ROOMOPTS,   0, 7 },
    // ---- nav rail (page 0, owner-draw) ----------------------------------
    { "BUTTON", "COMANDOS",   0, BS_OWNERDRAW,   6,  72, 120, 46, RIXP_BTN_NAV + 0, 0, 4 },
    { "BUTTON", "CRIATURAS",  0, BS_OWNERDRAW,   6, 126, 120, 46, RIXP_BTN_NAV + 1, 0, 4 },
    { "BUTTON", "SALA",       0, BS_OWNERDRAW,   6, 180, 120, 46, RIXP_BTN_NAV + 2, 0, 4 },
    { "BUTTON", "PARCHES",    0, BS_OWNERDRAW,   6, 234, 120, 46, RIXP_BTN_NAV + 3, 0, 4 },
    { "BUTTON", "CHAT",       0, BS_OWNERDRAW,   6, 288, 120, 46, RIXP_BTN_NAV + 4, 0, 4 },
    // ---- PAGE 1: COMANDOS ------------------------------------------------
    { "STATIC", "COMANDOS GM v925", 0, 0, 152, 124, 300, 16, 3004, 1, 5 },
    { "BUTTON", "Observador",       0, BS_OWNERDRAW, 152, 146, 116, 32, RIXP_BTN_OBSERVER, 1, 0 },
    { "BUTTON", "Clase+ (avanzar)", 0, BS_OWNERDRAW, 272, 146, 116, 32, RIXP_BTN_ADVANCE,  1, 0 },
    { "BUTTON", "AddBot",           0, BS_OWNERDRAW, 392, 146, 116, 32, RIXP_BTN_ADDBOT,   1, 0 },
    { "BUTTON", "Info sala",        0, BS_OWNERDRAW, 512, 146, 116, 32, RIXP_BTN_ROOMINFO, 1, 0 },
    { "STATIC", "MODERACION", 0, 0, 152, 194, 300, 16, 3005, 1, 5 },
    { "BUTTON", "Kick",      0, BS_OWNERDRAW, 152, 216, 116, 32, RIXP_BTN_KICK,      1, 2 },
    { "BUTTON", "Ban",       0, BS_OWNERDRAW, 272, 216, 116, 32, RIXP_BTN_BAN,       1, 2 },
    { "BUTTON", "Silenciar", 0, BS_OWNERDRAW, 392, 216, 116, 32, RIXP_BTN_MUTE,      1, 2 },
    { "BUTTON", "Sin criaturas",      0, BS_OWNERDRAW, 152, 256, 236, 32, RIXP_BTN_NOCELL,     1, 0 },
    { "BUTTON", "Permitir criaturas", 0, BS_OWNERDRAW, 396, 256, 232, 32, RIXP_BTN_ALLOWCELL,  1, 0 },
    { "STATIC", "COMANDO LIBRE  ·  se envia tal cual al server",
      0, 0, 152, 304, 440, 16, 3007, 1, 5 },
    { "EDIT",   "", 0, ES_AUTOHSCROLL, 152, 326, 352, 24, RIXP_ID_CUSTOM, 1, 0 },
    { "BUTTON", "Enviar", 0, BS_OWNERDRAW, 516, 322, 112, 32, RIXP_BTN_CUSTOM, 1, 1 },
    { "STATIC", "MANTENIMIENTO", 0, 0, 152, 372, 300, 16, 3015, 1, 5 },
    { "BUTTON", "Recargar ini", 0, BS_OWNERDRAW, 152, 394, 116, 32, RIXP_BTN_RELOAD, 1, 0 },
    { "BUTTON", "Prueba popup", 0, BS_OWNERDRAW, 272, 394, 116, 32, RIXP_BTN_TEST,   1, 0 },
    { "BUTTON", "Ocultar",     0, BS_OWNERDRAW, 392, 394, 116, 32, RIXP_BTN_HIDE,    1, 0 },
    // ---- PAGE 2: CRIATURAS ----------------------------------------------
    { "STATIC", "INVOCAR CRIATURA  ·  en partida (tecla F10)",
      0, 0, 152, 124, 440, 16, 3008, 2, 5 },
    { "STATIC", "SLOT / ID  ·  DataSetup\\creaturelist.txt",
      0, 0, 152, 150, 220, 14, 3009, 2, 6 },
    { "EDIT",   "156", 0, ES_AUTOHSCROLL, 152, 166, 120, 24, RIXP_ID_CREATURE, 2, 0 },
    { "BUTTON", "Invocar",    0, BS_OWNERDRAW, 296, 162, 160, 36, RIXP_BTN_SPAWN,  2, 1 },
    { "BUTTON", "Invocar x3", 0, BS_OWNERDRAW, 472, 162, 156, 36, RIXP_BTN_SPAWN3, 2, 1 },
    // S99 (fase 9): the team selector - "aliado / salvaje (crias de stage) /
    // enemigas". The active mode paints with the gold ring (see WM_DRAWITEM).
    { "STATIC", "EQUIPO  ·  se aplica a las NUEVAS invocaciones",
      0, 0, 152, 208, 440, 16, 3027, 2, 5 },
    { "BUTTON", "Salvaje (stage)", 0, BS_OWNERDRAW, 152, 230, 152, 34, RIXP_BTN_TEAM + 0, 2, 0 },
    { "BUTTON", "Aliado (mi eq.)", 0, BS_OWNERDRAW, 312, 230, 152, 34, RIXP_BTN_TEAM + 1, 2, 0 },
    { "BUTTON", "Enemigo",        0, BS_OWNERDRAW, 472, 230, 156, 34, RIXP_BTN_TEAM + 2, 2, 0 },
    { "STATIC", "ACCESOS RAPIDOS  ·  un clic = invoca", 0, 0, 152, 278, 440, 16, 3016, 2, 5 },
    { "BUTTON", "Alistar",   0, BS_OWNERDRAW, 152, 300, 116, 36, RIXP_BTN_FAV + 0, 2, 0 },
    { "BUTTON", "Blackstar", 0, BS_OWNERDRAW, 272, 300, 116, 36, RIXP_BTN_FAV + 1, 2, 0 },
    { "BUTTON", "Taurus",    0, BS_OWNERDRAW, 392, 300, 116, 36, RIXP_BTN_FAV + 2, 2, 0 },
    { "BUTTON", "Golem",     0, BS_OWNERDRAW, 512, 300, 116, 36, RIXP_BTN_FAV + 3, 2, 0 },
    { "STATIC", "AYUDA", 0, 0, 152, 348, 300, 16, 3017, 2, 5 },
    { "STATIC",
      "Ids en DataSetup\\creaturelist.txt: 0=Nak 1=Panzer 4=Golem 7=Taurus\n"
      "10=MasterGolem 11=GoldGolem ... 142=Alistar 143=Blackstar.\n"
      "DOS formatos: slot 4 = item 8004 (base 8000). El campo, F10 y\n"
      "/rix spawn aceptan AMBOS. Invocar x3 = tope [creatures] max.",
      0, 0, 152, 366, 476, 56, 3018, 2, 7 },
    { "STATIC", "default=156 · cuenta=1 · tope=3 · vida perpetua=1 ([creatures])",
      0, 0, 152, 426, 476, 16, 3019, 2, 7 },
    { "STATIC",
      "EQUIPO: salvaje = cria de stage (gris, ataca a todos);\n"
      "aliado = pelea de tu lado (tu equipo NO puede golpearla);\n"
      "enemigo = asiento espejo del otro equipo (viaja en el 0x309).\n"
      "Alistar/Blackstar: FixBulls (PARCHES) o entitiesmp-v51 en todos.",
      0, 0, 152, 446, 476, 64, 3025, 2, 7 },
    // ---- PAGE 3: SALA -----------------------------------------------------
    { "STATIC", "MODO DE SALA", 0, 0, 152, 124, 300, 16, 3011, 3, 5 },
    { "BUTTON", "Normal",  0, BS_OWNERDRAW, 152, 146, 116, 32, RIXP_BTN_KIND0, 3, 0 },
    { "BUTTON", "Basico",  0, BS_OWNERDRAW, 272, 146, 116, 32, RIXP_BTN_KIND1, 3, 0 },
    { "BUTTON", "SUPER",   0, BS_OWNERDRAW, 392, 146, 116, 32, RIXP_BTN_KIND2, 3, 0 },
    { "BUTTON", "Amistad", 0, BS_OWNERDRAW, 512, 146, 116, 32, RIXP_BTN_KIND3, 3, 0 },
    { "STATIC", "MODO DE JUEGO", 0, 0, 152, 194, 300, 16, 3012, 3, 5 },
    { "BUTTON", "Golem", 0, BS_OWNERDRAW, 152, 216, 74, 32, RIXP_BTN_GT1, 3, 0 },
    { "BUTTON", "DM",    0, BS_OWNERDRAW, 230, 216, 74, 32, RIXP_BTN_GT2, 3, 0 },
    { "BUTTON", "x2",    0, BS_OWNERDRAW, 308, 216, 74, 32, RIXP_BTN_GT3, 3, 0 },
    { "BUTTON", "Boss",  0, BS_OWNERDRAW, 386, 216, 74, 32, RIXP_BTN_GT4, 3, 0 },
    { "BUTTON", "Stage", 0, BS_OWNERDRAW, 464, 216, 84, 32, RIXP_BTN_GT7, 3, 0 },
    { "BUTTON", "Zombie",0, BS_OWNERDRAW, 552, 216, 76, 32, RIXP_BTN_GT9, 3, 0 },
    { "STATIC", "OPCIONES DE SALA  ·  records del dialogo (visual-local)",
      0, 0, 152, 264, 460, 16, 3013, 3, 5 },
    { "BUTTON", "Limite: ?",    0, BS_OWNERDRAW, 152, 286, 116, 32, RIXP_BTN_ROLIMIT,  3, 3 },
    { "BUTTON", "NoSummon: ?",  0, BS_OWNERDRAW, 272, 286, 116, 32, RIXP_BTN_ROSUMMON, 3, 3 },
    { "BUTTON", "NoPotion: ?",  0, BS_OWNERDRAW, 392, 286, 116, 32, RIXP_BTN_ROPOTION, 3, 3 },
    { "BUTTON", "NoAdvWeap: ?", 0, BS_OWNERDRAW, 512, 286, 116, 32, RIXP_BTN_ROADVW,   3, 3 },
    { "BUTTON", "NoRandom: ?",  0, BS_OWNERDRAW, 152, 326, 116, 32, RIXP_BTN_RORANDOM, 3, 3 },
    { "BUTTON", "Forzar limite 3", 0, BS_OWNERDRAW, 272, 326, 236, 32, RIXP_BTN_FORCEL3, 3, 1 },
    { "BUTTON", "Sala libre", 0, BS_OWNERDRAW, 512, 326, 116, 32, RIXP_BTN_FREEROOM, 3, 1 },
    { "STATIC", "LIMITE DE NIVEL  ·  presets del record",
      0, 0, 152, 374, 460, 16, 3014, 3, 5 },
    { "BUTTON", "1-50 Beginner", 0, BS_OWNERDRAW, 152, 396, 116, 32, RIXP_BTN_LVL150,  3, 0 },
    { "BUTTON", "1-99 Free War", 0, BS_OWNERDRAW, 272, 396, 116, 32, RIXP_BTN_LVL199,  3, 0 },
    { "BUTTON", "51-99 Advance", 0, BS_OWNERDRAW, 392, 396, 116, 32, RIXP_BTN_LVL5199, 3, 0 },
    { "BUTTON", "99-99 Solo GM", 0, BS_OWNERDRAW, 512, 396, 116, 32, RIXP_BTN_LVL9999, 3, 0 },
    { "STATIC", "STAGES  ·  obligacion de jugadores",
      0, 0, 152, 440, 460, 16, 3035, 3, 5 },
    { "BUTTON", "Iniciar stage solo: ?", 0, BS_OWNERDRAW, 152, 462, 236, 32,
      RIXP_BTN_STAGESOLO, 3, 3 },
    { "STATIC",
      "Arranca el stage aunque pida 2/3/4 jugadores (sin el popup "
      "\"faltan jugadores\"). Solo tu cliente: los stages que exijan mas "
      "de 1 jugador se abren igual para la sala.",
      0, 0, 396, 462, 232, 40, 3036, 3, 7 },
    { "STATIC",
      "Presets = record Min/MaxLevel (crea la sala DESPUES). \"Entrar sin limite\" y \"Stage\" en PARCHES.",
      0, 0, 152, 496, 476, 20, 3026, 3, 7 },
    // ---- PAGE 4: PARCHES --------------------------------------------------
    { "STATIC", "PARCHES EN MEMORIA  ·  GM-ONLY (solo tu cliente)",
      0, 0, 152, 124, 460, 16, 3010, 4, 5 },
    { "BUTTON", "Salas: ?",   0, BS_OWNERDRAW, 152, 146, 150, 32, RIXP_BTN_RTGATE,  4, 3 },
    { "STATIC",   "Invocar con 1/2/3 en salas sin criaturas (Zombie Hunt).",
      0, 0, 318, 150, 310, 26, 3030, 4, 7 },
    { "BUTTON", "Efectos: ?", 0, BS_OWNERDRAW, 152, 186, 150, 32, RIXP_BTN_RTCLEAR, 4, 3 },
    { "STATIC",   "Los stages ya no borran tus criaturas (chaosdungeon, eventstage...).",
      0, 0, 318, 190, 310, 26, 3031, 4, 7 },
    { "BUTTON", "Limite3: ?", 0, BS_OWNERDRAW, 152, 226, 150, 32, RIXP_BTN_RTLIMIT, 4, 3 },
    { "STATIC",   "El dialogo de crear sala abre con limite 3 por defecto.",
      0, 0, 318, 230, 310, 26, 3032, 4, 7 },
    { "BUTTON", "FixBulls: ?", 0, BS_OWNERDRAW, 152, 266, 150, 32, RIXP_BTN_BULLS, 4, 3 },
    { "STATIC",   "Cura el crash Alistar/Blackstar/Bull (clase rota de fabrica).",
      0, 0, 318, 270, 310, 26, 3033, 4, 7 },
    { "BUTTON", "Entrar: ?", 0, BS_OWNERDRAW, 152, 306, 150, 32, RIXP_BTN_JOIN, 4, 3 },
    { "STATIC",   "Entrar a salas fuera de tu nivel (join_gate + avanzado).",
      0, 0, 318, 310, 310, 26, 3034, 4, 7 },
    { "BUTTON", "Stage: ?", 0, BS_OWNERDRAW, 152, 346, 150, 32, RIXP_BTN_RTSTAGE, 4, 3 },
    { "STATIC",   "Iniciar stages aunque exijan 2/3/4 jugadores (S98).",
      0, 0, 318, 350, 310, 26, 3037, 4, 7 },
    { "STATIC",
      "Cada parche vive SOLO en tu cliente: los demas jugadores siguen\n"
      "stock (RiXGM = hack solo-GM). Excepcion: FixBulls existe como parche\n"
      "de ARCHIVO (entitiesmp-v51-BULLFIX.dll) recomendado para TODOS los\n"
      "clientes: cura el crash de Alistar/Blackstar/Bull tambien en stages\n"
      "y en las maquinas de los demas. Los toggles se aplican en el hilo\n"
      "del juego (1 frame despues, sin carreras).",
      0, 0, 152, 388, 476, 100, 3029, 4, 7 },
    // ---- PAGE 5: CHAT -----------------------------------------------------
    { "STATIC", "AVISOS  ·  usan el campo TEXTO (arriba)", 0, 0, 152, 124, 440, 16, 3006, 5, 5 },
    { "BUTTON", "Aviso (canal)", 0, BS_OWNERDRAW, 152, 146, 236, 36, RIXP_BTN_AVISO,    5, 1 },
    { "BUTTON", "Aviso server",  0, BS_OWNERDRAW, 398, 146, 230, 36, RIXP_BTN_SRVAVISO, 5, 1 },
    { "STATIC", "ANUNCIO + MACROS", 0, 0, 152, 200, 300, 16, 3022, 5, 5 },
    { "BUTTON", "Anuncio (texto)", 0, BS_OWNERDRAW, 152, 222, 476, 36, RIXP_BTN_ANNOUNCE, 5, 1 },
    { "BUTTON", "m1", 0, BS_OWNERDRAW, 152, 270, 88, 34, RIXP_BTN_MBASE + 0, 5, 0 },
    { "BUTTON", "m2", 0, BS_OWNERDRAW, 252, 270, 88, 34, RIXP_BTN_MBASE + 1, 5, 0 },
    { "BUTTON", "m3", 0, BS_OWNERDRAW, 352, 270, 88, 34, RIXP_BTN_MBASE + 2, 5, 0 },
    { "BUTTON", "m4", 0, BS_OWNERDRAW, 452, 270, 88, 34, RIXP_BTN_MBASE + 3, 5, 0 },
    { "BUTTON", "m5", 0, BS_OWNERDRAW, 552, 270, 88, 34, RIXP_BTN_MBASE + 4, 5, 0 },
    { "STATIC", "PLANTILLAS  ·  [panel] en RiXGM.ini", 0, 0, 152, 320, 300, 16, 3023, 5, 5 },
    { "STATIC",
      "Aviso/Aviso server/Anuncio usan el campo TEXTO y sus plantillas\n"
      "([panel] aviso=/aviso %s ...). Kick/Ban/Silenciar usan el campo\n"
      "JUGADOR. m1..m5 = [macros]. Recargar ini: COMANDOS > Mantenimiento.",
      0, 0, 152, 342, 476, 52, 3024, 5, 7 },
};

static const char* const kPanelPageNames[5] = {
    "Comandos", "Criaturas", "Sala", "Parches", "Chat y avisos"
};
static int g_iPanelPage = 0;    // nav index 0..4 (active page)
// (g_iLiveGt / g_iLiveKind live with the panel globals ABOVE - the refresh
//  writes them before this table is ever reached)

static const RixpCtrl* RixpFindCtrl(int id)
{
    const int n = (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]));
    for (int i = 0; i < n; ++i)
        if (kPanelCtrls[i].id == id) return &kPanelCtrls[i];
    return NULL;
}

// Switch the nav page: hide every other page's controls, repaint the rail
// (the active item paints differently) and the edit frames. GUI thread.
static void RixpSetPage(int p)
{
    if (p < 0 || p >= 5 || !g_hPanel) return;
    g_iPanelPage = p;
    const int n = (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]));
    for (int i = 0; i < n; ++i) {
        if (kPanelCtrls[i].page <= 0) continue;      // sticky stays visible
        HWND hc = GetDlgItem(g_hPanel, kPanelCtrls[i].id);
        if (!hc) continue;
        ShowWindow(hc, (kPanelCtrls[i].page == p + 1) ? SW_SHOWNA : SW_HIDE);
    }
    InvalidateRect(g_hPanel, NULL, FALSE);
}

// Darken a color for the pressed state.
static COLORREF RixDarken(COLORREF c, int amt)
{
    int r = (int)(c & 0xFF) - amt;
    int g = (int)((c >> 8) & 0xFF) - amt;
    int b = (int)((c >> 16) & 0xFF) - amt;
    if (r < 0) r = 0; if (g < 0) g = 0; if (b < 0) b = 0;
    return RGB((BYTE)r, (BYTE)g, (BYTE)b);
}

// Toggle-caption state: "...: ON"/": OK" -> 1, "...: ERR" -> -1, else 0
// (OFF/off/digits/"?" = neutral). Used by the owner-draw fill color.
static int RixCaptionState(HWND h)
{
    char c[48];
    if (!h || !GetWindowTextA(h, c, sizeof(c))) return 0;
    const char* p = strrchr(c, ':');
    p = p ? p + 1 : c;
    while (*p == ' ') ++p;
    if (strncmp(p, "ON", 2) == 0 || strncmp(p, "OK", 2) == 0) return 1;
    if (strncmp(p, "ERR", 3) == 0) return -1;
    return 0;
}

// The spawn executor shared by Invocar / Invocar x3 / the quick favorites
// (extracted from the old SPAWN case in S97 - same checks, same wording).
static void RixpDoSpawn(int cid, int cnt)
{
    if (!cfg_creaturesOn) {
        RixpStatus("criaturas desactivadas ([creatures] enabled=0)");
        return;
    }
    if (!RixRefreshCreatureApi(true)) {          // S92: live re-check
        RixpStatus("api incompleta: falta %s", RixCreatureApiMissing());
        return;
    }
    if (cid < 0) { RixpStatus("id invalido"); return; }
    if (RixQueueSpawn(RixCreatureSlotFromId(cid), cnt))
        RixpStatus("invocacion en cola: slot %d x%d (se ejecuta en el "
                   "hilo del juego, 1 frame)",
                   RixCreatureSlotFromId(cid), cnt);
    else
        RixpStatus("ya hay una invocacion pendiente (espera 1 frame)");
}

// --- button dispatch ---------------------------------------------------------

static void RixpOnButton(int id)
{
    char val[128];
    switch (id) {
    // -- the six commands the v925 server really has (decomp-checked) --
    case RIXP_BTN_OBSERVER: RixpSendTemplate(cfg_pCmdObserver, NULL, "observer"); break;
    case RIXP_BTN_ADVANCE:  RixpSendTemplate(cfg_pCmdAvanzar,  NULL, "avanzar");  break;
    case RIXP_BTN_ADDBOT:   RixpSendTemplate(cfg_pCmdAddBot,   NULL, "addbot");   break;
    case RIXP_BTN_ROOMINFO: RixpSendTemplate(cfg_pCmdRoomInfo, NULL, "roominfo"); break;
    case RIXP_BTN_AVISO:
        RixpGetEdit(RIXP_ID_TEXT, val, sizeof(val));
        RixpSendTemplate(cfg_pCmdAviso, val, "aviso");
        break;
    case RIXP_BTN_SRVAVISO:
        RixpGetEdit(RIXP_ID_TEXT, val, sizeof(val));
        RixpSendTemplate(cfg_pCmdSrvAviso, val, "aviso-server");
        break;
    // -- moderation: user templates (%s = the target name field) --
    case RIXP_BTN_KICK: {
        RixpGetEdit(RIXP_ID_TARGET, val, sizeof(val));
        // S92: KICK IS REAL NOW. A seat NUMBER (0..15) in "Jugador" goes
        // through the client's own op-64 sender - the exact wire the
        // vanilla master-kick button walks (server: TryKickFieldMember,
        // master-only, in room). Anything else (a name) keeps the old
        // template path for the day the server grows a /kick command.
        bool bNum = val[0] != 0;
        for (const char* q = val; *q; ++q)
            if (*q < '0' || *q > '9') { bNum = false; break; }
        if (bNum) {
            int seat = atoi(val);
            if (seat > 15) {
                RixpStatus("kick: asiento %d fuera de rango (0..15)", seat);
                break;
            }
            if (!g_bKickFnVerified) {
                RixpStatus("kick op64: firma no verificada (mira RiXGM.log)");
                break;
            }
            if (RixSendRoomKick(seat))
                RixpStatus("TX kick op64: asiento %d (solo MASTER, en SALA)",
                           seat);
            else
                RixpStatus("kick op64 NO enviado (socket/sig - mira log)");
            break;
        }
        if (!cfg_pTmplKick[0]) {
            RixpStatus("kick: pon el NUMERO de asiento (0..15) en Jugador = "
                       "kick real op64; o define la plantilla [panel] kick");
            break;
        }
        RixpSendTemplate(cfg_pTmplKick, val, "kick");
        break;
    }
    case RIXP_BTN_BAN:
        RixpGetEdit(RIXP_ID_TARGET, val, sizeof(val));
        RixpSendTemplate(cfg_pTmplBan, val, "ban");
        break;
    case RIXP_BTN_MUTE:
        RixpGetEdit(RIXP_ID_TARGET, val, sizeof(val));
        RixpSendTemplate(cfg_pTmplMute, val, "silenciar");
        break;
    case RIXP_BTN_NOCELL:
        RixpGetEdit(RIXP_ID_TARGET, val, sizeof(val));
        RixpSendTemplate(cfg_pTmplNoCell, val, "sin-criaturas");
        break;
    case RIXP_BTN_ALLOWCELL:
        RixpGetEdit(RIXP_ID_TARGET, val, sizeof(val));
        RixpSendTemplate(cfg_pTmplAllowCell, val, "permitir-criaturas");
        break;
    // -- chat --
    // S91: "Anuncio" is now a REAL announcement by default
    // ([panel] anuncio=/aviso %s -> the [GM] notice everyone sees). Set
    // anuncio=%s in the ini for a plain chat broadcast instead.
    case RIXP_BTN_ANNOUNCE:
        RixpGetEdit(RIXP_ID_TEXT, val, sizeof(val));
        RixpSendTemplate(cfg_pCmdAnuncio, val, "anuncio");
        break;
    case RIXP_BTN_MBASE + 0:
    case RIXP_BTN_MBASE + 1:
    case RIXP_BTN_MBASE + 2:
    case RIXP_BTN_MBASE + 3:
    case RIXP_BTN_MBASE + 4: {
        int i = id - RIXP_BTN_MBASE;
        if (i >= 0 && i < kMaxMacros && g_macros[i][0]) {
            RixSendTextWhere(g_macros[i], "auto");
            LogLine("panel-send m%d: \"%s\"", i + 1, g_macros[i]);
            RixpStatus("TX m%d: %.60s", i + 1, g_macros[i]);
            RixpNotePlain(g_macros[i]);   // S91: "[GM]" echo + repeat warn
        } else {
            RixpStatus("m%d no definido (RiXGM.ini [macros])", i + 1);
        }
        break;
    }
    // -- FASE 5 (S91): creatures (S97: executor extracted to RixpDoSpawn,
    //    shared with the quick favorites - same checks, same wording) --
    case RIXP_BTN_SPAWN:
    case RIXP_BTN_SPAWN3: {
        char cbuf[64];
        RixpGetEdit(RIXP_ID_CREATURE, cbuf, sizeof(cbuf));
        int cid = cbuf[0] ? atoi(cbuf) : cfg_creatureSlot;
        RixpDoSpawn(cid, (id == RIXP_BTN_SPAWN3) ? cfg_creatureMax
                                                 : cfg_creatureCount);
        break;
    }
    // -- S97 (fase 8): the nav rail + creature quick favorites --
    case RIXP_BTN_NAV + 0:
    case RIXP_BTN_NAV + 1:
    case RIXP_BTN_NAV + 2:
    case RIXP_BTN_NAV + 3:
    case RIXP_BTN_NAV + 4:
        RixpSetPage(id - RIXP_BTN_NAV);
        RixpStatus("menu: %s", kPanelPageNames[id - RIXP_BTN_NAV]);
        break;
    case RIXP_BTN_FAV + 0:
    case RIXP_BTN_FAV + 1:
    case RIXP_BTN_FAV + 2:
    case RIXP_BTN_FAV + 3: {
        int fi = id - RIXP_BTN_FAV;
        if (fi < 0 || fi > 3) break;
        char fb[16];
        snprintf(fb, sizeof(fb), "%d", cfg_favId[fi]);
        fb[sizeof(fb) - 1] = 0;
        SetDlgItemTextA(g_hPanel, RIXP_ID_CREATURE, fb);
        RixpDoSpawn(cfg_favId[fi], cfg_creatureCount);
        break;
    }
    // -- S99 (fase 9): the team selector (page CRIATURAS). Pure GUI-thread
    //    state: the spawn executor reads cfg_creatureTeam on the game thread
    //    at spawn time, so the change applies to the NEXT summon. --
    case RIXP_BTN_TEAM + 0:
    case RIXP_BTN_TEAM + 1:
    case RIXP_BTN_TEAM + 2: {
        int tm = id - RIXP_BTN_TEAM;
        if (tm < 0 || tm > 2) break;
        cfg_creatureTeam = tm;
        InvalidateRect(g_hPanel, NULL, FALSE);   // repaint the 3 buttons
        RixpStatus("equipo de invocacion: %s (aplica a las NUEVAS "
                   "criaturas; /rix equipo)", RixTeamName(tm));
        break;
    }
    case RIXP_BTN_FREEROOM:
        if (RixQueueRtOp(RTOP_FREEROOM))
            RixpStatus("sala libre: limite 3 + sin restricciones + nivel "
                       "1-99, en cola (1 frame, hilo del juego)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_LVL9999:
        if (RixQueueRtOp(RTOP_LEVELLIMIT | (99 << 8) | (99 << 16)))
            RixpStatus("nivel sala -> 99-99 (solo GM) en cola (records "
                       "[258]/[259] + FI)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    // -- S95 (fase 7a): live GM options. GUI thread -> the op queue -> the
    //    pump (game thread) applies/reverts/patches 1 frame later. --
    case RIXP_BTN_RTGATE:
        if (RixQueueRtOp(RTOP_TOGGLE_GATE))
            RixpStatus("salas: cambio en cola (1 frame, hilo del juego)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_RTCLEAR:
        if (RixQueueRtOp(RTOP_TOGGLE_CLEAR))
            RixpStatus("efectos: cambio en cola (1 frame, hilo del juego)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_RTLIMIT:
        if (RixQueueRtOp(RTOP_TOGGLE_LIMIT))
            RixpStatus("limite3: cambio en cola (1 frame, hilo del juego)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_FORCEL3:
        if (RixQueueRtOp(RTOP_FORCEL3))
            RixpStatus("forzar limite 3: en cola (room-UI 0x45A9=3; tus 3 "
                       "criaturas ya estan garantizadas por salas+efectos)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_KIND0:
    case RIXP_BTN_KIND1:
    case RIXP_BTN_KIND2:
    case RIXP_BTN_KIND3: {
        int kind = id - RIXP_BTN_KIND0;
        if (RixQueueRtOp(RTOP_KIND | (kind << 8)))
            RixpStatus("modo sala -> %s (%d): en cola (FI+0x139, solo este "
                       "cliente)", RixKindName(kind), kind);
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    }
    case RIXP_BTN_GT1:
    case RIXP_BTN_GT2:
    case RIXP_BTN_GT3:
    case RIXP_BTN_GT4:
    case RIXP_BTN_GT7:
    case RIXP_BTN_GT9: {
        int gt = (id == RIXP_BTN_GT1) ? 1 : (id == RIXP_BTN_GT2) ? 2 :
                 (id == RIXP_BTN_GT3) ? 3 : (id == RIXP_BTN_GT4) ? 4 :
                 (id == RIXP_BTN_GT7) ? 7 : 9;
        if (RixQueueRtOp(RTOP_GAMETYPE | (gt << 8)))
            RixpStatus("modo juego -> %s (%d): en cola (FI+0x131, solo este "
                       "cliente)", RixGameTypeName(gt), gt);
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    }
    // -- S96 (fase 7b): the room-option switches. Each one is queued as a
    //    RTOP_ROOMBYTE op; the actual byte write runs on the game thread
    //    (the pump drain). The buttons TOGGLE: the new value is computed
    //    from the live record so the panel state always mirrors reality --
    case RIXP_BTN_ROLIMIT:
    case RIXP_BTN_ROSUMMON:
    case RIXP_BTN_ROPOTION:
    case RIXP_BTN_ROADVW:
    case RIXP_BTN_RORANDOM: {
        int which = (id == RIXP_BTN_ROLIMIT)  ? 0 :
                    (id == RIXP_BTN_ROSUMMON) ? 1 :
                    (id == RIXP_BTN_ROPOTION) ? 2 :
                    (id == RIXP_BTN_ROADVW)   ? 3 : 4;
        // read the LIVE record byte (host-gated, SEH) to compute the toggle
        int cur = 0;
        __try {
            HMODULE hHost = GetModuleHandle(NULL);
            if ((DWORD)hHost == kRixImageBase) {
                void* ui = *(void**)kRixGlobal_RoomUi;
                if (ui) {
                    static const DWORD kRecOff[5] = {
                        kRoomUiOff_Limit, kRoomRec_NoSummon, kRoomRec_NoPotion,
                        kRoomRec_NoAdvW,  kRoomRec_NoRandom };
                    cur = ((unsigned char*)ui + kRoomUiOff_Record)[kRecOff[which]];
                }
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) { cur = 0; }
        int newVal = (which == 0)
                   ? (cur >= 3 ? 0 : 3)      // the limit toggles 3 <-> 0
                   : (cur ? 0 : 1);          // the checkboxes toggle 0 <-> 1
        if (RixQueueRtOp(RTOP_ROOMBYTE | (which << 8) | (newVal << 16)))
            RixpStatus("sala %s: %d -> %d en cola (record + espejo FI; "
                       "visual en tu sala - el server no guarda este campo)",
                       RixRoomByteName(which), cur, newVal);
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    }
    case RIXP_BTN_LVL150:
    case RIXP_BTN_LVL199:
    case RIXP_BTN_LVL5199: {
        int minL = (id == RIXP_BTN_LVL150) ? 1 :
                   (id == RIXP_BTN_LVL199) ? 1 : 51;
        int maxL = (id == RIXP_BTN_LVL150) ? 50 : 99;
        if (RixQueueRtOp(RTOP_LEVELLIMIT | (minL << 8) | (maxL << 16)))
            RixpStatus("nivel sala -> %d-%d en cola (records [258]/[259] "
                       "+ FI; si creas la sala despues, la lista lo muestra)",
                       minL, maxL);
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    }
    case RIXP_BTN_JOIN:
        if (RixQueueRtOp(RTOP_TOGGLE_JOIN))
            RixpStatus("entrar sin limite: cambio en cola (join_gate + "
                       "join_gate_adv; solo tu cliente)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    case RIXP_BTN_BULLS:
        if (RixQueueRtOp(RTOP_TOGGLE_BULL))
            RixpStatus("FixBulls: cambio en cola (el fix del crash "
                       "Alistar/Blackstar/Bull)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    // S98: the stage min-player bypass (both pages' buttons)
    case RIXP_BTN_STAGESOLO:
    case RIXP_BTN_RTSTAGE:
        if (RixQueueRtOp(RTOP_TOGGLE_STAGE))
            RixpStatus("stage solo: cambio en cola (iniciar stages de 2/3/4 "
                       "jugadores; solo tu cliente)");
        else RixpStatus("espera: hay una operacion pendiente");
        break;
    // -- free command line: goes to the WIRE (the /rix console is chat-only:
    //    its replies paint game UI, which this thread must never touch) --
    case RIXP_BTN_CUSTOM:
        RixpGetEdit(RIXP_ID_CUSTOM, val, sizeof(val));
        if (!val[0]) { RixpStatus("comando: el campo esta vacio"); break; }
        if (cfg_prefix[0] && strncmp(val, cfg_prefix, strlen(cfg_prefix)) == 0) {
            RixpStatus("'%s...' es local: escribelo en el chat del juego "
                       "(aqui solo se envian comandos al server)", cfg_prefix);
            break;
        }
        if (strlen(val) > 120) { RixpStatus("comando: %d bytes > 120", (int)strlen(val)); break; }
        RixSendTextWhere(val, "auto");
        LogLine("panel-send libre: \"%s\"", val);
        RixpStatus("TX comando: %s", val);
        RixpNotePlain(val);              // S91: echo when it is plain text
        break;
    case RIXP_BTN_RELOAD:
        if (g_szIniDir[0]) LoadConfig(g_szIniDir);
        RixpStatus("RiXGM.ini recargado (plantillas/macros al toque; "
                   "enabled=0 aplica al reiniciar)");
        break;
    case RIXP_BTN_TEST:
        // pure Win32 popup on purpose: MessageBoxA is safe from ANY thread,
        // so this button proves the GUI wiring without touching the engine
        // at all (the engine's own InfoMessage popup stays in /rix test T2,
        // which runs on the game thread where it belongs).
        MessageBoxA(NULL,
            "RiXGM Panel GM: boton de prueba OK.\n\n"
            "Si lees este cuadro, el panel esta vivo.\n"
            "Los botones envian por: PARTIDA->campo, SALA->op71, CANAL->op34.",
            "RiXGM", MB_OK | MB_ICONINFORMATION);
        RixpStatus("prueba: popup enviado");
        break;
    case RIXP_BTN_HIDE:
        SendMessageA(g_hPanel, RIXP_WM_TOGGLE, 0, 0);
        break;
    }
}

// --- window procedure (S97 v2: painted zones + owner-draw buttons) --------

static LRESULT CALLBACK RixpPanelProc(HWND h, UINT msg, WPARAM wp, LPARAM lp)
{
    switch (msg) {
    case RIXP_WM_TOGGLE:                    // wp: 0 hide, 1 show, 2 toggle
        if (wp == 2) wp = IsWindowVisible(h) ? 0 : 1;
        ShowWindow(h, wp ? SW_SHOWNA : SW_HIDE);
        LogLine("panel: %s", wp ? "visible" : "oculto");
        return 0;
    case WM_TIMER:
        if (wp == 1) {
            if (cfg_panelKey) {
                SHORT s = GetAsyncKeyState((int)cfg_panelKey);
                bool down = (s & 0x8000) != 0;
                if (down && !g_bPanelKeyLatch)
                    SendMessageA(h, RIXP_WM_TOGGLE, 2, 0);
                g_bPanelKeyLatch = down;
            }
            // FASE 5: mirror the latest spawn result into the status line
            // (written by the GAME thread under g_csSpawnResult - this poll
            // is the only cross-thread read, exactly the CS-guarded pattern)
            static LONG nLastRes = 0;
            if (g_lSpawnResultSeq != nLastRes) {
                nLastRes = g_lSpawnResultSeq;
                if (g_bCsSpawnInit) EnterCriticalSection(&g_csSpawnResult);
                char rb[160];
                strncpy(rb, g_szSpawnResult, sizeof(rb) - 1);
                rb[sizeof(rb) - 1] = 0;
                if (g_bCsSpawnInit) LeaveCriticalSection(&g_csSpawnResult);
                if (rb[0] && g_hPanelStatus)
                    SetWindowTextA(g_hPanelStatus, rb);
            }
            static int nTicks = 0;          // ~0.5 s: refresh the ctx line
            if (++nTicks >= 16) { nTicks = 0; RixpRefreshCtx(); RixpRefreshRt(); }
        }
        return 0;
    case WM_CLOSE:                           // X hides; the panel never dies
        ShowWindow(h, SW_HIDE);
        LogLine("panel: oculto (boton X)");
        return 0;
    // -- S97: paint the chrome - header band, rail, status band, dividers,
    //    and the flat 1px frames around the (borderless) edit fields. The
    //    children (buttons/statics/edits) paint themselves on top. --
    case WM_PAINT: {
        PAINTSTRUCT ps;
        HDC dc = BeginPaint(h, &ps);
        if (!dc) return 0;
        RECT r;
        // header band + accent underline
        SetRect(&r, 0, 0, kRixpW, kRixpHdrH);
        FillRect(dc, &r, g_hbrUiDeep);
        SetRect(&r, 0, kRixpHdrH - 2, kRixpW, kRixpHdrH);
        FillRect(dc, &r, g_hbrUiGold);
        // nav rail + rail/content separator + status band + its top line
        SetRect(&r, 0, kRixpHdrH, kRixpRailW, kRixpStatY);
        FillRect(dc, &r, g_hbrUiRail);
        SetRect(&r, kRixpRailW, kRixpHdrH, kRixpRailW + 1, kRixpStatY);
        FillRect(dc, &r, g_hbrUiBrd);
        SetRect(&r, 0, kRixpStatY, kRixpW, kRixpH);
        FillRect(dc, &r, g_hbrUiDeep);
        SetRect(&r, 0, kRixpStatY, kRixpW, kRixpStatY + 1);
        FillRect(dc, &r, g_hbrUiBrd);
        // sticky-bar divider (between the target bar and the page content)
        SetRect(&r, kRixpRailW + 8, 114, kRixpW - 12, 115);
        FillRect(dc, &r, g_hbrUiBrd);
        // header text: RiXGM (gold) + subtitle (muted) + page (right)
        SetBkMode(dc, TRANSPARENT);
        HFONT of = (HFONT)SelectObject(dc, g_fntPanelBig);
        SetTextColor(dc, kUiGold);
        TextOutA(dc, 16, 4, "RiXGM", 5);
        SelectObject(dc, g_fntPanelSmall);
        SetTextColor(dc, kUiMuted);
        char sub[96];
        snprintf(sub, sizeof(sub), "PANEL GM  -  hack solo-GM  -  %s",
                 RIXGM_VERSION);
        sub[sizeof(sub) - 1] = 0;
        TextOutA(dc, 17, 34, sub, lstrlenA(sub));
        SelectObject(dc, g_fntPanelTitle);
        SetTextColor(dc, kUiText);
        const char* pg = kPanelPageNames[g_iPanelPage];
        SetTextAlign(dc, TA_RIGHT);
        TextOutA(dc, kRixpW - 12, 8, pg, lstrlenA(pg));
        SelectObject(dc, g_fntPanelSmall);
        SetTextColor(dc, kUiMuted);
        const char* hint = "INSERT mostrar/ocultar  -  /rix panel";
        TextOutA(dc, kRixpW - 12, 32, hint, lstrlenA(hint));
        SetTextAlign(dc, TA_LEFT);
        SelectObject(dc, of);
        // flat frames around the VISIBLE edit fields (borderless edits get
        // a 1px card border painted by the parent - modern flat inputs)
        const int n = (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]));
        for (int i = 0; i < n; ++i) {
            const RixpCtrl* c = &kPanelCtrls[i];
            if (c->cls[0] != 'E') continue;              // EDIT only
            if (c->page != 0 && c->page != g_iPanelPage + 1) continue;
            SetRect(&r, c->x - 1, c->y - 1, c->x + c->w + 1, c->y + c->h + 1);
            FrameRect(dc, &r, g_hbrUiBrd);
        }
        EndPaint(h, &ps);
        return 0;
    }
    // -- S97: owner-draw buttons (BS_OWNERDRAW): flat rounded rect, kind
    //    color, pressed state, focus dots, live-mode highlight. --
    case WM_DRAWITEM: {
        const DRAWITEMSTRUCT* dis = (const DRAWITEMSTRUCT*)lp;
        if (!dis || dis->CtlType != ODT_BUTTON) break;
        const int id = (int)dis->CtlID;
        const RixpCtrl* c = RixpFindCtrl(id);
        const int kind = c ? c->kind : 0;
        COLORREF fill = kUiCard, txt = kUiText, brd = kUiCardBrd;
        bool big = false;
        int navActive = -1;
        switch (kind) {
        case 1: fill = kUiPrimary; brd = kUiPrimaryHi; txt = kUiText; big = true; break;
        case 2: fill = kUiDanger;  brd = kUiDangerBrd; txt = kUiText;  break;
        case 3: {                                    // toggle: caption-driven
            int st = RixCaptionState(dis->hwndItem);
            if (st > 0)      { fill = kUiOn;  brd = kUiOnBrd;  }
            else if (st < 0) { fill = kUiErr; brd = kUiErrBrd; }
            else             { fill = kUiOff; brd = kUiCardBrd; }
            txt = kUiText;
            break;
        }
        case 4:                                      // nav rail item
            navActive = (id == RIXP_BTN_NAV + g_iPanelPage) ? 1 : 0;
            if (navActive) { fill = kUiCard; brd = kUiCardBrd; txt = kUiText; big = true; }
            else           { fill = kUiRail; brd = kUiRail;    txt = kUiMuted; }
            break;
        default: break;                             // normal button
        }
        // live mode highlight (page SALA): gold ring on the CURRENT kind/gt
        if (kind == 0) {
            if (id >= RIXP_BTN_KIND0 && id <= RIXP_BTN_KIND3 &&
                (id - RIXP_BTN_KIND0) == g_iLiveKind) {
                brd = kUiPrimaryHi; txt = kUiGold;
            }
            static const int kGtIds[6]  = { RIXP_BTN_GT1, RIXP_BTN_GT2,
                RIXP_BTN_GT3, RIXP_BTN_GT4, RIXP_BTN_GT7, RIXP_BTN_GT9 };
            static const int kGtVal[6]  = { 1, 2, 3, 4, 7, 9 };
            for (int i = 0; i < 6; ++i)
                if (id == kGtIds[i] && kGtVal[i] == g_iLiveGt) {
                    brd = kUiPrimaryHi; txt = kUiGold; break;
                }
            // S99: the ACTIVE team mode gets the same gold ring (page
            // CRIATURAS, buttons salvaje/aliado/enemigo)
            if (id >= RIXP_BTN_TEAM && id <= RIXP_BTN_TEAM + 2 &&
                (id - RIXP_BTN_TEAM) == cfg_creatureTeam) {
                brd = kUiPrimaryHi; txt = kUiGold;
            }
        }
        if (dis->itemState & ODS_SELECTED) fill = RixDarken(fill, 26);
        RECT rc = dis->rcItem;
        HBRUSH hb = CreateSolidBrush(fill);
        HPEN   hp = CreatePen(PS_SOLID, 1, brd);
        HGDIOBJ ob = SelectObject(dis->hDC, hb);
        HGDIOBJ op = SelectObject(dis->hDC, hp);
        RoundRect(dis->hDC, rc.left, rc.top, rc.right, rc.bottom, 7, 7);
        if (kind == 4 && navActive) {          // the gold bar on the active item
            RECT bar; SetRect(&bar, rc.left + 3, rc.top + 6,
                              rc.left + 6, rc.bottom - 6);
            FillRect(dis->hDC, &bar, g_hbrUiGold);
        }
        char cap[64];
        int ncap = GetWindowTextA(dis->hwndItem, cap, sizeof(cap));
        SetBkMode(dis->hDC, TRANSPARENT);
        SetTextColor(dis->hDC, txt);
        HFONT of2 = (HFONT)SelectObject(dis->hDC,
                                        big ? g_fntPanelTitle : g_fntPanel);
        RECT rt = rc;
        if (kind == 4 && navActive) rt.left += 8;   // clear of the gold bar
        DrawTextA(dis->hDC, cap, ncap, &rt,
                  DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS);
        SelectObject(dis->hDC, of2);
        SelectObject(dis->hDC, op);
        SelectObject(dis->hDC, ob);
        DeleteObject(hb);
        DeleteObject(hp);
        if (dis->itemState & ODS_FOCUS) {
            RECT rf = rc; InflateRect(&rf, -3, -3);
            DrawFocusRect(dis->hDC, &rf);
        }
        return TRUE;
    }
    case WM_CTLCOLORSTATIC: {
        HDC dc = (HDC)wp;
        const int cid = GetDlgCtrlID((HWND)lp);
        // the 4 status lines live on the painted deep band
        if (cid == RIXP_ID_STATUS || cid == RIXP_ID_CTX ||
            cid == RIXP_ID_ROOMSTATE || cid == RIXP_ID_ROOMOPTS) {
            SetBkColor(dc, kUiDeep);
            SetTextColor(dc, (cid == RIXP_ID_STATUS) ? kUiText : kUiInfo);
            return (LRESULT)g_hbrUiDeep;
        }
        const RixpCtrl* c = RixpFindCtrl(cid);
        const int kind = c ? c->kind : 7;
        SetBkColor(dc, kPanelClrBg);
        SetTextColor(dc, (kind == 5) ? kUiGold : (kind == 6) ? kUiMuted
                                                             : kUiInfo);
        return (LRESULT)g_hbrPanelBg;
    }
    case WM_CTLCOLOREDIT:
        SetBkColor((HDC)wp, kPanelClrEditBg);
        SetTextColor((HDC)wp, kPanelClrText);
        return (LRESULT)g_hbrPanelEditBg;
    case WM_COMMAND:
        if (HIWORD(wp) == BN_CLICKED) RixpOnButton((int)LOWORD(wp));
        return 0;
    }
    return DefWindowProcA(h, msg, wp, lp);
}


// (S97: the control table + page logic moved ABOVE, before the button
// dispatch - RixpOnButton and the window proc both need RixpFindCtrl.)

// --- the GUI thread (S97 v2: 660x600, 5 pages, flat dark theme) -------------

static DWORD WINAPI RixpGuiThread(LPVOID)
{
    // the theme: dark blue-gray surfaces + a gold accent (Rakion-ish)
    g_hbrPanelBg     = CreateSolidBrush(kPanelClrBg);
    g_hbrPanelEditBg = CreateSolidBrush(kPanelClrEditBg);
    g_hbrUiDeep      = CreateSolidBrush(kUiDeep);
    g_hbrUiRail      = CreateSolidBrush(kUiRail);
    g_hbrUiGold      = CreateSolidBrush(kUiPrimaryHi);
    g_hbrUiBrd       = CreateSolidBrush(kUiCardBrd);
    // fonts: Segoe UI on modern Windows, mapper-fallback elsewhere
    g_fntPanel      = CreateFontA(-14, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelTitle = CreateFontA(-16, 0, 0, 0, FW_BOLD, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelBig   = CreateFontA(-24, 0, 0, 0, FW_BOLD, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelSmall = CreateFontA(-12, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    g_fntPanelSect  = CreateFontA(-12, 0, 0, 0, FW_BOLD, 0, 0, 0,
                                  ANSI_CHARSET, OUT_DEFAULT_PRECIS,
                                  CLIP_DEFAULT_PRECIS, DEFAULT_QUALITY,
                                  DEFAULT_PITCH | FF_DONTCARE, "Segoe UI");
    if (!g_fntPanel)      g_fntPanel      = (HFONT)GetStockObject(DEFAULT_GUI_FONT);
    if (!g_fntPanelTitle) g_fntPanelTitle = g_fntPanel;
    if (!g_fntPanelBig)   g_fntPanelBig   = g_fntPanelTitle;
    if (!g_fntPanelSmall) g_fntPanelSmall = g_fntPanel;
    if (!g_fntPanelSect)  g_fntPanelSect  = g_fntPanelTitle;

    WNDCLASSA wc;
    memset(&wc, 0, sizeof(wc));
    wc.style         = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc   = RixpPanelProc;
    wc.hInstance     = (HINSTANCE)&__ImageBase;
    wc.hCursor       = LoadCursorA(NULL, (LPCSTR)IDC_ARROW);
    wc.hbrBackground = g_hbrPanelBg;
    wc.lpszClassName = "RiXGMPanelClass";
    if (!RegisterClassA(&wc)) {
        LogLine("panel: RegisterClassA FAIL (GUI no arranca, todo lo demas sigue)");
        return 0;
    }

    RECT rc; SetRect(&rc, 0, 0, kRixpW, kRixpH);
    AdjustWindowRect(&rc, WS_CAPTION | WS_SYSMENU, FALSE);
    int w = rc.right - rc.left;
    int hgt = rc.bottom - rc.top;
    int sw = GetSystemMetrics(SM_CXSCREEN);
    g_hPanel = CreateWindowExA(WS_EX_TOPMOST | WS_EX_TOOLWINDOW,
        "RiXGMPanelClass", "RiXGM Panel GM  " RIXGM_VERSION,
        WS_POPUP | WS_CAPTION | WS_SYSMENU,
        sw - w - 24, 56, w, hgt, NULL, NULL, (HINSTANCE)&__ImageBase, NULL);
    if (!g_hPanel) {
        LogLine("panel: CreateWindowExA FAIL gle=%u (GUI no arranca)",
                (unsigned)GetLastError());
        return 0;
    }

    for (unsigned i = 0; i < sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0]); ++i) {
        const RixpCtrl* c = &kPanelCtrls[i];
        HWND hc = CreateWindowExA(c->ex, c->cls, c->text,
            c->style | WS_CHILD | WS_VISIBLE,
            c->x, c->y, c->w, c->h, g_hPanel, (HMENU)(size_t)c->id,
            (HINSTANCE)&__ImageBase, NULL);
        if (!hc) continue;
        // font by kind: sections bold-small, labels/notes small, rest normal
        HFONT f = g_fntPanel;
        if (c->kind == 5) f = g_fntPanelSect;
        else if (c->kind == 6 || c->kind == 7) f = g_fntPanelSmall;
        SendMessageA(hc, WM_SETFONT, (WPARAM)f, TRUE);
        // pages start hidden except the active one (COMANDOS) + page 0
        if (c->page > 0 && c->page != g_iPanelPage + 1)
            ShowWindow(hc, SW_HIDE);
        if (c->id == RIXP_ID_STATUS)     g_hPanelStatus    = hc;
        if (c->id == RIXP_ID_CTX)        g_hPanelCtx       = hc;
        if (c->id == RIXP_ID_ROOMSTATE)  g_hPanelRoomState = hc;
    }

    // quick-favorite captions + the [creatures] info line (live ini values)
    for (int i = 0; i < 4; ++i) {
        char cap[48];
        snprintf(cap, sizeof(cap), "%s  -  %d", cfg_favName[i], cfg_favId[i]);
        cap[sizeof(cap) - 1] = 0;
        SetDlgItemTextA(g_hPanel, RIXP_BTN_FAV + i, cap);
    }
    {
        char info[96];
        snprintf(info, sizeof(info),
                 "default=%d  -  cuenta=%d  -  tope=%d  -  tecla F10 "
                 "([creatures] RiXGM.ini)",
                 cfg_creatureSlot, cfg_creatureCount, cfg_creatureMax);
        info[sizeof(info) - 1] = 0;
        SetDlgItemTextA(g_hPanel, 3019, info);
    }
    RixpSetPage(0);                 // normalize visibility + first paint

    SetTimer(g_hPanel, 1, 30, NULL);
    RixpRefreshCtx();
    if (cfg_panelShow) {
        ShowWindow(g_hPanel, SW_SHOWNA);
        LogLine("panel: visible (show_on_start=1)");
    }
    LogLine("panel v2 listo: %dx%d, %d controles, 5 paginas, toggle VK%d",
            kRixpW, kRixpH,
            (int)(sizeof(kPanelCtrls) / sizeof(kPanelCtrls[0])),
            (int)cfg_panelKey);

    MSG msg;
    while (GetMessageA(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageA(&msg);
    }
    if (g_hPanel) KillTimer(g_hPanel, 1);
    if (g_hPanel) DestroyWindow(g_hPanel);
    g_hPanel = NULL; g_hPanelStatus = NULL; g_hPanelCtx = NULL;
    LogLine("panel: hilo GUI terminado");
    return 0;
}


// Start the panel (called from InitThread once the hooks are live).
static void RixPanelStart()
{
    if (g_hPanelThread) return;
    g_hPanelThread = CreateThread(NULL, 0, RixpGuiThread, NULL, 0,
                                  &g_dwPanelThreadId);
    if (g_hPanelThread) {
        LogLine("panel: hilo GUI iniciado (id %u)", (unsigned)g_dwPanelThreadId);
    } else {
        LogLine("panel: CreateThread FAIL gle=%u (sin GUI, todo lo demas sigue)",
                (unsigned)GetLastError());
    }
}

// ---------------------------------------------------------------------------
// S84 INTEGRITY EXIT-GUARD
//
// rix.exe self-checks ("CMD5CheckSum", init + broker/login time) MD5 the
// Bin\ DLLs + XFS files and kill the process with a SILENT exit(1) — no
// dialog, nothing in the log: exactly "the game closes right away".
// We replace the exit/_exit entries of the rix.exe IAT with guards that
// log the hit (with the caller address) and RETURN, so the check's success
// path continues. exit(0) (normal shutdown) is forwarded to the real CRT.
//
// Known integrity exit callers (for reading the log):
//   0x426A91  broker/login fingerprint compare after the big file check
//   0x426AA8  second check (0x43F2B0) fail
//   0x42A.../0x427.../0x589.../0x59E...  the 5 sibling check sites
//   0x591282  'Classes\save.dat' not found (shows a MessageBox first)
//   0x5916C9  'rakion.bin' read failure   (shows a MessageBox first)
//   0x599411  XTrap-era theEncryptMemory/CODE:1121 (dead, files absent)
// ---------------------------------------------------------------------------
typedef void (__cdecl* PFN_crt_exit)(int);   // the REAL CRT exit (cdecl, never returns)

// S85 NOTE — the guards themselves are __stdcall ON PURPOSE. rix.exe calls
// them through `push 1; call [exit]` compiled against a __declspec(noreturn)
// __cdecl prototype: the caller NEVER cleans the pushed argument. The S84
// guard was __cdecl and RETURNED from the interception — leaving the stack
// 4 bytes short for the rest of the function ("game still closes after the
// swallow"). A __stdcall guard pops the argument itself (ret 4), so we
// return to the caller with the stack EXACTLY as the compiler expected on
// the success path (the jne target is the same code we land on).
static void __stdcall Guard_exit(int code)
{
    if (code == 0 && g_pfnRealExit) {          // normal shutdown: honor it
        ((PFN_crt_exit)g_pfnRealExit)(code);   // never returns
        return;
    }
    LogLine("integrity-guard: exit(%d) intercepted, caller 0x%08X "
            "(self-check failed -> continuing anyway, stack healed)",
            code, (DWORD)(size_t)RIX_RETADDR());
    // deliberate return: the caller's success path follows the call
}

static void __stdcall Guard_uexit(int code)
{
    if (code == 0 && g_pfnRealUExit) {
        ((PFN_crt_exit)g_pfnRealUExit)(code);
        return;
    }
    LogLine("integrity-guard: _exit(%d) intercepted, caller 0x%08X",
            code, (DWORD)(size_t)RIX_RETADDR());
}

// Replace one rix.exe IAT slot (only if it still holds exactly
// <crtModule>!fnName — build verification, same philosophy as the chat hook).
static bool HookCrtSlot(DWORD iatAbsVA, const char* fnName, FARPROC hookFn,
                        FARPROC* outOrig)
{
    BYTE* rixBase = (BYTE*)GetModuleHandle(NULL);
    if ((DWORD)rixBase != kRixImageBase) {
        LogLine("exit-guard SKIPPED: host base 0x%08X != mapped 0x%08X",
                (DWORD)rixBase, kRixImageBase);
        return false;
    }
    void** slot = (void**)(rixBase + (iatAbsVA - kRixImageBase));
    HMODULE hCrt = NULL;
    if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
                            GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                            (LPCSTR)*slot, &hCrt) || !hCrt) {
        LogLine("exit-guard SKIPPED: slot 0x%08X points at no module", iatAbsVA);
        return false;
    }
    FARPROC p = GetProcAddress(hCrt, fnName);
    if (!p || (FARPROC)*slot != p) {
        LogLine("exit-guard SKIPPED: slot 0x%08X != CRT!%s "
                "(client build mismatch)", iatAbsVA, fnName);
        return false;
    }
    DWORD oldProt = 0;
    if (!VirtualProtect(slot, sizeof(void*), PAGE_READWRITE, &oldProt)) {
        LogLine("exit-guard FAIL: VirtualProtect on 0x%08X", iatAbsVA);
        return false;
    }
    *outOrig = (FARPROC)*slot;
    *slot = (void*)hookFn;
    VirtualProtect(slot, sizeof(void*), oldProt, &oldProt);
    FlushInstructionCache(GetCurrentProcess(), slot, sizeof(void*));
    return true;
}

static bool InstallExitGuards()
{
    bool a = HookCrtSlot(kIAT_exit,  "exit",  (FARPROC)Guard_exit,  &g_pfnRealExit);
    bool b = HookCrtSlot(kIAT_uexit, "_exit", (FARPROC)Guard_uexit, &g_pfnRealUExit);
    if (a || b) {
        LogLine("exit-guard ON: exit=%d _exit=%d (integrity self-checks "
                "neutralized)", (int)a, (int)b);
    }
    return a || b;
}

// -----------------------------------------------------------------------------
// Configuration
// -----------------------------------------------------------------------------
static void LoadConfig(const char* dir)
{
    char ini[MAX_PATH];
    snprintf(ini, sizeof(ini), "%s\\%s", dir, RIXGM_INI);
    ini[sizeof(ini)-1] = 0;
    // FASE 2: remember the ini path/dir so /rix reload and /rix f7 can use it
    strncpy(g_szIniPath, ini, sizeof(g_szIniPath)-1);
    g_szIniPath[sizeof(g_szIniPath)-1] = 0;
    strncpy(g_szIniDir, dir, sizeof(g_szIniDir)-1);
    g_szIniDir[sizeof(g_szIniDir)-1] = 0;
    char buf[256];
    cfg_enabled   = GetPrivateProfileIntA("RiXGM", "enabled", 1, ini) != 0;
    cfg_log       = GetPrivateProfileIntA("RiXGM", "log", 1, ini) != 0;
    cfg_hookInGame= GetPrivateProfileIntA("chat", "hook_ingame", 1, ini) != 0;
    cfg_exitGuard = GetPrivateProfileIntA("integrity", "exit_guard", 1, ini) != 0;
    cfg_patchHash  = GetPrivateProfileIntA("integrity", "patch_buddy2_hash", 1, ini) != 0;
    cfg_announceOnLoad = GetPrivateProfileIntA("RiXGM", "announce_on_load", 0, ini) != 0;
    cfg_keyAnnounce = GetPrivateProfileIntA("keys", "announce", VK_F7, ini);
    GetPrivateProfileStringA("messages", "announce_text",
        "[RiXGM] modo GM activo", buf, sizeof(buf), ini);
    strncpy(cfg_announceText, buf, sizeof(cfg_announceText)-1);
    cfg_announceText[sizeof(cfg_announceText)-1] = 0;

    // FASE 2 (S86): the /rix console — gate, prefix, macros m1..m5
    cfg_commandsOn = GetPrivateProfileIntA("commands", "enabled", 1, ini) != 0;
    GetPrivateProfileStringA("commands", "prefix", "/rix",
                              buf, sizeof(buf), ini);
    if (buf[0]) {
        strncpy(cfg_prefix, buf, sizeof(cfg_prefix)-1);
        cfg_prefix[sizeof(cfg_prefix)-1] = 0;
    }
    // S87: display switches - local replies + TX echo for announce/macros
    cfg_localPrint = GetPrivateProfileIntA("commands", "local_print", 1, ini) != 0;
    cfg_echoLocal  = GetPrivateProfileIntA("commands", "echo_local",  1, ini) != 0;
    for (int i = 0; i < kMaxMacros; ++i) {
        char key[8];
        snprintf(key, sizeof(key), "m%d", i+1);
        GetPrivateProfileStringA("macros", key, "", buf, sizeof(buf), ini);
        strncpy(g_macros[i], buf, sizeof(g_macros[i])-1);
        g_macros[i][sizeof(g_macros[i])-1] = 0;
    }

    // FASE 3 (S89): lobby/room detours + GM quick keys
    cfg_hookChannel = GetPrivateProfileIntA("lobby", "hook_channel", 1, ini) != 0;
    cfg_hookRoom    = GetPrivateProfileIntA("lobby", "hook_room",    1, ini) != 0;
    for (int i = 0; i < kMaxGmKeys; ++i) {
        char key[16], ckey[16], wkey[16];
        snprintf(key,  sizeof(key),  "key%d",   i+1);
        snprintf(ckey, sizeof(ckey), "cmd%d",   i+1);
        snprintf(wkey, sizeof(wkey), "where%d", i+1);
        cfg_gmKey[i] = GetPrivateProfileIntA("gmkeys", key, 0, ini);
        GetPrivateProfileStringA("gmkeys", ckey, "", buf, sizeof(buf), ini);
        strncpy(cfg_gmCmd[i], buf, sizeof(cfg_gmCmd[i])-1);
        cfg_gmCmd[i][sizeof(cfg_gmCmd[i])-1] = 0;
        GetPrivateProfileStringA("gmkeys", wkey, "auto", buf, sizeof(buf), ini);
        strncpy(cfg_gmWhere[i], buf, sizeof(cfg_gmWhere[i])-1);
        cfg_gmWhere[i][sizeof(cfg_gmWhere[i])-1] = 0;
    }

    // FASE 4 (S90): the GM panel ([panel]). Moderation templates default
    // EMPTY on purpose: the v925 server has no /kick //ban by chat - the
    // buttons stay inert (with a clear status message) until the user
    // fills them with the real syntax of their server.
    cfg_panelOn   = GetPrivateProfileIntA("panel", "enabled", 1, ini) != 0;
    cfg_panelKey  = GetPrivateProfileIntA("panel", "toggle_key", 45, ini);
    cfg_panelShow = GetPrivateProfileIntA("panel", "show_on_start", 0, ini) != 0;
    GetPrivateProfileStringA("panel", "kick",      "", buf, sizeof(buf), ini);
    strncpy(cfg_pTmplKick, buf, sizeof(cfg_pTmplKick)-1);
    cfg_pTmplKick[sizeof(cfg_pTmplKick)-1] = 0;
    GetPrivateProfileStringA("panel", "ban",       "", buf, sizeof(buf), ini);
    strncpy(cfg_pTmplBan, buf, sizeof(cfg_pTmplBan)-1);
    cfg_pTmplBan[sizeof(cfg_pTmplBan)-1] = 0;
    GetPrivateProfileStringA("panel", "mute",      "", buf, sizeof(buf), ini);
    strncpy(cfg_pTmplMute, buf, sizeof(cfg_pTmplMute)-1);
    cfg_pTmplMute[sizeof(cfg_pTmplMute)-1] = 0;
    GetPrivateProfileStringA("panel", "nocell",    "", buf, sizeof(buf), ini);
    strncpy(cfg_pTmplNoCell, buf, sizeof(cfg_pTmplNoCell)-1);
    cfg_pTmplNoCell[sizeof(cfg_pTmplNoCell)-1] = 0;
    GetPrivateProfileStringA("panel", "allowcell", "", buf, sizeof(buf), ini);
    strncpy(cfg_pTmplAllowCell, buf, sizeof(cfg_pTmplAllowCell)-1);
    cfg_pTmplAllowCell[sizeof(cfg_pTmplAllowCell)-1] = 0;
    struct { const char* key; char* dst; const char* def; } panelCmds[] = {
        { "cmd_observer", cfg_pCmdObserver, "/observer" },
        { "cmd_avanzar",  cfg_pCmdAvanzar,  "/avanzar"  },
        { "cmd_aviso",    cfg_pCmdAviso,    "/aviso %s" },
        { "cmd_srvaviso", cfg_pCmdSrvAviso, "/servidor %s" },
        { "cmd_roominfo", cfg_pCmdRoomInfo, "/roominfo" },
        { "cmd_addbot",   cfg_pCmdAddBot,   "/addbot"   },
        { "anuncio",      cfg_pCmdAnuncio,  "/aviso %s" },   // S91
    };
    for (unsigned i = 0; i < sizeof(panelCmds)/sizeof(panelCmds[0]); ++i) {
        GetPrivateProfileStringA("panel", panelCmds[i].key, panelCmds[i].def,
                                 buf, sizeof(buf), ini);
        strncpy(panelCmds[i].dst, buf, 95);
        panelCmds[i].dst[95] = 0;
    }

    // FASE 5 (S91): the creature engine configuration.
    cfg_creaturesOn  = GetPrivateProfileIntA("creatures", "enabled", 1, ini) != 0;
    cfg_creatureKey  = GetPrivateProfileIntA("creatures", "spawn_key", VK_F10, ini);
    cfg_creatureSlot = GetPrivateProfileIntA("creatures", "default", 156, ini);
    cfg_creatureCount= GetPrivateProfileIntA("creatures", "count", 1, ini);
    cfg_creatureMax  = GetPrivateProfileIntA("creatures", "max", 3, ini);
    // S98: eternal lifetime on every GM spawn (0 = keep the retail class
    // lifetime: cell creatures expire "al rato" like normal summons)
    cfg_creatureEternal = GetPrivateProfileIntA("creatures", "eternal",
                                                1, ini) != 0;
    // S99 (fase 9): the team selector - 0 salvaje (default, gray stage
    // creature), 1 aliado (my seat), 2 enemigo (mirror seat)
    cfg_creatureTeam = GetPrivateProfileIntA("creatures", "team", 0, ini);
    if (cfg_creatureTeam < 0) cfg_creatureTeam = 0;
    if (cfg_creatureTeam > 2) cfg_creatureTeam = 2;
    // FASE 10 (S100): the stream guard - runtime hardening of the four
    // CTStream chunk functions in Engine.dll (the crash-despues-de-invocar
    // fix). enabled=0 also stops ENFORCING (the hooks pass through), but
    // the cleanest disable is removing RiXGM itself.
    cfg_sgEnabled = GetPrivateProfileIntA("guard", "enabled", 1, ini) != 0;
    cfg_sgLog     = GetPrivateProfileIntA("guard", "log", 1, ini) != 0;
    if (cfg_creatureCount < 1) cfg_creatureCount = 1;
    if (cfg_creatureCount > 9) cfg_creatureCount = 9;
    if (cfg_creatureMax < 1)   cfg_creatureMax   = 1;
    if (cfg_creatureMax   > 9) cfg_creatureMax   = 9;
    // S97: the panel quick-favorites (page Criaturas)
    {
        static const char* kFavKeys[4] = { "fav1", "fav2", "fav3", "fav4" };
        static const int   kFavDefId[4] = { 142, 143, 7, 4 };
        static const char* kFavDefNm[4] = { "Alistar", "Blackstar",
                                            "Taurus", "Golem" };
        for (int i = 0; i < 4; ++i) {
            char keyId[16], keyNm[16];
            snprintf(keyId, sizeof(keyId), "%s_id", kFavKeys[i]);
            snprintf(keyNm, sizeof(keyNm), "%s_name", kFavKeys[i]);
            keyId[15] = 0; keyNm[15] = 0;
            cfg_favId[i] = (int)GetPrivateProfileIntA("creatures", keyId,
                                                      kFavDefId[i], ini);
            GetPrivateProfileStringA("creatures", keyNm, kFavDefNm[i],
                                     cfg_favName[i], sizeof(cfg_favName[i]),
                                     ini);
            if (cfg_favId[i] < 0) cfg_favId[i] = kFavDefId[i];
            cfg_favName[i][31] = 0;
        }
    }

    // FASE 6c (S94): runtime GM-only patches.
    cfg_rtSummonGate = GetPrivateProfileIntA("runtime", "patch_summon_gate",
                                             1, ini) != 0;
    cfg_rtStageClear = GetPrivateProfileIntA("runtime", "patch_stage_cellclear",
                                             1, ini) != 0;
    cfg_rtRoomLimit3 = GetPrivateProfileIntA("runtime", "patch_room_limit3",
                                             1, ini) != 0;
    // S96: the Alistar/Blackstar crash fix (default ON) + the join-any-room
    // level bypass (default OFF - the GM turns it on when needed)
    cfg_rtBullBase   = GetPrivateProfileIntA("runtime", "fix_bullbase",
                                             1, ini) != 0;
    cfg_rtJoinGate   = GetPrivateProfileIntA("runtime", "join_gate",
                                             0, ini) != 0;
    cfg_rtJoinAdv    = GetPrivateProfileIntA("runtime", "join_gate_adv",
                                             0, ini) != 0;
    // S98: start a stage even when it requires 1/2/3/4 players
    cfg_rtStageSolo  = GetPrivateProfileIntA("runtime", "patch_stage_solo",
                                             1, ini) != 0;
    cfg_rtRestore    = GetPrivateProfileIntA("runtime", "restore_on_detach",
                                             1, ini) != 0;
    // S95: auto "limite 3" the room UI when entering a match
    cfg_rtAutoLimit3 = GetPrivateProfileIntA("runtime", "auto_limit3",
                                             1, ini) != 0;
}

// -----------------------------------------------------------------------------
// Init thread: waits for the game modules, resolves the API table, installs
// the FASE 1 hook, verifies the version gate, then serves hotkeys.
// -----------------------------------------------------------------------------
static void SetupLogPath()
{
    char dllPath[MAX_PATH] = "";
    GetModuleFileNameA((HMODULE)&__ImageBase, dllPath, MAX_PATH);
    char* slash = strrchr(dllPath, '\\');
    if (slash) {
        *slash = 0;
        snprintf(g_szLogPath, sizeof(g_szLogPath), "%s\\%s", dllPath, RIXGM_LOG);
        g_szLogPath[MAX_PATH-1] = 0;
    }
}

static DWORD WINAPI InitThread(LPVOID)
{
    // 0. resolve the original Buddy2 OUTSIDE DllMain (loader-lock safety).
    //    CreateBuddy2 is first called at lobby time, long after this runs.
    //    S85: derive the path from OUR OWN module directory. The bare-name
    //    LoadLibraryA searches the EXE dir + CWD — NOT necessarily the
    //    folder Buddy2.dll lives in — which is why every run so far logged
    //    "buddy_orig MISSING" even with the file next to our DLL. Log the
    //    full path attempted + the Windows error code when it still fails.
    {
        char selfPath[MAX_PATH] = "";
        char origPath[MAX_PATH] = "";
        GetModuleFileNameA((HMODULE)&__ImageBase, selfPath, MAX_PATH);
        char* slash = strrchr(selfPath, '\\');
        if (slash) {
            slash[1] = 0;                     // keep dir + trailing slash
            snprintf(origPath, sizeof(origPath), "%s%s", selfPath, BUDDY_ORIG_DLL);
            origPath[sizeof(origPath)-1] = 0;
        }
        if (origPath[0]) {
            g_hBuddyOrig = LoadLibraryExA(origPath, NULL,
                                          LOAD_WITH_ALTERED_SEARCH_PATH);
            if (!g_hBuddyOrig) {
                LogLine("buddy_orig: LoadLibraryEx(%s) FAILED gle=%u "
                        "(126=file not there, 5=denied, 193/14001=bad image)",
                        origPath, (unsigned)GetLastError());
                g_hBuddyOrig = LoadLibraryA(BUDDY_ORIG_DLL);  // S80 fallback
                if (g_hBuddyOrig) LogLine("buddy_orig: bare-name fallback OK");
            }
        } else {
            g_hBuddyOrig = LoadLibraryA(BUDDY_ORIG_DLL);
        }
        if (g_hBuddyOrig) {
            g_pfnOrigCreateBuddy2 = GetProcAddress(g_hBuddyOrig, "CreateBuddy2");
            LogLine("buddy_orig loaded: CreateBuddy2=0x%08X%s",
                    (DWORD)g_pfnOrigCreateBuddy2,
                    g_pfnOrigCreateBuddy2 ? "" : " (PROC MISSING!)");
            if (!g_pfnOrigCreateBuddy2) {      // unusable -> unload cleanly
                FreeLibrary(g_hBuddyOrig);
                g_hBuddyOrig = NULL;
            }
        } else {
            LogLine("buddy_orig MISSING - expected at <our folder>\\Buddy2_orig.dll "
                    "- buddy chat dead, RiXGM still alive (S85)");
        }
    }

    // 1. wait for the host process modules (same pattern as Raiber)
    HMODULE hRix = NULL, hEng = NULL, hEnt = NULL;
    for (int i = 0; i < 600; ++i) {           // up to ~60 s
        hRix = GetModuleHandle(NULL);
        hEng = GetModuleHandleA("Engine.dll");
        hEnt = GetModuleHandleA("EntitiesMP.dll");
        if (hRix && hEng && hEnt) break;
        Sleep(100);
    }
    if (!(hRix && hEng && hEnt)) {
        LogLine("ABORT: host modules not found (not the RiX client?)");
        return 0;
    }
    g_hEngineDll = hEng; g_hEntitiesDll = hEnt;
    GetModuleRange(hEng, &g_dwEngineBase, &g_dwEngineSize);

    // 2. sanity: the host must be the v925 client we mapped in S80
    IMAGE_NT_HEADERS* nt = (IMAGE_NT_HEADERS*)((BYTE*)hRix +
        ((IMAGE_DOS_HEADER*)hRix)->e_lfanew);
    if ((DWORD)hRix != kRixImageBase) {
        LogLine("note: host base 0x%08X (mapped base is 0x%08X) - "
                "IAT absolute VAs will be rebased", (DWORD)hRix, kRixImageBase);
    }
    LogLine("host rix.exe base=0x%08X size=0x%X engine=0x%08X-0x%08X",
        (DWORD)hRix, nt->OptionalHeader.SizeOfImage,
        g_dwEngineBase, g_dwEngineBase + g_dwEngineSize);

    // 3. resolve the GM API table by NAME (version-safe)
    struct { const char* name; FARPROC* slot; } api[] = {
        { kSymSendChatDataInGame, (FARPROC*)&g_pfnSendChatDataInGame },
        { kSymSendChat,           NULL },  // logged, used in FASE 3
        { kSymCTStringFromChar,   (FARPROC*)&g_pfnCTStringCtor },
        { kSymCTStringDtor,       (FARPROC*)&g_pfnCTStringDtor },
        { kSymPrintChatMessage,   (FARPROC*)&g_pfnPrintChatMessage },
        { kSymCPrintF,            (FARPROC*)&g_pfnCPrintF },
        // S88: console/display diagnostics
        { kSymCONGetLastLine,     (FARPROC*)&g_pfnCONGetLastLine },
        { kSymCONNumberOfLinesAfter, (FARPROC*)&g_pfnCONLinesAfter },
        { kSymInfoMessage,        (FARPROC*)&g_pfnInfoMessage },
        { kSymWarningMessage,     (FARPROC*)&g_pfnWarningMessage },
        { kSym_pNetwork,          NULL },
        { kSym_g_FieldInfo,       NULL },
        { kSymCreateEventCreature, NULL },
        { kSymIsObserverFieldInfo, NULL },
        // FASE 3: context probes (in-match detection, own room seat)
        { kSymGetGlobalFieldInfo, (FARPROC*)&g_pfnGetGlobalFieldInfo },
        { kSymIsGamePlaying,     (FARPROC*)&g_pfnIsGamePlaying },
        { kSymGetMySlotNumber,   (FARPROC*)&g_pfnGetMySlotNumber },
        // FASE 5 (S91): the creature engine (engine.dll portion)
        { kSymCreateEventCreature, (FARPROC*)&g_pfnCreateEventCreature },
        { kSymSendOtherReliable,   (FARPROC*)&g_pfnSendOtherReliable },
        { kSymNetMsgCtor,          (FARPROC*)&g_pfnNetMsgCtor },
        { kSymNetMsgDtor,          (FARPROC*)&g_pfnNetMsgDtor },
        { kSymGetPlacement,        (FARPROC*)&g_pfnGetPlacement },
        { kSymGetPlayerField,      (FARPROC*)&g_pfnGetPlayerField },
    };
    for (unsigned i = 0; i < sizeof(api)/sizeof(api[0]); ++i) {
        FARPROC p = GetProcAddress(hEng, api[i].name);
        if (api[i].slot) *api[i].slot = p;
        LogLine("api %-60s -> %s", api[i].name, p ? "OK" : "MISSING");
    }

    // S88: the console instance pointer (exported DATA symbol — the slot
    // address IS the global). The engine init creates the console (write
    // verified at engine+0x920C); this read tells us the LIVE state, which
    // decides whether CPrintF-based display can work at all.
    {
        FARPROC ppCon = GetProcAddress(hEng, kSym_pConsole);
        if (ppCon) {
            g_ppConsole = (void**)ppCon;
            void* pCon = NULL;
            __try { pCon = *g_ppConsole; }
            __except(EXCEPTION_EXECUTE_HANDLER) { pCon = NULL; }
            LogLine("_pConsole global=0x%08X value=0x%08X (%s)",
                    (DWORD)ppCon, (DWORD)pCon,
                    pCon ? "console ALIVE" :
                           "NULL -> CPrintF no-op, display dead");
        } else {
            LogLine("_pConsole export MISSING (build mismatch?)");
        }
    }

    // 4. version gate: the rix.exe IAT slot of SendChatDataInGame must
    //    currently point into engine.dll (proves we are on the mapped build)
    if (cfg_hookInGame) {
        if (IatSlotPointsIntoEngine(kIAT_SendChatDataInGame)) {
            if (HookRixIat(kIAT_SendChatDataInGame,
                           (FARPROC)Hook_SendChatDataInGame,
                           &g_pfnOrigIatChat)) {
                g_bHookInstalled = true;
                LogLine("hook OK: SendChatDataInGame IAT 0x%08X -> 0x%08X "
                        "(orig 0x%08X)", kIAT_SendChatDataInGame,
                        (DWORD)Hook_SendChatDataInGame, (DWORD)g_pfnOrigIatChat);
            } else {
                LogLine("hook FAIL: VirtualProtect/IAT write refused");
            }
        } else {
            LogLine("hook SKIPPED: IAT 0x%08X does not point into engine.dll "
                    "(client build mismatch)", kIAT_SendChatDataInGame);
        }
    }

    // 4b. FASE 3: verify + install the two LOBBY/ROOM chat detours. The
    //     byte-signature check doubles as the injection gate (the raw
    //     entry is only ever called when its prologue matched).
    {
        BYTE* fnL = RixVa(kRixFn_SendChannelChat);
        BYTE* fnR = RixVa(kRixFn_SendFieldChatTCP);
        g_bLobbyFnVerified = (fnL && memcmp(fnL, kSigChatSender,
                                            sizeof(kSigChatSender)) == 0);
        g_bRoomFnVerified  = (fnR && memcmp(fnR, kSigChatSender,
                                            sizeof(kSigChatSender)) == 0);
        LogLine("fase3 sig: SendChannelChat@0x%08X %s  SendFieldChatTCP@0x%08X %s",
                kRixFn_SendChannelChat,
                g_bLobbyFnVerified ? "OK" : "MISMATCH (no lobby /rix, no inject)",
                kRixFn_SendFieldChatTCP,
                g_bRoomFnVerified  ? "OK" : "MISMATCH (no room /rix, no inject)");
        if (cfg_hookChannel && g_bLobbyFnVerified)
            RixInstallDetour(&g_detLobby, kRixFn_SendChannelChat,
                             (const void*)Hook_SendChannelChat, "channel(op34)",
                             kSigChatSender);
        else if (!cfg_hookChannel)
            LogLine("detour channel SKIPPED by ini ([lobby] hook_channel=0)");
        if (cfg_hookRoom && g_bRoomFnVerified)
            RixInstallDetour(&g_detRoom, kRixFn_SendFieldChatTCP,
                             (const void*)Hook_SendFieldChatTCP, "room(op71)",
                             kSigChatSender);
        else if (!cfg_hookRoom)
            LogLine("detour room SKIPPED by ini ([lobby] hook_room=0)");
        // S92: the op-64 kick entry (same prologue family - NOT detoured,
        // we only CALL it). A mismatch = Kick button and /rix kick fall
        // back to the [panel] kick template and say so.
        BYTE* fnK = RixVa(kRixFn_SendRoomKick);
        g_bKickFnVerified = (fnK && memcmp(fnK, kSigChatSender,
                                           sizeof(kSigChatSender)) == 0);
        LogLine("fase5 sig: SendRoomKick@0x%08X %s (kick real op64)",
                kRixFn_SendRoomKick,
                g_bKickFnVerified ? "OK" :
                "MISMATCH (kick cae a la plantilla)");
    }

    // 5. resolve the CNet instance the same way the game does
    //    (rix.exe:0x59739C: ecx = *(_pNetwork) + 0x119C)
    FARPROC ppNet = (FARPROC)GetProcAddress(hEng, kSym_pNetwork);
    if (ppNet) {
        g_ppEngineNetwork = (void**)ppNet;   // FASE 5: keep &the global
        void* pNet = *(void**)ppNet;         // the CNetworkLibrary instance
        if (pNet) {
            g_pCNetInstance = (void*)((BYTE*)pNet + 0x119C);
            LogLine("CNetworkLibrary=0x%08X -> CNet(+0x119C)=0x%08X "
                    "CSessionState(+0x24)=0x%08X",
                (DWORD)pNet, (DWORD)g_pCNetInstance,
                (DWORD)*(void**)((BYTE*)pNet + 0x24));
        }
    }

    // 5b. FASE 5 (S91): the creature engine - the entitiesmp symbol, the
    //     readiness gate and the game-thread heartbeat (RX-pump detour).
    {
        FARPROC pg = (FARPROC)GetProcAddress(hEnt, kSymGetCreatureStr);
        g_pfnGetCreatureStr = (PFN_GetCreatureStr)pg;
        LogLine("api %-60s -> %s", kSymGetCreatureStr,
                pg ? "OK" : "MISSING");
        RixRefreshCreatureApi(true);   // S92: live re-check from now on
        LogLine("fase5 creature api: %s (falta: %s)",
                g_bCreatureApiReady ? "READY" : "PENDIENTE",
                g_bCreatureApiReady ? "-" : RixCreatureApiMissing());
        if (!g_bCreatureApiReady)
            LogLine("fase5 creature api: se reevalua al vuelo (S92) - "
                    "espera a conectar y vuelve a intentar");
        if (!g_bCsSpawnInit) {
            InitializeCriticalSection(&g_csSpawnResult);
            g_bCsSpawnInit = true;
        }
        // the pump detour: sig-gated exactly like the chat detours. If the
        // prologue mismatches, the panel button/F10 fall back to reporting
        // "usa /rix spawn en el chat" (the chat hooks are game thread).
        BYTE* fnP = RixVa(kRixFn_RxPump);
        bool bPumpVerified = (fnP && memcmp(fnP, kSigRxPump, 8) == 0);
        LogLine("fase5 sig: RxPump@0x%08X %s", kRixFn_RxPump,
                bPumpVerified ? "OK" : "MISMATCH (sin heartbeat, /rix spawn "
                                        "sigue funcionando)");
        if (cfg_creaturesOn && bPumpVerified)
            RixInstallDetour(&g_detPump, kRixFn_RxPump,
                             (const void*)RixHookRxPump, "rxpump(heartbeat)",
                             kSigRxPump);
        else if (!cfg_creaturesOn)
            LogLine("detour pump SKIPPED by ini ([creatures] enabled=0)");
    }

    // 5c. FASE 6c (S94): the runtime GM-only patches - the S92/S93 byte
    //     fixes applied IN MEMORY so they exist only in the GM's client.
    //     Runs after the module wait (EntitiesMP.dll is mapped) and long
    //     before any room/stage/dialog can use these code paths.
    {
        int nRt = RixRuntimePatchesApply();
        LogLine("RiXGM %s fase9 ready. buddy_orig=0x%08X chatHook=%d "
                "prefix=%s detours=%d/%d lobbyFn=%d roomFn=%d creatureApi=%d "
                "pump=%d kickOp64=%d rt=%d/%d autoLimit3=%d eternal=%d "
                "(pcm=0x%08X cprintf=0x%08X)",
            RIXGM_VERSION, (DWORD)g_hBuddyOrig, (int)g_bHookInstalled,
            cfg_prefix,
            (int)g_detLobby.installed + (int)g_detRoom.installed +
            (int)g_detPump.installed, 3,
            (int)g_bLobbyFnVerified, (int)g_bRoomFnVerified,
            (int)g_bCreatureApiReady, (int)g_detPump.installed,
            (int)g_bKickFnVerified, nRt, kRtPatchCount,
            (int)cfg_rtAutoLimit3, (int)cfg_creatureEternal,
            (DWORD)g_pfnPrintChatMessage, (DWORD)g_pfnCPrintF);
        LogLine("fase9: vida perpetua en invocaciones (S98 fix del 'se bug "
                "y se sale') + ids base 8000 documentados + stage_solo "
                "(iniciar stages de 2/3/4 jugadores) - todo SOLO este cliente");
    }

    // S88: baseline console snapshot right after init (before any /rix use)
    RixLogConsoleState("startup");

    if (cfg_announceOnLoad) SendInGameChat(cfg_announceText);

    // FASE 4 (S90): the GM panel - own thread, own window, own message loop.
    // Started AFTER the hooks so /rix panel and the send router are live
    // by the time the user can click anything.
    if (cfg_panelOn) RixPanelStart();
    else LogLine("panel disabled by RiXGM.ini [panel]");

    // 6. serve hotkeys forever
    HotkeyLoop();
    return 0;
}

// -----------------------------------------------------------------------------
// DllMain
// -----------------------------------------------------------------------------
BOOL APIENTRY DllMain(HINSTANCE hinst, DWORD reason, LPVOID lpReserved)
{
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinst);

        // until the real original is resolved, the thunk jumps to a null
        // stub (loaded in the init thread — never from DllMain)
        g_pfnOrigCreateBuddy2 = (FARPROC)NullStub_CreateBuddy2;

        // log + config live next to our DLL (inside Bin\)
        SetupLogPath();
        InitializeCriticalSection(&g_csLog);
        g_bCsLogInit = true;
        const char* dir = strrchr(g_szLogPath, '\\');
        char dirbuf[MAX_PATH] = ".";
        if (dir) {
            size_t n = (size_t)(dir - g_szLogPath);
            if (n >= sizeof(dirbuf)) n = sizeof(dirbuf)-1;
            memcpy(dirbuf, g_szLogPath, n); dirbuf[n] = 0;
        }
        LoadConfig(dirbuf);
        LogLine("---- RiXGM %s loading (buddy2 slot) ----", RIXGM_VERSION);

        // S84: the integrity exit-guard MUST go in HERE (DllMain) — the
        // rix.exe self-checks run from the exe entry point (WinMain) onward,
        // which is strictly AFTER all DllMains. Installing at DllMain time
        // guarantees we are first. VirtualProtect on the already-resolved
        // IAT is the same mechanism Raiber uses; the exe IAT is fully bound
        // before any dependency DllMain runs.
        if (cfg_exitGuard) {
            g_bExitGuardOn = InstallExitGuards();
        } else {
            LogLine("exit-guard disabled by RiXGM.ini [integrity]");
        }

        // S85: patch the baked Buddy2.dll expected-MD5 BEFORE the exe entry
        // point can run any integrity check (all 4 check sites are in the
        // broker-login layer, which runs long after all DllMains). Pure
        // kernel32 file I/O + an embedded MD5 — no loader-lock risk here.
        if (cfg_patchHash) {
            g_bHashPatched = PatchBuddy2ExpectedHash();
        } else {
            LogLine("hash-patch disabled by RiXGM.ini [integrity]");
        }

        if (cfg_enabled) {
            HANDLE h = CreateThread(NULL, 0, InitThread, NULL, 0, NULL);
            if (h) CloseHandle(h);
        } else {
            LogLine("disabled by RiXGM.ini");
        }
    }
    else if (reason == DLL_PROCESS_DETACH) {
        LogLine("---- RiXGM detach (process exiting: %s) ----",
                (lpReserved != NULL) ? "yes" : "no (FreeLibrary)");
        // FASE 4 (S90): stop the GUI thread first (PostThreadMessage is the
        // documented cross-thread way; GetMessage returns 0 for WM_QUIT).
        if (g_dwPanelThreadId)
            PostThreadMessageA(g_dwPanelThreadId, WM_QUIT, 0, 0);
        if (g_bHookInstalled) UnhookRixIat(kIAT_SendChatDataInGame, g_pfnOrigIatChat);
        RixRemoveDetour(&g_detLobby, "channel(op34)");   // FASE 3
        RixRemoveDetour(&g_detRoom,  "room(op71)");      // FASE 3
        RixRemoveDetour(&g_detPump,  "rxpump(heartbeat)"); // FASE 5 (S91)
        RixSgRemoveAll();            // FASE 10 (S100): stream guard off
        RixRuntimePatchesRestore();   // FASE 6c (S94): stock bytes back
        if (g_hBuddyOrig) FreeLibrary(g_hBuddyOrig);
        if (g_hPanelThread) { CloseHandle(g_hPanelThread); g_hPanelThread = NULL; }
        if (g_bCsSpawnInit) { DeleteCriticalSection(&g_csSpawnResult); g_bCsSpawnInit = false; }
        if (g_bCsLogInit) { DeleteCriticalSection(&g_csLog); g_bCsLogInit = false; }
    }
    return TRUE;   // NEVER fail: we are a load-bearing import of the game exe
}
