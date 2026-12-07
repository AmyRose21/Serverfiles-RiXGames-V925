#!/usr/bin/env python3
# s86_verify.py — verification of the FASE 2 (/rix command console) changes
# in rixgm.cpp, session S86:
#   1. static checks: version bump, hook integration (command first,
#      swallow, defensive pass-through), 120-byte chat cap, ini reads
#      ([commands] prefix/enabled, [macros] m1-m5), hash-patch result
#      capture, pure-block markers.
#   2. ASCII check of every double-quoted literal in rixgm.cpp and of the
#      whole RiXGM.ini (chat travels in the client codepage; em dashes /
#      accents inside literals would mojibake or break MSVC without /utf-8).
#   3. LIVE unit test: the RIX_CMD_PURE block is extracted VERBATIM from
#      the source, compiled with g++ -Wall -Wextra and run against a vector
#      table (prefix token boundaries, case, tabs, overflow truncation,
#      raw-rest preservation, RixEqI pairs).
#   4. regression: the embedded MD5 still matches hashlib (S85), S84 guards
#      __stdcall, S85 orig-load/hardening intact.
#   5. g++ -fsyntax-only of the full rixgm.cpp against scripts/winstub.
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

# ---- FASE 2: version + structure --------------------------------------------
check("S86 version bumped", '#define RIXGM_VERSION  "1.2-fase2"' in src)
check("S86 ready line announces fase2 + prefix",
      'fase2 ready. buddy_orig=0x%08X chatHook=%d prefix=%s' in src)
check("S86 pure block markers present exactly once each",
      src.count("RIX_CMD_PURE_BEGIN") == 1 and src.count("RIX_CMD_PURE_END") == 1)
check("S86 RixTryCommand forward-declared before the hook",
      bool(re.search(r"static bool RixTryCommand\(const char\* text\);"
                     r"[\s\S]{0,400}static void RIX_HOOKCC Hook_SendChatDataInGame",
                     src)))
check("S86 hook tries the console BEFORE logging/passthrough",
      bool(re.search(r"if \(RixTryCommand\(text\)\) return;",
                     code)) and
      code.index("RixTryCommand(text)") < code.index("pfn(self, text, flag)"))
check("S86 consumed line never forwarded (no original call in the swallow path)",
      bool(re.search(r"if \(RixTryCommand\(text\)\) return;", code)))
check("S86 pass-through is defensive (IAT fallback, never NULL call)",
      "if (!pfn && g_pfnOrigIatChat)" in code
      and "pfn = (PFN_SendChatDataInGame)g_pfnOrigIatChat;" in code
      and "chat dropped: original SendChatDataInGame unresolved" in src
      and "pfn(self, text, flag);" in code)
check("S86 hook refreshes the CNet instance on every call",
      "if (self) g_pCNetInstance = self;" in code)
check("S86 SendInGameChat enforces the 120-byte server cap",
      "if (strlen(msg) > 120)" in code
      and "send-chat dropped: len %d > 120 cap" in src)
check("S86 RixReply buffers keep lines under the cap (112 body / 128 line)",
      "char body[112];" in code and "char line[128];" in code
      and bool(re.search(r"snprintf\(line, sizeof\(line\), \"\[RiXGM\] %s\", body\)",
                         src)))
check("S86 hash-patch result captured for /rix status",
      "g_bHashPatched = PatchBuddy2ExpectedHash();" in code)
check("S86 vsnprintf guarded for pre-2015 MSVC",
      "#define vsnprintf _vsnprintf" in src)
check("S86 dispatch table covers every documented command",
      all(f'RixEqI(cl.cmd, "{c}")' in src for c in
          ["help", "ayuda", "ver", "version", "status", "estado", "echo",
           "announce", "anuncio", "f7", "repeat", "repetir", "log",
           "reload", "recargar", "macros"])
      and "cl.cmd[0] == 'm'" in src)
check("S86 unknown command replies with help hint",
      'comando desconocido' in src)
check("S86 bare prefix (empty cmd) falls back to help",
      bool(re.search(r"if \(!cl\.cmd\[0\] \|\| RixEqI\(cl\.cmd, \"help\"\)", src)))
check("S86 commands gated by ini flag",
      "if (!cfg_commandsOn) return false;" in code)
check("S86 LoadConfig reads [commands] enabled+prefix and m1..m5",
      'GetPrivateProfileIntA("commands", "enabled", 1, ini)' in src
      and 'GetPrivateProfileStringA("commands", "prefix", "/rix"' in src
      and 'GetPrivateProfileStringA("macros", key, ""' in src
      and 'snprintf(key, sizeof(key), "m%d", i+1)' in src)
check("S86 /rix f7 persists via WritePrivateProfileStringA",
      'WritePrivateProfileStringA("messages", "announce_text"' in src)
check("S86 ini paths remembered for reload",
      "strncpy(g_szIniPath, ini" in code and "strncpy(g_szIniDir, dir" in code)
check("S86 strtol include present",
      "#include <cstdlib>" in src)

# ---- ASCII check (chat literals + ini) ---------------------------------------
bad = []
for m in re.finditer(r'"((?:\\.|[^"\\\n])*)"', src):
    for ch in m.group(1):
        if ord(ch) > 127:
            bad.append(f'{m.group(1)[:40]!r} has U+{ord(ch):04X}')
check("S86 every string literal in rixgm.cpp is pure ASCII",
      not bad, "; ".join(bad[:4]))
check("S86 RiXGM.ini is pure ASCII (codepage-safe for the 2012 client)",
      all(b < 128 for b in ini))
check("S86 ini documents [commands] and [macros]",
      b"[commands]" in ini and b"[macros]" in ini
      and b"prefix=/rix" in ini and b"m1=" in ini)

# ---- LIVE unit test: RIX_CMD_PURE extracted verbatim -------------------------
# (the marker lines themselves are navigation comments, not C++ — dropped)
_all = src.splitlines(True)
_lines = [l for l in _all
          if "RIX_CMD_PURE_BEGIN" not in l and "RIX_CMD_PURE_END" not in l]
_s = next(i for i, l in enumerate(_lines) if l.startswith("struct RixCmdLine"))
_e = next(i for i, l in enumerate(_lines)
          if l.startswith("// One console reply line"))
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
    {"  /rix echo hola mundo", "/rix"},
    {"/rixfoo", "/rix"},
    {"/rixfoo help", "/rix"},
    {"/rixx help", "/rix"},
    {"/rix", "/rixfoo"},
    {"/rixfoo help", "/rixfoo"},
    {"/gm ayuda", "/gm"},
    {"/rix   ", "/rix"},
    {"/rix\\t echo\\t tab\\t test", "/rix"},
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

exp_e = ["1", "1", "0", "1", "1", "1", "1", "0"]   # ("off","no") is the negative pair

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

        # expected: (parseOk, cmd, rest)
        exp = {
            0:  ("1", "", ""),                      # bare /rix -> help
            1:  ("1", "help", ""),
            2:  ("1", "HELP", ""),                  # case kept, RixEqI compares
            3:  ("1", "echo", "hola mundo"),
            4:  ("0", "", ""),                      # /rixfoo not ours
            5:  ("0", "", ""),
            6:  ("0", "", ""),                      # /rixx not ours
            7:  ("0", "", ""),                      # text shorter than prefix
            8:  ("1", "help", ""),                  # custom prefix works
            9:  ("1", "ayuda", ""),
            10: ("1", "", ""),                      # trailing blanks -> help
            11: ("1", "echo", "tab\t test"),        # raw rest, inner tabs kept
            12: ("1", "repeat", "3 hola"),
            13: ("1", "echo", ""),
            14: ("0", "", ""),                      # prefix not at start
            15: ("1", "a" * 23, "b c"),                  # 30a token -> 23a cap (cmd[24])
            16: ("1", "echo", ("0123456789" * 25)[:223]),  # rest truncation at 223
            17: ("1", "M3", ""),
        }
        ok = True
        for i, e in exp.items():
            g = got.get(("R", i))
            if g != e:
                ok = False
                check(f"parse case {i}", False, f"got {g}, want {e}")
        check("RixParseLine vectors (18 cases: boundaries, case, tabs, "
              "overflow, raw rest)", ok)
        eok = all(got.get(("E", i)) == (exp_e[i],) for i in range(8))
        check("RixEqI case-insensitive pairs (7 true + 1 false)", eok)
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
    char edge[57];
    for (int i = 0; i < 56; ++i) edge[i] = (char)('A' + (i %% 26));
    hex(edge, 56, out);              std::printf("E56 %%s\\n", out);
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
              and got.get("V3") == hashlib.md5(b"abc").hexdigest().upper()
              and got.get("E56") == hashlib.md5(
                  bytes((ord('A') + (i % 26)) for i in range(56))).hexdigest().upper())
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
                    os.path.join(HERE, "winstub"), tmp],
                   capture_output=True, text=True)
errs = r.stderr.strip()
check("g++ -fsyntax-only parses the full rixgm.cpp (FASE 2 included)",
      r.returncode == 0 and "error" not in errs.lower(), errs[:500])
os.unlink(tmp)

fails = sum(1 for _, ok, _ in results if not ok)
print(f"\n{len(results) - fails}/{len(results)} checks passed")
sys.exit(1 if fails else 0)
