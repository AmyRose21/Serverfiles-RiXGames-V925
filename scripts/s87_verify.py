#!/usr/bin/env python3
# s87_verify.py — verification of the S87 display fix ("aparece en el log
# pero no en el juego") in rixgm.cpp v1.3-fase2b:
#   1. static checks: version bump, new engine exports resolved
#      (PrintChatMessage / CPrintF / CTString ctor+dtor now STORED), the
#      RixPrintLocal display path + SEH fallback, replies go LOCAL
#      (RixReply -> RixPrintLocal, no SendInGameChat), transmit uses the
#      mirrored REAL flag (no hardcoded 0), TX echo for announce/repeat/
#      macro/F7 gated by echo_local, /rix test diagnostics command, ini
#      keys local_print/echo_local.
#   2. ASCII check of every literal (chat codepage safety).
#   3. LIVE unit test of the RIX_CMD_PURE block (unchanged from S86 —
#      regression: must still pass all 18 vectors).
#   4. regression: S85 embedded MD5 vs hashlib, S84/S85 structure intact.
#   5. g++ -fsyntax-only of the whole rixgm.cpp against scripts/winstub.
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

# ---- S87: version + display path ----------------------------------------------
check("S87 version bumped to 1.3-fase2b",
      '#define RIXGM_VERSION  "1.3-fase2b"' in src)
check("S87 PrintChatMessage mangled symbol present",
      '"?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z"' in src)
check("S87 CPrintF mangled symbol present",
      '"?CPrintF@@YAXPBDZZ"' in src)
check("S87 api table STORES the display functions (no NULL slots)",
      "{ kSymCTStringFromChar,   (FARPROC*)&g_pfnCTStringCtor }" in code
      and "{ kSymCTStringDtor,       (FARPROC*)&g_pfnCTStringDtor }" in code
      and "{ kSymPrintChatMessage,   (FARPROC*)&g_pfnPrintChatMessage }" in code
      and "{ kSymCPrintF,            (FARPROC*)&g_pfnCPrintF }" in code)
check("S87 RixPrintLocal exists and is SEH-guarded",
      bool(re.search(r"static void RixPrintLocal\(const char\* sender, "
                     r"const char\* text\)", code))
      and "local-print SEH -> CPrintF fallback" in src
      and "local-print ok (PrintChatMessage)" in src)
check("S87 RixPrintLocal requires the CTString ctor before calling",
      "cfg_localPrint && g_pfnPrintChatMessage && g_pfnCTStringCtor" in code)
check("S87 RixPrintLocal never transmits (no SendInGameChat inside it)",
      not re.search(r"static void RixPrintLocal[\s\S]{0,1800}SendInGameChat\(",
                    code))
check("S87 RixReply is LOCAL-ONLY (RixPrintLocal, no SendInGameChat)",
      bool(re.search(r"RixPrintLocal\(\s*\"\[RiXGM\]\", body\);", src))
      and not re.search(r"static void RixReply[\s\S]{0,600}SendInGameChat\(",
                        code))
check("S87 transmit mirrors the REAL flag (no hardcoded 0 anymore)",
      "g_pfnSendChatDataInGame(g_pCNetInstance, (char*)msg, (int)g_dwChatFlag);"
      in code
      and "g_pfnSendChatDataInGame(g_pCNetInstance, (char*)msg, 0);" not in code)
check("S87 hook captures the real flag on every line",
      "if (flag) g_dwChatFlag = (DWORD)flag;" in code)
check("S87 g_dwChatFlag defaults to the observed real value 1",
      "static DWORD g_dwChatFlag = 1;" in code)
check("S87 announce/repeat/macro/F7 all echo locally through RixPrintLocal",
      code.count("cfg_echoLocal) RixPrintLocal(") == 4)
check("S87 /rix test diagnostic command dispatched",
      'else if (RixEqI(cl.cmd, "test"))' in src
      and "RixCmdTest();" in code
      and bool(re.search(r"static void RixCmdTest\(\)", code)))
check("S87 test walks BOTH display routes + one transmit",
      bool(re.search(r"static void RixCmdTest[\s\S]{0,700}RixCPrintf\(", code))
      and bool(re.search(r"static void RixCmdTest[\s\S]{0,700}SendInGameChat\(",
                         code)))
check("S87 ready line reports the display state",
      "localPrint=%d (pcm=0x%08X cprintf=0x%08X)" in src)
check("S87 LoadConfig reads local_print + echo_local",
      'GetPrivateProfileIntA("commands", "local_print", 1, ini)' in src
      and 'GetPrivateProfileIntA("commands", "echo_local",  1, ini)' in src)
check("S87 help mentions test and the local nature of replies",
      "respuestas LOCALES" in src and "test" in src)
check("S87 transmit log line now labeled TX with the flag",
      'send-chat TX ok (flag=%d)' in src)

# ---- S86 regression: console structure still intact ---------------------------
check("S86 pure block markers present exactly once each",
      src.count("RIX_CMD_PURE_BEGIN") == 1 and src.count("RIX_CMD_PURE_END") == 1)
check("S86 hook tries the console BEFORE passthrough",
      bool(re.search(r"if \(RixTryCommand\(text\)\) return;", code))
      and code.index("RixTryCommand(text)") < code.index("pfn(self, text, flag)"))
check("S86 pass-through is defensive",
      "if (!pfn && g_pfnOrigIatChat)" in code
      and "pfn(self, text, flag);" in code)
check("S86 hook refreshes the CNet instance",
      "if (self) g_pCNetInstance = self;" in code)
check("S86 SendInGameChat enforces the 120-byte cap",
      "if (strlen(msg) > 120)" in code)
check("S86 dispatch table covers every documented command",
      all(f'RixEqI(cl.cmd, "{c}")' in src for c in
          ["help", "ayuda", "ver", "version", "status", "estado", "echo",
           "test", "announce", "anuncio", "f7", "repeat", "repetir", "log",
           "reload", "recargar", "macros"])
      and "cl.cmd[0] == 'm'" in src)
check("S86 /rix f7 persists via WritePrivateProfileStringA",
      'WritePrivateProfileStringA("messages", "announce_text"' in src)

# ---- ASCII check (chat literals + ini) -----------------------------------------
bad = []
for m in re.finditer(r'"((?:\\.|[^"\\\n])*)"', src):
    for ch in m.group(1):
        if ord(ch) > 127:
            bad.append(f'{m.group(1)[:40]!r} has U+{ord(ch):04X}')
check("every string literal in rixgm.cpp is pure ASCII", not bad,
      "; ".join(bad[:4]))
check("RiXGM.ini is pure ASCII",
      all(b < 128 for b in ini))
check("ini documents the S87 switches",
      b"local_print=1" in ini and b"echo_local=1" in ini
      and b"TRANSMIT-ONLY" in ini)

# ---- LIVE unit test: RIX_CMD_PURE extracted verbatim (S86 regression) ---------
_all = src.splitlines(True)
_lines = [l for l in _all
          if "RIX_CMD_PURE_BEGIN" not in l and "RIX_CMD_PURE_END" not in l]
_s = next(i for i, l in enumerate(_lines) if l.startswith("struct RixCmdLine"))
_e = next(i for i, l in enumerate(_lines)
          if l.startswith("// S87 - console printer fallback"))
pure = "".join(_lines[_s:_e])
assert "RixParseLine" in pure and "RixEqI" in pure \
    and "RixLowerAscii" in pure, "pure block extraction failed"

test_cpp = """#include <cstdio>
#include <cstring>
%(pure)s

struct Case { const char* text; const char* prefix; };
static const Case kCases[] = {
    {"/rix", "/rix"},
    {"/rix help", "/rix"},
    {"/RIX HELP", "/rix"},
    {"/rix echo hola mundo", "/rix"},
    {"/rixfoo", "/rix"},
    {"/rixfoo help", "/rix"},
    {"/rixx help", "/rix"},
    {"/rix", "/rixfoo"},
    {"/rixfoo help", "/rixfoo"},
    {"/gm test", "/gm"},
    {"/rix   ", "/rix"},
    {"/rix repeat 3 hola", "/rix"},
    {"/rix echo", "/rix"},
    {"hola /rix help", "/rix"},
    {"/rix aaaaaaaaaaaaaaaaaaaaaaaaaaaaa b c", "/rix"},
    {"/rix echo 01234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890123456789", "/rix"},
    {"/rix M3", "/rix"},
};
int main() {
    for (unsigned i = 0; i < sizeof(kCases)/sizeof(kCases[0]); ++i) {
        RixCmdLine cl;
        int ok = RixParseLine(kCases[i].text, kCases[i].prefix, &cl) ? 1 : 0;
        std::printf("R %%u\\t%%d\\t%%s\\t%%s\\n", i, ok, cl.cmd, cl.rest);
    }
    const char* ea[] = {"on","ON","onx","","no","NO","si","off"};
    const char* eb[] = {"on","on","on","","no","no","si","no"};
    for (unsigned i = 0; i < sizeof(ea)/sizeof(ea[0]); ++i)
        std::printf("E %%u\\t%%d\\n", i, RixEqI(ea[i], eb[i]) ? 1 : 0);
    std::printf("L %%d\\t%%d\\t%%d\\t%%d\\t%%d\\n",
        (int)RixLowerAscii('A'), (int)RixLowerAscii('Z'),
        (int)RixLowerAscii('a'), (int)RixLowerAscii('0'),
        (int)RixLowerAscii('/'));
    return 0;
}
""" % {"pure": pure}

exp_e = ["1", "1", "0", "1", "1", "1", "1", "0"]   # ("off","no") negative

with tempfile.TemporaryDirectory() as td:
    tcpp = os.path.join(td, "cmdtest.cpp")
    tbin = os.path.join(td, "cmdtest")
    open(tcpp, "w").write(test_cpp)
    r = subprocess.run(["g++", "-O2", "-Wall", "-Wextra", "-o", tbin, tcpp],
                       capture_output=True, text=True)
    check("pure block compiles standalone (g++ -Wall -Wextra)",
          r.returncode == 0, (r.stderr or "")[:400])
    if r.returncode == 0:
        r = subprocess.run([tbin], capture_output=True, text=True)
        lines = r.stdout.splitlines()
        got = {}
        for l in lines:
            if l.startswith("R "):
                parts = l.split("\t", 3)
                got[("R", int(parts[0].split()[1]))] = (
                    parts[1], parts[2], parts[3] if len(parts) > 3 else "")
            elif l.startswith("E "):
                parts = l.split("\t")
                got[("E", int(parts[0].split()[1]))] = (parts[1],)
            elif l.startswith("L "):
                got[("L", 0)] = tuple(l[2:].split("\t"))
        exp = {
            0:  ("1", "", ""),
            1:  ("1", "help", ""),
            2:  ("1", "HELP", ""),
            3:  ("1", "echo", "hola mundo"),
            4:  ("0", "", ""),
            5:  ("0", "", ""),
            6:  ("0", "", ""),
            7:  ("0", "", ""),
            8:  ("1", "help", ""),
            9:  ("1", "test", ""),
            10: ("1", "", ""),
            11: ("1", "repeat", "3 hola"),
            12: ("1", "echo", ""),
            13: ("0", "", ""),
            14: ("1", "a" * 23, "b c"),
            15: ("1", "echo", ("0123456789" * 25)[:223]),
            16: ("1", "M3", ""),
        }
        ok = True
        for i, e in exp.items():
            g = got.get(("R", i))
            if g != e:
                ok = False
                check(f"parse case {i}", False, f"got {g}, want {e}")
        check("RixParseLine vectors (17 cases, S86 regression)", ok)
        eok = all(got.get(("E", i)) == (exp_e[i],) for i in range(8))
        check("RixEqI case-insensitive pairs", eok)
        lok = got.get(("L", 0)) == ("97", "122", "97", "48", "47")
        check("RixLowerAscii ASCII-only lowering", lok)

# ---- REGRESSION S85: embedded MD5 still matches hashlib ----------------------
md5_start = src.index("// --- compact MD5")
md5_end = src.index("// MD5 of OUR OWN FILE")
md5_code = src[md5_start:md5_end]
md5_code = md5_code[md5_code.index("#define RIX_F"):]
md5_cpp = """#include <cstdio>
#include <cstring>
#include <cstdint>
typedef std::uint32_t DWORD;
%s
static void hex(const void* p, size_t n, char out[33]) {
    MD5Ctx c; MD5Init(&c); MD5Update(&c, p, n);
    unsigned char d[16]; MD5Final(d, &c);
    for (int i = 0; i < 16; ++i) sprintf(out + 2*i, "%%02X", d[i]);
    out[32] = 0;
}
int main() {
    char out[33];
    hex("", 0, out);                 std::printf("V0 %%s\\n", out);
    hex("abc", 3, out);              std::printf("V3 %%s\\n", out);
    char s[33];
    std::strcpy(s, "A03A9A44CC8623C57F9567435A0A4D5C");
    SwapTuples(s);                   std::printf("SWAP %%s\\n", s);
    return 0;
}
""" % md5_code
with tempfile.TemporaryDirectory() as td:
    tcpp = os.path.join(td, "md5test.cpp")
    tbin = os.path.join(td, "md5test")
    open(tcpp, "w").write(md5_cpp)
    r = subprocess.run(["g++", "-O2", "-o", tbin, tcpp],
                       capture_output=True, text=True)
    check("REGRESS S85 MD5 block still compiles", r.returncode == 0,
          (r.stderr or "")[:300])
    if r.returncode == 0:
        r = subprocess.run([tbin], capture_output=True, text=True)
        got = dict(l.split(" ", 1) for l in r.stdout.strip().splitlines())
        check("REGRESS S85 MD5 vectors vs hashlib",
              got.get("V0") == hashlib.md5(b"").hexdigest().upper()
              and got.get("V3") == hashlib.md5(b"abc").hexdigest().upper())
        check("REGRESS S85 swapTuples(baked) == MD5(original buddy2)",
              got.get("SWAP") == "30AA9AC4468CC32F756593470A5D4A5C")

# ---- REGRESSION S84/S85 (structure) ------------------------------------------
check("REGRESS S85 guards are __stdcall",
      bool(re.search(r"static void __stdcall Guard_exit\(int code\)", code))
      and bool(re.search(r"static void __stdcall Guard_uexit\(int code\)", code)))
check("REGRESS S85 patch is verified-then-written",
      "if (memcmp(slot, kRixBakedBuddy2, 32) != 0" in code
      and "memcpy(slot, self, 32);" in code)
check("REGRESS S85 orig loaded by full path",
      "LoadLibraryExA(origPath, NULL," in code)
check("REGRESS S84 kill slots intact",
      "kIAT_exit                = 0x5FEE98" in code
      and "kIAT_uexit               = 0x5FED04" in code)
check("REGRESS S80 hook constants intact",
      "kIAT_SendChatDataInGame = 0x5FE094" in code
      and "kRixImageBase = 0x00400000" in code)
check("REGRESS S80 DllMain never fails",
      "return TRUE;   // NEVER fail" in src)

# ---- g++ -fsyntax-only of the whole rixgm.cpp with the winstub ---------------
sed_src = re.sub(r"__try \{", "if (1) {", src)
sed_src = re.sub(r"\} __except\(EXCEPTION_EXECUTE_HANDLER\) \{",
                 "} else if (0) {", sed_src)
with tempfile.NamedTemporaryFile("w", suffix=".cpp", delete=False) as tf:
    tf.write(sed_src)
    tmp = tf.name
r = subprocess.run(["g++", "-fsyntax-only", "-Wno-attributes", "-I",
                    WINSTUB, tmp],
                   capture_output=True, text=True)
errs = r.stderr.strip()
check("g++ -fsyntax-only parses the full rixgm.cpp (S87 included)",
      r.returncode == 0 and "error" not in errs.lower(), errs[:500])
os.unlink(tmp)

fails = sum(1 for _, ok, _ in results if not ok)
print(f"\n{len(results) - fails}/{len(results)} checks passed")
sys.exit(1 if fails else 0)
