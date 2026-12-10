/* S108 - proof-of-life & status UI:
 *   - startup popup (visual proof the trap actually loaded)
 *   - F12 in-game status popup (vector, active proxies, counts, log path)
 *   - RixSetVector export called by the proxies
 * Kept deliberately dependency-light: user32 MessageBoxA resolved
 * dynamically, never through our own hooked IAT (mirror skips g_self).
 */
#include "common.h"

char g_vectorName[40] = "(carga directa)";

static fnMessageBox s_mb = NULL;

static fnMessageBox MB(void)
{
    if (!s_mb) {
        HMODULE u = GetModuleHandleA("user32.dll");
        if (!u) u = LoadLibraryA("user32.dll");
        if (u) s_mb = (fnMessageBox)GetProcAddress(u, "MessageBoxA");
    }
    return s_mb;
}

void Status_SetVector(const char* v)
{
    if (!v) return;
    int i;
    for (i = 0; v[i] && i < (int)sizeof(g_vectorName) - 1; i++)
        g_vectorName[i] = v[i];
    g_vectorName[i] = 0;
}

/* proxies shipped by this kit; keep in sync with gen_proxies.py */
static const char* const s_proxies[] = {
    "winmm.dll", "ws2_32.dll", "wsock32.dll", "imm32.dll"
};

static int EventExists(const char* proxy)
{
    char ev[80];
    _snprintf(ev, sizeof(ev), "Local\\RixErrorPopV2_%lu_%s",
              GetCurrentProcessId(), proxy);
    HANDLE h = OpenEventA(EVENT_ALL_ACCESS, FALSE, ev);
    if (h) { CloseHandle(h); return 1; }
    /* retry with the access mask wine prefers */
    h = OpenEventA(0, FALSE, ev);
    if (h) { CloseHandle(h); return 1; }
    return 0;
}

static void BuildProxyList(char* out, int cch)
{
    int len = 0, i;
    out[0] = 0;
    for (i = 0; i < (int)(sizeof(s_proxies) / sizeof(s_proxies[0])); i++) {
        if (!EventExists(s_proxies[i])) continue;
        if (len) {
            int w = _snprintf(out + len, cch - len, ", ");
            if (w > 0) len += w;
        }
        int w = _snprintf(out + len, cch - len, "%s", s_proxies[i]);
        if (w < 0) break;
        len += w;
    }
    if (!len) _snprintf(out, cch, "(ninguno - carga directa o proxy no detectado)");
}

static void OpenLogInNotepad(void)
{
    char log[MAX_PATH], cmd[MAX_PATH + 32];
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    GetLogPath(log, sizeof(log));
    _snprintf(cmd, sizeof(cmd), "notepad.exe \"%s\"", log);
    ZeroMemory(&si, sizeof(si)); si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));
    if (!CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi))
        Log_Write("[status] no pude abrir el notepad (err=%d)\r\n", GetLastError());
    else {
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
    }
}

void Status_ShowPopup(void)
{
    fnMessageBox mb = MB();
    if (!mb) return;
    char proxies[160];
    char log[MAX_PATH];
    char report[2048];
    int len;
    GetLogPath(log, sizeof(log));
    BuildProxyList(proxies, sizeof(proxies));
    len = _snprintf(report, sizeof(report),
        "RixErrorPop " RIX_VERSION " - ESTADO (pedido con F12)\r\n"
        "Vector de carga   : %s\r\n"
        "Proxies activos   : %s\r\n"
        "Excepciones 1a fase registradas: %lu\r\n"
        "Registro          : %s\r\n"
        "Volcado           : RakionCrash.dmp (al primer error grave)\r\n\r\n"
        "ACEPTAR abre el registro en el Bloc de notas.\r\n"
        "CANCELAR cierra esta ventana.\r\n",
        g_vectorName, proxies, (unsigned long)g_firstChanceCount, log);
    if (len < 0) return;
    Log_Write("[status] popup de estado mostrado\r\n");
    g_lastPopupTick = GetTickCount(); /* S108: counts for the no-double-popup rule */
    g_inPopup = 1;
    int rc = mb(NULL, report, RIX_TITLE " - ESTADO",
                MB_OKCANCEL | MB_ICONINFORMATION | MB_SETFOREGROUND | MB_TOPMOST);
    g_inPopup = 0;
    if (rc == IDOK) OpenLogInNotepad();
}

/* F12 edge detector; call once per second from the monitor loop */
void Status_Tick(void)
{
    static SHORT prev = 0;
    SHORT s;
    if (g_cfg.status_vk <= 0) return;
    s = GetAsyncKeyState(g_cfg.status_vk);
    if ((s & 0x8000) && !(prev & 0x8000))
        Status_ShowPopup();
    prev = s;
}

void Status_StartupPopup(void)
{
    fnMessageBox mb = MB();
    char exePath[MAX_PATH], log[MAX_PATH], txt[720];
    if (!mb || !g_cfg.show_startup) return;
    GetModuleFileNameA(NULL, exePath, sizeof(exePath));
    GetLogPath(log, sizeof(log));
    _snprintf(txt, sizeof(txt),
        "RixErrorPop " RIX_VERSION " CARGADO Y ACTIVO\r\n\r\n"
        "Si ves este mensaje, el cazador de errores esta funcionando.\r\n\r\n"
        "Proceso : %s (PID %lu)\r\n"
        "Registro: %s\r\n\r\n"
        "En el juego pulsa F12 para ver el estado en cualquier momento.\r\n"
        "Cuando el juego falle veras un popup con el error completo.\r\n",
        exePath, GetCurrentProcessId(), log);
    Log_Write("[status] popup de arranque mostrado (prueba de vida)\r\n");
    g_lastPopupTick = GetTickCount(); /* S108 */
    g_inPopup = 1;
    mb(NULL, txt, RIX_TITLE " - ACTIVO",
       MB_OK | MB_ICONINFORMATION | MB_SETFOREGROUND | MB_TOPMOST);
    g_inPopup = 0;
}

void Status_Init(void)
{
    static HANDLE evKeep = NULL; /* keep the core event alive */
    char ev[80];
    _snprintf(ev, sizeof(ev), "Local\\RixErrorPopV2_%lu_core", GetCurrentProcessId());
    evKeep = CreateEventA(NULL, TRUE, FALSE, ev);
    Status_StartupPopup();
}
