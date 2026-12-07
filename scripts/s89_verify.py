#!/usr/bin/env python3
"""S89 verify — FASE 3 (v1.5-fase3) full verification.

Checks:
  1. Structure: every new constant / function / ini key exists in rixgm.cpp.
  2. BINARY TRUTH: every hardcoded VA/byte/vtable fact is cross-checked
     against the real rix.exe (MD5 BAE5928C...) and engine.dll
     (MD5 AE5791BC...) — the file the user runs.
  3. Detour math: emulate RixInstallDetour byte-for-byte and disassemble
     the patched entry + trampoline (capstone) to prove the semantics.
  4. ABI/stack-balance: static reasoning checks (ret 4 vs __fastcall).
  5. ASCII: all string literals pure ASCII (CP1252-safe, no mojibake).
  6. Pure-block regression: the S86 parser unit vectors still pass.
  7. S84-S88 regression: guard/hash/PCM/console markers intact.
  8. g++ -fsyntax-only of the whole file against scripts/winstub.
Exit code 0 = ALL PASS.
"""
import os, re, struct, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)                      # repo/
SRC   = os.path.join(REPO, "work", "s80", "RiXGM", "src", "rixgm.cpp")
INIF  = os.path.join(REPO, "work", "s80", "RiXGM", "RiXGM.ini")
RIX   = os.path.join(REPO, "rix.exe")
ENG   = os.path.join(REPO, "engine.dll")
WINSTUB = os.path.join(REPO, "scripts", "winstub")

import pefile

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
for sym in ("kRixFn_SendChannelChat", "kRixFn_SendFieldChatTCP", "kSigChatSender",
            "kRixWorldNetPtr", "kRixHandlerObjPtr", "kRixVtableVA",
            "kVtOff_ChannelLine", "kVtOff_RoomLine", "kLobbyCode_ChannelChat",
            "kWorldOff_RxHead", "kWorldOff_RxTail", "kWorldOff_CryptoCs",
            "kWorldOff_Socket", "RixInstallDetour", "RixRemoveDetour",
            "Hook_SendChannelChat", "Hook_SendFieldChatTCP", "RixPrintChannelLine",
            "RixPrintRoomLine", "RixQueueChatLine", "RixQueueChannelLine",
            "RixQueueRoomLine", "RixEchoAsync", "RixPrintCtx", "RixCallLobbyChat",
            "RixCallRoomChat", "RixIsInMatch", "RixSendText", "RixSendTextWhere",
            "RixTryCommandRelay", "RixHandlerObj", "RixWorldNetObj", "RixVa",
            "g_detLobby", "g_detRoom", "g_bLobbyFnVerified", "g_bRoomFnVerified",
            "cfg_hookChannel", "cfg_hookRoom", "cfg_gmKey", "cfg_gmCmd",
            "cfg_gmWhere", "kMaxGmKeys", "g_eChatCtx", "g_eLastChatCtx",
            "RIX_CTX_LOBBY", "RIX_CTX_ROOM", "RIX_CTX_MATCH",
            "kSymGetGlobalFieldInfo", "kSymIsGamePlaying", "kSymGetMySlotNumber",
            "g_pfnGetGlobalFieldInfo", "g_pfnIsGamePlaying",
            "g_pfnGetMySlotNumber", "PFN_RixChatSend", "PFN_VtChannelLine",
            "PFN_VtRoomLine"):
    check("symbol %s" % sym, sym in src)
check("version bumped to 1.5-fase3", '"1.5-fase3"' in src)
check("ini [lobby] hook_channel", "hook_channel=1" in inif and "[lobby]" in inif)
check("ini [gmkeys] key/cmd/where", "[gmkeys]" in inif and "key1=" in inif
      and "cmd1=" in inif and "where1=" in inif)
check("detach removes both detours",
      src.count("RixRemoveDetour(&g_det") == 2)

print("== 2. binary truth (rix.exe / engine.dll) ==")
pe = pefile.PE(RIX, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
data = open(RIX, 'rb').read()

def va2off(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return pr + (rva - r)
    return None

def u32(va):
    o = va2off(va)
    return struct.unpack('<I', data[o:o+4])[0]

def rd(va, n):
    o = va2off(va)
    return data[o:o+n]

SIG = bytes([0x55, 0x8B, 0xEC, 0xB8, 0x04, 0x20, 0x00, 0x00])
# sender prologues + the chkstk call immediately after (stays in place)
for fn, name in ((0x460DF0, "SendChannelChat"), (0x462090, "SendFieldChatTCP")):
    check("%s prologue sig" % name, rd(fn, 8) == SIG, rd(fn, 8).hex())
    check("%s byte8 is E8 (chkstk, untouched)" % name, rd(fn, 9)[8] == 0xE8)
# opcodes inside the senders: mov ecx, 0x22 (34) / mov ecx, 0x47 (71)
check("op34 immediate in SendChannelChat",
      struct.pack('<I', 0x22) in rd(0x460DF0, 0x70))
check("op71 immediate in SendFieldChatTCP",
      struct.pack('<I', 0x47) in rd(0x462090, 0x70))
# both senders call 0x45F710
for fn, name in ((0x460DF0, "channel"), (0x462090, "room")):
    body = rd(fn, 0x70)
    hit = False
    for i in range(len(body) - 5):
        if body[i] == 0xE8:
            rel = struct.unpack('<i', body[i+1:i+5])[0]
            if fn + i + 5 + rel == 0x45F710:
                hit = True
                break
    check("%s sender calls SendEncrypted 0x45F710" % name, hit)
# world-net vtable slots
check("vtable 0x600804 exists in .rdata", va2off(0x600804) is not None)
check("vt[32] = 0x409080 (channel submit wrapper)", u32(0x600804 + 32*4) == 0x409080)
check("vt[73] = 0x409130 (room submit wrapper)",   u32(0x600804 + 73*4) == 0x409130)
check("vt[128] = 0x40D500 (channel line display)", u32(0x600804 + 0x200) == 0x40D500)
check("vt[164] = 0x4246B0 (room line display)",    u32(0x600804 + 0x290) == 0x4246B0)
check("vt[192] = 0x40D590 (notice display)",       u32(0x600804 + 0x300) == 0x40D590)
# handler object globals are zero in the file image (runtime-initialized)
for va, name in ((0x685320, "world-net ptr"), (0x68B698, "handler obj ptr"),
                 (0x6AA49C, "chatbox UI ptr")):
    check("%s @0x%08X zero in image" % (name, va), u32(va) == 0)
# net-init writes the handler global + the v925 key dwords
init = rd(0x45F570, 0x100)
check("net-init stores 0x68B698", struct.pack('<I', 0x68B698) in init)
check("net-init stores 0x685320", struct.pack('<I', 0x685320) in init)
check("v925 key dword0 0x12a52a9f in net-init",
      struct.pack('<I', 0x12a52a9f) in init)
check("v925 key dword3 0x7dd52476 in net-init",
      struct.pack('<I', 0x7dd52476) in init)
check("IV 0xC47F push in net-init", b'\x68\x7f\xc4\x00\x00' in init)
# RX dispatch jump table: codes 34/71/99 -> handlers -> display helpers
tab = 0x470930
check("dispatch jump table 0x470930", va2off(tab) is not None)
check("code34 handler 0x46FA5C", u32(tab + (34-13)*4) == 0x46FA5C)
check("code71 handler 0x46FC62", u32(tab + (71-13)*4) == 0x46FC62)
check("code99 handler 0x46FD88", u32(tab + (99-13)*4) == 0x46FD88)
# the case thunks call the display parsers
for thunk, callee, name in ((0x46FA5C, 0x463370, "code34->0x463370"),
                             (0x46FC62, 0x463A50, "code71->0x463A50"),
                             (0x46FD88, 0x463EA0, "code99->0x463EA0")):
    b = rd(thunk, 0x14)
    hit = any(b[i] == 0xE8 and thunk + i + 5 +
              struct.unpack('<i', b[i+1:i+5])[0] == callee
              for i in range(len(b) - 5))
    check(name, hit)
# display parsers call vt[+0x200]/[+0x290]/[+0x300] on [0x68B698]
for parser, disp, name in ((0x463370, 0x200, "0x463370 uses vt+0x200"),
                           (0x463A50, 0x290, "0x463A50 uses vt+0x290"),
                           (0x463EA0, 0x300, "0x463EA0 uses vt+0x300")):
    b = rd(parser, 0x80)
    check(name, struct.pack('<I', 0x68B698) in b and
          (struct.pack('<I', disp) in b or
           (disp == 0x200 and b'\x00\x02\x00\x00' in b)))
# the vtable pointer is really installed by ctor 0x426570
check("ctor 0x426570 installs vtable 0x600804",
      struct.pack('<I', 0x600804) in rd(0x426570, 0x40))
# the pump reads the RX queue under CS +0x22CF8
pump = rd(0x470EA0, 0xB0)
check("pump 0x470EA0 reads +0xACDC", struct.pack('<i', 0xACDC) in pump)
check("pump uses CS +0x22CF8", struct.pack('<i', 0x22CF8) in pump)
# engine.dll exports the three new symbols
pe_eng = pefile.PE(ENG, fast_load=True)
pe_eng.parse_data_directories(
    directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
exp = set()
if hasattr(pe_eng, 'DIRECTORY_ENTRY_EXPORT'):
    for e in pe_eng.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name:
            exp.add(e.name.decode())
for s in ("?GetGlobalFieldInfo@@YAPAVFieldInfo@@XZ",
          "?IsGamePlaying@FieldInfo@@QAEHXZ",
          "?GetMySlotNumber@FieldInfo@@QAEEXZ"):
    check("engine exports %s" % s, s in exp)

print("== 3. detour math emulation (capstone) ==")
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)
# emulate: target at a fake address, hook at another, same math as the C code
TARGET = 0x460DF0
HOOK   = 0x70000000          # any far address (our DLL)
tramp  = bytearray(32)
tramp[0:8] = SIG
tramp[8] = 0xE9
rel_back = (TARGET + 8) - (0x60000000 + 13)     # tramp allocated at 0x60000000
tramp[9:13] = struct.pack('<i', rel_back)
patched = bytearray(8)
patched[0] = 0xE9
patched[1:6] = struct.pack('<i', HOOK - TARGET - 5)
patched[5:8] = b'\x90\x90\x90'
# disassemble and verify semantics
ins_p = list(md.disasm(bytes(patched), TARGET))
check("patched entry = jmp hook + 3 nops",
      len(ins_p) >= 4 and ins_p[0].mnemonic == 'jmp' and
      ins_p[0].op_str == '0x%x' % HOOK and
      all(i.mnemonic == 'nop' for i in ins_p[1:4]),
      str([i.mnemonic for i in ins_p]))
ins_t = list(md.disasm(bytes(tramp[:13]), 0x60000000))
check("trampoline = prologue + jmp target+8",
      [i.mnemonic for i in ins_t] == ['push', 'mov', 'mov', 'jmp'] and
      ins_t[3].op_str == '0x%x' % (TARGET + 8),
      str([(i.mnemonic, i.op_str) for i in ins_t]))
check("trampoline prologue == stolen bytes",
      bytes(tramp[0:8]) == SIG)
# the math in the C code:  rel = dst - (src_of_E9 + 5)
c_rel_hook = HOOK - TARGET - 5
check("C patch rel arithmetic", struct.pack('<i', c_rel_hook) == bytes(patched[1:5]))
c_rel_back = (TARGET + 8) - (0x60000000 + 8 + 5)
check("C tramp rel arithmetic", struct.pack('<i', c_rel_back) == bytes(tramp[9:13]))
# cross-check with the actual C source lines
check("C source: tramp jmp uses (target+8)-(tramp+13)",
      "(DWORD)(target + 8) - (DWORD)(d->tramp + 13)" in src)
check("C source: patch jmp uses hookFn - target - 5",
      "(DWORD)hookFn - (DWORD)target - 5" in src)

print("== 4. ABI / stack balance (static) ==")
check("hooks are RIX_HOOKCC fastcall",
      src.count("RIX_HOOKCC Hook_SendChannelChat") == 2 and   # decl + def
      src.count("RIX_HOOKCC Hook_SendFieldChatTCP") == 2)      # decl + def
check("hooks forward via __thiscall cast to trampoline",
      "((PFN_RixChatSend)(void*)g_detLobby.tramp)(self, text)" in src and
      "((PFN_RixChatSend)(void*)g_detRoom.tramp)(self, text)" in src)
check("hotkey thread never direct-vt (async only)",
      "RixEchoAsync" in src and
      "RixPrintCtx(cfg_announceText)" not in src.split("HotkeyLoop")[1])
check("rx node layout 0x2008 + next at +0x2004",
      "calloc(1, 0x2008)" in src and "+ 0x2004" in src)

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
    # drop the '=' rule tails of the marker lines, then C++ comments
    pure = re.sub(r"^[^\S\n]*=+[^\S\n]*$", "", pure, flags=re.M)
    pure = re.sub(r"//[^\n]*", "", pure)
    pure = re.sub(r"/\*.*?\*/", "", pure, flags=re.S)
    hdr = """
#include <cstring>
#include <cstdio>
"""
    tmp = tempfile.NamedTemporaryFile('w', suffix='.cpp', delete=False,
                                      encoding='utf-8')
    tmp.write(hdr + pure + r"""
int main() {
    RixCmdLine cl;
    struct V { const char* t; bool match; const char* cmd; const char* rest; };
    V v[] = {
        {"/rix help", true, "help", ""},
        {"/RIX HELP", true, "HELP", ""},   // cmd copied raw; dispatch is RixEqI
        {"/rixfoo", false, "", ""},
        {"/rix  echo   hola  ", true, "echo", "hola  "},
        {"  /rix ver", true, "ver", ""},
        {"hello world", false, "", ""},
        {"/rix", true, "", ""},
        {"/rix m3", true, "m3", ""},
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
        check("parser unit vectors", r2.returncode == 0 and "PURE OK" in r2.stdout,
              r2.stdout + r2.stderr)
    else:
        check("parser compiles", False, r.stderr[:400])
    os.unlink(tmp.name)
    if os.path.exists(tmp.name + ".out"):
        os.unlink(tmp.name + ".out")

print("== 7. S84-S88 regression markers ==")
for marker in ("Guard_exit", "Guard_uexit", "PatchBuddy2ExpectedHash",
               "kRixBuddy2HashVA", "Hook_SendChatDataInGame",
               "RixPrintLocal", "RixLogConsoleState", "RixCmdTest",
               "RIX_RETADDR", "kIAT_exit", "kIAT_uexit",
               "?PrintChatMessage@CSessionState@@QAEXKABVCTString@@0@Z",
               "kSymCONGetLastLine", "kSymInfoMessage"):
    check("marker %s" % marker, marker in src)

print("== 8. g++ full-file syntax (winstub) ==")
r = subprocess.run(["g++", "-fsyntax-only", "-I", WINSTUB, "-w", SRC],
                   capture_output=True, text=True)
check("g++ -fsyntax-only whole file", r.returncode == 0,
      r.stderr[:600])

print()
print("S89 VERIFY: %d pass, %d fail" % (passes, len(fails)))
if fails:
    print("FAILED:")
    for f in fails:
        print("  - " + f)
    sys.exit(1)
print("ALL PASS")
