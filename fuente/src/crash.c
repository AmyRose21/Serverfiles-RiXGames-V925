/* S109 - native crash catching v3.
 *
 * Layers:
 *  1. VEH (first-chance): logs every exception with module+offset.
 *     - S109 NEW: 0xC0000374 (HEAP CORRUPTION) and 0xC0000409 (STACK BUFFER
 *       OVERRUN / fail-fast raise) are captured at FIRST CHANCE with the full
 *       report + popup. Why: Windows kills the process with __fastfail right
 *       after the first-chance pass for these codes - the unhandled filter
 *       NEVER runs. Field proven by the 2026-12-09 RixErrorPop.log: last line
 *       was the 0xC0000374 first-chance, then the process died with NO
 *       unhandled report, NO exit-hook log (fast-fail skips DLL detach too).
 *     - S109 NEW: AV targets on 64K boundaries are annotated as engine
 *       demand-paging (normal Serious Engine streaming pattern, hundreds per
 *       session, all handled by the engine's own SEH - NOT the killer).
 *  2. Unhandled filter: full report + popup + one-shot dump for everything
 *     that reaches second chance. Uses a STATIC buffer (no HeapAlloc: some
 *     crashes arrive with the heap already unusable) and writes the full
 *     report via Log_RawLine (Log_Write caps at 2048 bytes).
 *  3. Filter replacement block (the game/BugTrap cannot silence us).
 *
 * Popup threading for the fail-fast codes: the crashing thread usually sits
 * INSIDE ntdll heap code holding a heap lock, so calling MessageBoxA from it
 * risks a deadlock. Instead the popup is shown by a STANDBY THREAD created at
 * install time (its loader/CRT initialization happened long before the
 * crash); waking it costs one SetEvent (zero allocations). The crashing
 * thread then waits (bounded, popup_wait_secs) on the done event before it
 * lets Windows kill the process. If the popup path deadlocks anyway, the
 * wait times out and the game dies exactly like before - never worse.
 * Everything on the crashing thread is allocation-free by construction:
 * CreateFileA/WriteFile logging, VirtualQuery guarded reads, _snprintf into
 * static buffers, and a freshness-gated module table (no
 * CreateToolhelp32Snapshot at crash time).
 */
#include "common.h"

RixRingEntry g_ring[RIX_RING_SIZE];
volatile int g_ringPos = 0;
void* g_prevFilter = NULL;
static void* g_veh = NULL;
static void* g_realSUEF = NULL;

/* S109: static report storage (allocation-free fatal path) */
static char g_fatalText[RIX_MAX_REPORT];
static char g_fatalTitle[160];

/* S109: first-chance fatal plumbing */
HANDLE g_fcDoneEvent = NULL;          /* manual-reset, shared with exit_hook */
static HANDLE g_fcWake = NULL;         /* auto-reset: wakes the standby thread */
static HANDLE g_fcThread = NULL;
static volatile LONG g_fcPending = 0;
static PEXCEPTION_POINTERS g_fcEp = NULL;
static DWORD g_fcTid = 0;

/* rate limiting for VEH logging */
#define RL_SLOTS 256
typedef struct RlSlot { DWORD key; DWORD count; } RlSlot;
static RlSlot g_rl[RL_SLOTS];
volatile DWORD g_firstChanceCount = 0;
volatile LONG g_nativePopups = 0;

/* ---------------- exception code names ---------------- */
static const char* CodeName(DWORD c)
{
    switch (c) {
    case 0xC0000005: return "ACCESS_VIOLATION";
    case 0xC000001D: return "ILLEGAL_INSTRUCTION";
    case 0xC0000025: return "NONCONTINUABLE_EXCEPTION";
    case 0xC000008C: return "ARRAY_BOUNDS_EXCEEDED";
    case 0xC0000094: return "INT_DIVIDE_BY_ZERO";
    case 0xC0000095: return "INT_OVERFLOW";
    case 0xC00000FD: return "STACK_OVERFLOW";
    case 0xC0000135: return "DLL_NOT_FOUND";
    case 0xC0000139: return "ENTRYPOINT_NOT_FOUND";
    case 0xC0000142: return "DLL_INITIALIZE_FAILED";
    case 0xC0000374: return "HEAP_CORRUPTION";
    case 0xC0000409: return "STACK_BUFFER_OVERRUN/FASTFAIL";
    case 0xC000041D: return "FATAL_USER_CALLBACK_EXCEPTION";
    case 0xC0000417: return "INVALID_USER_BUFFER";
    case 0xC0000420: return "ASSERTION_FAILURE";
    case 0xC0000006: return "IN_PAGE_ERROR";
    case 0xC0000017: return "NO_MEMORY";
    case 0xC0000096: return "PRIVILEGED_INSTRUCTION";
    case 0xC0000193: return "REG_NAT_CONSUMPTION";
    case 0xE06D7363: return "MSVC_CPP_EXCEPTION (C++ throw)";
    case 0xE0434F4D: return ".NET_CLR_EXCEPTION";
    case 0x80000003: return "BREAKPOINT";
    default: return NULL;
    }
}

static int RateLimited(DWORD code, DWORD addr)
{
    DWORD key = (code & 0xFFFF) ^ (addr >> 2);
    int idx = key & (RL_SLOTS - 1);
    if (g_rl[idx].key != key) { g_rl[idx].key = key; g_rl[idx].count = 0; }
    g_rl[idx].count++;
    if (g_rl[idx].count <= 3) return 0;               /* first 3: log */
    g_firstChanceCount++;
    if (g_firstChanceCount < 500) return 1;            /* then suppress */
    return (g_firstChanceCount % 100 == 0) ? 0 : 1;   /* every 100th */
}

/* try to decode MSVC C++ exception thrown text (ThrowF_t throws char*) */
static void DecodeCppThrow(PEXCEPTION_RECORD er, char* out, int cch)
{
    out[0] = 0;
    char guess[240];
    if (!er || er->NumberParameters < 3) return;
    if (er->ExceptionInformation[0] != 0x19930520) return;
    DWORD objPtr = er->ExceptionInformation[2];
    if (!objPtr) return;
    /* heuristic 1: object pointer is the char* value itself */
    if (ProbeStr(guess, (void*)objPtr, sizeof(guess))) {
        _snprintf(out, cch, "C++ throw text (direct): %s", guess);
        return;
    }
    /* heuristic 2: dereference once, then probe */
    DWORD p = 0;
    if (SafeReadDword(objPtr, &p) && p && ProbeStr(guess, (void*)p, sizeof(guess))) {
        _snprintf(out, cch, "C++ throw text (deref): %s", guess);
    }
}

/* ---------------- ring buffer ---------------- */
static void RingPush(DWORD code, DWORD addr, const char* extra)
{
    int idx = g_ringPos;
    g_ringPos = (idx + 1) % RIX_RING_SIZE;
    RixRingEntry* e = &g_ring[idx];
    e->code = code;
    e->addr = addr;
    e->tid = GetCurrentThreadId();
    e->tick = GetTickCount();
    Mods_FormatAddr(e->where, sizeof(e->where), addr);
    _snprintf(e->extra, sizeof(e->extra), "%s", extra ? extra : "");
}

/* S108: any first-chance exception within the last ms milliseconds? */
int Ring_RecentWithin(DWORD ms)
{
    DWORD now = GetTickCount();
    int i;
    for (i = 0; i < RIX_RING_SIZE; i++) {
        RixRingEntry* e = &g_ring[i];
        if (!e->code) continue;
        if (now - e->tick <= ms) return 1;
    }
    return 0;
}

/* ============ S109: first-chance fatal capture ============ */

static int IsFailFastFatal(DWORD code)
{
    return code == 0xC0000374 /* STATUS_HEAP_CORRUPTION */
        || code == 0xC0000409; /* STATUS_STACK_BUFFER_OVERRUN incl. RaiseFailFastException */
}

/* Standby popup thread. Created at install time so its loader + CRT thread
 * initialization happened long before any crash; waking it is a zero-cost
 * SetEvent. Shows the popup FIRST (the user's whole point), then clipboard,
 * then the one-shot minidump - so even if the dump deadlocks inside a
 * corrupted heap, the popup was already on screen and the log was written. */
static DWORD WINAPI FatalPopupThread(void* param)
{
    (void)param;
    for (;;) {
        if (WaitForSingleObject(g_fcWake, INFINITE) != WAIT_OBJECT_0) continue;
        /* pending flag 1 -> 0 means this wake was a real fatal request */
        if (InterlockedCompareExchange(&g_fcPending, 0, 1) != 1) continue;
        g_lastPopupTick = GetTickCount();
        g_inPopup = 1;
        ShowPopupText(g_fatalTitle, g_fatalText);
        g_inPopup = 0;
        if (g_cfg.copy_clipboard) CopyToClipboard(g_fatalText);
        Dump_WriteTid(g_fcEp, "first-chance fatal (standby thread)", g_fcTid);
        SetEvent(g_fcDoneEvent);
    }
    return 0;
}

/* The crashing thread runs this - EVERY call here must be allocation-free. */
static void FatalFirstChance(PEXCEPTION_POINTERS ep, DWORD code)
{
    char where[80];
    const char* reason;

    if (InterlockedExchange(&g_busy, 1) == 1)
        return; /* already reporting (re-entry or another thread got here) */

    InterlockedIncrement(&g_nativePopups);
    g_fcEp = ep;
    g_fcTid = GetCurrentThreadId();
    Mods_FormatAddr(where, sizeof(where), (DWORD)ep->ExceptionRecord->ExceptionAddress);

    _snprintf(g_fatalTitle, sizeof(g_fatalTitle),
              RIX_TITLE " - FATAL 0x%08X %s", code,
              code == 0xC0000374 ? "(CORRUPCION DE HEAP)"
                                 : "(STACK OVERRUN/FAIL-FAST)");
    if (code == 0xC0000374)
        reason = "CORRUPCION DE HEAP (0xC0000374) detectada por ntdll.\r\n"
                 "Windows va a matar el juego INMEDIATAMENTE despues de esta\r\n"
                 "notificacion (fail-fast: no hay segunda oportunidad).\r\n"
                 "Este popup + RixErrorPop.log + RakionCrash.dmp son TODO lo\r\n"
                 "que se puede ver del error. La pila abajo delata QUIEN\r\n"
                 "corrompio la memoria del heap (mira las lineas s#NN).";
    else
        reason = "STACK BUFFER OVERRUN / FAIL-FAST (0xC0000409).\r\n"
                 "Igual que la corrupcion de heap: el proceso muere apenas\r\n"
                 "pase esta notificacion. Reporte capturado a primera oportunidad.";

    Log_Write("[FATAL-FC] 0x%08X at %s tid=%lu - fail-fast inminente: para este "
              "codigo Windows NUNCA llama al filtro de excepciones. Capturando "
              "el reporte COMPLETO ahora (unica oportunidad).\r\n",
              code, where, g_fcTid);

    Crash_BuildReport(g_fatalText, RIX_MAX_REPORT, ep, reason);

    /* full text via Log_RawLine: Log_Write would truncate at 2048 bytes */
    Log_RawLine("--- CRASH REPORT (first-chance fatal) begin ---\r\n");
    Log_RawLine(g_fatalText);
    Log_RawLine("\r\n--- CRASH REPORT (first-chance fatal) end ---\r\n");

    if (g_cfg.popup_heap_fatal) {
        if (g_fcThread && g_fcWake && g_fcDoneEvent && PopupGate_Allow(code)) {
            InterlockedExchange(&g_fcPending, 1);
            ResetEvent(g_fcDoneEvent);
            SetEvent(g_fcWake);
            DWORD w = WaitForSingleObject(
                g_fcDoneEvent, (DWORD)g_cfg.popup_wait_secs * 1000);
            Log_Write("[FATAL-FC] popup+portapapeles+dump %s (wait=0x%lX)\r\n",
                      w == WAIT_OBJECT_0 ? "completos"
                                         : "se agoto el tiempo de espera",
                      (unsigned long)w);
        } else {
            /* standby thread missing (crash before install finished):
             * last resort - direct popup on the crashing thread. */
            Log_Write("[FATAL-FC] hilo en espera no disponible: popup directo\r\n");
            g_lastPopupTick = GetTickCount();
            g_inPopup = 1;
            ShowPopupText(g_fatalTitle, g_fatalText);
            g_inPopup = 0;
        }
    }
    /* g_busy stays 1 on purpose: the process is dying, nothing else may
     * pop up or rebuild this buffer while the user reads the popup. */
}

/* ---------------- VEH ---------------- */
static LONG CALLBACK RixVeh(PEXCEPTION_POINTERS ep)
{
    PEXCEPTION_RECORD er = ep->ExceptionRecord;
    DWORD code = er->ExceptionCode;
    DWORD addr = (DWORD)er->ExceptionAddress;

    /* do not log thread-name debugger events */
    if (code == 0x406D1388) return EXCEPTION_CONTINUE_SEARCH;

    /* S109: the codes Windows fast-fails on get the full capture NOW */
    if (IsFailFastFatal(code)) {
        RingPush(code, addr, "");
        FatalFirstChance(ep, code);
        return EXCEPTION_CONTINUE_SEARCH;
    }

    char extra[260];
    extra[0] = 0;
    if (code == 0xE06D7363) DecodeCppThrow(er, extra, sizeof(extra));

    RingPush(code, addr, extra);

    if (g_cfg.log_first_chance && !RateLimited(code, addr)) {
        char where[80];
        Mods_FormatAddr(where, sizeof(where), addr);
        Log_Write("[first-chance] code=0x%08X (%s) at %s tid=%lu%s%s%s\r\n",
                  code, CodeName(code) ? CodeName(code) : "unknown",
                  where, GetCurrentThreadId(),
                  extra[0] ? " | " : "", extra, "");
        if (code == 0xC0000005 && er->NumberParameters >= 2) {
            const char* mode = er->ExceptionInformation[0] == 0 ? "READ"
                              : er->ExceptionInformation[0] == 1 ? "WRITE"
                              : er->ExceptionInformation[0] == 8 ? "DEP" : "?";
            DWORD target = er->ExceptionInformation[1];
            Log_Write("[first-chance] AV type=%s target=0x%08X%s\r\n",
                      mode, target,
                      (target & 0xFFFF) == 0
                        ? "  [borde de pagina 64K: demand-paging del engine "
                          "- NORMAL, el engine la maneja]"
                        : "");
        }
    }
    return EXCEPTION_CONTINUE_SEARCH; /* never disturb the game's own handling */
}

/* ---------------- unhandled filter ---------------- */
static LONG CALLBACK RixUnhandled(PEXCEPTION_POINTERS ep)
{
    if (InterlockedExchange(&g_busy, 1) == 1)
        return EXCEPTION_CONTINUE_SEARCH; /* recursion: give up quietly */

    Dump_Write(ep, "excepcion no manejada"); /* dump BEFORE anything */

    int len = Crash_BuildReport(g_fatalText, RIX_MAX_REPORT, ep,
                                "UNHANDLED EXCEPTION - the game is about to die");
    Log_RawLine("--- CRASH REPORT (unhandled exception) begin ---\r\n");
    Log_RawLine(g_fatalText);
    Log_RawLine("\r\n--- CRASH REPORT (unhandled exception) end ---\r\n");

    if (g_cfg.show_native && len > 0 &&
        PopupGate_Allow((DWORD)ep->ExceptionRecord->ExceptionAddress)) {
        InterlockedIncrement(&g_nativePopups);
        ShowPopupText(RIX_TITLE " - GAME CRASH", g_fatalText);
        if (g_cfg.copy_clipboard && len > 0) CopyToClipboard(g_fatalText);
    }
    InterlockedExchange(&g_busy, 0);
    /* CONTINUE_SEARCH: engine SEH / WER still run -> MonitorRix .dmp intact */
    return EXCEPTION_CONTINUE_SEARCH;
}

/* SetUnhandledExceptionFilter stub: keeps our filter installed while
 * remembering whatever the game wanted to install. */
static LPTOP_LEVEL_EXCEPTION_FILTER WINAPI RixSUEFStub(LPTOP_LEVEL_EXCEPTION_FILTER f)
{
    if (f && f != (LPTOP_LEVEL_EXCEPTION_FILTER)&RixUnhandled) {
        g_prevFilter = f;
        char where[80];
        Mods_FormatAddr(where, sizeof(where), (DWORD)__builtin_return_address(0));
        Log_Write("[filter] someone tried to install its own unhandled filter "
                  "(%p, caller %s) - captured, RixErrorPop stays active\r\n", f, where);
    }
    return (LPTOP_LEVEL_EXCEPTION_FILTER)&RixUnhandled;
}

void Crash_Reassert(void)
{
    if (g_realSUEF) {
        typedef LPTOP_LEVEL_EXCEPTION_FILTER (WINAPI* fnSUEF)(LPTOP_LEVEL_EXCEPTION_FILTER);
        ((fnSUEF)g_realSUEF)((LPTOP_LEVEL_EXCEPTION_FILTER)&RixUnhandled);
    }
}

void Crash_Install(void)
{
    DWORD tid = 0;
    g_veh = AddVectoredExceptionHandler(1, &RixVeh);

    /* S109: standby popup thread + its events, BEFORE anything can crash.
     * g_fcDoneEvent is manual-reset so BOTH the crashing thread and the
     * exit hooks can wait on it at the same time. */
    g_fcWake = CreateEventA(NULL, FALSE, FALSE, NULL);   /* auto-reset   */
    g_fcDoneEvent = CreateEventA(NULL, TRUE, FALSE, NULL); /* manual-reset */
    if (g_fcWake && g_fcDoneEvent) {
        g_fcThread = CreateThread(NULL, 0x8000, FatalPopupThread, NULL, 0, &tid);
        if (g_fcThread) {
            Log_Write("[fatal-fc] hilo de popup en espera listo (tid=%lu) - "
                      "corrupcion de heap mostrara popup a primera oportunidad\r\n",
                      tid);
        } else {
            Log_Write("[fatal-fc] CreateThread fallo (err=%d) - popup de "
                      "respaldo directo\r\n", GetLastError());
        }
    } else {
        Log_Write("[fatal-fc] eventos no creados (err=%d) - popup de "
                  "respaldo directo\r\n", GetLastError());
    }

    HMODULE k = GetModuleHandleA("kernel32.dll");
    g_realSUEF = (void*)GetProcAddress(k, "SetUnhandledExceptionFilter");
    typedef LPTOP_LEVEL_EXCEPTION_FILTER (WINAPI* fnSUEF)(LPTOP_LEVEL_EXCEPTION_FILTER);
    g_prevFilter = ((fnSUEF)g_realSUEF)(&RixUnhandled);
    if (g_cfg.block_filter_replace) {
        int n = IatHookAll("kernel32.dll", "SetUnhandledExceptionFilter",
                           (void*)&RixSUEFStub, g_realSUEF, "SUEF-block");
        Log_Write("[filter] unhandled filter installed; SUEF blocked in %d modules\r\n", n);
    } else {
        Log_Write("[filter] unhandled filter installed (no block)\r\n");
    }
}

void Crash_Uninstall(void)
{
    if (g_veh) { RemoveVectoredExceptionHandler(g_veh); g_veh = NULL; }
    if (g_realSUEF) {
        typedef LPTOP_LEVEL_EXCEPTION_FILTER (WINAPI* fnSUEF)(LPTOP_LEVEL_EXCEPTION_FILTER);
        ((fnSUEF)g_realSUEF)((LPTOP_LEVEL_EXCEPTION_FILTER)g_prevFilter);
    }
}

/* ---------------- report builder ---------------- */
static void GetStackBounds(DWORD* lo, DWORD* hi)
{
    DWORD teb = 0;
    __asm__ volatile("mov %%fs:0x18, %0" : "=r"(teb));
    /* NT_TIB: +4 StackBase (top), +8 StackLimit (bottom) */
    DWORD b1 = 0, b2 = 0;
    if (teb && SafeReadDword(teb + 4, &b1) && SafeReadDword(teb + 8, &b2)) {
        *hi = b1; *lo = b2;
    } else { *lo = 0x10000; *hi = 0; }
}

static int WalkStack(char* out, int cch, CONTEXT* ctx, int maxFrames)
{
    int len = 0, frames = 0;
    DWORD lo, hi;
    GetStackBounds(&lo, &hi);
    if (hi <= lo || !ctx || !ctx->Ebp) return 0;
    DWORD frame = ctx->Ebp;
    DWORD prev = 0;
    for (int i = 0; i < maxFrames; i++) {
        if (frame < lo + 4 || frame + 8 >= hi) break;
        if (frame <= prev) break; /* must move strictly up the stack */
        DWORD ret = 0;
        if (!SafeReadDword(frame + 4, &ret) || ret < 0x10000) break;
        char where[80];
        Mods_FormatAddr(where, sizeof(where), ret);
        int w = _snprintf(out + len, cch - len, "  #%02d  %s\r\n", i, where);
        if (w < 0) break;
        len += w;
        frames++;
        prev = frame;
        DWORD next = 0;
        if (!SafeReadDword(frame, &next)) break;
        frame = next;
    }
    if (!frames) {
        int w = _snprintf(out + len, cch - len, "  (EBP walk unavailable)\r\n");
        if (w > 0) len += w;
    }
    return len;
}

/* S109: raw stack scan - MSVC release code omits frame pointers, so the EBP
 * walk often stops inside ntdll. Scanning DWORDs above Esp and resolving the
 * ones that land inside a module recovers return addresses (and for heap
 * corruption: the call into ntdll's heap API = who corrupted the heap).
 * Skips our own DLL frames and consecutive duplicates. */
static int WalkStackScan(char* out, int cch, CONTEXT* ctx, int maxEntries)
{
    int len = 0, shown = 0, i;
    DWORD prev = 0, lo, hi;
    if (!ctx || !ctx->Esp) return 0;
    GetStackBounds(&lo, &hi);
    for (i = 0; i < 1200 && shown < maxEntries; i++) {
        DWORD v = 0;
        if (ctx->Esp + 4 * (DWORD)i + 4 > hi) break;
        if (!SafeReadDword(ctx->Esp + 4 * i, &v)) break;
        if (v <= 0x10000 || v == prev) continue;
        prev = v;
        if (IsSelfAddr(v)) continue;
        if (!Mods_FindAddr(v, NULL)) continue; /* stack noise, not code */
        char where[80];
        Mods_FormatAddr(where, sizeof(where), v);
        int w = _snprintf(out + len, cch - len, "  s#%02d  %s\r\n", shown, where);
        if (w < 0) break;
        len += w;
        shown++;
    }
    if (!shown) {
        int w = _snprintf(out + len, cch - len,
                          "  (nada resoluble en el stack scan)\r\n");
        if (w > 0) len += w;
    }
    return len;
}

int Crash_BuildReport(char* out, int cch, PEXCEPTION_POINTERS ep, const char* extraLine)
{
    if (!out || cch < 64) return 0;
    int len = 0;

    /* S109: refresh ONLY if stale. CreateToolhelp32Snapshot allocates from
     * the (possibly corrupted) heap; the monitor thread keeps the table <2s
     * old anyway. Crash time = zero allocations. */
    if (g_modsTick == 0 || GetTickCount() - g_modsTick > 2000)
        Mods_Refresh();

    PEXCEPTION_RECORD er = ep ? ep->ExceptionRecord : NULL;
    PCONTEXT ctx = ep ? ep->ContextRecord : NULL;
    const char* name = er ? CodeName(er->ExceptionCode) : NULL;
    char exePath[MAX_PATH];
    GetModuleFileNameA(NULL, exePath, sizeof(exePath));

    len += _snprintf(out + len, cch - len,
        "ERROR CAUGHT BY RIXERRORPOP " RIX_VERSION "\r\n"
        "Process : %s (PID %lu, thread %lu)\r\n",
        exePath, GetCurrentProcessId(), GetCurrentThreadId());
    if (extraLine && extraLine[0])
        len += _snprintf(out + len, cch - len, "Reason   : %s\r\n", extraLine);

    if (!er) {
        len += _snprintf(out + len, cch - len, "(no exception record)\r\n");
        out[len] = 0;
        return len;
    }

    {
        char where[80];
        Mods_FormatAddr(where, sizeof(where), (DWORD)er->ExceptionAddress);
        len += _snprintf(out + len, cch - len,
            "Exception: code 0x%08X%s%s%s at %s\r\n",
            er->ExceptionCode, name ? " [" : "", name ? name : "", name ? "]" : "",
            where);
    }

    if (er->ExceptionCode == 0xC0000005 && er->NumberParameters >= 2) {
        const char* mode = er->ExceptionInformation[0] == 0 ? "READ"
                          : er->ExceptionInformation[0] == 1 ? "WRITE"
                          : er->ExceptionInformation[0] == 8 ? "DEP-execute" : "UNKNOWN";
        len += _snprintf(out + len, cch - len,
                         "Access violation: %s at 0x%08X\r\n",
                         mode, er->ExceptionInformation[1]);
    }
    if (er->ExceptionCode == 0xE06D7363) {
        char throwTxt[260];
        DecodeCppThrow(er, throwTxt, sizeof(throwTxt));
        if (throwTxt[0])
            len += _snprintf(out + len, cch - len, "%s\r\n", throwTxt);
    }

    if (ctx) {
        len += _snprintf(out + len, cch - len,
            "Registers: EIP=%08X ESP=%08X EBP=%08X EAX=%08X EBX=%08X ECX=%08X "
            "EDX=%08X ESI=%08X EDI=%08X EFLAGS=%08X\r\n",
            ctx->Eip, ctx->Esp, ctx->Ebp, ctx->Eax, ctx->Ebx, ctx->Ecx, ctx->Edx,
            ctx->Esi, ctx->Edi, ctx->EFlags);

        len += _snprintf(out + len, cch - len, "Call stack (EBP walk):\r\n");
        len += WalkStack(out + len, cch - len, ctx, RIX_MAX_STACK_FRAMES);

        len += _snprintf(out + len, cch - len,
                         "Call stack (raw scan - who called into the heap):\r\n");
        len += WalkStackScan(out + len, cch - len, ctx, 32);
    }

    {
        int shown = 0;
        for (int i = 0; i < RIX_RING_SIZE; i++) {
            int idx = (g_ringPos + RIX_RING_SIZE - 1 - i) % RIX_RING_SIZE;
            RixRingEntry* e = &g_ring[idx];
            if (!e->code) break;
            if (!shown)
                len += _snprintf(out + len, cch - len, "Recent first-chance exceptions:\r\n");
            shown = 1;
            int w = _snprintf(out + len, cch - len,
                "  [%lu ms ago] 0x%08X at %s%s%s\r\n",
                GetTickCount() - e->tick, e->code, e->where,
                e->extra[0] ? " | " : "", e->extra);
            if (w > 0) len += w; else break;
        }
    }

    len += _snprintf(out + len, cch - len,
        "---\r\nThis report was also appended to " RIX_LOG_NAME
        " and copied to RakionCrash.dmp.\r\n");
    if (len < cch) out[len] = 0; else out[cch - 1] = 0;
    if (len >= cch) len = cch - 1;
    return len;
}
