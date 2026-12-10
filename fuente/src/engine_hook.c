/* S107 - Engine.dll error export hooks (FatalError / WarningMessage /
 * InfoMessage) via 5-byte trampolines.
 *
 * Verified against the REAL retail Engine.dll (MD5 ae5791bceb213c43cbde13d3d3dd5261):
 *   ?FatalError@@YAXPBDZZ       RVA 0x31810  bytes 55 8b ec 6a ff ...
 *   ?WarningMessage@@YAXPBDZZ   RVA 0x31920  bytes 55 8b ec 6a ff ...
 *   ?InfoMessage@@YAXPBDZZ     RVA 0x319d0  bytes 55 8b ec 6a ff ...
 * The first 5 bytes are a clean instruction boundary (push ebp; mov ebp,esp;
 * push -1), so the trampoline re-executes them and jumps to orig+5.
 * A RWX page is allocated NEAR Engine.dll so the 5-byte E9 patch always fits
 * the rel32 range even if our DLL gets rebased far away.
 */
#include "common.h"

int  g_engineHooked = 0;
void* g_tramp_fatal = NULL;
void* g_tramp_warn  = NULL;
void* g_tramp_info  = NULL;

/* naked forwarders (hooks.S) */
extern void RxFatal_hook(void);
extern void RixWarning_hook(void);
extern void RixInfo_hook(void);

/* per-hook installation info */
typedef struct EngHook {
    const char* name;
    DWORD rva;
    void** trampSlot;
    void* handler;
    DWORD patchAddr;     /* runtime address of export */
    BYTE  orig[5];       /* original bytes for uninstall */
    int   installed;
} EngHook;

static EngHook g_hooks[3] = {
    { "FatalError",     0x31810, &g_tramp_fatal, (void*)&RxFatal_hook,   {0}, 0 },
    { "WarningMessage", 0x31920, &g_tramp_warn,  (void*)&RixWarning_hook, {0}, 0 },
    { "InfoMessage",    0x319d0, &g_tramp_info,  (void*)&RixInfo_hook,    {0}, 0 },
};

/* expected stolen prologue of every hooked export */
static const BYTE g_expect[5] = { 0x55, 0x8B, 0xEC, 0x6A, 0xFF };

static int ReadBytes(DWORD addr, BYTE* dst, int n)
{
    int i;
    for (i = 0; i < n; i++) {
        DWORD v = 0;
        if (!SafeReadDword((addr + i) & ~3u, &v)) return 0;
        dst[i] = (BYTE)((v >> (((addr + i) & 3) * 8)) & 0xFF);
    }
    return 1;
}

int EngineHook_TryInstall(void)
{
    int i;
    if (g_engineHooked) return 1;
    if (!g_cfg.hook_engine_exports) return 0;

    HMODULE eng = GetModuleHandleA("Engine.dll");
    if (!eng) return 0; /* not loaded yet; monitor thread retries */
    DWORD base = (DWORD)eng;

    /* 1. verify EVERY export still has the expected prologue */
    for (i = 0; i < 3; i++) {
        EngHook* h = &g_hooks[i];
        BYTE cur[5];
        h->patchAddr = base + h->rva;
        if (!ReadBytes(h->patchAddr, cur, 5)) {
            Log_Write("[engine] %s at %s: unreadable - no hook\r\n",
                      h->name, "Engine.dll");
            return 0;
        }
        if (memcmp(cur, g_expect, 5) != 0) {
            Log_Write("[engine] %s prologue mismatch at Engine.dll+0x%X "
                      "(%02X %02X %02X %02X %02X) - NOT hooking (build differs)\r\n",
                      h->name, h->rva, cur[0], cur[1], cur[2], cur[3], cur[4]);
            return 0;
        }
        memcpy(h->orig, cur, 5);
    }

    /* 2. RWX springboard page NEAR engine (within rel32 always) */
    BYTE* page = NULL;
    int attempt;
    for (attempt = 1; attempt < 8192 && !page; attempt++) {
        page = (BYTE*)VirtualAlloc((void*)(base - (DWORD)attempt * 0x10000), 0x1000,
                                   MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
    }
    if (!page) {
        Log_Write("[engine] could not allocate springboard near Engine.dll\r\n");
        return 0;
    }

    int off = 0;
    for (i = 0; i < 3; i++) {
        EngHook* h = &g_hooks[i];

        /* 2a. trampoline: stolen prologue + absolute jmp to orig+5 */
        BYTE* tramp = page + off; off += 16;
        memcpy(tramp, g_expect, 5);
        tramp[5] = 0x68; *(DWORD*)(tramp + 6) = h->patchAddr + 5; tramp[10] = 0xC3;

        /* 2b. springboard: absolute jmp to our naked handler */
        BYTE* spring = page + off; off += 16;
        spring[0] = 0x68; *(DWORD*)(spring + 1) = (DWORD)h->handler; spring[5] = 0xC3;

        /* 2c. patch the export with E9 rel32 -> springboard */
        DWORD rel = (DWORD)spring - (h->patchAddr + 5);
        BYTE patch[5];
        patch[0] = 0xE9;
        *(DWORD*)(patch + 1) = rel;
        DWORD oldProt = 0;
        if (!VirtualProtect((void*)h->patchAddr, 5, PAGE_READWRITE, &oldProt)) {
            Log_Write("[engine] VirtualProtect failed on %s\r\n", h->name);
            continue;
        }
        memcpy((void*)h->patchAddr, patch, 5);
        DWORD tmpProt;
        VirtualProtect((void*)h->patchAddr, 5, oldProt, &tmpProt);
        FlushInstructionCache(GetCurrentProcess(), (void*)h->patchAddr, 5);

        *h->trampSlot = tramp;
        h->installed = 1;
        Log_Write("[engine] %s hooked at Engine.dll+0x%X "
                  "(tramp %p, spring %p)\r\n",
                  h->name, h->rva, tramp, spring);
    }
    g_engineHooked = 1;
    Log_Write("[engine] hooks installed - engine FatalError/Warning/Info "
              "now report to RixErrorPop\r\n");
    return 1;
}

void EngineHook_Uninstall(void)
{
    int i;
    for (i = 0; i < 3; i++) {
        EngHook* h = &g_hooks[i];
        if (!h->installed) continue;
        DWORD oldProt = 0;
        if (VirtualProtect((void*)h->patchAddr, 5, PAGE_READWRITE, &oldProt)) {
            memcpy((void*)h->patchAddr, h->orig, 5);
            DWORD tmp;
            VirtualProtect((void*)h->patchAddr, 5, oldProt, &tmp);
            FlushInstructionCache(GetCurrentProcess(), (void*)h->patchAddr, 5);
            h->installed = 0;
        }
    }
    g_engineHooked = 0;
}

/* ---------------- C helpers called by the naked forwarders ---------------- */

static void BuildEnginePopup(const char* kind, const char* text, DWORD caller)
{
    char report[1400];
    char where[80];
    Mods_Refresh();
    Mods_FormatAddr(where, sizeof(where), caller);
    _snprintf(report, sizeof(report),
        "ENGINE %s CAUGHT BY RIXERRORPOP " RIX_VERSION "\r\n"
        "Message:\r\n%s\r\n\r\n"
        "Raised from: %s\r\n"
        "---\r\n"
        "The game's own error box follows this one.\r\n"
        "Fatal errors close the game after you press OK.\r\n"
        "Report also appended to " RIX_LOG_NAME ".\r\n",
        kind, text, where);
    Log_Write("--- ENGINE %s ---\r\n%s\r\n", kind, report);
    char title[128];
    _snprintf(title, sizeof(title), RIX_TITLE " - ENGINE %s", kind);
    ShowPopupText(title, report);
    if (g_cfg.copy_clipboard) CopyToClipboard(report);
}

void RixOnFatal(const char* fmt, va_list ap)
{
    char text[1024];
    if (!SafeReadable(fmt, 1)) /* fmt pointer readable? */
        _snprintf(text, sizeof(text), "(bad format pointer %p)", fmt);
    else {
        va_list ap2 = ap; /* _vsnprintf consumes ap; copy first */
        _vsnprintf(text, sizeof(text) - 1, fmt, ap2);
        text[sizeof(text) - 1] = 0;
    }
    if (InterlockedExchange(&g_busy, 1) != 0) return; /* reentrancy */
    Log_Write("[ENGINE FatalError] %s\r\n", text);
    Dump_Write(NULL, "engine FatalError"); /* S108: state snapshot */
    if (g_cfg.show_fatal) {
        DWORD caller = (DWORD)__builtin_return_address(0);
        BuildEnginePopup("FatalError", text, caller);
    }
    InterlockedExchange(&g_busy, 0);
}

void RixOnWarning(const char* fmt, va_list ap)
{
    char text[600];
    if (!SafeReadable(fmt, 1))
        _snprintf(text, sizeof(text), "(bad format pointer %p)", fmt);
    else {
        va_list ap2 = ap;
        _vsnprintf(text, sizeof(text) - 1, fmt, ap2);
        text[sizeof(text) - 1] = 0;
    }
    Log_Write("[ENGINE Warning] %s\r\n", text);
    if (g_cfg.show_warnings) {
        if (InterlockedExchange(&g_busy, 1) != 0) return;
        DWORD caller = (DWORD)__builtin_return_address(0);
        BuildEnginePopup("Warning", text, caller);
        InterlockedExchange(&g_busy, 0);
    }
}

void RixOnInfo(const char* fmt, va_list ap)
{
    char text[600];
    if (!SafeReadable(fmt, 1))
        _snprintf(text, sizeof(text), "(bad format pointer %p)", fmt);
    else {
        va_list ap2 = ap;
        _vsnprintf(text, sizeof(text) - 1, fmt, ap2);
        text[sizeof(text) - 1] = 0;
    }
    Log_Write("[ENGINE Info] %s\r\n", text);
    if (g_cfg.show_infos) {
        if (InterlockedExchange(&g_busy, 1) != 0) return;
        DWORD caller = (DWORD)__builtin_return_address(0);
        BuildEnginePopup("Info", text, caller);
        InterlockedExchange(&g_busy, 0);
    }
}
