#!/usr/bin/env python3
"""S95 verification - 100% battery (golden rule 6).

Checks, in order:
  A. THE SPAWN FIX (the "SEH dentro del motor / spawn abortado" bug):
     source wiring + binary truth of the convention and ownership.
  B. FieldInfo room-state mapping (GAMETYPE +0x131, KIND +0x139) against
     the binaries + the op-65 parser + the server decomp.
  C. The room creature-limit census (zero engine readers = cosmetic).
  D. Panel v2.0 wiring: IDs unique, 61 controls, sizes, every new button
     handled, pump drains the op queue, ini keys.
  E. Regressions: S94 patch signatures still byte-true, S84-S94 controls
     intact, g++ -fsyntax-only clean.
"""
import re, struct, subprocess, sys, os
import capstone, pefile

ROOT = "/home/z/my-project/Serverfiles-RiXGames-V925"
SRC  = f"{ROOT}/work/s80/RiXGM/src/rixgm.cpp"
INI  = f"{ROOT}/work/s80/RiXGM/RiXGM.ini"
WINSTUB = f"{ROOT}/scripts/winstub"

passed = failed = 0
def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}  {detail}")

src = open(SRC, encoding="utf-8", errors="replace").read()
ini = open(INI, encoding="utf-8", errors="replace").read()

# ---------------------------------------------------------------- module maps
def mod(path):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    exps = {}
    expdir = getattr(pe, "DIRECTORY_ENTRY_EXPORT", None)
    if not hasattr(expdir, "symbols"):
        expdir = expdir[0] if expdir else None
    for e in getattr(expdir, "symbols", []) or []:
        if e.name:
            exps[base + e.address] = e.name.decode(errors="replace")
    imps = {}
    for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
        dll = entry.dll.decode()
        for imp in entry.imports:
            if imp.address:
                nm = imp.name.decode(errors="replace") if imp.name else f"ord{imp.ordinal}"
                imps[imp.address] = f"{dll}!{nm}"
    secs = {}
    for s in pe.sections:
        secs[s.Name.rstrip(b"\0").decode(errors="replace")] = \
            (s.VirtualAddress, s.get_data())
    return pe, base, exps, imps, secs

peE, bE, expE, impE, secE = mod(f"{ROOT}/engine.dll")
peR, bR, expR, impR, secR = mod(f"{ROOT}/rix.exe")
peN, bN, expN, impN, secN = mod(f"{ROOT}/entitiesmp.dll")

def hx(data, rva, va, n):
    """hex of n bytes at absolute va inside a section dict."""
    for name, (sva, data_) in None, [(k, v) for k, v in []]:
        pass
    # rva-based lookup
    for tva, data_ in secE_textcache if False else []:
        pass
    return None

# simpler: precompute .text data for each module
tE = secE[".text"][1]; tEva = secE[".text"][0]
tR = secR[".text"][1]; tRva = secR[".text"][0]
tN = secN[".text"][1]; tNva = secN[".text"][0]
def hE(va, n): o = va - bE - tEva; return tE[o:o+n].hex()
def hR(va, n): o = va - bR - tRva; return tR[o:o+n].hex()
def hN(va, n): o = va - bN - tNva; return tN[o:o+n].hex()

print("== A. THE SPAWN FIX (convention + ownership) ==")

# A1 engine: CreateEventCreature@CSessionState exists at 0x36122180
check("A1 engine export ?CreateEventCreature@CSessionState... @0x36122180",
      0x36122180 in expE and
      "CreateEventCreature" in expE[0x36122180] and "CSessionState" in expE[0x36122180],
      expE.get(0x36122180, "(missing)"))

# A2 the callee feeds [ebp+0xc] STRAIGHT into StringDuplicate (char* value):
# 0x361221A6: 8B 45 0C        mov eax,[ebp+0xc]
# 0x361221A9: 50              push eax
# 0x361221B1: E8 ..           call StringDuplicate
check("A2 callee: mov eax,[ebp+0xc]; push; call StringDuplicate (the 3rd "
      "arg IS the char* value)",
      hE(0x361221A6, 3) == "8b450c" and hE(0x361221A9, 1) == "50" and
      tE[0x361221B1 - bE - tEva] == 0xE8, hE(0x361221A6, 16))

# A3 the consume: StringFree on [ebp+0xc] at the epilogue
# 0x36122206: 8B 55 0C  mov edx,[ebp+0xc]
# 0x36122209: 52        push edx
# 0x36122211: E8 ..     call StringFree ; add esp,4
check("A3 callee CONSUMES the caller string (StringFree([ebp+0xc]) at "
      "0x36122206..11)",
      hE(0x36122206, 3) == "8b550c" and hE(0x36122209, 1) == "52" and
      tE[0x36122211 - bE - tEva] == 0xE8, hE(0x36122206, 16))

# A4 StringFree body: static-empty refcount or free()
check("A4 StringFree: cmp esi,0x362FDBC8 then jne to the free path",
      hE(0x3602EE57, 8) == "81fec8db2f36" + "7509" and
      hE(0x3602EE68, 2) == "ff0d", hE(0x3602EE57, 12))

# A5 CTString dtor = StringFree(this->str), single call
dtor = None
for va, nm in expE.items():
    if nm.startswith("??1CTString@@"):
        dtor = va; break
check("A5 ??1CTString dtor exists and is StringFree(*(this)) only",
      dtor is not None and hE(dtor, 4) == "8b0150" + "e8" and
      dtor + 8 + struct.unpack("<i", bytes.fromhex(hE(dtor + 4, 4)))[0] == 0x3602EE50,
      f"{hex(dtor) if dtor else None} {hE(dtor,8) if dtor else ''}")

# A6 StringDuplicate is an export (used by the callee)
check("A6 ?StringDuplicate export @0x3602EEF0",
      expE.get(0x3602EEF0, "").startswith("?StringDuplicate"))

# A7 retail entitiesmp site: the sret temp stays ON the stack as arg 3
# 0x3513034B push ecx (reserve) ; 0x3513034F mov eax,esp (8B C4) ;
# 0x35130357 push ecx(slot) ; 0x35130358 push eax(sret) ;
# 0x35130359 call GetCreatureStr ; 0x35130368 add esp,8 (temp remains)
seq7 = hN(0x3513034B, 1) == "51" and hN(0x3513034F, 2) == "8bc4" and \
      hN(0x35130359, 1) == "e8" and hN(0x35130368, 3) == "83c408"
check("A7 retail entitiesmp: push/mov eax,esp/call GetCreatureStr/add esp,8",
      seq7,
      f"{hN(0x3513034B,1)} {hN(0x3513034F,2)} {hN(0x35130359,1)} "
      f"{hN(0x35130368,3)}")

# A8 entitiesmp IAT 0x354BEA48 -> engine CreateEventCreature@CSessionState
check("A8 entitiesmp IAT 0x354BEA48 imports ?CreateEventCreature@CSessionState",
      "CreateEventCreature" in impN.get(0x354BEA48, "") and
      "CSessionState" in impN.get(0x354BEA48, ""), impN.get(0x354BEA48))

# A9 retail rix.exe site 0x4129FE..0x412A16 same idiom + IAT 0x5FE4E8
check("A9 rix IAT 0x5FE4E8 imports ?CreateEventCreature@CSessionState",
      "CreateEventCreature" in impR.get(0x5FE4E8, "") and
      "CSessionState" in impR.get(0x5FE4E8, ""), impR.get(0x5FE4E8))
check("A9b rix site: sub ecx,0x1F40 (item id -> slot) then GetCreatureStr",
      hR(0x4129ED, 3) == "81e9" + "401f0000"[:8] or
      hR(0x4129ED, 6) == "81e9401f0000", hR(0x4129ED, 6))

# A10 our source: the FIX is in (cls[0] by value, per-iteration string,
#     no dtor after hand-off, cap = cfg_creatureMax)
check("A10 src: call passes cls[0] (the char* VALUE)",
      "g_pfnCreateEventCreature(session, pl, cls[0])" in src)
check("A10b src: the buggy (pl, cls) form is GONE",
      "g_pfnCreateEventCreature(session, pl, cls)" not in src)
check("A10c src: fresh GetCreatureStr inside the loop",
      src.count("g_pfnGetCreatureStr(cls, (unsigned long)slot)") == 1 and
      "for (int i = 0; i < count; ++i) {" in src)
check("A10d src: exactly 2 pre-check dtors (empty-name, null-placement) "
      "and none after hand-off",
      src.count("g_pfnCTStringDtor(cls)") == 2)
check("A10e src: per-action cap is cfg_creatureMax (not 9) in the executor",
      "if (count > cfg_creatureMax)" in src and
      "count = cfg_creatureMax;" in src)
check("A10f src: RixQueueSpawn caps at cfg_creatureMax",
      "if (count > cfg_creatureMax) count = cfg_creatureMax;  // S95: cap 3" in src)

print("== B. FieldInfo room-state mapping (mode/kind) ==")

# B1 op-65 parser bytes (rix fn 0x417B60): record -> FieldInfo
check("B1 parser: record[0x100] -> FI+0x131 (GAMETYPE) @0x417BC9..D0",
      hR(0x417BC9, 7) == "0fb697" + "00010000", hR(0x417BC9, 8))
check("B1b parser: record[0xFF] -> FI+0x135 @0x417BD6..DD",
      hR(0x417BD6, 7) == "0fb687" + "ff000000", hR(0x417BD6, 8))
check("B1c parser: record[0x101] dword -> FI+0x139 @0x417C0F..15",
      hR(0x417C0F, 6) == "8b97" + "01010000", hR(0x417C0F, 6))
check("B1d parser: mov [esi+0x139],edx @0x417C15",
      hR(0x417C15, 6) == "8996" + "39010000", hR(0x417C15, 6))

# B2 GAMETYPE=7 (STAGE) writer + the +0x138=1 companion
check("B2 rix stage entry: mov [esi+0x131],7 @0x42BD01",
      hR(0x42BD01, 7) == "c686" + "31010000" + "07", hR(0x42BD01, 7))
check("B2b rix stage entry: mov [esi+0x138],1 @0x42BD11",
      hR(0x42BD11, 7) == "c686" + "38010000" + "01", hR(0x42BD11, 7))

# B3 join case: [edi+4] -> FI+0x131 @0x42C815..19 + companion @0x42C82F
check("B3 rix join case: [edi+4] -> FI+0x131 @0x42C819",
      hR(0x42C819, 6) == "8886" + "31010000", hR(0x42C819, 6))
check("B3b rix join case: mov [esi+0x138],1 @0x42C82F",
      hR(0x42C82F, 7) == "c686" + "38010000" + "01", hR(0x42C82F, 7))

# B4 the GAMETYPE==9 summon gate is still where S92 said (regression)
check("B4 entitiesmp ButtonsActions gate: 74 2D at 0x3527EE85 (stock)",
      hN(0x3527EE85, 2) == "742d", hN(0x3527EE85, 2))

# B5 server decomp truth: RoomRuleOptions925 layout + kinds
rro = open(f"{ROOT}/work/s17/decomp/RakionServer/World/Network/"
           "RoomRuleOptions925.cs", encoding="utf-8", errors="replace").read()
check("B5 server: offsets 252/253/255/256/257 + Kind 1/2/3",
      "RoundsOffset = 252" in rro and "DurationOffset = 253" in rro and
      "FragOffset = 255" in rro and "ModeOffset = 256" in rro and
      "KindOffset = 257" in rro and "KindBasic = 1" in rro and
      "KindSuper = 2" in rro and "KindFriendship = 3" in rro)
check("B5b server: Mode sanitize 1..4 (ChangeRule limits)",
      "rounds >= 1 && rounds <= 4" in rro)
rcc = open(f"{ROOT}/work/s17/decomp/RakionServer/World/Network/"
           "RoomCreationCompatibility.cs", encoding="utf-8",
           errors="replace").read()
check("B5c server: TryParseV925 stops at [260] (no creature limit modeling)",
      "LevelRangeCode = data[260]" in rcc and "data[261]" not in rcc)

print("== C. creature-limit census (zero engine readers) ==")
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def byte_readers(text, tva, base, disp):
    """count cmp/mov/test byte accesses [reg+disp] in .text"""
    needle = struct.pack("<I", disp)
    n = 0; i = 0
    while True:
        i = text.find(needle, i)
        if i < 0: break
        va = base + tva + i
        win = text[max(0, i-12):i+12]
        winva = va - min(12, i)
        for ins in md.disasm(win, winva):
            if ins.address <= va and va + 4 <= ins.address + ins.size:
                if (ins.mnemonic.startswith(("cmp", "mov", "test")) and
                        ins.op_str.startswith("byte ptr [") and "+ 0x" in ins.op_str):
                    n += 1
                break
        i += 1
    return n
for disp, nm in ((0x135, "FI+0x135 (FragLimit)"),
                 (0x136, "FI+0x136 (ForbidCreature)"),
                 (0x137, "FI+0x137 (UsePotion)")):
    nE = byte_readers(tE, tEva, bE, disp)
    nN = byte_readers(tN, tNva, bN, disp)
    check(f"C {nm}: ZERO readers in engine+entitiesmp", nE + nN == 0,
          f"engine={nE} ent={nN}")

print("== D. panel v2.0 + live ops wiring ==")

# D1 IDs unique
ids = re.findall(r"#define\s+RIXP_(BTN|ID)_(\w+)\s+(\d+)", src)
nums = [int(x[2]) for x in ids]
check("D1 all RIXP ids unique", len(nums) == len(set(nums)),
      f"{len(nums)} ids, dups: {[n for n in set(nums) if nums.count(n)>1]}")

# D2 control count + new controls present
ctrls = re.findall(r'\{ "(?:STATIC|EDIT|BUTTON)", "([^"]*)"', src)
# count only inside kPanelCtrls (after its declaration)
tbl = src[src.index("static const RixpCtrl kPanelCtrls[]"):]
tbl = tbl[:tbl.index("};")]
n_ctrl = len(re.findall(r'\{ "(?:STATIC|EDIT|BUTTON)"', tbl))
check("D2 kPanelCtrls has 57 controls (39 S94 + 18 S95)", n_ctrl == 57,
      f"got {n_ctrl}")
for txt in ("- Opciones GM (S95: todo separado) -", "Salas: ?",
            "Efectos: ?", "Limite3: ?", "Forzar limite 3 en esta sala",
            "Normal", "Basico", "SUPER", "Amistad", "Golem", "Zombie",
            "sala: -"):
    check(f"D2b control text present: '{txt}'", f'"{txt}"' in tbl)

# D3 window size 352x632
check("D3 window client 352x632",
      "SetRect(&rc, 0, 0, 352, 632);" in src and "352x632" in src)

# D4 every new button id handled in RixpOnButton
for name in ("RIXP_BTN_RTGATE", "RIXP_BTN_RTCLEAR", "RIXP_BTN_RTLIMIT",
             "RIXP_BTN_FORCEL3", "RIXP_BTN_KIND0", "RIXP_BTN_KIND3",
             "RIXP_BTN_GT1", "RIXP_BTN_GT9"):
    check(f"D4 case {name} handled", f"case {name}:" in src)

# D5 the op queue: enum + queue + drain + pump wiring
for frag in ("RTOP_TOGGLE_GATE = 1", "RTOP_KIND        = 4",
             "RTOP_GAMETYPE    = 5", "RTOP_FORCEL3     = 6",
             "static volatile LONG g_lRtOpPending",
             "static bool RixQueueRtOp(LONG op)",
             "static void RixRtDrainOp()",
             "    RixRtDrainOp();"):
    check(f"D5 fragment present: {frag.strip()}", frag in src)

# D6 auto-limit3 + edge detect
check("D6 cfg_rtAutoLimit3 declared + loaded + used",
      "static bool  cfg_rtAutoLimit3= true;" in src and
      'GetPrivateProfileIntA("runtime", "auto_limit3"' in src and
      "cfg_rtAutoLimit3 && inMatch && !g_bWasInMatch" in src)

# D7 /rix commands wired
check("D7 /rix modo + limite3 + parches(rest) wired",
      'RixEqI(cl.cmd, "modo")' in src and 'RixEqI(cl.cmd, "limite3")' in src and
      "RixCmdPatches(cl.rest);" in src and
      "static void RixCmdModo(const char* rest)" in src and
      "static void RixCmdLimite3()" in src)

# D8 refresh wiring
check("D8 RixpRefreshRt defined + called from WM_TIMER + roomstate hwnd",
      "static void RixpRefreshRt()" in src and
      "RixpRefreshCtx(); RixpRefreshRt();" in src and
      "g_hPanelRoomState = hc" in src)

# D9 kind/gametype write functions + SEH
for frag in ("static void RixOpApplyKind(int kind)",
             "static void RixOpApplyGameType(int gt)",
             "static void RixOpForceLimit3()",
             "kFieldOff_GameType = 0x131", "kFieldOff_Kind     = 0x139",
             "kRixGlobal_RoomUi  = 0x6AA49C", "kRoomUiOff_Limit   = 0x45A9"):
    check(f"D9 fragment: {frag}", frag in src)

# D10 ini keys
check("D10 ini: auto_limit3 present + max=3 default comment",
      "auto_limit3=1" in ini and "max=3" in ini)

print("== E. regressions ==")

# E1 S94 patch signatures still byte-true vs the repo files
check("E1 stock EntitiesMP sig @0x27EE85 (summon gate, 74 2D 8D 4D E4...)",
      hN(0x3527EE85, 10) == "742d8d4de4e8a123feff", hN(0x3527EE85, 10))
check("E1b stock EntitiesMP sig @0x2E8B90 (stage clear prologue)",
      hN(0x352E8B90, 11) == "558bec53e8d7eaffff8bd8", hN(0x352E8B90, 11))
check("E1c stock rix.exe sig @0x55B823 (dialog reset, limit default 0)",
      hR(0x55B823, 17) == "8b159ca46a0088" + "82a9450000" + "a19ca46a00",
      hR(0x55B823, 17))

# E2 the S95 source still contains the three S94 patch tables intact
for frag in ('{ "summon_gate",    "patch_summon_gate",    false, 0x27EE85,',
             '{ "stage_cellclear", "patch_stage_cellclear", false, 0x2E8B90,',
             '{ "room_limit3",    "patch_room_limit3",    true,  0x15B823,'):
    check(f"E2 patch table entry: {frag.split(',')[0]}", frag in src)

# E3 previous panel sections intact (S84-S94 regression)
for txt in ("RiXGM Panel GM", "Observador", "Clase+ (avanzar)", "AddBot",
            "Info sala", "Aviso (texto)", "Aviso server", "Kick", "Ban",
            "Silenciar", "Sin criaturas", "Permitir criaturas",
            "Anuncio (texto)", "m1", "Invocar", "Invocar x3", "Enviar",
            "Recargar ini", "Prueba popup", "Ocultar"):
    check(f"E3 control intact: '{txt}'", f'"{txt}"' in tbl)
check("E3b context line intact", '"Contexto de envio: -"' in tbl)

# E4 the executor still has the retail TX block + SEH wrapper
check("E4 executor: TX 0x309 block + outer SEH intact",
      "kNetCode_CreatureEvent, msg);" in src and
      'RixSpawnReport("SEH dentro del motor (spawn abortado)");' in src)

# E5 g++ syntax check
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-I", WINSTUB, SRC],
                   capture_output=True, text=True)
check("E5 g++ -fsyntax-only whole file", r.returncode == 0, r.stderr[:400])

# E6 version bump
check("E6 version 1.10-fase7a",
      '#define RIXGM_VERSION  "1.10-fase7a"' in src)

print(f"\n==== S95 VERIFY: {passed} PASS / {failed} FAIL ====")
sys.exit(1 if failed else 0)
