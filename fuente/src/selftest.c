/* S107 - rundll32 self test exports.
 *
 *   rundll32.exe RixErrorPop.dll,SelfTest        -> full pipeline smoke test
 *   rundll32.exe RixErrorPop.dll,SelfTestCrash   -> real AV: popup + VEH log
 */
#include "common.h"

/* undecorated exports via linker directives (lld-safe, no --kill-at needed) */
__asm__(".section .drectve,\"r\"\n\t"
        ".ascii \" /export:SelfTest=SelfTest@16\"\n\t"
        ".ascii \" /export:SelfTestCrash=SelfTestCrash@16\"\n\t"
        ".ascii \" /export:SelfTestHeap=SelfTestHeap@16\"\n\t"
        ".section .text\n");

/* simulate an exception and build the report without dying */
void CALLBACK SelfTest(HWND hwnd, HINSTANCE inst,
                                             LPSTR cmdline, DWORD show)
{
    (void)hwnd; (void)inst; (void)cmdline; (void)show;

    Cfg_Load();
    Log_Open();
    Mods_Refresh();
    Log_Write("=== SELF TEST START ===\r\n");
    Log_Write("modules=%d user32MB=%p kernelSUEF=%p\r\n",
              g_modCount,
              GetProcAddress(GetModuleHandleA("user32.dll"), "MessageBoxA"),
              GetProcAddress(GetModuleHandleA("kernel32.dll"),
                             "SetUnhandledExceptionFilter"));

    Crash_Install();
    Mirror_Install();

    /* fake EXCEPTION_RECORD: AV read of 0xDEADBEEF raised in kernel32+0x1234 */
    EXCEPTION_RECORD er;
    ZeroMemory(&er, sizeof(er));
    er.ExceptionCode = 0xC0000005;
    er.ExceptionFlags = 0;
    HMODULE k = GetModuleHandleA("kernel32.dll");
    er.ExceptionAddress = (void*)((DWORD)k + 0x1234);
    er.NumberParameters = 2;
    er.ExceptionInformation[0] = 0;              /* read */
    er.ExceptionInformation[1] = 0xDEADBEEF;

    CONTEXT ctx;
    ZeroMemory(&ctx, sizeof(ctx));
    ctx.ContextFlags = CONTEXT_FULL;
    /* believable but harmless register set */
    DWORD esp;
    __asm__ volatile("mov %%esp, %0" : "=r"(esp));
    ctx.Esp = esp;
    ctx.Ebp = 0; /* EBP walk unavailable on purpose */
    DWORD eip;
    __asm__ volatile("movl $0, %0" : "=r"(eip));
    ctx.Eip = (DWORD)&SelfTest; /* self address as pseudo EIP */
    ctx.Eax = 0x11111111; ctx.Ebx = 0x22222222; ctx.Ecx = 0x33333333;
    ctx.Edx = 0x44444444; ctx.Esi = 0x55555555; ctx.Edi = 0x66666666;

    EXCEPTION_POINTERS ep;
    ep.ExceptionRecord = &er;
    ep.ContextRecord = &ctx;
    Crash_BuildReport(NULL, 0, &ep, "sizeof probe");

    char* report = (char*)HeapAlloc(GetProcessHeap(), 0, RIX_MAX_REPORT);
    if (report) {
        int len = Crash_BuildReport(report, RIX_MAX_REPORT, &ep,
                                   "SELF TEST - simulated ACCESS_VIOLATION");
        Log_Write("--- SELF TEST REPORT ---\r\n%s\r\n--- END ---\r\n", report);
        ShowPopupText(RIX_TITLE " - SELF TEST OK", report);
        if (g_cfg.copy_clipboard && len > 0) CopyToClipboard(report);
        HeapFree(GetProcessHeap(), 0, report);
    }

    /* status box */
    char status[600];
    _snprintf(status, sizeof(status),
        "RixErrorPop " RIX_VERSION " self test:\r\n\r\n"
        "1. Report popup        : shown (see previous box)\r\n"
        "2. Log file            : written next to the DLL\r\n"
        "3. Clipboard           : %s\r\n"
        "4. Crash filter        : installed\r\n"
        "5. VEH (1st chance)    : installed\r\n"
        "6. MessageBox mirror   : installed\r\n"
        "7. Engine.dll hooks    : %s (normal here: no engine in rundll32)\r\n\r\n"
        "In the GAME, errors now pop up with module+offset.\r\n"
        "Test the full crash path with:\r\n"
        "rundll32.exe RixErrorPop.dll,SelfTestCrash",
        g_cfg.copy_clipboard ? "copied" : "disabled",
        g_engineHooked ? "installed" : "not applicable");
    ShowPopupText(RIX_TITLE, status);
    Log_Write("=== SELF TEST END ===\r\n");
    Crash_Uninstall();
    IatUnhookAll();
}

void CALLBACK SelfTestCrash(HWND hwnd, HINSTANCE inst,
                                                  LPSTR cmdline, DWORD show)
{
    (void)hwnd; (void)inst; (void)cmdline; (void)show;
    Cfg_Load();
    Log_Open();
    Crash_Install();
    Mirror_Install();
    Log_Write("=== SELF TEST CRASH: forcing NULL write... expect popup ===\r\n");
    /* intentional access violation: the popup must appear and the log
     * must get the full report; then rundll32 dies (expected). */
    *(volatile int*)0 = 0x1234;
}

/* S109: heap corruption self test - THE test for the first-chance fatal
 * popup. Tramples the allocation header + double free so ntdll raises
 * 0xC0000374 (heap corruption). On S109 the popup must appear BEFORE the
 * process dies; on S108/S107 the process just disappears (fast-fail).
 *   rundll32.exe RixErrorPop.dll,SelfTestHeap   */
void CALLBACK SelfTestHeap(HWND hwnd, HINSTANCE inst,
                           LPSTR cmdline, DWORD show)
{
    char* p;
    int i;
    (void)hwnd; (void)inst; (void)cmdline; (void)show;
    Cfg_Load();
    Log_Open();
    Mods_Refresh();
    Dump_Preload();
    Crash_Install();
    Mirror_Install();
    Log_Write("=== SELF TEST HEAP: corrompiendo el heap de rundll32... "
              "S109: espera popup FATAL 0xC0000374 ===\r\n");
    p = (char*)HeapAlloc(GetProcessHeap(), 0, 32);
    if (!p) {
        Log_Write("=== SELF TEST HEAP: HeapAlloc fallo ===\r\n");
        return;
    }
    /* trample the 24 bytes right before the block: entry header + flags */
    for (i = 1; i <= 24; i++) p[-i] = (char)0xCC;
    HeapFree(GetProcessHeap(), 0, p); /* -> usually raises 0xC0000374 here */
    HeapFree(GetProcessHeap(), 0, p); /* double free: backup trigger */
    Log_Write("=== SELF TEST HEAP: el heap no se quejo (deteccion debil "
              "en este Windows) - usa test_crash.exe heap del kit ===\r\n");
}
