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

#include <windows.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>

// linker-provided module base (works in MSVC and MinGW)
extern "C" IMAGE_DOS_HEADER __ImageBase;

// vs2010-era CRT has no C99 snprintf
#if defined(_MSC_VER) && _MSC_VER < 1900
#define snprintf _snprintf
#endif

// __thiscall on free functions: MSVC keyword, MinGW attribute
#if defined(_MSC_VER)
#define RIX_THISCALL __thiscall
#else
#define RIX_THISCALL __attribute__((thiscall))
#endif

// -----------------------------------------------------------------------------
// Module identity
// -----------------------------------------------------------------------------
#define RIXGM_NAME     "RiXGM"
#define RIXGM_VERSION  "1.0-fase1"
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

// --- thiscall helpers (x86) ----------------------------------------------------
typedef void (RIX_THISCALL *PFN_SendChatDataInGame)(void* self, char* text, int flag);

// -----------------------------------------------------------------------------
// Globals
// -----------------------------------------------------------------------------
static HMODULE g_hEngineDll     = NULL;
static HMODULE g_hEntitiesDll   = NULL;
static HMODULE g_hBuddyOrig     = NULL;
static FARPROC g_pfnOrigCreateBuddy2 = NULL;
static PFN_SendChatDataInGame g_pfnSendChatDataInGame = NULL;
static void*    g_pCNetInstance = NULL;       // captured CNet (base+0x119C)
static DWORD    g_dwEngineBase = 0, g_dwEngineSize = 0;
static bool     g_bHookInstalled = false;
static FARPROC  g_pfnOrigIatChat = NULL;      // original IAT content
static CRITICAL_SECTION g_csLog;
static bool     g_bCsLogInit = false;

// Configuration (RiXGM.ini)
static bool  cfg_enabled      = true;
static bool  cfg_log          = true;
static bool  cfg_hookInGame   = true;   // hook SendChatDataInGame
static bool  cfg_announceOnLoad = false;
static DWORD cfg_keyAnnounce  = VK_F7;   // announce/test key
static char  cfg_announceText[128] = "[RiXGM] modo GM activo";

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

#if defined(_MSC_VER) && defined(_M_IX86)
extern "C" __declspec(naked) void CreateBuddy2()
{
    __asm jmp dword ptr [g_pfnOrigCreateBuddy2]
}
#elif !defined(RIXGM_NO_CODE_CREATEBUDDY2)
// Non-MSVC build path WITHOUT the forwarder .def: a code fallback that calls
// the original with the one argument rix.exe pushes (see call site note).
// When building with RiXGM-fwd.def (loader-native forwarder), define
// RIXGM_NO_CODE_CREATEBUDDY2 to avoid a duplicate export.
extern "C" void CreateBuddy2()
{
    typedef void* (__stdcall *PFN1)(void*);
    if (g_pfnOrigCreateBuddy2) ((PFN1)g_pfnOrigCreateBuddy2)(0);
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
// FASE 1 hook: CNet::SendChatDataInGame(char* text, int flag)
// In-match room chat. Pass-through + logging + CNet 'this' capture.
// The captured instance lets later phases call the ORIGINAL function for
// synthesized GM chat (hotkeys), exactly like the game itself does.
// -----------------------------------------------------------------------------
static void RIX_THISCALL Hook_SendChatDataInGame(void* self, char* text, int flag)
{
    if (g_pCNetInstance == NULL) g_pCNetInstance = self;   // capture (learn)
    if (text && text[0]) {
        // log plain ASCII chat, clip long strings
        char buf[160]; size_t i = 0;
        for (; text[i] && i < sizeof(buf)-1; ++i) {
            buf[i] = (text[i] >= 0x20 && text[i] < 0x7F) ? text[i] : '?';
        }
        buf[i] = 0;
        LogLine("ingame-chat flag=%d len=%d text=\"%s\" cnet=0x%08X",
                flag, (int)strlen(text), buf, (DWORD)self);
    }
    g_pfnSendChatDataInGame(self, text, flag);              // pass-through
}

// -----------------------------------------------------------------------------
// Synthesized GM chat (FASE 3 target: lobby path; FASE 1 uses in-game path)
// -----------------------------------------------------------------------------
static void SendInGameChat(const char* msg)
{
    if (!g_pfnSendChatDataInGame || !g_pCNetInstance) {
        LogLine("send-chat skipped: cnet/func not ready yet");
        return;
    }
    __try {
        g_pfnSendChatDataInGame(g_pCNetInstance, (char*)msg, 0);
        LogLine("send-chat ok: \"%s\"", msg);
    } __except(EXCEPTION_EXECUTE_HANDLER) {
        LogLine("send-chat SEH exception (ignored)");
    }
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
        }
        Sleep(30);
    }
}

// -----------------------------------------------------------------------------
// Configuration
// -----------------------------------------------------------------------------
static void LoadConfig(const char* dir)
{
    char ini[MAX_PATH];
    snprintf(ini, sizeof(ini), "%s\\%s", dir, RIXGM_INI);
    ini[sizeof(ini)-1] = 0;
    char buf[256];
    cfg_enabled   = GetPrivateProfileIntA("RiXGM", "enabled", 1, ini) != 0;
    cfg_log       = GetPrivateProfileIntA("RiXGM", "log", 1, ini) != 0;
    cfg_hookInGame= GetPrivateProfileIntA("chat", "hook_ingame", 1, ini) != 0;
    cfg_announceOnLoad = GetPrivateProfileIntA("RiXGM", "announce_on_load", 0, ini) != 0;
    cfg_keyAnnounce = GetPrivateProfileIntA("keys", "announce", VK_F7, ini);
    GetPrivateProfileStringA("messages", "announce_text",
        "[RiXGM] modo GM activo", buf, sizeof(buf), ini);
    strncpy(cfg_announceText, buf, sizeof(cfg_announceText)-1);
    cfg_announceText[sizeof(cfg_announceText)-1] = 0;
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
    g_hBuddyOrig = LoadLibraryA(BUDDY_ORIG_DLL);
    if (g_hBuddyOrig) {
        g_pfnOrigCreateBuddy2 = GetProcAddress(g_hBuddyOrig, "CreateBuddy2");
        LogLine("buddy_orig loaded: CreateBuddy2=0x%08X",
                (DWORD)g_pfnOrigCreateBuddy2);
    } else {
        LogLine("buddy_orig MISSING (rename the original Buddy2.dll to "
                "Buddy2_orig.dll) — buddy chat dead, RiXGM still alive");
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
        LogLine("note: host base 0x%08X (mapped base is 0x%08X) — "
                "IAT absolute VAs will be rebased", (DWORD)hRix, kRixImageBase);
    }
    LogLine("host rix.exe base=0x%08X size=0x%X engine=0x%08X-0x%08X",
        (DWORD)hRix, nt->OptionalHeader.SizeOfImage,
        g_dwEngineBase, g_dwEngineBase + g_dwEngineSize);

    // 3. resolve the GM API table by NAME (version-safe)
    struct { const char* name; FARPROC* slot; } api[] = {
        { kSymSendChatDataInGame, (FARPROC*)&g_pfnSendChatDataInGame },
        { kSymSendChat,           NULL },  // logged, used in FASE 3
        { kSymCTStringFromChar,   NULL },
        { kSymCTStringDtor,       NULL },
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

    LogLine("RiXGM %s fase1 ready. buddy_orig=0x%08X chatHook=%d",
        RIXGM_VERSION, (DWORD)g_hBuddyOrig, (int)g_bHookInstalled);

    if (cfg_announceOnLoad) SendInGameChat(cfg_announceText);

    // 6. serve hotkeys forever
    HotkeyLoop();
    return 0;
}

// -----------------------------------------------------------------------------
// DllMain
// -----------------------------------------------------------------------------
BOOL APIENTRY DllMain(HINSTANCE hinst, DWORD reason, LPVOID)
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

        if (cfg_enabled) {
            HANDLE h = CreateThread(NULL, 0, InitThread, NULL, 0, NULL);
            if (h) CloseHandle(h);
        } else {
            LogLine("disabled by RiXGM.ini");
        }
    }
    else if (reason == DLL_PROCESS_DETACH) {
        if (g_bHookInstalled) UnhookRixIat(kIAT_SendChatDataInGame, g_pfnOrigIatChat);
        if (g_hBuddyOrig) FreeLibrary(g_hBuddyOrig);
        if (g_bCsLogInit) { DeleteCriticalSection(&g_csLog); g_bCsLogInit = false; }
    }
    return TRUE;   // NEVER fail: we are a load-bearing import of the game exe
}
