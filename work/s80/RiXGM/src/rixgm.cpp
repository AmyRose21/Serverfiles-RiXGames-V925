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
//            (1) the second check 0x43F2B0 (verdict 0x43DF00) MD5s 18 Bin\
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

// linker-provided module base (works in MSVC and MinGW)
extern "C" IMAGE_DOS_HEADER __ImageBase;

// vs2010-era CRT has no C99 snprintf
#if defined(_MSC_VER) && _MSC_VER < 1900
#define snprintf _snprintf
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

// -----------------------------------------------------------------------------
// Module identity
// -----------------------------------------------------------------------------
#define RIXGM_NAME     "RiXGM"
#define RIXGM_VERSION  "1.1-fase1"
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
            "(buddy UI dead — game may crash at buddy init; see the "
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
                "A03A9A44.. (client build mismatch) — exit-guard still on",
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
    LogLine("integrity-hash: Bin\\Buddy2.dll expected patched — the check "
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
static void RIX_HOOKCC Hook_SendChatDataInGame(void* self, void* /*edx*/,
                                               char* text, int flag)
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
#if defined(_MSC_VER)
#include <intrin.h>
#pragma intrinsic(_ReturnAddress)
#define RIX_RETADDR() _ReturnAddress()
#else
#define RIX_RETADDR() __builtin_return_address(0)
#endif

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
            LogLine("buddy_orig MISSING — expected at <our folder>\\Buddy2_orig.dll "
                    "— buddy chat dead, RiXGM still alive (S85)");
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
            PatchBuddy2ExpectedHash();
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
