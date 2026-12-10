/* S108 - RixErrorPop.dll entry: deferred init + monitor thread.
 *
 * Load order: any of the 4 system-DLL proxies (winmm/ws2_32/wsock32/imm32)
 * loads us at process start, BEFORE Engine.dll. DllMain stays minimal;
 * everything else happens on the init thread to avoid loader-lock issues.
 *
 * v2 additions: silent-exit hooks, minidump, startup proof popup, F12.
 */
#include "common.h"

HMODULE g_self = NULL;
volatile LONG g_busy = 0;

static int g_shuttingDown = 0;

/* ---------------- init / monitor thread ---------------- */
static DWORD WINAPI InitThread(void* param)
{
    char exePath[MAX_PATH];

    (void)param;
    Cfg_Load();
    Log_Open();
    Mods_Refresh();
    GetModuleFileNameA(NULL, exePath, sizeof(exePath));

    Log_Write("====================================================\r\n");
    Log_Write("RixErrorPop " RIX_VERSION " loaded via %s\r\n", g_vectorName);
    Log_Write("Process : %s (PID %lu)\r\n", exePath, GetCurrentProcessId());
    Log_Write("Config  : fatal=%d native=%d warn=%d info=%d startup=%d "
              "silent_exit=%d heapfatal=%d wait=%ds f12_vk=%d dump=%d "
              "clipboard=%d firstchance=%d engine_hooks=%d mirror=%d "
              "block=%d\r\n",
              g_cfg.show_fatal, g_cfg.show_native, g_cfg.show_warnings,
              g_cfg.show_infos, g_cfg.show_startup, g_cfg.show_silent_exit,
              g_cfg.popup_heap_fatal, g_cfg.popup_wait_secs, g_cfg.status_vk,
              g_cfg.write_dump, g_cfg.copy_clipboard,
              g_cfg.log_first_chance, g_cfg.hook_engine_exports,
              g_cfg.hook_messagebox, g_cfg.block_filter_replace);
    Log_Write("Modules : %d loaded\r\n", g_modCount);
    {
        int i;
        for (i = 0; i < g_modCount; i++)
            Log_Write("  %-24s base=0x%08X size=0x%X\r\n",
                      g_mods[i].name, g_mods[i].base, g_mods[i].size);
    }

    /* S109: preload dbghelp NOW - loading DLLs at crash time allocates
     * from the (possibly corrupted) heap and can deadlock the handler. */
    Dump_Preload();

    /* crash catching first: from now on every exception is visible */
    Crash_Install();

    /* silent-exit detection: the engine loves dying without a word */
    Exits_Install();

    /* dialog mirror */
    Mirror_Install();

    /* proof of life: startup popup + named event for the F12 proxy list */
    Status_Init();

    /* monitor loop: wait for Engine.dll, install hooks, keep everything alive */
    DWORD start = GetTickCount();
    DWORD lastReassert = 0;
    int printedWaiting = 0;
    while (!g_shuttingDown) {
        DWORD now = GetTickCount();
        if (g_cfg.monitor_secs > 0 &&
            now - start > (DWORD)g_cfg.monitor_secs * 1000) break;

        if (!g_engineHooked) {
            if (EngineHook_TryInstall())
                Log_Write("[monitor] engine hooks ready after %lu ms\r\n", now - start);
            else if (!printedWaiting) {
                printedWaiting = 1;
                if (GetModuleHandleA("Engine.dll"))
                    Log_Write("[monitor] Engine.dll found but hooks not installed "
                              "(see above)\r\n");
                else
                    Log_Write("[monitor] waiting for Engine.dll...\r\n");
            }
        }

        if (now - lastReassert >= (DWORD)g_cfg.reassert_secs * 1000) {
            lastReassert = now;
            Crash_Reassert();
            Exits_Reassert(); /* new modules may have appeared: idempotent walk */
            if (g_cfg.hook_messagebox) Mirror_Install();
        }

        /* F12 status hotkey (cheap, once a second) */
        Status_Tick();

        /* keep the module table fresh for module+offset resolution */
        if (!(now & 1)) Mods_Refresh();

        Sleep(1000);
    }
    Log_Write("[monitor] done (monitor_secs elapsed); RixErrorPop stays "
              "installed until process exit\r\n");
    return 0;
}

/* ---------------- DLL entry ---------------- */
int WINAPI DllMain(HINSTANCE hinst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    switch (reason) {
    case DLL_PROCESS_ATTACH:
        g_self = (HMODULE)hinst;
        DisableThreadLibraryCalls(hinst);
        {
            HANDLE h = CreateThread(NULL, 0, InitThread, NULL, 0, NULL);
            if (h) CloseHandle(h);
        }
        break;
    case DLL_PROCESS_DETACH:
    case DLL_THREAD_DETACH:
        break;
    }
    return TRUE;
}

/* export-table additions via drectve (lld rejects --def-file).
 * NOTE (S107 WORKLOG): lld adds the leading underscore to the RHS symbol. */
__asm__(".section .drectve,\"r\"\n\t"
        ".ascii \" /export:RixErrorPop_Uninstall=RixErrorPop_Uninstall@0\"\n\t"
        ".section .text\n");

/* S108: called by the proxies right after LoadLibrary - tells us which
 * vector carried us into the process (shown in startup + F12 popups) */
__asm__(".section .drectve,\"r\"\n\t"
        ".ascii \" /export:RixSetVector=RixSetVector\"\n\t"
        ".section .text\n");
void __cdecl RixSetVector(const char* v)
{
    Status_SetVector(v);
}

/* called by rundll32 or any loader after manual unhooking */
void CALLBACK RixErrorPop_Uninstall(void)
{
    g_shuttingDown = 1;
    Sleep(1500); /* let monitor thread exit its loop */
    EngineHook_Uninstall();
    IatUnhookAll();
    Crash_Uninstall();
    Log_Write("[uninstall] hooks removed cleanly\r\n");
}
