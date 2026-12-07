#!/usr/bin/env python3
"""S90 verify — FASE 4 (v1.6-fase4) full verification.

Checks:
  1. Structure: every FASE 4 symbol / control id / ini key exists.
  2. Ini <-> code cross-check: [panel] keys match LoadConfig reads, the
     moderation templates ship EMPTY (the v925 server has no such chat
     commands - inert buttons, never a guessed syntax).
  3. GUI invariants: unique control ids, every button id in the table has
     a handler case, all controls fit the 352x420 client area, no
     BS_GROUPBOX (uncolorable label background on a dark panel).
  4. THREAD DISCIPLINE (the FASE 3 lesson): the GUI implementation block
     never calls a direct game-UI painter (RixPrintChannelLine /
     RixPrintRoomLine / RixPrintCtx / RixPrintLocal) - sends go through
     RixSendTextWhere only, cross-thread UI goes through PostMessage /
     the /rix dispatcher's PostMessage, the test button uses pure
     MessageBoxA (safe from any thread).
  5. ASCII: all string literals pure ASCII (CP1252-safe, no mojibake).
  6. Pure-block regression: the S86 parser unit vectors still pass.
  7. S84-S89 regression markers intact (guards/hash/PCM/console/detours).
  8. g++ -fsyntax-only of the whole file against scripts/winstub
     (extended with the S90 GUI stubs).
Exit code 0 = ALL PASS.
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)                      # repo/
SRC   = os.path.join(REPO, "work", "s80", "RiXGM", "src", "rixgm.cpp")
INIF  = os.path.join(REPO, "work", "s80", "RiXGM", "RiXGM.ini")
LEEME = os.path.join(REPO, "work", "s80", "RiXGM", "LEEME-S90-INSTALAR.txt")
WINSTUB = os.path.join(REPO, "scripts", "winstub")

fails = []
passes = 0
def check(name, ok, detail=""):
    global passes
    if ok:
        passes += 1
        print("  ok  %s" % name)
    else:
        fails.append(name)
        print("  FAIL %s %s" % (name, detail))

src = open(SRC, "r", encoding="latin-1").read()
inif = open(INIF, "r", encoding="latin-1").read()

print("== 1. structure ==")
for sym in ("RIXGM_VERSION  \"1.6-fase4\"", "cfg_panelOn", "cfg_panelKey",
            "cfg_panelShow", "cfg_pTmplKick", "cfg_pTmplBan", "cfg_pTmplMute",
            "cfg_pTmplNoCell", "cfg_pTmplAllowCell", "cfg_pCmdObserver",
            "cfg_pCmdAvanzar", "cfg_pCmdAviso", "cfg_pCmdSrvAviso",
            "cfg_pCmdRoomInfo", "cfg_pCmdAddBot",
            "RixpStatus", "RixpGetEdit", "RixpTemplate", "RixpSendTemplate",
            "RixpRefreshCtx", "RixpOnButton", "RixpPanelProc", "RixpGuiThread",
            "RixPanelStart", "RixCmdPanel", "kPanelCtrls", "g_hPanel",
            "g_hPanelStatus", "g_hPanelCtx", "g_hPanelThread",
            "g_dwPanelThreadId", "g_bPanelKeyLatch",
            "RIXP_ID_TARGET", "RIXP_ID_TEXT", "RIXP_ID_CUSTOM",
            "RIXP_BTN_OBSERVER", "RIXP_BTN_ADVANCE", "RIXP_BTN_ADDBOT",
            "RIXP_BTN_ROOMINFO", "RIXP_BTN_AVISO", "RIXP_BTN_SRVAVISO",
            "RIXP_BTN_KICK", "RIXP_BTN_BAN", "RIXP_BTN_MUTE",
            "RIXP_BTN_NOCELL", "RIXP_BTN_ALLOWCELL", "RIXP_BTN_ANNOUNCE",
            "RIXP_BTN_MBASE", "RIXP_BTN_CUSTOM", "RIXP_BTN_RELOAD",
            "RIXP_BTN_TEST", "RIXP_BTN_HIDE", "RIXP_ID_STATUS", "RIXP_ID_CTX",
            "RIXP_WM_TOGGLE"):
    check("symbol %s" % sym, sym in src)

# /rix panel wired into the dispatcher + help + status
check("dispatcher has panel branch",
      'RixEqI(cl.cmd, "panel") || RixEqI(cl.cmd, "gui")' in src)
check("help mentions panel", "panel [on|off] - ventana GM" in src)
check("status shows panel state", "panel=%s ventana=%s" in src)
check("InitThread starts the panel", "if (cfg_panelOn) RixPanelStart();" in src)
check("detach stops the GUI thread",
      "PostThreadMessageA(g_dwPanelThreadId, WM_QUIT, 0, 0)" in src)

# FASE 3 regression (the panel rides on these, unchanged)
for sym in ("kRixFn_SendChannelChat", "kRixFn_SendFieldChatTCP",
            "RixSendTextWhere", "RixEchoAsync", "RixIsInMatch",
            "HotkeyLoop", "g_detLobby", "g_detRoom"):
    check("FASE3 marker %s" % sym, sym in src)

print("== 2. ini <-> code ==")
panel_sec = inif.split("[panel]", 1)
check("[panel] section in ini", len(panel_sec) == 2)
if len(panel_sec) == 2:
    sec = panel_sec[1].split("[", 1)[0]
    def ini_val(key):
        m = re.search(r"^[ \t]*%s[ \t]*=[ \t]*([^\r\n]*)" % key, sec, re.M)
        return m.group(1).strip() if m else None
    for key in ("enabled", "toggle_key", "show_on_start",
                "kick", "ban", "mute", "nocell", "allowcell",
                "cmd_observer", "cmd_avanzar", "cmd_aviso",
                "cmd_srvaviso", "cmd_roominfo", "cmd_addbot"):
        check("ini key %s" % key, re.search(r"^\s*%s\s*=" % key, sec, re.M) is not None)
    # every ini [panel] value key is READ by LoadConfig
    for key in ("\"panel\", \"enabled\"", "\"panel\", \"toggle_key\"",
                "\"panel\", \"show_on_start\"", "\"panel\", \"kick\"",
                "\"panel\", \"ban\"", "\"panel\", \"mute\"",
                "\"panel\", \"nocell\"", "\"panel\", \"allowcell\"",
                "\"cmd_observer\"", "\"cmd_avanzar\"", "\"cmd_aviso\"",
                "\"cmd_srvaviso\"", "\"cmd_roominfo\"", "\"cmd_addbot\""):
        check("LoadConfig reads %s" % key, key in src)
    # the shipped moderation templates are EMPTY (honest defaults)
    for key in ("kick", "ban", "mute", "nocell", "allowcell"):
        check("ini %s ships EMPTY" % key, ini_val(key) == "")
    # the six real v925 commands ship as the fixed buttons
    for key, val in (("cmd_observer", "/observer"), ("cmd_avanzar", "/avanzar"),
                     ("cmd_aviso", "/aviso %s"), ("cmd_srvaviso", "/servidor %s"),
                     ("cmd_roominfo", "/roominfo"), ("cmd_addbot", "/addbot")):
        check("ini %s = %s" % (key, val), ini_val(key) == val, repr(ini_val(key)))
    check("toggle_key default 45 (INSERT)", ini_val("toggle_key") == "45")

# the ini documents the server truth (so the user does not "fill" kick with
# a made-up command and think it works)
check("ini documents the v925 command truth",
      "NO existe /kick" in inif and "ban = panel web" in inif)

print("== 3. GUI invariants ==")
# resolve symbolic RIXP_* ids from the #defines
defines = {}
for m2 in re.finditer(r"^#define\s+(RIXP_[A-Z_]+)\s+(\d+)[ \t]*(?://.*)?$",
                      src, re.M):
    defines[m2.group(1)] = int(m2.group(2))
check("RIXP id defines parsed", len(defines) >= 20, str(sorted(defines)))
def resolve(tok):
    tok = tok.strip()
    m = re.match(r"^([A-Za-z0-9_]+)(?:\s*\+\s*(\d+))?$", tok)
    if not m:
        return None
    base = int(m.group(1)) if m.group(1).isdigit() else defines.get(m.group(1))
    if base is None:
        return None
    return base + (int(m.group(2)) if m.group(2) else 0)

# unique control ids in the table
tbl = re.search(r"kPanelCtrls\[\]\s*=\s*\{(.*?)\n\};", src, re.S)
check("control table found", tbl is not None)
if tbl:
    rows = re.findall(
        r"\{\s*\"(STATIC|EDIT|BUTTON)\",\s*\"[^\"]*\",\s*([A-Za-z0-9_]+|\d+),\s*"
        r"([A-Za-z0-9_]+|\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*"
        r"([A-Za-z0-9_]+(?:\s*\+\s*\d+)?),\s*(?:true|false)\s*\}", tbl.group(1))
    ids = [resolve(r[7]) for r in rows]
    check("all table ids resolvable", all(i is not None for i in ids),
          str([r[7] for r in rows if resolve(r[7]) is None]))
    ids = [i for i in ids if i is not None]
    check("control ids unique", len(ids) == len(set(ids)), str(ids))
    check("control count >= 30", len(ids) >= 30, str(len(ids)))
    # every RIXP_BTN_* case in RixpOnButton has a table entry
    btn_names = set(re.findall(r"case RIXP_BTN_([A-Z]+):", src))
    missing = [n for n in btn_names
               if defines.get("RIXP_BTN_" + n) not in ids]
    # MBASE uses case RIXP_BTN_MBASE + 0..4 (resolved ids 2131..2135)
    mbase = defines.get("RIXP_BTN_MBASE")
    if "MBASE" in btn_names:
        missing = [n for n in missing if n != "MBASE"]
        for k in range(5):
            if (mbase + k) not in ids:
                missing.append("MBASE+%d" % k)
    check("every button case exists in the table", not missing, str(missing))
    # all controls inside the 352x420 client rect
    oob = []
    for cls, ex, st, x, y, w, h, cid in rows:
        if int(x) + int(w) > 352 or int(y) + int(h) > 420:
            oob.append((cls, cid, x, y, w, h))
    check("all controls fit 352x420", not oob, str(oob[:4]))
    # no group boxes (label bg is WM_CTLCOLORBTN - not colorable)
    check("no BS_GROUPBOX in the table", "GROUPBOX" not in tbl.group(1))
# the window is topmost + toolwindow (trainer style), popup + caption
check("window style WS_POPUP|WS_CAPTION|WS_SYSMENU + EX_TOPMOST|EX_TOOLWINDOW",
      "WS_EX_TOPMOST | WS_EX_TOOLWINDOW" in src and
      "WS_POPUP | WS_CAPTION | WS_SYSMENU" in src)
check("toggle edge-detected (latch)",
      "g_bPanelKeyLatch" in src and "SendMessageA(h, RIXP_WM_TOGGLE, 2, 0)" in src)
check("WM_CLOSE hides instead of destroying",
      "case WM_CLOSE:" in src and "ShowWindow(h, SW_HIDE);" in src)
check("test button uses pure MessageBoxA",
      "MessageBoxA(NULL," in src and "MB_OK | MB_ICONINFORMATION" in src)
check("template splice is manual (no sprintf of user data)",
      "static void RixpTemplate" in src and "strstr(tmpl, \"%s\")" in src)
check("120-byte cap kept on panel sends",
      src.count("strlen(line) > 120") >= 1 and "strlen(val) > 120" in src)

print("== 4. thread discipline (GUI block never paints game UI) ==")
gui = src.split("RixpStatus(const char* fmt", 1)
check("GUI implementation block found", len(gui) == 2)
if len(gui) == 2:
    block = gui[1].split("// ---------------------------------------------------------------------------\n// S84 INTEGRITY", 1)[0]
    block = block.split("RixPanelStart", 1)[0] if "RixPanelStart" in block else block
    for forbidden in ("RixPrintChannelLine", "RixPrintRoomLine",
                      "RixPrintCtx", "RixPrintLocal", "RixQueueChatLine",
                      "RixReply(", "PrintChatMessage"):
        check("GUI block free of %s" % forbidden, forbidden not in block)
    # the only cross-thread game call is the send router (like FASE 3 gmkeys)
    check("GUI sends via RixSendTextWhere only",
      "RixSendTextWhere(" in block and "SendInGameChat(" not in block)
    # /rix panel from the chat hook goes through PostMessage
    disp = src.split("static void RixCmdPanel", 1)
    if len(disp) == 2:
        dpiece = disp[1][:900]
        check("RixCmdPanel uses PostMessage only",
              "PostMessageA(g_hPanel, RIXP_WM_TOGGLE" in dpiece and
              "ShowWindow" not in dpiece)

print("== 5. ASCII literals ==")
bad = []
for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
    s = m.group(1)
    try:
        s.encode('ascii')
    except UnicodeEncodeError:
        bad.append(s[:40])
check("all string literals ASCII", not bad, str(bad[:5]))

print("== 6. pure-block regression (S86 vectors) ==")
m = re.search(r"RIX_CMD_PURE_BEGIN(.*?)RIX_CMD_PURE_END", src, re.S)
check("pure block present", m is not None)
if m:
    pure = m.group(1)
    pure = re.sub(r"^[^\S\n]*=+[^\S\n]*$", "", pure, flags=re.M)
    pure = re.sub(r"//[^\n]*", "", pure)
    pure = re.sub(r"/\*.*?\*/", "", pure, flags=re.S)
    hdr = "#include <cstring>\n#include <cstdio>\n"
    tmp = tempfile.NamedTemporaryFile('w', suffix='.cpp', delete=False,
                                      encoding='utf-8')
    tmp.write(hdr + pure + r"""
int main() {
    RixCmdLine cl;
    struct V { const char* t; bool match; const char* cmd; const char* rest; };
    V v[] = {
        {"/rix help", true, "help", ""},
        {"/RIX HELP", true, "HELP", ""},
        {"/rixfoo", false, "", ""},
        {"/rix  echo   hola  ", true, "echo", "hola  "},
        {"  /rix ver", true, "ver", ""},
        {"hello world", false, "", ""},
        {"/rix", true, "", ""},
        {"/rix m3", true, "m3", ""},
        {"/rix panel", true, "panel", ""},
        {"/rix panel on", true, "panel", "on"},
    };
    for (unsigned i = 0; i < sizeof(v)/sizeof(v[0]); ++i) {
        RixCmdLine c;
        bool m = RixParseLine(v[i].t, "/rix", &c);
        if (m != v[i].match) { printf("F%d match %d\\n", i, m); return 1; }
        if (m && strcmp(c.cmd, v[i].cmd) != 0) { printf("F%d cmd %s\\n", i, c.cmd); return 1; }
        if (m && strcmp(c.rest, v[i].rest) != 0) { printf("F%d rest [%s]\\n", i, c.rest); return 1; }
    }
    printf("PURE OK\\n");
    return 0;
}
""")
    tmp.close()
    r = subprocess.run(["g++", "-o", tmp.name + ".out", tmp.name, "-w"],
                       capture_output=True, text=True)
    if r.returncode == 0:
        r2 = subprocess.run([tmp.name + ".out"], capture_output=True, text=True)
        check("parser unit vectors (incl. /rix panel)",
              r2.returncode == 0 and "PURE OK" in r2.stdout,
              r2.stdout + r2.stderr)
    else:
        check("parser compiles", False, r.stderr[:400])
    os.unlink(tmp.name)
    if os.path.exists(tmp.name + ".out"):
        os.unlink(tmp.name + ".out")

print("== 7. S84-S89 regression markers ==")
for marker in ("Guard_exit", "Guard_uexit", "PatchBuddy2ExpectedHash",
               "kRixBuddy2HashVA", "Hook_SendChatDataInGame",
               "Hook_SendChannelChat", "Hook_SendFieldChatTCP",
               "RixPrintLocal", "RixLogConsoleState", "RixCmdTest",
               "RIX_RETADDR", "kIAT_exit", "kIAT_uexit",
               "RixInstallDetour", "RixRemoveDetour", "RixTryCommandRelay",
               "RixQueueChannelLine", "RixQueueRoomLine",
               "?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z",
               "kSymCONGetLastLine", "kSymInfoMessage",
               "kSigChatSender", "RixEchoAsync"):
    check("marker %s" % marker, marker in src)

print("== 8. g++ full-file syntax (winstub) ==")
r = subprocess.run(["g++", "-fsyntax-only", "-I", WINSTUB, "-w", SRC],
                   capture_output=True, text=True)
check("g++ -fsyntax-only whole file (S90 GUI stubs)",
      r.returncode == 0, r.stderr[:600])

print("== 9. delivery ==")
check("LEEME-S90-INSTALAR.txt exists", os.path.isfile(LEEME))

print()
print("S90 VERIFY: %d pass, %d fail" % (passes, len(fails)))
if fails:
    print("FAILED:")
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("ALL PASS")
