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
#define RIXGM_VERSION  "1.4-fase2c"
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

// --- thiscall helpers (x86) ----------------------------------------------------
typedef void (RIX_THISCALL *PFN_SendChatDataInGame)(void* self, char* text, int flag);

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
    RixPrintLocal("[RiXGM]", body);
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
    RixReply("respuestas LOCALES (solo tu pantalla); announce/macros SI se envian");
    RixReply("ej: %s echo hola | %s test | %s con | %s announce [EVENTO]",
             cfg_prefix, cfg_prefix, cfg_prefix, cfg_prefix);
    RixReply("macros y prefijo se editan en RiXGM.ini ([macros] [commands])");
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
    RixReply("prefijo=%s macros=%d/%d f7=VK%02d (%s)", cfg_prefix,
             RixMacrosInUse(), kMaxMacros, cfg_keyAnnounce,
             cfg_announceText);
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

    SendInGameChat("[RiXGM] [T3] TRANSMITIDA al campo (solo la ven los demas)");
    RixReply("[test] T3 TX enviada flag=%d - tu no la ves (diseno del motor)",
             (int)g_dwChatFlag);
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
    SendInGameChat(rest);      // raw text, no [RiXGM] prefix: it IS the notice
    if (cfg_echoLocal) RixPrintLocal("anuncio", rest);   // S87: GM sees the TX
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
    for (long k = 0; k < n; ++k) SendInGameChat(pEnd);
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
    SendInGameChat(g_macros[idx]);
    if (cfg_echoLocal) RixPrintLocal("macro", g_macros[idx]);  // S87 TX echo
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
    else if (cl.cmd[0] == 'm' && cl.cmd[1] >= '1' && cl.cmd[1] <= '9'
             && cl.cmd[2] == 0)
        RixCmdMacro((int)(cl.cmd[1] - '1'));
    else
        RixReply("comando desconocido \"%s\" - usa %s help", cl.cmd, cfg_prefix);

    return true;    // consumed: never forwarded, never broadcast
}

// -----------------------------------------------------------------------------
// Hotkey loop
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
    for (;;) {
        if (cfg_keyAnnounce && KeyPressedOnce(cfg_keyAnnounce, &latchAnnounce)) {
            LogLine("hotkey announce pressed");
            SendInGameChat(cfg_announceText);
            if (cfg_echoLocal) RixPrintLocal("anuncio", cfg_announceText);
        }
        Sleep(30);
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

    // 5. resolve the CNet instance the same way the game does
    //    (rix.exe:0x59739C: ecx = *(_pNetwork) + 0x119C)
    FARPROC ppNet = (FARPROC)GetProcAddress(hEng, kSym_pNetwork);
    if (ppNet) {
        void* pNet = *(void**)ppNet;         // the CNetworkLibrary instance
        if (pNet) {
            g_pCNetInstance = (void*)((BYTE*)pNet + 0x119C);
            LogLine("CNetworkLibrary=0x%08X -> CNet(+0x119C)=0x%08X",
                (DWORD)pNet, (DWORD)g_pCNetInstance);
        }
    }

    LogLine("RiXGM %s fase2 ready. buddy_orig=0x%08X chatHook=%d prefix=%s "
            "localPrint=%d (pcm=0x%08X cprintf=0x%08X)",
        RIXGM_VERSION, (DWORD)g_hBuddyOrig, (int)g_bHookInstalled, cfg_prefix,
        (int)(cfg_localPrint && g_pfnPrintChatMessage),
        (DWORD)g_pfnPrintChatMessage, (DWORD)g_pfnCPrintF);

    // S88: baseline console snapshot right after init (before any /rix use)
    RixLogConsoleState("startup");

    if (cfg_announceOnLoad) SendInGameChat(cfg_announceText);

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
        if (g_bHookInstalled) UnhookRixIat(kIAT_SendChatDataInGame, g_pfnOrigIatChat);
        if (g_hBuddyOrig) FreeLibrary(g_hBuddyOrig);
        if (g_bCsLogInit) { DeleteCriticalSection(&g_csLog); g_bCsLogInit = false; }
    }
    return TRUE;   // NEVER fail: we are a load-bearing import of the game exe
}
