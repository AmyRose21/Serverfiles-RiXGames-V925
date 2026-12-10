/* S107 - MessageBox mirror: capture every dialog the game shows (including
 * the engine "Exception!!" box) into the log, plus optional context popup.
 * Implemented as IAT hooks (pointer swap only, no code patching).
 */
#include "common.h"

void* g_realMessageBoxA = NULL;
void* g_realMessageBoxW = NULL;
static int g_mirrorInstalled = 0;

static int ContainsErrorish(const char* s)
{
    if (!s) return 0;
    static const char* words[] = { "fatal", "exception", "error", "critical", 0 };
    char lower[256];
    int i;
    for (i = 0; s[i] && i < (int)sizeof(lower) - 1; i++) {
        char c = s[i];
        if (c >= 'A' && c <= 'Z') c += 32;
        lower[i] = c;
    }
    lower[i] = 0;
    for (i = 0; words[i]; i++)
        if (strstr(lower, words[i])) return 1;
    return 0;
}

static void RixOnGameDialog(const char* text, const char* caption, UINT type,
                            DWORD caller)
{
    char where[80];
    Mods_Refresh();
    Mods_FormatAddr(where, sizeof(where), caller);

    /* log: caption + truncated text */
    char shortText[520];
    if (!ProbeStr(shortText, text, sizeof(shortText)))
        _snprintf(shortText, sizeof(shortText), "(unreadable text @ %p)", text);
    Log_Write("[dialog] caption='%s' type=0x%X caller=%s\r\n"
              "[dialog] text=%s\r\n",
              caption ? caption : "(null)", type, where, shortText);

    /* context popup for error-ish dialogs only */
    if (g_cfg.dialog_popup &&
        !g_inPopup &&
        caption && strcmp(caption, RIX_TITLE) != 0 &&
        !strstr(caption, "RIXERRORPOP") &&
        (ContainsErrorish(caption) || ContainsErrorish(shortText))) {
        if (PopupGate_Allow(caller)) {
            char report[900];
            _snprintf(report, sizeof(report),
                "GAME DIALOG CAPTURED BY RIXERRORPOP " RIX_VERSION "\r\n"
                "Dialog  : '%s'\r\n"
                "Shown by: %s\r\n"
                "Text:\r\n%s\r\n\r\n"
                "---\r\nThe original dialog was already shown.\r\n"
                "This box adds the module+offset that showed it.\r\n"
                "Report also in " RIX_LOG_NAME ".\r\n",
                caption, where, shortText);
            if (InterlockedExchange(&g_busy, 1) == 0) {
                ShowPopupText(RIX_TITLE " - GAME DIALOG", report);
                InterlockedExchange(&g_busy, 0);
            }
        }
    }
}

static int WINAPI RixMessageBoxA_Mirror(HWND h, LPCSTR text, LPCSTR caption, UINT type)
{
    typedef int (WINAPI* fnMB)(HWND, LPCSTR, LPCSTR, UINT);
    int r = ((fnMB)g_realMessageBoxA)(h, text, caption, type);
    if (!g_inPopup && g_mirrorInstalled) {
        char capBuf[128];
        if (!ProbeStr(capBuf, caption, sizeof(capBuf))) caption = "(unreadable)";
        RixOnGameDialog(text, capBuf, type, (DWORD)__builtin_return_address(0));
    }
    return r;
}

static int WINAPI RixMessageBoxW_Mirror(HWND h, LPCWSTR text, LPCWSTR caption, UINT type)
{
    typedef int (WINAPI* fnMB)(HWND, LPCWSTR, LPCWSTR, UINT);
    int r = ((fnMB)g_realMessageBoxW)(h, text, caption, type);
    if (!g_inPopup && g_mirrorInstalled) {
        char capA[128], textA[520];
        WideCharToMultiByte(CP_ACP, 0, caption ? caption : L"", -1, capA, sizeof(capA), 0, 0);
        WideCharToMultiByte(CP_ACP, 0, text ? text : L"", -1, textA, sizeof(textA), 0, 0);
        DWORD caller = (DWORD)__builtin_return_address(0);
        RixOnGameDialog(textA, capA, type, caller);
    }
    return r;
}

void Mirror_Install(void)
{
    HMODULE u = GetModuleHandleA("user32.dll");
    if (!u) u = LoadLibraryA("user32.dll");
    g_realMessageBoxA = (void*)GetProcAddress(u, "MessageBoxA");
    g_realMessageBoxW = (void*)GetProcAddress(u, "MessageBoxW");
    if (!g_cfg.hook_messagebox || g_mirrorInstalled) return;
    if (!g_realMessageBoxA) return;
    int nA = IatHookAll("user32.dll", "MessageBoxA",
                        (void*)&RixMessageBoxA_Mirror, g_realMessageBoxA, "MB-A");
    int nW = 0;
    if (g_realMessageBoxW)
        nW = IatHookAll("user32.dll", "MessageBoxW",
                        (void*)&RixMessageBoxW_Mirror, g_realMessageBoxW, "MB-W");
    g_mirrorInstalled = 1;
    Log_Write("[mirror] MessageBoxA mirrored in %d modules, MessageBoxW in %d\r\n",
              nA, nW);
}

void Mirror_Uninstall(void)
{
    /* IatUnhookAll() in main.c rolls back every IAT patch incl. mirror */
    g_mirrorInstalled = 0;
}
