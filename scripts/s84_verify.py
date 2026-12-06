#!/usr/bin/env python3
# s84_verify.py — static verification of the S84 integrity exit-guard in
# rixgm.cpp (+ regression of the S80-S83 invariants that must NOT regress).
# Run from anywhere. Also runs a g++ -fsyntax-only parse with the winstub.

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
check("paren balance (==)", bal["("] == bal[")"], f"{bal['(']}/{bal[')']}")

# ---- S84: the guard exists and is correct ----
check("S84 guard functions present",
      bool(re.search(r"static void __cdecl Guard_exit\(int code\)", code))
      and bool(re.search(r"static void __cdecl Guard_uexit\(int code\)", code)))
check("S84 guard forwards exit(0) to the real CRT",
      code.count("((PFN_crt_exit)g_pfnRealExit)(code);") == 1
      and code.count("((PFN_crt_exit)g_pfnRealUExit)(code);") == 1)
check("S84 guard logs the intercepted kill",
      'integrity-guard: exit(%d) intercepted' in src)
check("S84 kill slots = verified rix.exe IAT VAs",
      "kIAT_exit                = 0x5FEE98" in code
      and "kIAT_uexit               = 0x5FED04" in code)
check("S84 slot verification = GetProcAddress equality",
      bool(re.search(r"GetProcAddress\(hCrt, fnName\)", code))
      and bool(re.search(r"\(FARPROC\)\*slot != p", code)))
check("S84 GetModuleHandleExA used with FROM_ADDRESS flag",
      "GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS" in code)
check("S84 guard installed in DllMain (before CreateThread)",
      bool(re.search(r"InstallExitGuards\(\);[\s\S]{0,400}CreateThread", code)))
check("S84 guard has ini kill-switch",
      'GetPrivateProfileIntA("integrity", "exit_guard", 1, ini)' in src)
check("S84 DllMain detach logs process-exit vs FreeLibrary",
      "process exiting" in src and "lpReserved" in code)
check("S84 _ReturnAddress portability (MSVC intrinsic / GCC builtin)",
      bool(re.search(r"#define RIX_RETADDR\(\) _ReturnAddress\(\)", code))
      and bool(re.search(r"#define RIX_RETADDR\(\) __builtin_return_address\(0\)", code)))
check("S84 intrin.h include is MSVC-only",
      bool(re.search(r"#if defined\(_MSC_VER\)\s*\n#include <intrin\.h>", code)))

# ---- regression: S80-S83 invariants ----
check("REGRESS naked CreateBuddy2 thunk intact",
      bool(re.search(r"extern \"C\" __declspec\(naked\) void CreateBuddy2\(\)", src))
      and "__asm jmp dword ptr [g_pfnOrigCreateBuddy2]" in src)
check("REGRESS NullStub (cdecl, caller-cleans — matches rix.exe:0x4907D2 add esp,4)",
      "static int __cdecl NullStub_CreateBuddy2() { return 0; }" in code)
check("REGRESS hook = fastcall trampoline (self, dummy edx, text, flag)",
      bool(re.search(r"static void RIX_HOOKCC Hook_SendChatDataInGame\("
                     r"void\* self, void\* /\*edx\*/", src)))
check("REGRESS hook pass-through call (self, text, flag)",
      "g_pfnSendChatDataInGame(self, text, flag);" in code)
check("REGRESS no RIX_THISCALL on free function definitions (C3865)",
      not re.findall(r"^[\w ]*RIX_THISCALL\s+\w+\s*\([^;]*\)\s*$", code, flags=re.M))
check("REGRESS IAT chat hook guard present (IatSlotPointsIntoEngine)",
      "IatSlotPointsIntoEngine" in code)
check("REGRESS _CRT_SECURE_NO_WARNINGS before includes",
      0 < src.find("#define _CRT_SECURE_NO_WARNINGS") < src.find("#include"))
check("REGRESS buddy_orig lazy load outside DllMain (loader-lock safety)",
      code.find("LoadLibraryA(BUDDY_ORIG_DLL)") > code.find("InitThread"))

# ---- ini ----
check("INI has [integrity] exit_guard=1",
      bool(re.search(r"\[integrity\][^\[]*exit_guard=1", ini)))

# ---- g++ -fsyntax-only (real compiler parse) ----
try:
    with tempfile.NamedTemporaryFile("w", suffix=".cpp", delete=False) as f:
        sed_src = re.sub(r"__try \{", "if (1) {", src)
        sed_src = re.sub(r"\} __except\(EXCEPTION_EXECUTE_HANDLER\) \{",
                         "} else if (0) {", sed_src)
        f.write(sed_src)
        tmp = f.name
    r = subprocess.run(["g++", "-fsyntax-only", "-I",
                        os.path.join(HERE, "winstub"), tmp],
                       capture_output=True, text=True, timeout=60)
    errs = [l for l in r.stderr.splitlines() if "error" in l.lower()]
    check("g++ -fsyntax-only parses clean", r.returncode == 0 and not errs,
          "; ".join(errs[:3]))
finally:
    try:
        os.unlink(tmp)
    except Exception:
        pass

fails = [r for r in results if not r[1]]
print(f"\n{len(results) - len(fails)}/{len(results)} checks passed")
sys.exit(1 if fails else 0)
