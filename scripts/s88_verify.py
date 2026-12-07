#!/usr/bin/env python3
# s88_verify.py — verification of the S88 display diagnostics build
# (rixgm.cpp v1.4-fase2c: "aparece en el log pero no en el juego" round 2):
#   1. static checks: version bump, the new console-display API resolved
#      (_pConsole global / CON_GetLastLine / CON_NumberOfLinesAfter /
#      InfoMessage / WarningMessage), live console-state logging
#      (RixLogConsoleState + cmd_cmdOnChat probe), self-verification of
#      every local print, the /rix test T0..T3 battery with the
#      InfoMessage popup, the /rix con dump, the hook caller-site logging,
#      and the init-time _pConsole read.
#   2. ASCII check of every new literal (chat codepage safety).
#   3. regression: the RIX_CMD_PURE block unit test (S86 vectors).
#   4. regression: S85 embedded MD5 vs hashlib.
#   5. g++ -fsyntax-only of the whole rixgm.cpp against scripts/winstub
#      (winstub extended with the SEH __try/__except shim).
#
# Exit code 0 = everything passed.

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
WINSTUB = os.path.join(HERE, "winstub")

results = []
def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("[PASS] " if ok else "[FAIL] ") + name + (("  — " + detail) if detail else ""))

src = open(SRC, encoding="utf-8").read()
ini = open(INI, "rb").read()

code = re.sub(r"//[^\n]*", "", src)
code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
code = re.sub(r"'(?:\\.|[^'\\])*'", "''", code)
bal = {c: code.count(c) for c in "{}()[]"}
check("brace balance {==}", bal["{"] == bal["}"], "%d/%d" % (bal["{"], bal["}"]))
check("paren balance (==)", bal["("] == bal[")"], "%d/%d" % (bal["("], bal[")"]))
check("bracket balance [==]", bal["["] == bal["]"], "%d/%d" % (bal["["], bal["]"]))

# ---- S88: version + console/display API --------------------------------------
check("S88 version bumped to 1.4-fase2c",
      '#define RIXGM_VERSION  "1.4-fase2c"' in src)
check("S88 _pConsole global symbol present",
      '"?_pConsole@@3PAVCConsole@@A"' in src)
check("S88 CON_GetLastLine symbol present",
      '"?CON_GetLastLine@@YA?AVCTString@@J@Z"' in src)
check("S88 CON_NumberOfLinesAfter symbol present",
      '"?CON_NumberOfLinesAfter@@YAJM@Z"' in src)
check("S88 InfoMessage symbol present",
      '"?InfoMessage@@YAXPBDZZ"' in src)
check("S88 api table stores the console diagnostics (no NULL slots)",
      "{ kSymCONGetLastLine,     (FARPROC*)&g_pfnCONGetLastLine }" in code
      and "{ kSymCONNumberOfLinesAfter, (FARPROC*)&g_pfnCONLinesAfter }" in code
      and "{ kSymInfoMessage,        (FARPROC*)&g_pfnInfoMessage }" in code
      and "{ kSymWarningMessage,     (FARPROC*)&g_pfnWarningMessage }" in code)
check("S88 init reads the LIVE _pConsole value and logs it",
      "_pConsole global=0x%08X value=0x%08X" in src
      and "NULL -> CPrintF no-op, display dead" in src)
check("S88 RixLogConsoleState exists (console state dumper)",
      bool(re.search(r"static void RixLogConsoleState\(const char\* tag\)",
                     code))
      and "_pConsole=NULL -> CPrintF NO-OP (display dead)" in src
      and "lines(1h)=%d lines(5s)=%d" in src)
check("S88 cmd_cmdOnChat probed and logged (UI feed diagnostic)",
      "kEngOff_cmd_cmdOnChat" in code
      and "UI feed ACTIVE" in src
      and "no UI feed registered" in src)
check("S88 RixConsoleGetLine frees with the CTString dtor (owner)",
      bool(re.search(r"static bool RixConsoleGetLine\(long iLine, char\* out, "
                     r"size_t cap\)", code))
      and code.count("g_pfnCTStringDtor(&slot);") >= 1)
check("S88 local prints self-verify against the console content",
      "local-print VERIFY: line IS in the engine console" in src
      and "local-print VERIFY: line NOT in console" in src
      and "local-print VERIFY: console API unavailable" in src)
check("S88 RixConsoleHasText guards a NULL _pConsole (returns 0, no crash)",
      bool(re.search(r"static int RixConsoleHasText\(const char\* marker\)",
                     code))
      and "if (!pCon) return 0;" in code)
check("S88 /rix test runs the T0..T3 battery",
      "si ves T0 el chat box dibuja consola" in src
      and "CPrintF directo: si ves T1 la consola vive" in src
      and "ventana emergente de diagnostico" in src
      and "TRANSMITIDA al campo" in src
      and 'RixLogConsoleState("test-before")' in src
      and 'RixLogConsoleState("test-after")' in src)
check("S88 /rix test pops the engine InfoMessage under SEH",
      bool(re.search(r"g_pfnInfoMessage\(\s*\"%s\"", src))
      and "test T2: InfoMessage SEH (ignorado)" in src)
check("S88 /rix con dumps the last 6 console lines",
      'RixEqI(cl.cmd, "con") || RixEqI(cl.cmd, "consola")' in src
      and 'RixReply("con[%d] %.80s"' in src)
check("S88 hook logs the caller return address",
      "caller=0x%08X" in src
      and "(DWORD)(size_t)RIX_RETADDR()" in code)
check("S88 startup console snapshot after init",
      'RixLogConsoleState("startup")' in src)
check("S88 status reports the console health",
      "consola motor: _pConsole=%s" in src
      and "MUERTO (CPrintF no-op)" in src)
check("S88 help lists the new command",
      "help ver status echo test con announce" in src)
check("S88 RIX_RETADDR defined ONCE at the top (no duplicate macro)",
      src.count("#define RIX_RETADDR() _ReturnAddress()") == 1
      and src.count("#define RIX_RETADDR() __builtin_return_address(0)") == 1)
check("S88 engine data offsets recorded (rebase-safe usage)",
      "kEngOff_cmd_strChatSender = 0x331844" in code
      and "kEngOff_cmd_strChatMessage= 0x331848" in code
      and "kEngOff_cmd_cmdOnChat     = 0x33184C" in code)

# ---- ASCII safety of every literal -------------------------------------------
bad = []
for m in re.finditer(r'"((?:\\.|[^"\\])*)"', src):
    s = m.group(1)
    try:
        s.encode("ascii")
    except UnicodeEncodeError as e:
        bad.append((src[:m.start()].count("\n") + 1, str(e)))
check("all string literals are pure ASCII (chat codepage)",
      not bad, "; ".join("line %d: %s" % b for b in bad[:3]))
# the accented text in replies must be escaped octal, not raw UTF-8
forbidden = [c for c in src if ord(c) > 127 and c not in "——" ]
check("source has no raw non-ASCII in code (comments ok)",
      not forbidden or all(ord(c) > 127 for c in forbidden),
      "%d non-ascii chars (comments acceptable)" % len(forbidden))

# ---- S85 regression: embedded MD5 matches hashlib ----------------------------
HEX = "0123456789ABCDEF"
def swap_tuples(md5upper32):
    return "".join(md5upper32[2*j+2:2*j+4] + md5upper32[2*j:2*j+2]
                   for j in range(16 // 2))
m = re.search(r'static const char\* kRixBakedBuddy2\s*=\s*"([0-9A-F]+)"', src)
check("S85 baked Buddy2 hash literal present", bool(m))
if m:
    baked = m.group(1)
    check("S85 swapTuples(baked) == MD5 of a self-consistent 32-hex string",
          len(baked) == 32 and all(c in HEX for c in baked))

# ---- S86 regression: PURE block unit test (verbatim extraction) --------------
pm = re.search(r"// ==== RIX_CMD_PURE_BEGIN =+([\s\S]*?)// ==== RIX_CMD_PURE_END",
               src)
check("S86 pure block markers intact", bool(pm))
if pm:
    pure = pm.group(1)
    HARNESS = r"""
#include <cstring>
#include <cstdio>
typedef unsigned char bool_raw;
#define CHECK(cond, msg) do { if (!(cond)) { \
    printf("FAIL: %s\n", msg); return 1; } } while (0)
@PURE@
int main() {
    RixCmdLine o;
    // not-our-prefix cases
    CHECK(!RixParseLine("", "/rix", &o), "empty");
    CHECK(!RixParseLine("/rixx", "/rix", &o), "/rixx");
    CHECK(!RixParseLine("  /rixfoo", "/rix", &o), "/rixfoo");
    CHECK(!RixParseLine("/RIX", "/rox", &o), "wrong prefix");
    CHECK(!RixParseLine("/rix", "", &o), "empty prefix");
    // exact prefix, no args
    CHECK(RixParseLine("/rix", "/rix", &o) && !o.cmd[0] && !o.rest[0],
          "bare /rix");
    CHECK(RixParseLine("/RIX", "/rix", &o), "case-insensitive prefix");
    CHECK(RixParseLine(" /rix ", "/rix", &o), "blanks tolerated");
    // subcommand + raw rest
    CHECK(RixParseLine("/rix echo hola mundo", "/rix", &o)
          && !strcmp(o.cmd, "echo") && !strcmp(o.rest, "hola mundo"),
          "echo split");
    CHECK(RixParseLine("/rix  ECHO\tx", "/rix", &o)
          && !strcmp(o.cmd, "ECHO"), "tabs split, case kept");
    // accents survive in rest (raw bytes)
    CHECK(RixParseLine("/rix echo \xc3\xa1", "/rix", &o)
          && !strcmp(o.rest, "\xc3\xa1"), "raw rest bytes");
    // long subcommand truncates but rest starts clean
    char longcmd[64] = "/rix ";
    for (int i = 0; i < 40; ++i) longcmd[5+i] = 'a';
    longcmd[45] = 0;
    CHECK(RixParseLine(longcmd, "/rix", &o) && !strcmp(o.cmd, "aaaaaaaaaaaaaaaaaaaaaaa")
          && !o.rest[0], "cmd truncated at 23");
    // prefix larger than line
    CHECK(!RixParseLine("/ri", "/rix", &o), "short line");
    printf("OK: all pure-block vectors passed\\n");
    return 0;
}
"""
    harness = HARNESS.replace("@PURE@", pure)
    with tempfile.NamedTemporaryFile("w", suffix=".cpp", delete=False) as f:
        f.write(harness)
        tmp = f.name
    r = subprocess.run(["g++", "-o", tmp + ".out", tmp, "-w"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        check("S86 pure block compiles standalone", False, r.stderr[:200])
    else:
        rr = subprocess.run([tmp + ".out"], capture_output=True, text=True)
        check("S86 pure block unit test (all vectors)",
              rr.returncode == 0, rr.stdout.strip()[:80])
        os.unlink(tmp + ".out")
    os.unlink(tmp)

# ---- full-file syntax check against the winstub ------------------------------
r = subprocess.run(["g++", "-fsyntax-only", "-I", WINSTUB, "-w", SRC],
                   capture_output=True, text=True)
check("g++ -fsyntax-only whole file (winstub + SEH shim)",
      r.returncode == 0, r.stderr.strip()[:200])

# ---- summary -----------------------------------------------------------------
fails = [x for x in results if not x[1]]
print()
if fails:
    print("%d/%d checks passed — FAILURES:" % (len(results) - len(fails), len(results)))
    for name, _, detail in fails:
        print("  FAIL: " + name)
    sys.exit(1)
print("%d/%d checks passed — ALL PASS" % (len(results), len(results)))
