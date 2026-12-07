// Minimal windows.h stub for syntax-only validation of rixgm.cpp on Linux.
// NOT a real SDK — just enough declarations for g++ -fsyntax-only.
#pragma once
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstddef>

typedef unsigned long DWORD;
typedef unsigned short WORD;
typedef unsigned char BYTE;
typedef int BOOL;
typedef long LONG;
typedef short SHORT;
typedef unsigned int UINT;
typedef void* LPVOID;
typedef void* HANDLE;
typedef void* HMODULE;
typedef void* HINSTANCE;
typedef void* FARPROC;      // simplified
typedef const char* LPCSTR;
typedef char* LPSTR;
typedef char CHAR;
#define WINAPI
#define APIENTRY
#define CALLBACK
// Linux g++ has no __stdcall/__cdecl keywords — empty for syntax check only
#define __stdcall
#define __cdecl
#define MAX_PATH 260
#ifndef TRUE
#define TRUE 1
#define FALSE 0
#endif

struct CRITICAL_SECTION { void* DebugInfo; long LockCount, RecursionCount;
    void* OwningThread; void* LockSemaphore; DWORD SpinCount; };
inline void InitializeCriticalSection(CRITICAL_SECTION*) {}
inline void EnterCriticalSection(CRITICAL_SECTION*) {}
inline void LeaveCriticalSection(CRITICAL_SECTION*) {}
inline void DeleteCriticalSection(CRITICAL_SECTION*) {}

struct SYSTEMTIME { WORD wYear, wMonth, wDayOfWeek, wDay, wHour, wMinute, wSecond, wMilliseconds; };
inline void GetLocalTime(SYSTEMTIME*) {}

typedef struct _IMAGE_DOS_HEADER { WORD e_magic, e_cblp, e_cp, e_crlc, e_cparhdr,
    e_minalloc, e_maxalloc, e_ss, e_sp, e_csum, e_ip, e_cs, e_lfarlc, e_ovno;
    WORD e_res[4]; WORD e_oemid, e_oeminfo; WORD e_res2[10]; LONG e_lfanew; } IMAGE_DOS_HEADER;
typedef struct _IMAGE_FILE_HEADER { WORD Machine, NumberOfSections; DWORD TimeDateStamp,
    PointerToSymbolTable, NumberOfSymbols; WORD SizeOfOptionalHeader, Characteristics; } IMAGE_FILE_HEADER;
#define IMAGE_NT_OPTIONAL_HDR32_MAGIC 0x10b
typedef struct _IMAGE_OPTIONAL_HEADER { WORD Magic; BYTE MajorLinkerVersion, MinorLinkerVersion;
    DWORD SizeOfCode, SizeOfInitializedData, SizeOfUninitializedData, AddressOfEntryPoint,
    BaseOfCode, BaseOfData, ImageBase, SectionAlignment, FileAlignment, SizeOfImage; } IMAGE_OPTIONAL_HEADER;
typedef struct _IMAGE_NT_HEADERS { DWORD Signature; IMAGE_FILE_HEADER FileHeader;
    IMAGE_OPTIONAL_HEADER OptionalHeader; } IMAGE_NT_HEADERS;

inline HMODULE GetModuleHandleA(const char*) { return 0; }
inline HMODULE GetModuleHandle(const char* n) { return GetModuleHandleA(n); }
#define GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS 4
#define GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT 2
inline BOOL GetModuleHandleExA(DWORD, LPCSTR, HMODULE*) { return 0; }
inline FARPROC GetProcAddress(HMODULE, const char*) { return 0; }
inline HMODULE LoadLibraryA(const char*) { return 0; }
inline BOOL FreeLibrary(HMODULE) { return 1; }

struct MEMORY_BASIC_INFORMATION { void* BaseAddress; void* AllocationBase; DWORD AllocationProtect;
    unsigned long RegionSize; DWORD State, Protect, Type; };
inline DWORD VirtualQuery(const void*, MEMORY_BASIC_INFORMATION*, unsigned long) { return 0; }
inline BOOL VirtualProtect(void*, unsigned long, DWORD, DWORD*) { return 1; }
inline BOOL FlushInstructionCache(HANDLE, const void*, unsigned long) { return 1; }
inline HANDLE GetCurrentProcess() { return 0; }

inline HANDLE CreateThread(void*, unsigned long, DWORD (*)(LPVOID), LPVOID, DWORD, DWORD*) { return 0; }
inline BOOL CloseHandle(HANDLE) { return 1; }
inline void Sleep(DWORD) {}
inline BOOL DisableThreadLibraryCalls(HMODULE) { return 1; }
inline DWORD GetModuleFileNameA(HMODULE, char*, DWORD) { return 0; }

inline UINT GetPrivateProfileIntA(const char*, const char*, int, const char*) { return 0; }
inline DWORD GetPrivateProfileStringA(const char*, const char*, const char*,
    char*, DWORD, const char*) { return 0; }
// S86 (FASE 2): /rix f7 persists the announce text
inline BOOL WritePrivateProfileStringA(const char*, const char*, const char*,
    const char*) { return 1; }
inline SHORT GetAsyncKeyState(int) { return 0; }

// ---- S85 additions ----
#define LOAD_WITH_ALTERED_SEARCH_PATH 8
inline HMODULE LoadLibraryExA(const char*, void*, DWORD) { return 0; }
inline DWORD GetLastError() { return 0; }
#define GENERIC_READ           0x80000000L
#define FILE_SHARE_READ        1
#define FILE_SHARE_WRITE       2
#define FILE_SHARE_DELETE      4
#define OPEN_EXISTING          3
#define FILE_ATTRIBUTE_NORMAL  0x80
inline HANDLE CreateFileA(const char*, DWORD, DWORD, void*, DWORD, DWORD, void*) { return 0; }
#define INVALID_HANDLE_VALUE ((HANDLE)(long)-1)
inline BOOL ReadFile(HANDLE, void*, DWORD, DWORD*, void*) { return 0; }

#define VK_F7 0x76
#define VK_F10 0x79
#define PAGE_READWRITE 0x04
#define DLL_PROCESS_ATTACH 1
#define DLL_PROCESS_DETACH 0

// ---- S91 additions (FASE 5): interlocked + tick ----
inline LONG InterlockedExchange(volatile LONG* p, LONG v)
{ LONG o = *p; *p = v; return o; }
inline LONG InterlockedIncrement(volatile LONG* p) { return ++(*p); }
inline DWORD GetTickCount() { return 0; }

// ---- S88 additions: SEH shim (syntax-only) + intrinsic ----
#define EXCEPTION_EXECUTE_HANDLER 1
#define __try       if (true)
#define __except(x) else if (x)
#ifndef IMAGE_DIRECTORY_ENTRY_IMPORT
struct _IMAGE_IMPORT_DESCRIPTOR; 
#endif

// ---- S89 additions (FASE 3): memory + misc stubs ----
#define MEM_COMMIT  0x1000
#define MEM_RESERVE 0x2000
#define MEM_RELEASE 0x8000
#define PAGE_EXECUTE_READWRITE 0x40
inline void* VirtualAlloc(void*, unsigned long, DWORD, DWORD) { return 0; }
inline BOOL VirtualFree(void*, unsigned long, DWORD) { return 1; }
#ifndef _WINDEF_
typedef unsigned long size_t_w;  // not used; keep harmless
#endif
// calloc/free/memcmp come from <cstdlib>/<cstring> in rixgm.cpp; ensure the
// C headers are pulled in the same order MSVC would:
// (already included by the source itself)

// ---- S90 additions (FASE 4): the GM panel GUI stubs (syntax-only) ----
typedef void* HWND;
typedef void* HDC;
typedef void* HBRUSH;
typedef void* HFONT;
typedef void* HCURSOR;
typedef void* HMENU;
typedef unsigned long DWORD_PTR_;
typedef unsigned long WPARAM;
typedef long LPARAM;
typedef long LRESULT;
typedef DWORD COLORREF;
typedef WORD ATOM;
#define HIWORD(x) ((WORD)(((unsigned long)(x)) >> 16))
#define LOWORD(x) ((WORD)((unsigned long)(x)))
struct RECT { LONG left, top, right, bottom; };
struct POINT { LONG x, y; };
struct MSG { HWND hwnd; UINT message; WPARAM wParam; LPARAM lParam;
             DWORD time; POINT pt; };
struct WNDCLASSA {
    UINT style;
    LRESULT (CALLBACK* lpfnWndProc)(HWND, UINT, WPARAM, LPARAM);
    int cbClsExtra, cbWndExtra;
    HINSTANCE hInstance;
    void* hIcon; HCURSOR hCursor; HBRUSH hbrBackground;
    LPCSTR lpszMenuName, lpszClassName;
};
// window messages / styles
#define WM_APP       0x8000
#define WM_QUIT      0x0012
#define WM_CLOSE     0x0010
#define WM_COMMAND   0x0111
#define WM_TIMER     0x0113
#define WM_SETFONT   0x0030
#define WM_CTLCOLORSTATIC 0x0138
#define WM_CTLCOLOREDIT   0x0133
#define BN_CLICKED   0
#define WS_CHILD       0x40000000L
#define WS_VISIBLE     0x10000000L
#define WS_TABSTOP     0x00010000L
#define WS_POPUP       0x80000000L
#define WS_CAPTION     0x00C00000L
#define WS_SYSMENU     0x00080000L
#define WS_EX_TOPMOST      0x00000008L
#define WS_EX_TOOLWINDOW   0x00000080L
#define WS_EX_CLIENTEDGE   0x00000200L
#define ES_AUTOHSCROLL 0x0080L
#define SS_LEFT       0x00000000L
#define CS_HREDRAW  0x0002
#define CS_VREDRAW  0x0001
#define SW_HIDE     0
#define SW_SHOW     5
#define SW_SHOWNA   8
#define IDC_ARROW   ((LPCSTR)32512)
#define DEFAULT_GUI_FONT 17
#define ANSI_CHARSET 0
#define OUT_DEFAULT_PRECIS 0
#define CLIP_DEFAULT_PRECIS 0
#define DEFAULT_QUALITY 0
#define DEFAULT_PITCH 0
#define FF_DONTCARE   0
#define FW_NORMAL 400
#define FW_BOLD   700
#define SM_CXSCREEN 0
inline COLORREF RGB(int r, int g, int b)
{ return (COLORREF)((r & 0xFF) | ((g & 0xFF) << 8) | ((b & 0xFF) << 16)); }
inline BOOL SetRect(RECT* r, int a, int b, int c, int d)
{ r->left = a; r->top = b; r->right = c; r->bottom = d; return TRUE; }
inline BOOL AdjustWindowRect(RECT*, DWORD, BOOL) { return TRUE; }
inline int GetSystemMetrics(int) { return 1920; }
inline ATOM RegisterClassA(const WNDCLASSA*) { return (ATOM)1; }
inline HWND CreateWindowExA(DWORD, LPCSTR, LPCSTR, DWORD, int, int, int, int,
                            HWND, HMENU, HINSTANCE, void*) { return 0; }
inline LRESULT DefWindowProcA(HWND, UINT, WPARAM, LPARAM) { return 0; }
inline int GetMessageA(MSG*, HWND, UINT, UINT) { return 0; }
inline BOOL TranslateMessage(const MSG*) { return FALSE; }
inline LRESULT DispatchMessageA(const MSG*) { return 0; }
inline BOOL PostMessageA(HWND, UINT, WPARAM, LPARAM) { return TRUE; }
inline BOOL PostThreadMessageA(DWORD, UINT, WPARAM, LPARAM) { return TRUE; }
inline LRESULT SendMessageA(HWND, UINT, WPARAM, LPARAM) { return 0; }
inline BOOL ShowWindow(HWND, int) { return TRUE; }
inline BOOL IsWindowVisible(HWND) { return FALSE; }
inline BOOL SetWindowTextA(HWND, LPCSTR) { return TRUE; }
inline int GetWindowTextA(HWND, LPSTR, int) { return 0; }
inline UINT SetTimer(HWND, UINT, UINT, void*) { return 1; }
inline BOOL KillTimer(HWND, UINT) { return TRUE; }
inline BOOL DestroyWindow(HWND) { return TRUE; }
inline HWND GetDlgItem(HWND, int) { return 0; }
inline HBRUSH CreateSolidBrush(COLORREF) { return 0; }
inline HFONT CreateFontA(int, int, int, int, int, DWORD, DWORD, DWORD, DWORD,
                         DWORD, DWORD, DWORD, DWORD, LPCSTR) { return 0; }
inline BOOL SetBkColor(HDC, COLORREF) { return TRUE; }
inline BOOL SetTextColor(HDC, COLORREF) { return TRUE; }
inline HCURSOR LoadCursorA(HINSTANCE, LPCSTR) { return 0; }
inline void* GetStockObject(int) { return 0; }
inline int MessageBoxA(HWND, LPCSTR, LPCSTR, UINT) { return 1; }
#define MB_OK               0x00000000L
#define MB_ICONINFORMATION  0x00000040L
