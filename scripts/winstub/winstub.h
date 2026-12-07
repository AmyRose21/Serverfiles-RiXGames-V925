/* winstub.h - minimal Win32 surface for `g++ -fsyntax-only` on Linux.
 * Rebuilt in S97 (the S89-S96 copies were lost in the sandbox reset).
 * Everything is declared, nothing is defined: we only PARSE the source.
 * Includes the SEH shim (__try/__except) that previous sessions used. */
#ifndef RIX_WINSTUB_H
#define RIX_WINSTUB_H

#include <stddef.h>
#include <stdint.h>

/* ---- calling conventions / declspec (parse-only no-ops) ------------------ */
#ifndef _MSC_VER
#define __stdcall
#define __cdecl
#define __fastcall
#define WINAPI
#define APIENTRY
#define CALLBACK
#define PASCAL
#define __declspec(x)
#define __try        if (1)
#define __except(x)  else if (0)
#define IN
#define OUT
#define OPTIONAL
#endif

typedef unsigned char   BYTE;
typedef unsigned short  WORD;
typedef unsigned long   DWORD;
typedef int             INT;
typedef unsigned int    UINT;
typedef int             BOOL;
#ifndef TRUE
#define TRUE 1
#endif
#ifndef FALSE
#define FALSE 0
#endif
typedef char            CHAR;
typedef short           SHORT;
typedef long            LONG;
typedef unsigned long   ULONG;
typedef long long       LONGLONG;
typedef unsigned long long ULONGLONG;
typedef void*           LPVOID;
typedef void*           PVOID;
typedef const void*     LPCVOID;
typedef char*           LPSTR;
typedef const char*     LPCSTR;
typedef void*           HANDLE;
typedef void*           HMODULE;
typedef void*           HINSTANCE;
typedef void*           HWND;
typedef void*           HDC;
typedef void*           HBRUSH;
typedef void*           HFONT;
typedef void*           HGDIOBJ;
typedef void*           HPEN;
typedef intptr_t (WINAPI* FARPROC)();  // parse-only
typedef void*           HICON;
typedef void*           HCURSOR;
typedef void*           HMENU;
typedef DWORD           COLORREF;
typedef DWORD*          LPDWORD;
typedef WORD*           LPWORD;
typedef BYTE*           LPBYTE;
typedef char16_t        WCHAR;
typedef wchar_t*        LPWSTR;
typedef const wchar_t* LPCWSTR;
typedef LONG            HRESULT;
typedef UINT            UINT_PTR;
typedef DWORD           DWORD_PTR;
typedef size_t          SIZE_T;

typedef intptr_t        INT_PTR;
typedef uintptr_t       UINT_PTR2;
typedef intptr_t        LRESULT;
typedef uintptr_t       WPARAM;
typedef intptr_t        LPARAM;

#define MAX_PATH 260
#define CALLBACK_PTR(x)

struct RECT { LONG left, top, right, bottom; };
typedef RECT* LPRECT;
struct POINT { LONG x, y; };
typedef POINT* LPPOINT;
struct SIZE { LONG cx, cy; };
typedef SIZE* LPSIZE;

/* PE headers (the source declares extern __ImageBase of this type) */
struct IMAGE_DOS_HEADER { WORD e_magic, e_cblp, e_cp, e_crlc, e_cparhdr;
    WORD e_minalloc, e_maxalloc, e_ss, e_sp, e_csum, e_ip, e_cs;
    WORD e_lfarlc, e_ovno, e_res[4], e_oemid, e_oeminfo, e_res2[10];
    LONG e_lfanew; };
struct IMAGE_FILE_HEADER { WORD Machine, NumberOfSections; DWORD TimeDateStamp;
    DWORD PointerToSymbolTable, NumberOfSymbols; WORD SizeOfOptionalHeader,
    Characteristics; };
struct IMAGE_OPTIONAL_HEADER32 { WORD Magic; BYTE MajorLinkerVersion,
    MinorLinkerVersion; DWORD SizeOfCode, SizeOfInitializedData,
    SizeOfUninitializedData, AddressOfEntryPoint, BaseOfCode, BaseOfData;
    DWORD ImageBase, SectionAlignment, FileAlignment; WORD MajorOSVersion,
    MinorOSVersion, MajorImageVersion, MinorImageVersion, MajorSubsystemVersion,
    MinorSubsystemVersion; DWORD Win32VersionValue, SizeOfImage,
    SizeOfHeaders, CheckSum; WORD Subsystem, DllCharacteristics; DWORD
    SizeOfStackReserve, SizeOfStackCommit, SizeOfHeapReserve, SizeOfHeapCommit,
    LoaderFlags, NumberOfRvaAndSizes; };
struct IMAGE_NT_HEADERS32 { DWORD Signature; IMAGE_FILE_HEADER FileHeader;
    IMAGE_OPTIONAL_HEADER32 OptionalHeader; };
typedef IMAGE_NT_HEADERS32 IMAGE_NT_HEADERS;   // the source uses the short name
struct IMAGE_SECTION_HEADER { BYTE Name[8]; DWORD VirtualSize, VirtualAddress,
    SizeOfRawData, PointerToRawData, PointerToRelocations,
    PointerToLinenumbers; WORD NumberOfRelocations, NumberOfLinenumbers;
    DWORD Characteristics; };
struct IMAGE_IMPORT_DESCRIPTOR { DWORD OriginalFirstThunk, TimeDateStamp,
    ForwarderChain, Name, FirstThunk; };
struct MSG { HWND hwnd; UINT message; WPARAM wParam; LPARAM lParam;
             DWORD time; POINT pt; };
struct PAINTSTRUCT { HDC hdc; BOOL fErase; RECT rcPaint; BOOL fRestore;
                     BOOL fIncUpdate; BYTE rgbReserved[32]; };

struct SECURITY_ATTRIBUTES { DWORD nLength; LPVOID lpSecurityDescriptor;
                             BOOL bInheritHandle; };
typedef SECURITY_ATTRIBUTES* LPSECURITY_ATTRIBUTES;

struct CRITICAL_SECTION { void* DebugInfo; LONG LockCount; LONG RecursionCount;
                          HANDLE OwningThread; HANDLE LockSemaphore;
                          DWORD SpinCount; };
typedef CRITICAL_SECTION* LPCRITICAL_SECTION;
typedef CRITICAL_SECTION* CRITICAL_SECTION_PTR;

/* ---- fonts / GDI ---------------------------------------------------------- */
#define FW_NORMAL 400
#define FW_BOLD   700
#define ANSI_CHARSET 0
#define OUT_DEFAULT_PRECIS 0
#define CLIP_DEFAULT_PRECIS 0
#define DEFAULT_QUALITY 0
#define DRAFT_QUALITY 1
#define DEFAULT_PITCH 0
#define FF_DONTCARE 0
#define PROOF_QUALITY 2
#define CLIP_STROKE_PRECIS 2
#define OUT_CHARACTER_PRECIS 2

struct LOGFONTA { LONG lfHeight; LONG lfWidth; LONG lfEscapement;
                  LONG lfOrientation; LONG lfWeight; BYTE lfItalic;
                  BYTE lfUnderline; BYTE lfStrikeOut; BYTE lfCharSet;
                  BYTE lfOutPrecision; BYTE lfClipPrecision;
                  BYTE lfQuality; BYTE lfPitchAndFamily; CHAR lfFaceName[32]; };

/* ---- DrawText / text ------------------------------------------------------ */
#define DT_CENTER 0x0001
#define DT_VCENTER 0x0004
#define DT_SINGLELINE 0x0020
#define DT_END_ELLIPSIS 0x8000
#define DT_WORDBREAK 0x0010
#define DT_LEFT 0x0000
#define DT_NOPREFIX 0x0080
#define TA_LEFT 0
#define TA_RIGHT 2
#define TRANSPARENT 1
#define OPAQUE 2
#define PS_SOLID 0
#define PS_NULL 5
#define NULL_PEN 8
#define WHITE_BRUSH 0
#define LTGRAY_BRUSH 1
#define GRAY_BRUSH 2
#define DKGRAY_BRUSH 3
#define BLACK_BRUSH 4
#define NULL_BRUSH 5
#define DEFAULT_GUI_FONT 17
#define SYSTEM_FONT 13

/* ---- windows styles ------------------------------------------------------- */
#define WS_OVERLAPPED 0
#define WS_POPUP 0x80000000UL
#define WS_CHILD 0x40000000UL
#define WS_VISIBLE 0x10000000UL
#define WS_DISABLED 0x08000000UL
#define WS_CLIPSIBLINGS 0x04000000UL
#define WS_CAPTION 0x00C00000UL
#define WS_SYSMENU 0x00080000UL
#define WS_THICKFRAME 0x00040000UL
#define WS_MINIMIZEBOX 0x00020000UL
#define WS_MAXIMIZEBOX 0x00010000UL
#define WS_TABSTOP 0x00010000UL
#define WS_GROUP 0x00020000UL
#define WS_BORDER 0x00800000UL
#define WS_EX_TOPMOST 0x00000008UL
#define WS_EX_TOOLWINDOW 0x00000080UL
#define WS_EX_CLIENTEDGE 0x00000200UL
#define WS_EX_STATICEDGE 0x00020000UL
#define WS_EX_TRANSPARENT 0x00000020UL
#define WS_EX_DLGMODALFRAME 0x00000001UL

/* ---- button / edit / static styles --------------------------------------- */
#define BS_PUSHBUTTON 0
#define BS_DEFPUSHBUTTON 1
#define BS_CHECKBOX 2
#define BS_AUTOCHECKBOX 3
#define BS_RADIOBUTTON 4
#define BS_OWNERDRAW 0xB
#define BS_FLAT 0x8000
#define ES_LEFT 0
#define ES_CENTER 1
#define ES_MULTILINE 4
#define ES_AUTOHSCROLL 0x80
#define ES_AUTOVSCROLL 0x40
#define ES_PASSWORD 0x20
#define ES_READONLY 0x800
#define SS_LEFT 0
#define SS_CENTER 1
#define SS_RIGHT 2
#define SS_OWNERDRAW 0xD
#define SS_BITMAP 0xE

/* ---- messages ------------------------------------------------------------- */
#define WM_NULL 0
#define WM_CREATE 1
#define WM_DESTROY 2
#define WM_MOVE 3
#define WM_SIZE 5
#define WM_ACTIVATE 6
#define WM_SETFOCUS 7
#define WM_KILLFOCUS 8
#define WM_PAINT 0x000F
#define WM_CLOSE 0x0010
#define WM_QUIT 0x0012
#define WM_ERASEBKGND 0x0014
#define WM_SHOWWINDOW 0x0018
#define WM_SETFONT 0x0030
#define WM_GETFONT 0x0031
#define WM_GETTEXT 0x000D
#define WM_SETTEXT 0x000C
#define WM_GETTEXTLENGTH 0x000E
#define WM_COMMAND 0x0111
#define WM_TIMER 0x0113
#define WM_HSCROLL 0x0114
#define WM_VSCROLL 0x0115
#define WM_INITDIALOG 0x0110
#define WM_NOTIFY 0x004E
#define WM_ENTERIDLE 0x0121
#define WM_MOUSEMOVE 0x0200
#define WM_LBUTTONDOWN 0x0201
#define WM_LBUTTONUP 0x0202
#define WM_KEYDOWN 0x0100
#define WM_KEYUP 0x0101
#define WM_CHAR 0x0102
#define WM_SYSKEYDOWN 0x0104
#define WM_CTLCOLOR 0x0019
#define WM_CTLCOLORSTATIC 0x0138
#define WM_CTLCOLOREDIT 0x0133
#define WM_CTLCOLORBTN 0x0135
#define WM_CTLCOLORLISTBOX 0x0134
#define WM_DRAWITEM 0x002B
#define WM_MEASUREITEM 0x002C
#define WM_VKEYTOITEM 0x002E
#define WM_CHARTOITEM 0x002F
#define WM_USER 0x0400
#define WM_APP 0x8000
#define BM_CLICK 0x00F5
#define BM_GETCHECK 0x00F0
#define BM_SETCHECK 0x00F1
#define BN_CLICKED 0
#define BN_DOUBLECLICKED 5
#define EM_GETSEL 0x00B0
#define EM_SETSEL 0x00B1
#define EM_GETLINECOUNT 0x00BA
#define EM_LINEFROMCHAR 0x00C9
#define EM_LINEINDEX 0x00BB
#define EM_SETREADONLY 0x00CF
#define EN_CHANGE 0x0300

/* ---- show / misc ---------------------------------------------------------- */
#define SW_HIDE 0
#define SW_SHOW 5
#define SW_SHOWNA 8
#define SW_SHOWNORMAL 1
#define SW_SHOWDEFAULT 10
#define CS_HREDRAW 0x0002
#define CS_VREDRAW 0x0001
#define CS_DBLCLKS 0x0008
#define IDC_ARROW ((LPCSTR)32512)
#define IDC_IBEAM ((LPCSTR)32513)
#define MB_OK 0
#define MB_OKCANCEL 1
#define MB_YESNO 4
#define MB_ICONINFORMATION 0x40
#define MB_ICONWARNING 0x30
#define MB_ICONERROR 0x10
#define MB_ICONQUESTION 0x20
#define MB_TOPMOST 0x40000
#define MB_SETFOREGROUND 0x10000
#define SM_CXSCREEN 0
#define SM_CYSCREEN 1
#define IMAGE_ICON 1
#define LR_LOADFROMFILE 0x0010
#define GWL_STYLE (-16)
#define SWP_NOZORDER 0x0004
#define SWP_NOMOVE 0x0002
#define SWP_NOSIZE 0x0001

/* ---- virtual keys --------------------------------------------------------- */
#define VK_INSERT 45
#define VK_DELETE 46
#define VK_HOME 36
#define VK_END 35
#define VK_PRIOR 33
#define VK_NEXT 34
#define VK_LEFT 37
#define VK_UP 38
#define VK_RIGHT 39
#define VK_DOWN 40
#define VK_RETURN 13
#define VK_ESCAPE 27
#define VK_SPACE 32
#define VK_SHIFT 16
#define VK_CONTROL 17
#define VK_MENU 18
#define VK_TAB 9
#define VK_F1 112
#define VK_F2 113
#define VK_F3 114
#define VK_F4 115
#define VK_F5 116
#define VK_F6 117
#define VK_F7 118
#define VK_F8 119
#define VK_F9 120
#define VK_F10 121
#define VK_F11 122
#define VK_F12 123
#define VK_NUMPAD0 96
#define VK_MULTIPLY 106
#define VK_ADD 107
#define VK_LWIN 91

/* ---- process / memory ----------------------------------------------------- */
#define PAGE_NOACCESS 0x01
#define PAGE_READONLY 0x02
#define PAGE_READWRITE 0x04
#define PAGE_WRITECOPY 0x08
#define PAGE_EXECUTE 0x10
#define PAGE_EXECUTE_READ 0x20
#define PAGE_EXECUTE_READWRITE 0x40
#define PAGE_EXECUTE_WRITECOPY 0x80
#define MEM_COMMIT 0x1000
#define MEM_RESERVE 0x2000
#define MEM_DECOMMIT 0x4000
#define MEM_RELEASE 0x8000
#define MEM_FREE 0x10000
#define PROCESS_ALL_ACCESS 0x1F0FFF
#define INFINITE 0xFFFFFFFFUL
#define WAIT_OBJECT_0 0
#define WAIT_TIMEOUT 258
#define STILL_ACTIVE 259
#define DLL_PROCESS_ATTACH 1
#define DLL_PROCESS_DETACH 0
#define DLL_THREAD_ATTACH 2
#define DLL_THREAD_DETACH 3

/* ---- DRAWITEMSTRUCT ------------------------------------------------------- */
#define ODT_MENU 1
#define ODT_LISTBOX 2
#define ODT_COMBO 3
#define ODT_BUTTON 4
#define ODS_SELECTED 0x0001
#define ODS_GRAYED 0x0002
#define ODS_DISABLED 0x0004
#define ODS_CHECKED 0x0008
#define ODS_FOCUS 0x0010
#define ODS_DEFAULT 0x0020
#define ODS_HOTLIGHT 0x0040
#define ODS_INACTIVE 0x0080

struct DRAWITEMSTRUCT {
    UINT CtlType; UINT CtlID; UINT itemID; UINT itemAction; UINT itemState;
    HWND hwndItem; HDC hDC; RECT rcItem; ULONG itemData;
};

struct WNDCLASSA {
    UINT style;
    LRESULT (CALLBACK* lpfnWndProc)(HWND, UINT, WPARAM, LPARAM);
    int cbClsExtra; int cbWndExtra;
    HINSTANCE hInstance;
    HICON hIcon; HCURSOR hCursor; HBRUSH hbrBackground;
    LPCSTR lpszMenuName; LPCSTR lpszClassName;
};
typedef WNDCLASSA* PWNDCLASSA;

struct SYSTEMTIME { WORD wYear, wMonth, wDayOfWeek, wDay, wHour, wMinute,
                          wSecond, wMilliseconds; };
struct MEMORY_BASIC_INFORMATION { PVOID BaseAddress; PVOID AllocationBase;
    DWORD AllocationProtect; SIZE_T RegionSize; DWORD State;
    DWORD Protect; DWORD Type; };
void GetLocalTime(SYSTEMTIME*);
SIZE_T VirtualQuery(LPCVOID, MEMORY_BASIC_INFORMATION*, SIZE_T);
struct OVERLAPPED { ULONG Internal, InternalHigh; DWORD Offset, OffsetHigh;
                    HANDLE hEvent; };

/* ---- APIs (declared, not defined) ---------------------------------------- */
extern "C" {

/* kernel-ish */
HMODULE GetModuleHandleA(LPCSTR);
#define GetModuleHandle GetModuleHandleA
#define GetWindowText GetWindowTextA
#define SetWindowText SetWindowTextA
#define GetModuleFileName GetModuleFileNameA
#define LoadLibrary LoadLibraryA
#define MessageBox MessageBoxA
#define LoadCursor LoadCursorA
#define RegisterClass RegisterClassA
#define DefWindowProc DefWindowProcA
#define SendMessage SendMessageA
#define PostMessage PostMessageA
#define GetMessage GetMessageA
#define PeekMessage PeekMessageA
#define DispatchMessage DispatchMessageA
#define CreateWindowEx CreateWindowExA
#define DrawText DrawTextA
#define TextOut TextOutA
#define SetDlgItemText SetDlgItemTextA
#define GetDlgItemText GetDlgItemTextA
#define WritePrivateProfileString WritePrivateProfileStringA
#define GetPrivateProfileString GetPrivateProfileStringA
BOOL GetModuleFileNameA(HMODULE, LPSTR, DWORD);
FARPROC GetProcAddress(HMODULE, LPCSTR);
HMODULE LoadLibraryA(LPCSTR);
#define LOAD_WITH_ALTERED_SEARCH_PATH 0x8
HMODULE LoadLibraryExA(LPCSTR, HANDLE, DWORD);
#define GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS 4
#define GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT 2
BOOL GetModuleHandleExA(DWORD, LPCSTR, HMODULE*);
BOOL DisableThreadLibraryCalls(HMODULE);
BOOL FreeLibrary(HMODULE);
DWORD GetLastError(void);
void Sleep(DWORD);
HANDLE GetCurrentProcess(void);
DWORD GetCurrentThreadId(void);
DWORD GetCurrentProcessId(void);
BOOL CloseHandle(HANDLE);
HANDLE CreateThread(LPSECURITY_ATTRIBUTES, SIZE_T,
                    DWORD (WINAPI*)(LPVOID), LPVOID, DWORD, LPDWORD);
DWORD WaitForSingleObject(HANDLE, DWORD);
BOOL GetExitCodeThread(HANDLE, LPDWORD);
LONG InterlockedExchange(volatile LONG*, LONG);
LONG InterlockedCompareExchange(volatile LONG*, LONG, LONG);
LONG InterlockedIncrement(volatile LONG*);
LONG InterlockedDecrement(volatile LONG*);
void InitializeCriticalSection(CRITICAL_SECTION*);
void EnterCriticalSection(CRITICAL_SECTION*);
void LeaveCriticalSection(CRITICAL_SECTION*);
void DeleteCriticalSection(CRITICAL_SECTION*);
BOOL VirtualProtect(LPVOID, SIZE_T, DWORD, DWORD*);
BOOL FlushInstructionCache(HANDLE, LPCVOID, SIZE_T);
LPVOID VirtualAlloc(LPVOID, SIZE_T, DWORD, DWORD);
BOOL VirtualFree(LPVOID, SIZE_T, DWORD);
DWORD GetTickCount(void);
BOOL QueryPerformanceCounter(LONGLONG*);
BOOL QueryPerformanceFrequency(LONGLONG*);
BOOL IsBadReadPtr(LPCVOID, size_t);
DWORD TlsAlloc(void);
LPVOID TlsGetValue(DWORD);
BOOL TlsSetValue(DWORD, LPVOID);
BOOL TlsFree(DWORD);
void ExitProcess(UINT);
BOOL WriteProcessMemory(HANDLE, LPVOID, LPCVOID, SIZE_T, SIZE_T*);
BOOL ReadProcessMemory(HANDLE, LPCVOID, LPVOID, SIZE_T, SIZE_T*);
HANDLE OpenProcess(DWORD, BOOL, DWORD);
#define GENERIC_READ 0x80000000UL
#define GENERIC_WRITE 0x40000000UL
#define FILE_SHARE_READ 1
#define FILE_SHARE_WRITE 2
#define FILE_SHARE_DELETE 4
#define OPEN_EXISTING 3
#define CREATE_ALWAYS 2
#define FILE_ATTRIBUTE_NORMAL 0x80
#define INVALID_HANDLE_VALUE ((HANDLE)(intptr_t)-1)
HANDLE CreateFileA(LPCSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
BOOL ReadFile(HANDLE, LPVOID, DWORD, LPDWORD, OVERLAPPED*);
BOOL WriteFile(HANDLE, LPCVOID, DWORD, LPDWORD, OVERLAPPED*);
BOOL SetFilePointer(HANDLE, LONG, LONG*, DWORD);
BOOL CloseHandle(HANDLE);

/* profiles / ini */
UINT GetPrivateProfileIntA(LPCSTR, LPCSTR, INT, LPCSTR);
UINT GetPrivateProfileStringA(LPCSTR, LPCSTR, LPCSTR, LPSTR, UINT, LPCSTR);
BOOL WritePrivateProfileStringA(LPCSTR, LPCSTR, LPCSTR, LPCSTR);
UINT GetPrivateProfileSectionA(LPCSTR, LPSTR, UINT, LPCSTR);

/* user32 windowing */
BOOL RegisterClassA(const WNDCLASSA*);
BOOL UnregisterClassA(LPCSTR, HINSTANCE);
HWND CreateWindowExA(DWORD, LPCSTR, LPCSTR, DWORD, int, int, int, int,
                     HWND, HMENU, HINSTANCE, LPVOID);
BOOL DestroyWindow(HWND);
BOOL ShowWindow(HWND, int);
BOOL IsWindowVisible(HWND);
BOOL UpdateWindow(HWND);
BOOL InvalidateRect(HWND, const RECT*, BOOL);
BOOL GetClientRect(HWND, LPRECT);
BOOL GetWindowRect(HWND, LPRECT);
BOOL ScreenToClient(HWND, LPPOINT);
int MessageBoxA(HWND, LPCSTR, LPCSTR, UINT);
LRESULT DefWindowProcA(HWND, UINT, WPARAM, LPARAM);
LRESULT SendMessageA(HWND, UINT, WPARAM, LPARAM);
BOOL PostMessageA(HWND, UINT, WPARAM, LPARAM);
BOOL PostThreadMessageA(DWORD, UINT, WPARAM, LPARAM);
int GetMessageA(MSG*, HWND, UINT, UINT);
BOOL PeekMessageA(MSG*, HWND, UINT, UINT, UINT);
BOOL TranslateMessage(const MSG*);
LRESULT DispatchMessageA(const MSG*);
UINT_PTR SetTimer(HWND, UINT_PTR, UINT, void*);
BOOL KillTimer(HWND, UINT_PTR);
HWND SetFocus(HWND);
HWND GetFocus(void);
HWND GetDlgItem(HWND, int);
int GetDlgCtrlID(HWND);
BOOL GetDlgItemTextA(HWND, int, LPSTR, int);
BOOL SetDlgItemTextA(HWND, int, LPCSTR);
LONG GetWindowLongA(HWND, int);
LONG SetWindowLongA(HWND, int, LONG);
BOOL SetWindowPos(HWND, HWND, int, int, int, int, UINT);
SHORT GetAsyncKeyState(int);
SHORT GetKeyState(int);
HDC GetDC(HWND);
HDC BeginPaint(HWND, PAINTSTRUCT*);
BOOL EndPaint(HWND, const PAINTSTRUCT*);
int ReleaseDC(HWND, HDC);
BOOL AdjustWindowRect(LPRECT, DWORD, BOOL);
int GetSystemMetrics(int);
HCURSOR LoadCursorA(HINSTANCE, LPCSTR);
DWORD GetWindowThreadProcessId(HWND, LPDWORD);
BOOL IsWindow(HWND);
BOOL EnableWindow(HWND, BOOL);

/* text on windows */
int GetWindowTextA(HWND, LPSTR, int);
BOOL SetWindowTextA(HWND, LPCSTR);
int GetWindowTextLengthA(HWND);

/* GDI */
int SetBkMode(HDC, int);
COLORREF SetBkColor(HDC, COLORREF);
COLORREF SetTextColor(HDC, COLORREF);
UINT SetTextAlign(HDC, UINT);
BOOL TextOutA(HDC, int, int, LPCSTR, int);
BOOL DrawTextA(HDC, LPCSTR, int, LPRECT, UINT);
int FillRect(HDC, const RECT*, HBRUSH);
int FrameRect(HDC, const RECT*, HBRUSH);
BOOL RoundRect(HDC, int, int, int, int, int, int);
BOOL Rectangle(HDC, int, int, int, int);
BOOL DrawFocusRect(HDC, const RECT*);
BOOL InflateRect(LPRECT, int, int);
BOOL SetRect(LPRECT, int, int, int, int);
BOOL OffsetRect(LPRECT, int, int);
BOOL PtInRect(const RECT*, POINT);
HBRUSH CreateSolidBrush(COLORREF);
HPEN CreatePen(int, int, COLORREF);
HGDIOBJ SelectObject(HDC, HGDIOBJ);
BOOL DeleteObject(HGDIOBJ);
BOOL MoveToEx(HDC, int, int, LPPOINT);
BOOL LineTo(HDC, int, int);
HFONT CreateFontA(int, int, int, int, int, DWORD, DWORD, DWORD, DWORD,
                  DWORD, DWORD, DWORD, DWORD, LPCSTR);
HGDIOBJ GetStockObject(int);
BOOL GetTextExtentPoint32A(HDC, LPCSTR, int, LPSIZE);

/* compat shims */
int lstrlenA(LPCSTR);
LPSTR lstrcpyA(LPSTR, LPCSTR);
LPSTR lstrcatA(LPSTR, LPCSTR);
int lstrcmpA(LPCSTR, LPCSTR);
int lstrcmpiA(LPCSTR, LPCSTR);
LPSTR CharLowerBuffA(LPSTR, DWORD);

}  /* extern "C" */

/* RGB macro (GDI color order) */
#ifndef RGB
#define RGB(r, g, b) ((COLORREF)(((BYTE)(r) | ((WORD)((BYTE)(g)) << 8)) | \
                    (((DWORD)(BYTE)(b)) << 16)))
#endif

/* HIWORD/LOWORD */
#ifndef LOWORD
#define LOWORD(l) ((WORD)(((DWORD_PTR)(l)) & 0xFFFF))
#endif
#ifndef HIWORD
#define HIWORD(l) ((WORD)((((DWORD_PTR)(l)) >> 16) & 0xFFFF))
#endif
#ifndef MAKEINTRESOURCEA
#define MAKEINTRESOURCEA(i) ((LPCSTR)(UINT_PTR)(i))
#endif

#endif /* RIX_WINSTUB_H */
