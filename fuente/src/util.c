/* S107 - module enumeration, address formatting, IAT hooking, safe probes */
#include "common.h"
#include <tlhelp32.h>

RixModule g_mods[RIX_MAX_MODULES];
int       g_modCount = 0;
DWORD     g_modsTick = 0; /* S109: freshness of the table (crash path avoids re-snapshot) */

/* ---------- paths ---------- */
static void DirOfSelf(char* out, int cch)
{
    out[0] = 0;
    if (!g_self) return;
    GetModuleFileNameA(g_self, out, cch);
    char* s = strrchr(out, '\\');
    if (s) *(s + 1) = 0; else out[0] = 0;
}
void GetIniPath(char* out, int cch)
{
    DirOfSelf(out, cch);
    _snprintf(out + strlen(out), cch - strlen(out) - 1, RIX_INI_NAME);
}
void GetLogPath(char* out, int cch)
{
    DirOfSelf(out, cch);
    _snprintf(out + strlen(out), cch - strlen(out) - 1, RIX_LOG_NAME);
}

/* ---------- module map ---------- */
void Mods_Refresh(void)
{
    g_modCount = 0;
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, 0);
    if (snap == INVALID_HANDLE_VALUE) return;
    MODULEENTRY32 me;
    ZeroMemory(&me, sizeof(me));
    me.dwSize = sizeof(me);
    if (Module32First(snap, &me)) {
        do {
            if (g_modCount >= RIX_MAX_MODULES) break;
            RixModule* m = &g_mods[g_modCount];
            int i;
            for (i = 0; me.szModule[i] && i < (int)sizeof(m->name) - 1; i++)
                m->name[i] = (char)me.szModule[i];
            m->name[i] = 0;
            m->base = (DWORD)me.modBaseAddr;
            m->size = me.modBaseSize;
            g_modCount++;
        } while (Module32Next(snap, &me));
    }
    CloseHandle(snap);
    g_modsTick = GetTickCount(); /* S109 */
}

const RixModule* Mods_FindAddr(DWORD addr, DWORD* offsetOut)
{
    int i;
    for (i = 0; i < g_modCount; i++) {
        if (addr >= g_mods[i].base && addr < g_mods[i].base + g_mods[i].size) {
            if (offsetOut) *offsetOut = addr - g_mods[i].base;
            return &g_mods[i];
        }
    }
    return NULL;
}

void Mods_FormatAddr(char* out, int cch, DWORD addr)
{
    DWORD off = 0;
    const RixModule* m = Mods_FindAddr(addr, &off);
    if (m) _snprintf(out, cch, "%s+0x%X", m->name, off);
    else   _snprintf(out, cch, "0x%08X", addr);
}

int IsSelfAddr(DWORD addr)
{
    DWORD off = 0;
    const RixModule* m = Mods_FindAddr(addr, &off);
    return m && (DWORD)g_self == m->base;
}

/* ---------- safe string probe (saferead.c guards) ---------- */
int ProbeStr(char* dst, const void* maybeStr, int maxChars)
{
    if (!dst || maxChars < 2) return 0;
    dst[0] = 0;
    DWORD addr = (DWORD)maybeStr;
    if (!addr || !SafeReadable((void*)addr, 1)) return 0;
    int i = 0;
    for (; i < maxChars - 1; i++) {
        unsigned char c = 0;
        if (!SafeReadByte(addr + i, &c)) break;
        if (c == 0) break;
        if (c < 0x20 || c > 0x7E) {
            if (c == '\n' || c == '\r' || c == '\t') { dst[i] = ' '; continue; }
            break; /* stop at non-printable */
        }
        dst[i] = (char)c;
    }
    dst[i] = 0;
    return i > 0;
}

/* ---------- IAT hooking ---------- */
typedef struct IatPatch {
    DWORD thunkVA;
    DWORD oldValue;
    char  modName[32];
} IatPatch;
static IatPatch g_iatPatches[RIX_MAX_MODULES * 2];
static int g_iatPatchCount = 0;

static void StrLower(char* s)
{
    for (; *s; s++) if (*s >= 'A' && *s <= 'Z') *s += 32;
}

/* scan one module's import table; patch matching thunks. SEH-free. */
static int IatHookModule(HMODULE mod, const char* modName,
                         const char* importDll, const char* funcName,
                         void* hookAddr, void* realAddr, const char* tag)
{
    int patched = 0;
    DWORD base = (DWORD)mod;
    DWORD e_lfanew = 0, importRva = 0;
    if (!SafeReadable((void*)base, 2)) return 0;
    if (*(WORD*)base != IMAGE_DOS_SIGNATURE) return 0;
    if (!SafeReadDword(base + 0x3C, &e_lfanew)) return 0;
    DWORD nt = base + e_lfanew;
    if (!SafeReadable((void*)nt, 4)) return 0;
    if (*(DWORD*)nt != IMAGE_NT_SIGNATURE) return 0;
    if (!SafeReadDword(nt + 0x80, &importRva)) return 0; /* OptHdr+0x68 = DataDirectory[IMPORT] */
    if (!importRva) return 0;

    char wantBase[64];
    _snprintf(wantBase, sizeof(wantBase), "%s", importDll);
    StrLower(wantBase);
    char* dot = strrchr(wantBase, '.');
    if (dot) *dot = 0;

    DWORD impRva = importRva;
    for (int di = 0; di < 128; di++) { /* descriptor loop, hard cap */
        DWORD desc = base + impRva + di * 20;
        DWORD nameRva = 0, firstThunk = 0, origThunk = 0;
        if (!SafeReadDword(desc + 12, &nameRva)) break;
        if (!SafeReadDword(desc + 16, &firstThunk)) break;
        if (!nameRva && !firstThunk) break;
        if (!SafeReadDword(desc + 0, &origThunk)) origThunk = 0;

        char dllName[64];
        if (!ProbeStr(dllName, (void*)(base + nameRva), sizeof(dllName))) continue;
        StrLower(dllName);
        dot = strrchr(dllName, '.');
        if (dot) *dot = 0;
        if (strcmp(dllName, wantBase) != 0) continue;

        if (!origThunk) origThunk = firstThunk;
        for (int idx = 0; idx < 4096; idx++) {
            DWORD intEntry = 0, iatEntry = 0;
            if (!SafeReadDword(base + origThunk + idx * 4, &intEntry)) break;
            if (!SafeReadDword(base + firstThunk + idx * 4, &iatEntry)) break;
            if (!intEntry && !iatEntry) break; /* end of thunk list */
            if (intEntry & 0x80000000) continue; /* by ordinal */
            char nm[64];
            if (!ProbeStr(nm, (void*)(base + intEntry + 2), sizeof(nm))) continue;
            if (strcmp(nm, funcName) != 0) continue;

            DWORD* slot = (DWORD*)(base + firstThunk + idx * 4);
            DWORD cur = iatEntry;
            if (cur == (DWORD)hookAddr) continue;          /* already ours */
            if (cur != (DWORD)realAddr) {
                Log_Write("[iat] %s!%s in %s already hooked by someone else "
                          "(cur=0x%08X) - NOT touching\r\n",
                          importDll, funcName, modName, cur);
                continue;
            }
            DWORD oldProt = 0;
            if (!VirtualProtect(slot, 4, PAGE_READWRITE, &oldProt)) continue;
            if (g_iatPatchCount < (int)(sizeof(g_iatPatches) / sizeof(g_iatPatches[0]))) {
                IatPatch* p = &g_iatPatches[g_iatPatchCount++];
                p->thunkVA = (DWORD)slot;
                p->oldValue = cur;
                _snprintf(p->modName, sizeof(p->modName), "%s", modName);
            }
            *slot = (DWORD)hookAddr;
            DWORD tmp;
            VirtualProtect(slot, 4, oldProt, &tmp);
            patched++;
            if (g_cfg.verbose)
                Log_Write("[iat] %s!%s in %s hooked (thunk 0x%08X)\r\n",
                          importDll, funcName, modName, (DWORD)slot);
        }
        return patched; /* dll matched once is enough */
    }
    return patched;
}

int IatHookAll(const char* importDll, const char* funcName,
               void* hookAddr, void* realAddr, const char* tag)
{
    int total = 0;
    Mods_Refresh();
    int i;
    for (i = 0; i < g_modCount; i++) {
        if (g_mods[i].base == (DWORD)g_self) continue;
        total += IatHookModule((HMODULE)g_mods[i].base, g_mods[i].name,
                               importDll, funcName, hookAddr, realAddr, tag);
    }
    if (total && g_cfg.verbose)
        Log_Write("[iat] %s: %d modules patched\r\n", tag, total);
    return total;
}

void IatUnhookAll(void)
{
    int i;
    for (i = 0; i < g_iatPatchCount; i++) {
        DWORD* slot = (DWORD*)g_iatPatches[i].thunkVA;
        DWORD oldProt = 0;
        if (VirtualProtect(slot, 4, PAGE_READWRITE, &oldProt)) {
            *slot = g_iatPatches[i].oldValue;
            DWORD tmp; VirtualProtect(slot, 4, oldProt, &tmp);
        }
    }
    g_iatPatchCount = 0;
}
