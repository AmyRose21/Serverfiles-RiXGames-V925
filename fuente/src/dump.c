/* S108/S109 - one-shot minidump writer (dbghelp).
 *
 * S109 changes:
 *  - Dump_Preload(): dbghelp + MiniDumpWriteDump are resolved at STARTUP.
 *    Loading a DLL at crash time allocates from the (possibly corrupted)
 *    heap - the number one way to deadlock inside a fail-fast handler.
 *  - Dump_WriteTid(): the exception stream must record the CRASHING
 *    thread's id. When the standby popup thread writes the dump for a heap
 *    corruption, GetCurrentThreadId() would lie; the caller passes the tid
 *    that owns the EXCEPTION_POINTERS.
 *
 * Tries the modern system dbghelp first, falls back to whatever
 * "dbghelp.dll" the loader finds (the retail Rakion client ships its own
 * copy in Bin\ - old but MiniDumpWriteDump exists since 5.1, so either
 * works). The dump goes next to this DLL as RakionCrash.dmp.
 * One dump per process session (first crash wins); WER/MonitorRix dumps
 * are NOT affected because our unhandled filter returns CONTINUE_SEARCH.
 */
#include "common.h"

typedef struct RixMiniExcInfo {
    DWORD ThreadId;
    PEXCEPTION_POINTERS ExceptionPointers;
    BOOL ClientPointers;
} RixMiniExcInfo;

typedef BOOL (WINAPI* fnMiniDumpWriteDump)(HANDLE, DWORD, HANDLE, UINT,
                                           RixMiniExcInfo*, void*, void*);

static volatile LONG g_dumpDone = 0;
static HMODULE g_dbgPreloaded = NULL;
static fnMiniDumpWriteDump g_dumpFnPreloaded = NULL;

void Dump_Preload(void)
{
    char sys[MAX_PATH];
    if (!g_cfg.write_dump) return;

    /* modern system dbghelp first (absolute path, same order as Dump_Write) */
    GetSystemDirectoryA(sys, sizeof(sys));
    _snprintf(sys + strlen(sys), sizeof(sys) - strlen(sys) - 1, "\\dbghelp.dll");
    g_dbgPreloaded = LoadLibraryA(sys);
    if (!g_dbgPreloaded) g_dbgPreloaded = LoadLibraryA("dbghelp.dll");
    g_dumpFnPreloaded = (fnMiniDumpWriteDump)
        (g_dbgPreloaded ? GetProcAddress(g_dbgPreloaded, "MiniDumpWriteDump")
                        : NULL);
    Log_Write("[dump] preload dbghelp: %s\r\n",
              g_dumpFnPreloaded
                  ? "MiniDumpWriteDump listo (sin cargar nada en crash)"
                  : "no disponible; se intentara en el momento del error");
}

static void Dump_WriteTidImpl(PEXCEPTION_POINTERS ep, const char* reason, DWORD tid)
{
    HMODULE dbg = g_dbgPreloaded;
    fnMiniDumpWriteDump fn = g_dumpFnPreloaded;
    char sys[MAX_PATH], selfdir[MAX_PATH], path[MAX_PATH];
    HANDLE h;
    BOOL ok = FALSE;
    RixMiniExcInfo ei;

    if (!g_cfg.write_dump) return;
    if (InterlockedExchange(&g_dumpDone, 1) == 1) return;

    /* fallback: crash-time load ONLY if the preload could not */
    if (!fn) {
        GetSystemDirectoryA(sys, sizeof(sys));
        _snprintf(sys + strlen(sys), sizeof(sys) - strlen(sys) - 1, "\\dbghelp.dll");
        dbg = LoadLibraryA(sys);
        if (!dbg) dbg = LoadLibraryA("dbghelp.dll");
        fn = (fnMiniDumpWriteDump)(dbg ? GetProcAddress(dbg, "MiniDumpWriteDump") : NULL);
        if (!fn) {
            Log_Write("[dump] dbghelp/MiniDumpWriteDump no disponible\r\n");
            return;
        }
    }

    if (!g_self || !GetModuleFileNameA(g_self, selfdir, sizeof(selfdir))) {
        _snprintf(selfdir, sizeof(selfdir), ".\\");
    } else {
        char* s = strrchr(selfdir, '\\');
        if (s) *(s + 1) = 0;
    }
    _snprintf(path, sizeof(path), "%sRakionCrash.dmp", selfdir);

    h = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS,
                    FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        Log_Write("[dump] no pude crear %s (err=%d)\r\n", path, GetLastError());
        return;
    }
    if (ep) {
        ei.ThreadId = tid;
        ei.ExceptionPointers = ep;
        ei.ClientPointers = TRUE;
        ok = fn(GetCurrentProcess(), GetCurrentProcessId(), h, 0, &ei, NULL, NULL);
    } else {
        ok = fn(GetCurrentProcess(), GetCurrentProcessId(), h, 0, NULL, NULL, NULL);
    }
    CloseHandle(h);
    Log_Write("[dump] %s: %s -> %s\r\n",
              reason ? reason : "crash", ok ? "OK" : "FALLO", path);
}

void Dump_WriteTid(PEXCEPTION_POINTERS ep, const char* reason, DWORD tid)
{
    Dump_WriteTidImpl(ep, reason, tid);
}

void Dump_Write(PEXCEPTION_POINTERS ep, const char* reason)
{
    Dump_WriteTidImpl(ep, reason, GetCurrentThreadId());
}
