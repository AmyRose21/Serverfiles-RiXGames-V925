#!/usr/bin/env python3
# s85_verify.py — verification of the S85 fixes in rixgm.cpp:
#   1. hash-table patch (baked Buddy2 expected-MD5 rewrite, self-MD5)
#   2. __stdcall exit-guards (stack hygiene on swallow)
#   3. full-path Buddy2_orig.dll loading with error codes
#   4. logged NULL-stub CreateBuddy2
# Plus: a REAL compiled test of the embedded MD5 + SwapTuples against
# Python's hashlib, and the S80-S84 regression suite.

import hashlib
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/z/my-project/repo" if os.path.isdir("/home/z/my-project/repo/work") \
    else os.path.dirname(HERE)
SRC = os.path.join(REPO, "work", "s80", "RiXGM", "src", "rixgm.cpp")
INI = os.path.join(REPO, "work", "s80", "RiXGM", "RiXGM.ini")
OURS = "/home/z/my-project/upload/Buddy2.dll"

results = []
def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("[PASS] " if ok else "[FAIL] ") + name + (("  — " + detail) if detail else ""))

src = open(SRC, encoding="utf-8").read()
ini = open(INI, encoding="utf-8").read()

code = re.sub(r"//[^\n]*", "", src)
code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
code = re.sub(r"'(?:\\.|[^'\\])*'", "''", code)
bal = {c: code.count(c) for c in "{}()[]"}
check("brace balance {==}", bal["{"] == bal["}"], f'{bal["{"]}/{bal["}"]}')
check("paren balance (==)", bal["("] == bal[")"], f'{bal["("]}/{bal[")"]}')
check("bracket balance [==]", bal["["] == bal["]"], f'{bal["["]}/{bal["]"]}')

# ---- S85: version + constants ----------------------------------------------
check("S85 version bumped", '#define RIXGM_VERSION  "1.1-fase1"' in src)
check("S85 Buddy2 hash slot VA 0x60136C",
      "kRixBuddy2HashVA = 0x60136C" in code)
check("S85 Buddy2 path str VA 0x601390",
      "kRixBuddy2PathVA = 0x601390" in code)
check("S85 retail baked hash for build verification",
      '"A03A9A44CC8623C57F9567435A0A4D5C"' in src)
check("S85 table layout cross-check vs path string",
      'memcmp((void*)(rix + (kRixBuddy2PathVA - kRixImageBase))' in code)
check("S85 SwapTuples loop i=2 step 3 swap s[i]<->s[i-2]",
      bool(re.search(r"for \(size_t i = 2; i < 32; i \+= 3\)", code))
      and bool(re.search(r"char t = s\[i\]; s\[i\] = s\[i-2\]; s\[i-2\] = t;", code)))
check("S85 self-MD5: opens own file with CreateFileA+ReadFile",
      "GetModuleFileNameA((HMODULE)&__ImageBase" in code
      and "CreateFileA(path, GENERIC_READ" in code
      and bool(re.search(r"while \(ReadFile\(f, buf, sizeof\(buf\)", code)))
check("S85 self-MD5 formats UPPERCASE (matches the game formatter)",
      '"%02X"' in src)
check("S85 patch is verified-then-written via VirtualProtect",
      "if (memcmp(slot, kRixBakedBuddy2, 32) != 0" in code
      and "memcpy(slot, self, 32);" in code
      and "FlushInstructionCache(GetCurrentProcess(), slot, 32)" in code)
check("S85 patch installed in DllMain before the init thread",
      bool(re.search(r"PatchBuddy2ExpectedHash\(\);[\s\S]{0,300}CreateThread", code)))
check("S85 patch ini-gated", 'patch_buddy2_hash", 1, ini)' in src)
check("S85 ini documents the key", "patch_buddy2_hash=1" in ini)
check("S85 MD5 tables present (K + shifts)",
      "0xd76aa478" in code and "0xeb86d391" in code
      and "7,12,17,22" in code and "6,10,15,21" in code)

# ---- S85: __stdcall guards (stack hygiene) ----------------------------------
check("S85 guards are __stdcall (ret 4 — heals the noreturn push)",
      bool(re.search(r"static void __stdcall Guard_exit\(int code\)", code))
      and bool(re.search(r"static void __stdcall Guard_uexit\(int code\)", code)))
check("S85 real CRT forward typedef stays __cdecl",
      "typedef void (__cdecl* PFN_crt_exit)(int);" in code)
check("S85 guard forwards exit(0) to the real CRT",
      code.count("((PFN_crt_exit)g_pfnRealExit)(code);") == 1
      and code.count("((PFN_crt_exit)g_pfnRealUExit)(code);") == 1)

# ---- S85: buddy_orig full-path loading --------------------------------------
check("S85 orig loaded by full path from own module dir",
      "LoadLibraryExA(origPath, NULL," in code
      and "LOAD_WITH_ALTERED_SEARCH_PATH" in code
      and "snprintf(origPath, sizeof(origPath)" in code)
check("S85 orig load failure logs GetLastError",
      "FAILED gle=%u" in src and "GetLastError()" in code)
check("S85 bare-name fallback kept (S80 behaviour)",
      bool(re.search(r"g_hBuddyOrig = LoadLibraryA\(BUDDY_ORIG_DLL\);", code)))
check("S85 unusable orig (proc missing) is unloaded",
      bool(re.search(r"FreeLibrary\(g_hBuddyOrig\);", code)))

# ---- S85: logged NULL-stub thunk ---------------------------------------------
check("S85 naked thunk guards the NULL path and logs it",
      bool(re.search(r"cmp\s+eax, offset NullStub_CreateBuddy2", src))
      and "call RixOnCreateBuddy2NoOrig" in src
      and "pushad" in src and "popad" in src)
check("S85 thunk still forwards untouched (rix_fwd: jmp eax)",
      bool(re.search(r"rix_fwd:\s*\n\s+jmp\s+eax", src)))
check("S85 non-MSVC fallback forwards the real argument (cdecl)",
      bool(re.search(r"extern \"C\" void CreateBuddy2\(void\* arg\)", src)))

# ---- REGRESSION S84 ----------------------------------------------------------
check("REGRESS S84 kill slots = verified rix.exe IAT VAs",
      "kIAT_exit                = 0x5FEE98" in code
      and "kIAT_uexit               = 0x5FED04" in code)
check("REGRESS S84 slot verification = GetProcAddress equality",
      bool(re.search(r"GetProcAddress\(hCrt, fnName\)", code))
      and bool(re.search(r"\(FARPROC\)\*slot != p", code)))
check("REGRESS S84 guard installed in DllMain",
      bool(re.search(r"InstallExitGuards\(\);", code)))
check("REGRESS S84 guard logs the intercepted kill with caller VA",
      'integrity-guard: exit(%d) intercepted' in src)
check("REGRESS S84 _ReturnAddress portability",
      bool(re.search(r"#define RIX_RETADDR\(\) _ReturnAddress\(\)", code))
      and bool(re.search(r"#define RIX_RETADDR\(\) __builtin_return_address\(0\)", code)))

# ---- REGRESSION S80-S83 -------------------------------------------------------
check("REGRESS S83 fastcall hook (self, dummy edx, text, flag)",
      bool(re.search(r"static void RIX_HOOKCC Hook_SendChatDataInGame\("
                     r"void\* self, void\* /\*edx\*/,\s*"
                     r"char\* text, int flag\)", src, re.S)))
check("REGRESS S83 pass-through calls the captured original",
      "g_pfnSendChatDataInGame(self, text, flag);" in code)
check("REGRESS S80 hook constants",
      "kIAT_SendChatDataInGame = 0x5FE094" in code
      and "kRixImageBase = 0x00400000" in code)
check("REGRESS S80 engine symbols resolved by name",
      "?SendChatDataInGame@CNet@@QAEXPADH@Z" in src
      and "?_pNetwork@@3PAVCNetworkLibrary@@A" in src)
check("REGRESS S80 NullStub kept (cdecl, caller cleans — 0x4907D2)",
      "static int __cdecl NullStub_CreateBuddy2() { return 0; }" in code)
check("REGRESS S80 DllMain never fails",
      "return TRUE;   // NEVER fail" in src)
check("REGRESS S80 DllMain detach still unloads/unhooks",
      "UnhookRixIat(kIAT_SendChatDataInGame, g_pfnOrigIatChat)" in code
      and "FreeLibrary(g_hBuddyOrig)" in code)

# ---- LIVE TEST: compile the embedded MD5 + SwapTuples and compare ----------
md5_start = src.index("// --- compact MD5")
md5_end = src.index("// MD5 of OUR OWN FILE")
md5_code = src[md5_start:md5_end]
# strip the leading comment block of the section
md5_code = md5_code[md5_code.index("#define RIX_F"):]

test_cpp = """#include <cstdio>
#include <cstring>
#include <cstdint>
#include <cstdlib>
#include <initializer_list>
typedef std::uint32_t DWORD;   // faithful 32-bit DWORD on Linux x64
%s
static void md5hex(const void* p, size_t n, char out[33]) {
    MD5Ctx c; MD5Init(&c); MD5Update(&c, p, n);
    unsigned char d[16]; MD5Final(d, &c);
    for (int i = 0; i < 16; ++i) sprintf(out + 2*i, "%%02X", d[i]);
    out[32] = 0;
}
int main(int argc, char** argv) {
    if (argc > 1 && std::strcmp(argv[1], "file") == 0) {
        // chunked file hash exactly like ComputeSelfMD5Upper (4096 chunks)
        FILE* f = std::fopen(argv[2], "rb");
        if (!f) return 2;
        MD5Ctx c; MD5Init(&c);
        unsigned char buf[4096]; size_t n;
        while ((n = std::fread(buf, 1, sizeof(buf), f)) != 0) MD5Update(&c, buf, n);
        std::fclose(f);
        unsigned char d[16]; MD5Final(d, &c);
        char out[33];
        for (int i = 0; i < 16; ++i) sprintf(out + 2*i, "%%02X", d[i]);
        out[32] = 0;
        std::printf("FILE %%s\\n", out);
        return 0;
    }
    char out[33];
    md5hex("", 0, out);           std::printf("V0 %%s\\n", out);
    md5hex("a", 1, out);          std::printf("V1 %%s\\n", out);
    md5hex("abc", 3, out);        std::printf("V3 %%s\\n", out);
    md5hex("abcdefghijklmnopqrstuvwxyz", 26, out); std::printf("V26 %%s\\n", out);
    char edge[128];
    for (int n : {55, 56, 57, 63, 64, 65, 127, 128}) {
        for (int i = 0; i < n; ++i) edge[i] = (char)('A' + (i %% 26));
        md5hex(edge, n, out);      std::printf("E%%d %%s\\n", n, out);
    }
    char s[33];
    std::strcpy(s, "A03A9A44CC8623C57F9567435A0A4D5C");
    SwapTuples(s);                 std::printf("SWAP %%s\\n", s);
    SwapTuples(s);                 std::printf("SWAP2 %%s\\n", s);
    return 0;
}
""" % md5_code

with tempfile.TemporaryDirectory() as td:
    tcpp = os.path.join(td, "md5test.cpp")
    tbin = os.path.join(td, "md5test")
    open(tcpp, "w").write(test_cpp)
    r = subprocess.run(["g++", "-O2", "-Wall", "-Wextra", "-o", tbin, tcpp],
                       capture_output=True, text=True)
    check("MD5/SwapTuples extract compiles with g++ -Wall -Wextra",
          r.returncode == 0, (r.stderr or "")[:400])
    if r.returncode == 0:
        r = subprocess.run([tbin], capture_output=True, text=True)
        got = dict(l.split(" ", 1) for l in r.stdout.strip().splitlines())
        ok = True
        # vectors vs hashlib
        vecs = {"V0": b"", "V1": b"a", "V3": b"abc",
                "V26": b"abcdefghijklmnopqrstuvwxyz"}
        for n in (55, 56, 57, 63, 64, 65, 127, 128):
            vecs[f"E{n}"] = bytes((ord('A') + (i % 26)) for i in range(n))
        for k, v in vecs.items():
            exp = hashlib.md5(v).hexdigest().upper()
            if got.get(k) != exp:
                ok = False
                check(f"MD5 vector {k}", False, f'{got.get(k)} != {exp}')
        check("MD5 vectors match hashlib (8 edge padding sizes incl.)", ok)
        check("SwapTuples(baked) == MD5(original Buddy2.dll)",
              got.get("SWAP") == "30AA9AC4468CC32F756593470A5D4A5C",
              f'got {got.get("SWAP")}')
        check("SwapTuples is an involution (swap(swap(x))==x)",
              got.get("SWAP2") == "A03A9A44CC8623C57F9567435A0A4D5C")
        if os.path.isfile(OURS):
            r2 = subprocess.run([tbin, "file", OURS], capture_output=True, text=True)
            fh = r2.stdout.strip().split(" ")[1] if r2.stdout.strip() else ""
            check("MD5 chunked-file path matches hashlib on our DLL",
                  fh == hashlib.md5(open(OURS, "rb").read()).hexdigest().upper(),
                  fh)

# ---- g++ -fsyntax-only of the whole rixgm.cpp with the winstub --------------
# MSVC SEH (__try/__except) has no g++ equivalent — neutralize it for the
# parse only (same technique as s84_verify.py).
with tempfile.NamedTemporaryFile("w", suffix=".cpp", delete=False) as tf:
    sed_src = re.sub(r"__try \{", "if (1) {", src)
    sed_src = re.sub(r"\} __except\(EXCEPTION_EXECUTE_HANDLER\) \{",
                     "} else if (0) {", sed_src)
    tf.write(sed_src)
    tmp = tf.name
r = subprocess.run(["g++", "-fsyntax-only", "-Wno-attributes", "-I",
                    os.path.join(HERE, "winstub"), tmp],
                   capture_output=True, text=True)
errs = r.stderr.strip()
check("g++ -fsyntax-only parses the full rixgm.cpp",
      r.returncode == 0 and "error" not in errs.lower(),
      errs[:500])
os.unlink(tmp)

fails = sum(1 for _, ok, _ in results if not ok)
print(f"\n{len(results) - fails}/{len(results)} checks passed")
sys.exit(1 if fails else 0)
