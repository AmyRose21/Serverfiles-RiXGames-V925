/* S107 - thread-safe rotating log file */
#include "common.h"

static CRITICAL_SECTION g_logCs;
static int g_logCsOk = 0;
static char g_logPath[MAX_PATH] = "";

void Log_Open(void)
{
    if (!g_logCsOk) { InitializeCriticalSection(&g_logCs); g_logCsOk = 1; }
    GetLogPath(g_logPath, sizeof(g_logPath));
    /* rotate if too big */
    HANDLE h = CreateFileA(g_logPath, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                           NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        LARGE_INTEGER sz;
        if (GetFileSizeEx(h, &sz) && sz.QuadPart > (LONGLONG)g_cfg.rotate_kb * 1024) {
            char old[MAX_PATH];
            _snprintf(old, sizeof(old), "%s.old", g_logPath);
            CloseHandle(h);
            CopyFileA(g_logPath, old, FALSE);
            DeleteFileA(g_logPath);
        } else {
            CloseHandle(h);
        }
    }
}

void Log_RawLine(const char* line)
{
    if (!g_cfg.log_enable || !g_logPath[0]) return;
    if (!g_logCsOk) return;
    EnterCriticalSection(&g_logCs);
    HANDLE h = CreateFileA(g_logPath, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                           NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h != INVALID_HANDLE_VALUE) {
        DWORD written;
        WriteFile(h, line, (DWORD)strlen(line), &written, NULL);
        CloseHandle(h);
    }
    LeaveCriticalSection(&g_logCs);
}

void Log_Write(const char* fmt, ...)
{
    if (!g_cfg.log_enable) return;
    char buf[2048];
    SYSTEMTIME st;
    GetLocalTime(&st);
    int n = _snprintf(buf, sizeof(buf), "[%02d-%02d %02d:%02d:%02d.%03d] ",
                      st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond, st.wMilliseconds);
    va_list ap; va_start(ap, fmt);
    _vsnprintf(buf + n, sizeof(buf) - n - 4, fmt, ap);
    va_end(ap);
    int len = (int)strlen(buf);
    if (len > 0 && buf[len - 1] != '\n') {
        buf[len] = '\r'; buf[len + 1] = '\n'; buf[len + 2] = 0;
    }
    Log_RawLine(buf);
}
