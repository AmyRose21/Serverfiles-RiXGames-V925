/* S108/S109 - silent-exit detector.
 *
 * The #1 way Rakion hides its errors: the engine catches the exception,
 * shows NOTHING and calls ExitProcess()/TerminateProcess() -> "el rakion
 * simplemente se cerro". These IAT hooks intercept those calls in every
 * loaded module (including msvcrt/UCRT's own exit path) and:
 *   - always log them
 *   - show a popup when the exit is "interesting" (non-zero code or a
 *     first-chance exception happened seconds before) unless we already
 *     showed a crash popup moments ago (no double popups)
 *   - write the one-shot RakionCrash.dmp before dying
 * PostQuitMessage is logged (it is the normal WM_QUIT shutdown path).
 *
 * S109: if a first-chance FATAL popup (heap corruption) is on screen, the
 * dying thread waits for it BEFORE calling the real ExitProcess, so the
 * process cannot kill the popup while the user is reading it. Report text
 * goes to a static buffer (no HeapAlloc on a possibly broken heap).
 */
#include "common.h"

static void* g_realExit = NULL;
static void* g_realTerm = NULL;
static void* g_realPQM = NULL;
static volatile LONG g_inExitHook = 0;

/* S109: static report buffer - allocation-free on a corrupted heap */
static char g_exitText[RIX_MAX_REPORT];

typedef VOID (WINAPI* fnExitProcess)(UINT);
typedef BOOL (WINAPI* fnTerminateProcess)(HANDLE, UINT);
typedef VOID (WINAPI* fnPostQuitMessage)(int);

/* S109: give the user time to read the fatal popup: if a first-chance fatal
 * is in progress (g_busy held by crash.c), wait until it finishes. */
static void WaitWhileFatalPopup(void)
{
    DWORD ms = (DWORD)g_cfg.popup_wait_secs * 1000;
    if (g_busy && g_fcDoneEvent)
        WaitForSingleObject(g_fcDoneEvent, ms);
}

static void SilentExitReport(const char* api, UINT code)
{
    Dump_Write(NULL, api); /* best-effort dump of the dying process */
    Crash_BuildReport(g_exitText, RIX_MAX_REPORT, NULL,
                      "EL JUEGO SE VA A CERRAR SIN MOSTRAR NINGUN ERROR");
    Log_Write("--- CIERRE SILENCIOSO via %s(%u) - reporte completo sigue ---\r\n",
              api, code);
    Log_RawLine(g_exitText);
    Log_RawLine("\r\n--- FIN CIERRE SILENCIOSO ---\r\n");
    ShowPopupText(RIX_TITLE " - CIERRE SILENCIOSO DETECTADO", g_exitText);
    if (g_cfg.copy_clipboard) CopyToClipboard(g_exitText);
}

static VOID WINAPI H_ExitProcess(UINT code)
{
    DWORD now;
    BOOL interesting;
    if (InterlockedExchange(&g_inExitHook, 1) == 1) {
        if (g_realExit) ((fnExitProcess)g_realExit)(code);
        return;
    }
    Log_Write("[EXIT] ExitProcess(%u) interceptado\r\n", code);
    now = GetTickCount();
    interesting = (code != 0) || Ring_RecentWithin(15000);
    if (g_cfg.show_silent_exit && interesting &&
        !(g_lastPopupTick && now - g_lastPopupTick < 30000)) {
        if (InterlockedExchange(&g_busy, 1) == 0) {
            SilentExitReport("ExitProcess", code);
            InterlockedExchange(&g_busy, 0);
        }
    }
    WaitWhileFatalPopup(); /* S109: never kill a fatal popup being read */
    InterlockedExchange(&g_inExitHook, 0);
    if (g_realExit) ((fnExitProcess)g_realExit)(code);
}

static BOOL WINAPI H_TerminateProcess(HANDLE h, UINT code)
{
    if (h == GetCurrentProcess() || h == (HANDLE)-1) {
        DWORD now;
        if (InterlockedExchange(&g_inExitHook, 1) == 0) {
            Log_Write("[EXIT] TerminateProcess(self, %u) interceptado\r\n", code);
            now = GetTickCount();
            if (g_cfg.show_silent_exit &&
                !(g_lastPopupTick && now - g_lastPopupTick < 30000)) {
                if (InterlockedExchange(&g_busy, 1) == 0) {
                    SilentExitReport("TerminateProcess", code);
                    InterlockedExchange(&g_busy, 0);
                }
            }
            WaitWhileFatalPopup(); /* S109 */
            InterlockedExchange(&g_inExitHook, 0);
        }
    }
    if (g_realTerm) return ((fnTerminateProcess)g_realTerm)(h, code);
    return FALSE;
}

static VOID WINAPI H_PostQuitMessage(int n)
{
    Log_Write("[EXIT] PostQuitMessage(%d)\r\n", n);
    if (g_realPQM) ((fnPostQuitMessage)g_realPQM)(n);
}

void Exits_Install(void)
{
    HMODULE k = GetModuleHandleA("kernel32.dll");
    HMODULE u = GetModuleHandleA("user32.dll");
    int n1 = 0, n2 = 0, n3 = 0;
    if (g_realExit) return; /* already installed */
    g_realExit = (void*)GetProcAddress(k, "ExitProcess");
    g_realTerm = (void*)GetProcAddress(k, "TerminateProcess");
    g_realPQM = (u ? (void*)GetProcAddress(u, "PostQuitMessage") : NULL);
    if (g_realExit)
        n1 = IatHookAll("kernel32.dll", "ExitProcess",
                        (void*)&H_ExitProcess, g_realExit, "exit-hook");
    if (g_realTerm)
        n2 = IatHookAll("kernel32.dll", "TerminateProcess",
                        (void*)&H_TerminateProcess, g_realTerm, "exit-hook");
    if (g_realPQM)
        n3 = IatHookAll("user32.dll", "PostQuitMessage",
                        (void*)&H_PostQuitMessage, g_realPQM, "exit-hook");
    Log_Write("[exit] hooks listos: ExitProcess=%d mods, TerminateProcess=%d, "
              "PostQuitMessage=%d\r\n", n1, n2, n3);
}

void Exits_Reassert(void)
{
    /* IatHookModule skips thunks that already point to us -> idempotent */
    if (!g_realExit) { Exits_Install(); return; }
    IatHookAll("kernel32.dll", "ExitProcess",
               (void*)&H_ExitProcess, g_realExit, "exit-hook");
    IatHookAll("kernel32.dll", "TerminateProcess",
               (void*)&H_TerminateProcess, g_realTerm, "exit-hook");
    IatHookAll("user32.dll", "PostQuitMessage",
               (void*)&H_PostQuitMessage, g_realPQM, "exit-hook");
}
