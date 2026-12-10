/* S107 - popup display, clipboard copy, popup rate limiting */
#include "common.h"

volatile int g_inPopup = 0;
volatile DWORD g_lastPopupTick = 0; /* S108: suppress duplicate exit popups */

/* rate limit per site: open hash keyed by siteKey */
#define GATE_SLOTS 128
typedef struct GateSlot { DWORD key; DWORD count; } GateSlot;
static GateSlot g_gate[GATE_SLOTS];
static CRITICAL_SECTION g_gateCs;
static int g_gateOk = 0;

int PopupGate_Allow(DWORD siteKey)
{
    if (g_cfg.max_per_site <= 0) return 1; /* 0 = unlimited */
    if (!g_gateOk) { InitializeCriticalSection(&g_gateCs); g_gateOk = 1; }
    int idx = (siteKey >> 4) ^ (siteKey >> 12) ^ siteKey;
    idx &= (GATE_SLOTS - 1);
    int ok;
    EnterCriticalSection(&g_gateCs);
    if (g_gate[idx].key != siteKey) { g_gate[idx].key = siteKey; g_gate[idx].count = 0; }
    g_gate[idx].count++;
    ok = (g_gate[idx].count <= (DWORD)g_cfg.max_per_site);
    LeaveCriticalSection(&g_gateCs);
    return ok;
}

void CopyToClipboard(const char* text)
{
    if (!OpenClipboard(NULL)) return;
    EmptyClipboard();
    int len = (int)strlen(text);
    HGLOBAL h = GlobalAlloc(GMEM_MOVEABLE, len + 1);
    if (h) {
        char* p = (char*)GlobalLock(h);
        if (p) {
            memcpy(p, text, len + 1);
            GlobalUnlock(h);
            SetClipboardData(CF_TEXT, h);
        }
        /* system owns h after SetClipboardData; do not free on success */
    }
    CloseClipboard();
}

void ShowPopupText(const char* title, const char* text)
{
    typedef int (WINAPI* fnMB)(HWND, LPCSTR, LPCSTR, UINT);
    fnMB mb = (fnMB)g_realMessageBoxA;
    if (!mb) {
        HMODULE u = GetModuleHandleA("user32.dll");
        if (!u) u = LoadLibraryA("user32.dll");
        if (u) mb = (fnMB)GetProcAddress(u, "MessageBoxA");
        g_realMessageBoxA = (void*)mb;
    }
    if (!mb) return;
    g_lastPopupTick = GetTickCount(); /* S108 */
    g_inPopup = 1;
    mb(NULL, text ? text : "(null)", title ? title : RIX_TITLE,
       MB_ICONERROR | MB_SETFOREGROUND | MB_TOPMOST | MB_TASKMODAL);
    g_inPopup = 0;
}
