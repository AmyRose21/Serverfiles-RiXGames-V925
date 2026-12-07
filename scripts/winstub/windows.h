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
#define PAGE_READWRITE 0x04
#define DLL_PROCESS_ATTACH 1
#define DLL_PROCESS_DETACH 0

// ---- S88 additions: SEH shim (syntax-only) + intrinsic ----
#define EXCEPTION_EXECUTE_HANDLER 1
#define __try       if (true)
#define __except(x) else if (x)
#ifndef IMAGE_DIRECTORY_ENTRY_IMPORT
struct _IMAGE_IMPORT_DESCRIPTOR; 
#endif
