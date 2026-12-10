/* RixErrorPop common header (32-bit x86, ANSI, msvcrt)
 * S109 v3.0: first-chance fatal capture for 0xC0000374 / 0xC0000409. */
#ifndef RIXERRORPOP_COMMON_H
#define RIXERRORPOP_COMMON_H

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>

#define RIX_VERSION "S109 v3.0"
#define RIX_DUMP_NAME "RakionCrash.dmp"
#define RIX_TITLE "RixErrorPop"
#define RIX_LOG_NAME "RixErrorPop.log"
#define RIX_INI_NAME "RixErrorPop.ini"
#define RIX_MAX_MODULES 512
#define RIX_RING_SIZE 16
#define RIX_MAX_REPORT 16384
#define RIX_MAX_STACK_FRAMES 24

/* ---------------- config (config.c) ---------------- */
typedef struct RixConfig {
    int show_fatal;      /* popup on engine FatalError (default 1) */
    int show_native;     /* popup on unhandled native crash (default 1) */
    int show_warnings;   /* popup on engine WarningMessage (default 0) */
    int show_infos;      /* popup on engine InfoMessage (default 0) */
    int max_per_site;    /* max popups per unique fault site (default 5, 0=unlimited) */
    int copy_clipboard;  /* copy report to clipboard on popup (default 1) */
    int popup_heap_fatal;/* S109: first-chance popup on 0xC0000374/0xC0000409 (default 1) */
    int popup_wait_secs; /* S109: how long the dying thread waits for the popup (default 120) */
    int log_enable;
    int log_first_chance;/* log every first-chance exception (default 1) */
    int rotate_kb;       /* log rotation size (default 4096) */
    int hook_engine_exports;
    int hook_messagebox; /* mirror game MessageBox A/W into log (default 1) */
    int dialog_popup;    /* popup our context box on game dialogs w/ error-ish caption (default 1) */
    int block_filter_replace; /* keep our unhandled filter installed (default 1) */
    int reassert_secs;   /* re-assert filter + IAT walk interval (default 5) */
    int monitor_secs;    /* how long the monitor thread lives (default 7200) */
    int show_startup;     /* S108: popup at load = visual proof we are alive */
    int show_silent_exit;/* S108: popup when the game exits silently */
    int status_vk;        /* S108: hotkey for the status popup (123=F12, 0=off) */
    int write_dump;       /* S108: one-shot RakionCrash.dmp via dbghelp */
    int verbose;
} RixConfig;

extern RixConfig g_cfg;
void Cfg_Load(void);

/* ---------------- log (log.c) ---------------- */
void Log_Open(void);
void Log_Write(const char* fmt, ...);
void Log_RawLine(const char* line); /* already formatted, NO length cap */
void Log_Close(void);

/* ---------------- util (util.c) ---------------- */
typedef struct RixModule {
    char  name[64];
    DWORD base;
    DWORD size;
} RixModule;
extern RixModule g_mods[RIX_MAX_MODULES];
extern int       g_modCount;
extern DWORD     g_modsTick; /* S109: GetTickCount() of the last Mods_Refresh */
void Mods_Refresh(void);
const RixModule* Mods_FindAddr(DWORD addr, DWORD* offsetOut);
/* "Engine.dll+0x1234 (base 0x36000000)" or "0x77ABCD" */
void Mods_FormatAddr(char* out, int cch, DWORD addr);
/* safe string probe: copies at most maxChars-1, returns 1 on success */
int  ProbeStr(char* dst, const void* maybeStr, int maxChars);
/* VirtualQuery-guarded reads (saferead.c) - SEH-free crash safety */
int  SafeReadable(const void* p, DWORD bytes);
int  SafeReadDword(DWORD addr, DWORD* out);
int  SafeReadByte(DWORD addr, unsigned char* out);
void GetIniPath(char* out, int cch);
void GetLogPath(char* out, int cch);
/* walk IATs of ALL loaded modules: replace thunk pointing to realAddr with hookAddr */
int  IatHookAll(const char* importDll, const char* funcName,
                void* hookAddr, void* realAddr, const char* tag);
void IatUnhookAll(void);
/* is this address inside OUR own dll? (avoid self-patching) */
int  IsSelfAddr(DWORD addr);

/* ---------------- popup/report (report.c) ---------------- */
extern volatile int g_inPopup;
extern volatile DWORD g_lastPopupTick; /* S108: last popup shown at (tick) */
typedef int (WINAPI* fnMessageBox)(HWND, LPCSTR, LPCSTR, UINT);
void ShowPopupText(const char* title, const char* text);
void CopyToClipboard(const char* text);
/* rate-limit helper: 1 = still under limit, 0 = suppress further popups */
int  PopupGate_Allow(DWORD siteKey);

/* ---------------- crash (crash.c) ---------------- */
typedef struct RixRingEntry {
    DWORD code;
    DWORD addr;
    DWORD tid;
    DWORD tick;
    char  where[80];
    char  extra[160]; /* C++ throw text etc. */
} RixRingEntry;
extern RixRingEntry g_ring[RIX_RING_SIZE];
extern volatile int g_ringPos;
extern volatile DWORD g_firstChanceCount; /* S108: total first-chance seen */
extern volatile LONG g_nativePopups;     /* S108: native crash popups shown */
int  Ring_RecentWithin(DWORD ms);          /* S108: any exception in last ms? */
void Crash_Install(void);   /* VEH + unhandled filter + SUEF block + S109 standby thread */
void Crash_Uninstall(void);
void Crash_Reassert(void);  /* re-install our unhandled filter (monitor thread) */
/* build the full crash report text into out (returns len) */
int  Crash_BuildReport(char* out, int cch, PEXCEPTION_POINTERS ep,
                       const char* extraLine);
/* S109: manual-reset event signaled when the first-chance fatal popup+dump
 * finished; the exit hooks wait on it so a dying thread cannot kill the
 * popup window while the user is reading it. */
extern HANDLE g_fcDoneEvent;

/* ---------------- engine hook (engine_hook.c) ---------------- */
int  EngineHook_TryInstall(void);   /* 1 = installed, 0 = not yet/failed */
void EngineHook_Uninstall(void);
extern int g_engineHooked;
/* called by the naked forwarders (hooks.S) */
void RixOnFatal(const char* fmt, va_list ap);
void RixOnWarning(const char* fmt, va_list ap);
void RixOnInfo(const char* fmt, va_list ap);

/* ---------------- mirror (mirror.c) ---------------- */
void Mirror_Install(void);
void Mirror_Uninstall(void);

/* ---------------- status (status.c, S108) ---------------- */
extern char g_vectorName[40]; /* which proxy DLL carried us in */
void Status_SetVector(const char* v);
void Status_Init(void);       /* named event + startup popup */
void Status_Tick(void);       /* F12 edge detector (call ~1/s) */
void Status_ShowPopup(void);

/* ---------------- silent-exit hooks (exit_hook.c, S108) ---------------- */
void Exits_Install(void);
void Exits_Reassert(void);    /* idempotent re-walk for new modules */

/* ---------------- minidump (dump.c, S108; S109 adds preload+tid) ---------------- */
void Dump_Preload(void);      /* S109: load dbghelp at startup, NOT at crash time */
void Dump_Write(PEXCEPTION_POINTERS ep, const char* reason);
/* S109: same, with the ThreadId that owns ep (the crashing thread, not the
 * thread that happens to call MiniDumpWriteDump) */
void Dump_WriteTid(PEXCEPTION_POINTERS ep, const char* reason, DWORD tid);

/* ---------------- main glue ---------------- */
extern HMODULE g_self;
extern volatile LONG g_busy; /* global reentrancy guard */
extern void* g_prevFilter;   /* previous unhandled filter (game/engine) */
extern void* g_realMessageBoxA;
extern void* g_realMessageBoxW;
void SelfTest_Run(void);
void SelfTest_Crash(void);

#endif
