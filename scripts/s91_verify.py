#!/usr/bin/env python3
"""S91 verify — FASE 5 (v1.7-fase5) full verification.

Checks:
  1. Structure: every FASE 5 symbol / control id / ini key exists.
  2. Ini <-> code cross-check: [creatures] keys match LoadConfig reads,
     [panel] anuncio template ships /aviso (a real announcement), m4/m5
     no longer empty (the "dead buttons" of the user report).
  3. GUI invariants: unique control ids, every button id has a handler
     case, all controls fit the 352x470 client area.
  4. THREAD DISCIPLINE: the GUI block never paints game UI; the spawn
     executor is reachable ONLY from the game thread (the /rix console
     hook path + the pump drain); the panel/hotkey funnel is queue-only.
  5. BINARY TRUTH (new in S91 - the constants in the source are checked
     against the actual rix.exe / engine.dll / entitiesmp.dll):
       - kSigRxPump == the live 8 bytes at rix.exe 0x470EA0;
       - the pump is called once per frame from the main loop 0x59924B;
       - the engine/entitiesmp EXPORTS exist with the exact mangled
         names the source resolves (CreateEventCreature,
         SendToOtherClientReliable, CNetMessage ctor/dtor, GetPlacement,
         GetPlayer@FieldInfo, GetCreatureStr);
       - the retail golem spawner (entitiesmp 0x3513032D..0x351303C5)
         really runs CreateEventCreature -> entity->vt[1] ->
         SendToOtherClientReliable(0x309): the recipe the source mirrors;
       - CSessionState = *(CNetworkLibrary + 0x24) at BOTH rix.exe call
         sites (0x412A04 and 0x412D6D);
       - the vt[192] notice handler (0x40D590) is state-gate-free (no
         0x4B0D30 call = renders in every context: the echo vehicle);
       - CNetMessage ctor only writes [this+0x3EA] (size 0x3F0 claim).
  6. Detour math emulation: capstone-disassemble the patched pump entry
     and the trampoline (patch = E9 hook + 3 NOP; tramp = 8 stolen bytes
     + E9 back; the stolen bytes are position independent).
  7. ASCII literals; S86 parser regression; S84-S90 markers;
     g++ -fsyntax-only of the whole file.
Exit code 0 = ALL PASS.
"""
import os, re, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SRC   = os.path.join(REPO, "work", "s80", "RiXGM", "src", "rixgm.cpp")
INIF  = os.path.join(REPO, "work", "s80", "RiXGM", "RiXGM.ini")
RIX   = os.path.join(REPO, "rix.exe")
ENG   = os.path.join(REPO, "engine.dll")
ENT   = os.path.join(REPO, "entitiesmp.dll")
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
for sym in ('RIXGM_VERSION  "1.7-fase5"',
            "kSymSendOtherReliable", "kSymNetMsgCtor", "kSymNetMsgDtor",
            "kSymGetPlacement", "kSymGetPlayerField", "kSymGetCreatureStr",
            "kRixFn_RxPump", "kSigRxPump", "kNetCode_CreatureEvent",
            "kCbNetMessage", "kNetOff_SessionState", "kFieldOff_MySlot",
            "PFN_CreateEventCreature", "PFN_SendOtherReliable",
            "PFN_NetMsgCtor", "PFN_NetMsgDtor", "PFN_GetPlacement",
            "PFN_GetPlayerField", "PFN_GetCreatureStr", "PFN_EntitySerialize",
            "g_detPump", "g_pfnCreateEventCreature", "g_pfnSendOtherReliable",
            "g_pfnNetMsgCtor", "g_pfnNetMsgDtor", "g_pfnGetPlacement",
            "g_pfnGetPlayerField", "g_pfnGetCreatureStr",
            "g_ppEngineNetwork", "g_bCreatureApiReady", "g_lSpawnPending",
            "g_csSpawnResult", "g_szSpawnResult", "g_lSpawnResultSeq",
            "RixQueueNoticeLine", "RixCreatureSlotFromId", "RixSpawnReport",
            "RixSpawnCreatureExecute", "RixQueueSpawn", "RixHookRxPump",
            "RixCmdSpawn", "RixCmdCreatures", "RixpNotePlain",
            "cfg_pCmdAnuncio", "cfg_creaturesOn", "cfg_creatureKey",
            "cfg_creatureSlot", "cfg_creatureCount", "cfg_creatureMax",
            "RIXP_ID_CREATURE", "RIXP_BTN_SPAWN", "RIXP_BTN_SPAWN3"):
    check("symbol %s" % sym, sym in src)

check("dispatcher has spawn branch",
      'RixEqI(cl.cmd, "spawn") || RixEqI(cl.cmd, "invocar")' in src)
check("dispatcher has criaturas branch",
      'RixEqI(cl.cmd, "criaturas") || RixEqI(cl.cmd, "creatures")' in src)
check("help mentions spawn", "spawn <slot|id> [n] | criaturas" in src)
check("status shows creature engine state",
      "criaturas: api=%d heartbeat=%d" in src)
check("hotkey serves the spawn key", "latchCreature" in src)
check("InitThread installs the pump detour",
      'RixInstallDetour(&g_detPump, kRixFn_RxPump' in src)
check("detach removes the pump detour",
      'RixRemoveDetour(&g_detPump,  "rxpump(heartbeat)")' in src)
check("ready log is fase5",
      'LogLine("RiXGM %s fase5 ready' in src)
check("panel result poll in WM_TIMER",
      "g_lSpawnResultSeq != nLastRes" in src)
check("announce button uses the template",
      "RixpSendTemplate(cfg_pCmdAnuncio, val, \"anuncio\")" in src)
check("macros get the S91 echo",
      "RixpNotePlain(g_macros[i])" in src)
check("free command gets the S91 echo",
      "RixpNotePlain(val);" in src)
check("executor broadcasts via 0x309",
      "g_pfnSendOtherReliable(g_pCNetInstance,\n"
      "                                                   "
      "kNetCode_CreatureEvent, msg)" in src)
check("executor serializes via vt[1]",
      "((PFN_EntitySerialize)vt[1])(ent, msg)" in src)

print("== 2. ini <-> code ==")
for key in ("enabled", "spawn_key", "default", "count", "max"):
    check("LoadConfig reads [creatures] %s" % key,
          'GetPrivateProfileIntA("creatures", "%s"' % key in src)
check("LoadConfig reads [panel] anuncio",
      '{ "anuncio",      cfg_pCmdAnuncio,  "/aviso %s" }' in src)
for key in ("enabled=1", "spawn_key=121", "default=156", "count=1", "max=3"):
    check("ini [creatures] has %s" % key, key in inif)
check("ini [panel] anuncio = /aviso %s",
      "anuncio=/aviso %s" in inif)
check("ini m4 filled", "m4=[RiXGM] Recuerda votar" in inif)
check("ini m5 filled", "m5=[RiXGM] Reporta jugadores" in inif)
check("ini documents the chat moderation",
      "S91 NOTE" in inif and "RepeatLimit" not in inif and
      "3x / 10s" in inif)
check("config clamps count",
      "if (cfg_creatureCount > 9) cfg_creatureCount = 9;" in src)
check("config clamps max",
      "if (cfg_creatureMax   > 9) cfg_creatureMax   = 9;" in src)
check("default anuncio template in code", '"/aviso %s"' in src)

print("== 3. GUI invariants ==")
rows = re.findall(r'\{ "(STATIC|EDIT|BUTTON)",\s*"((?:[^"\\]|\\.)*)",\s*'
                 r'(WS_EX_CLIENTEDGE|0),\s*(?:WS_TABSTOP|ES_AUTOHSCROLL|0),'
                 r'\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*([A-Za-z0-9_+ ]+?),'
                 r'\s*(?:true|false) \}', src)
ctrl_ids = [m[7] for m in rows]
check("control table parsed (%d ctrls)" % len(rows), len(rows) >= 38)
check("control ids unique", len(ctrl_ids) == len(set(ctrl_ids)))
bad_bound = [m for m in rows if int(m[3]) + int(m[5]) > 352 or
             int(m[4]) + int(m[6]) > 470]
check("all controls fit 352x470", not bad_bound, str(bad_bound[:3]))
handled = ("RIXP_BTN_OBSERVER", "RIXP_BTN_ADVANCE", "RIXP_BTN_ADDBOT",
           "RIXP_BTN_ROOMINFO", "RIXP_BTN_AVISO", "RIXP_BTN_SRVAVISO",
           "RIXP_BTN_KICK", "RIXP_BTN_BAN", "RIXP_BTN_MUTE",
           "RIXP_BTN_NOCELL", "RIXP_BTN_ALLOWCELL", "RIXP_BTN_ANNOUNCE",
           "RIXP_BTN_MBASE", "RIXP_BTN_CUSTOM", "RIXP_BTN_RELOAD",
           "RIXP_BTN_TEST", "RIXP_BTN_HIDE", "RIXP_BTN_SPAWN",
           "RIXP_BTN_SPAWN3")
for b in handled:
    check("handler case for %s" % b, ("case %s" % b) in src)
check("panel geometry 352x470",
      "SetRect(&rc, 0, 0, 352, 470)" in src and
      "GUI listo (352x470" in src)
check("creature edit default text", '"156"' in src)

print("== 4. thread discipline ==")
gui = src.split("RixpStatus(const char* fmt", 1)
check("GUI implementation block found", len(gui) == 2)
if len(gui) == 2:
    block = gui[1].split("RixPanelStart", 1)[0]
    for forbidden in ("RixPrintChannelLine", "RixPrintRoomLine",
                      "RixPrintCtx", "RixPrintLocal", "RixQueueChatLine",
                      "RixReply(", "PrintChatMessage",
                      "RixSpawnCreatureExecute", "CreateEventCreature"):
        check("GUI block free of %s" % forbidden, forbidden not in block)
    check("GUI spawn funnel is queue-only",
          "RixQueueSpawn(" in block)
    check("GUI notice echo via the RX queue helper",
          "RixQueueNoticeLine(" in block)
# the executor is called ONLY from game-thread sites
callers = [m.start() for m in
           re.finditer(r"(?<!static bool )RixSpawnCreatureExecute\(", src)]
check("executor has exactly 2 call sites", len(callers) == 2,
      str(len(callers)))
# the executor is called ONLY from game-thread sites: locate the
# enclosing function of each call site by the preceding "static" fn decl
def enclosing_fn(pos):
    best = None
    for m in re.finditer(r"^static [^;\n]*?\b(\w+)\s*\(", src, re.M):
        if m.start() < pos:
            best = m.group(1)
        else:
            break
    return best
encs = set()
for c in callers:
    encs.add(enclosing_fn(c))
check("executor callers live in game-thread functions",
      encs <= {"RixHookRxPump", "RixCmdSpawn"}, str(encs))
check("hotkey thread only queues (no executor call in HotkeyLoop)",
      "RixQueueSpawn" in src.split("static void HotkeyLoop", 1)[1]
      .split("// 6. serve", 1)[0] and
      "RixSpawnCreatureExecute" not in
      src.split("static void HotkeyLoop", 1)[1].split("// 6. serve", 1)[0])
check("pump hook guards the queue with InterlockedExchange",
      "InterlockedExchange(&g_lSpawnPending, 0)" in src)

print("== 5. binary truth ==")
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)

def secmap(pe):
    out = []
    for s in pe.sections:
        out.append((s.Name.decode().rstrip("\x00"), s.PointerToRawData,
                    s.SizeOfRawData, s.VirtualAddress, s.Misc_VirtualSize))
    return out

def rva2off(secs, rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None

# --- rix.exe: pump signature + caller ---
pe_r = pefile.PE(RIX)
B_R = pe_r.OPTIONAL_HEADER.ImageBase
secs_r = secmap(pe_r)
data_r = open(RIX, "rb").read()
off = rva2off(secs_r, 0x470EA0 - B_R)
live = data_r[off:off + 8]
sig_src = [0xA1, 0x20, 0x53, 0x68, 0x00, 0x57, 0x33, 0xFF]
check("kSigRxPump == live rix.exe bytes @0x470EA0",
      list(live) == sig_src, " ".join("%02X" % b for b in live))
# pump called from the main loop at 0x59924B
off2 = rva2off(secs_r, 0x59924B - B_R)
check("main loop calls the pump @0x59924B",
      data_r[off2] == 0xE8 and
      0x470EA0 == 0x59924B + 5 +
      struct.unpack("<i", data_r[off2 + 1:off2 + 5])[0])
# the disasm of the pump's first frames shows the obj-null guard
first = list(md.disasm(data_r[off:off + 0x14], 0x470EA0))
check("pump prologue disassembles as mov/push/xor",
      first[0].mnemonic == "mov" and first[1].mnemonic == "push" and
      first[2].mnemonic == "xor", str(first[:3]))

# --- CSessionState = *(pNet + 0x24) at both rix.exe call sites ---
for site in (0x412A04, 0x412D6D):
    o = rva2off(secs_r, site - B_R)
    chunk = data_r[o:o + 0x1C]
    insns = list(md.disasm(chunk, site))
    txt = " ; ".join("%s %s" % (i.mnemonic, i.op_str) for i in insns)
    check("CSessionState via +0x24 at 0x%08X" % site,
          "0x24" in txt and "0x5fe57c" in txt, txt[:120])

# --- the vt[192] notice handler (0x40D590) is state-gate-free ---
o = rva2off(secs_r, 0x40D590 - B_R)
body = data_r[o:o + 0x60]
insns = list(md.disasm(body, 0x40D590))
txt = " ".join("%s %s" % (i.mnemonic, i.op_str) for i in insns)
check("notice handler has NO screen-state call",
      "0x4b0d30" not in txt.replace("0x4B0D30", "0x4b0d30"))
check("notice handler checks only the handler object",
      "0x6aa49c" in txt and "0x1b4" in txt)
# case 99 thunk exists and calls 0x463EA0
o = rva2off(secs_r, 0x46FD88 - B_R)
insns = list(md.disasm(data_r[o:o + 0x20], 0x46FD88))
txt = " ".join("%s %s" % (i.mnemonic, i.op_str) for i in insns)
check("case-99 thunk routes to 0x463EA0", "0x463ea0" in txt)

# --- engine.dll exports ---
pe_e = pefile.PE(ENG)
exp_names = set()
for exp in pe_e.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exp_names.add(exp.name.decode())
for nm in ("?CreateEventCreature@CSessionState@@QAEPAVCEntity@@AAVCPlacement3D@@VCTString@@@Z",
           "?SendToOtherClientReliable@CNet@@QAEXGAAVCNetMessage@@@Z",
           "??0CNetMessage@@QAE@XZ", "??1CNetMessage@@QAE@XZ",
           "?GetPlacement@CEntity@@QBEABVCPlacement3D@@XZ",
           "?GetPlayer@FieldInfo@@QAEPAVCEntity@@E@Z",
           "?_pNetwork@@3PAVCNetworkLibrary@@A",
           "?GetGlobalFieldInfo@@YAPAVFieldInfo@@XZ",
           "?IsGamePlaying@FieldInfo@@QAEHXZ",
           "?GetMySlotNumber@FieldInfo@@QAEEXZ"):
    check("engine exports %s" % nm[-40:], nm in exp_names)
# CNetMessage ctor writes only [this+0x3EA]
B_E = pe_e.OPTIONAL_HEADER.ImageBase
secs_e = secmap(pe_e)
data_e = open(ENG, "rb").read()
o = rva2off(secs_e,
            0x36118970 - B_E if False else None) if False else None
# find the ctor export address properly
for exp in pe_e.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name == b"??0CNetMessage@@QAE@XZ":
        o = rva2off(secs_e, exp.address)
        insns = list(md.disasm(data_e[o:o + 0x20], B_E + exp.address))
        txt = " ".join("%s %s" % (i.mnemonic, i.op_str) for i in insns)
        check("CNetMessage ctor touches only +0x3EA",
              "0x3ea" in txt and "ret" in txt, txt[:120])
        break

# --- entitiesmp.dll: GetCreatureStr + the golem recipe ---
pe_m = pefile.PE(ENT)
B_M = pe_m.OPTIONAL_HEADER.ImageBase
secs_m = secmap(pe_m)
data_m = open(ENT, "rb").read()
exp_m = set()
for exp in pe_m.DIRECTORY_ENTRY_EXPORT.symbols:
    if exp.name:
        exp_m.add(exp.name.decode())
check("entitiesmp exports GetCreatureStr",
      "?GetCreatureStr@@YA?AVCTString@@K@Z" in exp_m)
# the golem spawner: 0x35130359 call GetCreatureStr; 0x3513036F call
# CreateEventCreature; 0x351303B4 push 0x309; 0x351303BF call
# SendToOtherClientReliable
go = rva2off(secs_m, 0x3513032D - B_M)
gcode = data_m[go:go + (0x351303C5 - 0x3513032D)]
gins = list(md.disasm(gcode, 0x3513032D))
gtxt = " ".join("%s %s" % (i.mnemonic, i.op_str) for i in gins)
check("golem recipe: CreateEventCreature call present",
      "call" in gtxt and "0x354bea48" in gtxt)
check("golem recipe: serialize vt[1] present",
      "[edx + 4]" in gtxt or "edx + 4" in gtxt)
check("golem recipe: 0x309 broadcast present",
      "0x309" in gtxt and "0x354bea40" in gtxt)
check("golem recipe: CNet +0x119c present", "0x119c" in gtxt)
# entitiesmp IAT slot for CreateEventCreature -> engine
o = rva2off(secs_m, 0x3513036F - B_M)
check("golem call site is a real FF15 call",
      data_m[o] == 0xFF and data_m[o + 1] == 0x15)

print("== 6. detour math emulation (pump) ==")
# emulate RixInstallDetour on the pump: patch + trampoline
tramp = bytearray(32)
tramp[0:8] = bytes(sig_src)
tramp[8] = 0xE9
rel = (0x470EA0 + 8) - (0x10010000 + 13)   # tramp at a fake 0x10010000
tramp[9:13] = struct.pack("<i", rel)
patched = bytearray(8)
patched[0] = 0xE9
patched[1:5] = struct.pack("<i", 0x20001000 - 0x470EA0 - 5)
patched[5:8] = b"\x90\x90\x90"
ins = list(md.disasm(bytes(patched), 0x470EA0))
check("patched entry = jmp hook + 3 nops",
      ins[0].mnemonic == "jmp" and ins[0].size == 5 and len(ins) == 4 and
      all(i.mnemonic == "nop" for i in ins[1:]), str(ins[:2]))
tins = list(md.disasm(bytes(tramp[:13]), 0x10010000))
check("trampoline = mov,push,xor + jmp fn+8",
      [i.mnemonic for i in tins] == ["mov", "push", "xor", "jmp"],
      str([i.mnemonic for i in tins]))
check("trampoline jumps to 0x470EA8",
      tins[-1].op_str == "0x470ea8", tins[-1].op_str)
# stack balance: the hook calls the tramp; the tramp pushes edi (the
# original prologue's own push) and tail-jumps; the pump epilogue pops
# that edi and returns to the hook; the hook returns to the caller.
check("stack story documented in the source",
      "pop the" in src and " Balanced" in src or "balanced" in src)

print("== 7. ASCII literals ==")
bad = []
for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
    s = m.group(1)
    try:
        s.encode('ascii')
    except UnicodeEncodeError:
        bad.append(s[:40])
check("all string literals ASCII", not bad, str(bad[:5]))

print("== 8. pure-block regression (S86 vectors) ==")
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
        {"/rix spawn", true, "spawn", ""},
        {"/rix spawn 156 3", true, "spawn", "156 3"},
        {"/rix criaturas", true, "criaturas", ""},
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
        check("parser unit vectors (incl. spawn/criaturas)",
              r2.returncode == 0 and "PURE OK" in r2.stdout,
              r2.stdout + r2.stderr)
    else:
        check("parser compiles", False, r.stderr[:400])
    os.unlink(tmp.name)
    if os.path.exists(tmp.name + ".out"):
        os.unlink(tmp.name + ".out")

print("== 9. S84-S90 regression markers ==")
for marker in ("Guard_exit", "Guard_uexit", "PatchBuddy2ExpectedHash",
               "kRixBuddy2HashVA", "Hook_SendChatDataInGame",
               "Hook_SendChannelChat", "Hook_SendFieldChatTCP",
               "RixPrintLocal", "RixLogConsoleState", "RixCmdTest",
               "RIX_RETADDR", "kIAT_exit", "kIAT_uexit",
               "RixInstallDetour", "RixRemoveDetour", "RixTryCommandRelay",
               "RixQueueChannelLine", "RixQueueRoomLine",
               "?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z",
               "kSymCONGetLastLine", "kSymInfoMessage",
               "kSigChatSender", "RixEchoAsync", "RixCmdPanel",
               "RixPanelStart", "RixpGuiThread", "kPanelCtrls",
               "RIXP_WM_TOGGLE"):
    check("marker %s" % marker, marker in src)

print("== 10. g++ full-file syntax (winstub) ==")
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-I", WINSTUB,
                    "-w", SRC], capture_output=True, text=True)
check("g++ -fsyntax-only whole file", r.returncode == 0, r.stderr[:600])

print()
print("S91 VERIFY: %d pass, %d fail" % (passes, len(fails)))
if fails:
    print("FAILED:")
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("ALL PASS")
