/* S107 - safe memory reading: VirtualQuery-based, no SEH (clang-mingw safe) */
#include "common.h"

int SafeReadable(const void* p, DWORD bytes)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (!p) return 0;
    DWORD addr = (DWORD)p;
    /* do not let a dword read straddle a page edge */
    if (bytes > 1 && (addr & 0xFFF) + bytes > 0x1000) {
        if (bytes == 4) return 0; /* caller re-checks per byte if needed */
    }
    if (VirtualQuery(p, &mbi, sizeof(mbi)) != sizeof(mbi)) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    if (mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ)) {
        /* executable-only pages are fine to READ as code, strings unlikely but ok */
    }
    return 1;
}

int SafeReadDword(DWORD addr, DWORD* out)
{
    if (!SafeReadable((void*)addr, 4)) return 0;
    *out = *(DWORD*)addr;
    return 1;
}

int SafeReadByte(DWORD addr, unsigned char* out)
{
    if (!SafeReadable((void*)addr, 1)) return 0;
    *out = *(unsigned char*)addr;
    return 1;
}
