#!/usr/bin/env python3
# s83_verify.py — static verification of the S83 C3865 fix in rixgm.cpp.
# Repo-relative: run from anywhere, it locates the repo via this file's path.
# Optional: pass the path of the ORIGINAL (pre-S83) rixgm.cpp as argv[1] to
# enable the one-time S80-vs-S83 diff check; otherwise that check is skipped.
# Also runs a g++ -fsyntax-only parse (with scripts/winstub stub headers and
# a sed transform of __try/__except) when g++ is available.

import os
import re
import sys
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SRC = os.path.join(REPO, "work", "s80", "RiXGM", "src", "rixgm.cpp")
STUB = os.path.join(HERE, "winstub")
ORIG = sys.argv[1] if len(sys.argv) > 1 else None

results = []
def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("[PASS] " if ok else "[FAIL] ") + name + (("  — " + detail) if detail else ""))

src = open(SRC, encoding="utf-8").read()
lines = src.splitlines()

# 1. brace/paren/bracket balance, computed on code with comments/strings stripped
code = re.sub(r"//[^\n]*", "", src)
code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
code = re.sub(r"'(?:\\.|[^'\\])*'", "''", code)
bal = {c: code.count(c) for c in "{}()[]"}
check("brace balance {==}", bal["{"] == bal["}"], f'{bal["{"]}/{bal["}"]}')
check("paren balance (==)", bal["("] == bal[")"], f'{bal["("]}/{bal[")"]}')
check("bracket balance [==]", bal["["] == bal["]"], f'{bal["["]}/{bal["]"]}')

# 2. NO RIX_THISCALL / __thiscall on FREE function DEFINITIONS (the C3865 bug)
free_def = re.findall(r"^[\w ]*RIX_THISCALL\s+\w+\s*\([^;]*\)\s*$", code, flags=re.M)
check("no RIX_THISCALL on free function definitions", not free_def,
      f"{len(free_def)} found" if free_def else "0 found")
naked_thiscall = re.findall(r"__thiscall\s+\w+\s*\(", code)
check("no raw __thiscall outside macro defs", len(naked_thiscall) == 0, f"{naked_thiscall}")

# 3. RIX_HOOKCC macro: MSVC = __fastcall, MinGW = attribute fastcall
check("RIX_HOOKCC = __fastcall (MSVC path)",
      bool(re.search(r"#define RIX_HOOKCC\s+__fastcall", code)))
check("RIX_HOOKCC = __attribute__((fastcall)) (MinGW path)",
      bool(re.search(r"#define RIX_HOOKCC\s+__attribute__\(\(fastcall\)\)", code)))

# 4. the hook signature: fastcall trampoline = 4 params, 2nd is unnamed dummy
m = re.search(r"static void RIX_HOOKCC Hook_SendChatDataInGame\(([^)]*)\)", code)
ok = False
detail = "signature not found"
if m:
    params = [p.strip() for p in m.group(1).split(",")]
    # comments are stripped, so 'void* /*edx*/' appears as 'void*'
    ok = (len(params) == 4 and params[0].startswith("void* self")
          and params[1].replace(" ", "") in ("void*", "void*/*edx*/")
          and params[2] == "char* text" and params[3] == "int flag")
    detail = f"params={params}"
check("hook = fastcall trampoline (self, dummy edx, text, flag)", ok, detail)

# 5. original-invocation inside the hook still passes exactly (self, text, flag)
check("hook pass-through call (self, text, flag)",
      bool(re.search(r"g_pfnSendChatDataInGame\(self, text, flag\);", code)))

# 6. typedef of the resolved original (thiscall fn POINTER, 3 params)
check("PFN_SendChatDataInGame typedef (thiscall ptr, 3 params)",
      bool(re.search(r"typedef void \(RIX_THISCALL \*PFN_SendChatDataInGame\)"
                     r"\(void\* self, char\* text, int flag\);", code)))

# 7. _CRT_SECURE_NO_WARNINGS defined BEFORE any include
fd, fi = src.find("#define _CRT_SECURE_NO_WARNINGS"), src.find("#include")
check("_CRT_SECURE_NO_WARNINGS before includes", 0 < fd < fi, f"define@{fd} include@{fi}")

# 8. optional diff vs the pre-S83 original (one-time gate)
if ORIG and os.path.exists(ORIG):
    import difflib
    diff = list(difflib.unified_diff(open(ORIG, encoding="utf-8").read().splitlines(),
                                     lines, "orig", "S83", n=0, lineterm=""))
    removed = [l[1:] for l in diff if l.startswith("-") and not l.startswith("---")]
    check("diff vs original: removals are exactly the 3 intended replaced lines",
          removed == ["// __thiscall on free functions: MSVC keyword, MinGW attribute",
                      "// -----------------------------------------------------------------------------",
                      "static void RIX_THISCALL Hook_SendChatDataInGame(void* self, char* text, int flag)"],
          f"removed={removed}")
else:
    print("[SKIP] diff vs original (pass the orig path as argv[1] to enable)")

# 9. IAT installer still casts the hook
check("IAT installer still casts Hook_SendChatDataInGame",
      bool(re.search(r"\(FARPROC\)Hook_SendChatDataInGame", code)))

# 10. naked CreateBuddy2 thunk + null stub intact (the load-bearing export)
naked = re.search(r"__declspec\(naked\) void CreateBuddy2\(\)", code)
asmjmp = re.search(r"__asm jmp dword ptr \[g_pfnOrigCreateBuddy2\]", code)
check("naked CreateBuddy2 thunk intact", bool(naked and asmjmp))
check("NullStub_CreateBuddy2 intact", bool(re.search(r"static int __cdecl NullStub_CreateBuddy2", code)))

# 11. all 7 baked engine.dll symbol names still present (S80 7/7 gate; in src)
syms = ["?SendChatDataInGame@CNet@@QAEXPADH@Z",
        "?SendChat@CNetworkLibrary@@QAEXKKABVCTString@@@Z",
        "??0CTString@@QAE@PBD@Z", "??1CTString@@QAE@XZ",
        "?_pNetwork@@3PAVCNetworkLibrary@@A", "?g_Field_Info@@3VFieldInfo@@A",
        "?CreateEventCreature@CSessionState@@QAEPAVCEntity@@AAVCPlacement3D@@VCTString@@@Z"]
missing = [s for s in syms if s not in src]
check("7/7 engine.dll export names present", not missing, f"missing: {missing}")

# 12. no leftover placeholder junk
junk = [t for t in ("TODO", "XXX", "FIXME", "undefined", "NaN") if t in code]
check("no TODO/XXX/FIXME junk", not junk, f"{junk}")

# 13. SEH block intact in SendInGameChat
check("SendInGameChat SEH guard intact",
      bool(re.search(r"__try\s*\{", code))
      and bool(re.search(r"__except\(EXCEPTION_EXECUTE_HANDLER\)", code)))

# 14. IAT constants unchanged (version gate safety)
for name, val in [("kRixImageBase", "0x00400000"),
                  ("kIAT_SendChatDataInGame", "0x5FE094"),
                  ("kIAT_pNetworkSlot", "0x5FE57C")]:
    check(f"{name} = {val}", re.search(name + r"\s*=\s*" + val, code) is not None)

# 15. real-compiler syntax parse (g++ + stub headers; SEH sed-transformed)
gxx = None
for cand in ("g++", "clang++"):
    if subprocess.run(["which", cand], capture_output=True).returncode == 0:
        gxx = cand
        break
if gxx and os.path.isdir(STUB):
    transformed = (src.replace("__try {", "if (1) {")
                      .replace("} __except(EXCEPTION_EXECUTE_HANDLER) {", "} else if (0) {"))
    with tempfile.NamedTemporaryFile("w", suffix=".cpp", delete=False,
                                     encoding="utf-8") as tf:
        tf.write(transformed)
        tmp = tf.name
    try:
        r = subprocess.run([gxx, "-fsyntax-only", "-std=c++03", "-I", STUB, tmp],
                           capture_output=True, text=True)
        hard = [l for l in (r.stderr or "").splitlines() if ": error" in l.lower()]
        # 'thiscall/fastcall attribute ignored' is EXPECTED on x64 hosts
        check(f"{gxx} -fsyntax-only parse clean (0 errors)", not hard,
              (r.stderr or "").strip()[:200])
    finally:
        os.unlink(tmp)
else:
    print("[SKIP] real-compiler parse (no g++/clang++ or missing winstub/ in sandbox)")

fails = [r for r in results if not r[1]]
print(f"\n===== {len(results) - len(fails)}/{len(results)} PASS =====")
sys.exit(1 if fails else 0)
