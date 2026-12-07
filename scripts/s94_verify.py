#!/usr/bin/env python3
"""S94 — FASE 6c verification: RUNTIME GM-ONLY PATCHES in RiXGM v1.9-fase6c.

Verifies that the three S92/S93 byte patches now live INSIDE RiXGM (the
GM-only Buddy2.dll) instead of as distributable patched FILES:

  1. Source structure: version, [runtime] ini keys, patch table, apply /
     restore functions, InitThread/DllMain wiring, /rix parches command.
  2. Safety invariants: signature gate BEFORE any write, identity check
     before restore, VirtualProtect + FlushInstructionCache, host-base
     gate for the rix.exe rewrite (absolute VA 0x6AA49C), SEH on reads,
     restore only what we applied.
  3. BINARY TRUTH against the repo files:
       - stock entitiesmp.dll (v48 aaae85aa...) contains the STOCK
         signatures at RVA 0x27EE85 / 0x2E8B90 (exactly what RiXGM
         expects to find before patching);
       - stock rix.exe contains the 17-byte stock pattern at RVA 0x15B823;
       - the PROVEN file patches (v49, v50, rix-v93-LIMITE3.exe) contain
         EXACTLY the bytes RiXGM writes at runtime (memory == file proof);
       - byte-diff isolation: stock vs v49 = 2 bytes, v49 vs v50 = 3
         bytes, rix vs LIMITE3 = the 6 changing bytes inside the 17.
  4. ini: [runtime] section with the 4 keys.
  5. Decision-logic simulation on the REAL bytes (pure-python port of
     RixRtApplyOne): stock -> APPLY, patched -> ALREADY, foreign -> SKIP.
  6. g++ -fsyntax-only of the whole rixgm.cpp (winstub).
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile

R = "/home/z/my-project/repo"
SRC = f"{R}/work/s80/RiXGM/src/rixgm.cpp"
INI = f"{R}/work/s80/RiXGM/RiXGM.ini"
WINSTUB = f"{R}/scripts/winstub"

ENT_STOCK = f"{R}/entitiesmp.dll"                  # v48
ENT_V49 = f"{R}/entitiesmp-v49-SUMMON.dll"         # S92 file patch
ENT_V50 = f"{R}/entitiesmp-v50-STAGE.dll"          # S93a file patch
RIX_STOCK = f"{R}/rix.exe"
RIX_L3 = f"{R}/rix-v93-LIMITE3.exe"                # S93b file patch

MD5_STOCK = "aaae85aa3b820bea6f2dee361bf915b5"
MD5_V49 = "07bf7d87e003af5c8ec33c8e23b9b778"
MD5_V50 = "4fd306a718ec183b2f4ad304d96fe059"
MD5_RIX = "bae5928c657cc4bc2a41e88ffc85c94f"
MD5_RIX_L3 = "99cd150fa0f03bf6665550ec0014e4f3"

# ---- the three runtime patches (mirrors of the C table) --------------------
SIG_SUMMON = bytes.fromhex("74 2d 8d 4d e4 e8 a1 23 fe ff")     # 10
TO_SUMMON = bytes.fromhex("90 90")                              # 2
SIG_STAGE = bytes.fromhex("55 8b ec 53 e8 d7 ea ff ff 8b d8")   # 11
TO_STAGE = bytes.fromhex("c2 0c 00")                            # 3
SIG_LIMIT = bytes.fromhex("8b 15 9c a4 6a 00 88 82 a9 45 00 00"
                          " a1 9c a4 6a 00")                    # 17
TO_LIMIT = bytes.fromhex("8b 15 9c a4 6a 00 c6 82 a9 45 00 00 03"
                         " 8b c2 90 90")                        # 17

RVA_SUMMON = 0x27EE85     # VA 0x3527EE85 (entitiesmp base 0x35000000)
RVA_STAGE = 0x2E8B90      # VA 0x352E8B90
RVA_LIMIT = 0x15B823      # VA 0x55B823 (rix.exe base 0x400000)
FILE_DELTA_ENT = 0x27EE85 - 0x27E285     # RVA - file offset = 0xC00


passes, fails = [], []


def check(name, ok, detail=""):
    (passes if ok else fails).append(name)
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def read_at(path, off, n):
    with open(path, "rb") as f:
        f.seek(off)
        return f.read(n)


def ent_off(rva):
    return rva - FILE_DELTA_ENT


print("== 1. source: version + config + patch table ==")
src = open(SRC, encoding="utf-8", errors="replace").read()

check("version 1.9-fase6c", '#define RIXGM_VERSION  "1.9-fase6c"' in src)

for var in ("cfg_rtSummonGate", "cfg_rtStageClear", "cfg_rtRoomLimit3",
            "cfg_rtRestore"):
    check(f"config global {var}", f"static bool  {var}" in src)

for key in ("patch_summon_gate", "patch_stage_cellclear",
            "patch_room_limit3", "restore_on_detach"):
    check(f"ini parse [runtime] {key}",
          f'GetPrivateProfileIntA("runtime", "{key}"' in src)

check("RT_ enum (OFF/APPLIED/ALREADY/SIGSKIP/FAIL)",
      "RT_OFF = 0, RT_APPLIED = 1, RT_ALREADY = 2, RT_SIGSKIP = 3, RT_FAIL = 4"
      in src)
check("patch struct RixRtPatch", "typedef struct RixRtPatch" in src)
check("patch table g_rtPatches[3]", "static RixRtPatch g_rtPatches[3]" in src)

check("table: summon_gate rva 0x27EE85",
      re.search(r'"summon_gate",\s*"patch_summon_gate",\s*false,\s*0x27EE85',
                src) is not None)
check("table: stage_cellclear rva 0x2E8B90",
      re.search(r'"stage_cellclear",\s*"patch_stage_cellclear",\s*false,\s*0x2E8B90',
                src) is not None)
check("table: room_limit3 rva 0x15B823 (host)",
      re.search(r'"room_limit3",\s*"patch_room_limit3",\s*true,\s*0x15B823',
                src) is not None)

check("sig array summon (10B)", "0x74, 0x2D, 0x8D, 0x4D, 0xE4, 0xE8, 0xA1,"
      " 0x23, 0xFE, 0xFF" in src)
check("to   array summon (90 90)", "kRtToSummonGate[2]  = { 0x90, 0x90 }" in src)
check("sig array stage (11B)", "0x55, 0x8B, 0xEC, 0x53, 0xE8, 0xD7, 0xEA,"
      " 0xFF, 0xFF, 0x8B, 0xD8" in src)
check("to   array stage (C2 0C 00)",
      "kRtToStageClear[3]  = { 0xC2, 0x0C, 0x00 }" in src)
check("sig array limit (17B: 88 82 A9 45 + A1 9C A4)",
      "0x88, 0x82, 0xA9, 0x45, 0x00, 0x00," in src and
      "0xA1, 0x9C, 0xA4, 0x6A, 0x00" in src)
check("to   array limit (C6 82 A9 45 .. 03 + 8B C2 90 90)",
      "0xC6, 0x82, 0xA9, 0x45, 0x00, 0x00, 0x03," in src and
      "0x8B, 0xC2, 0x90, 0x90 };" in src)

print("== 2. source: wiring + safety invariants ==")
check("RixRtApplyOne defined", "static bool RixRtApplyOne(RixRtPatch* p)"
      in src)
check("RixRuntimePatchesApply defined",
      "static int RixRuntimePatchesApply()" in src)
check("RixRuntimePatchesRestore defined",
      "static void RixRuntimePatchesRestore()" in src)
check("InitThread step 5c calls apply (before ready log)",
      re.search(r"5c\. FASE 6c.*?RixRuntimePatchesApply\(\)", src,
                re.S) is not None and "rt=%d/3" in src)
check("DllMain detach calls restore",
      'RixRuntimePatchesRestore();   // FASE 6c (S94): stock bytes back'
      in src)

# safety: signature gate BEFORE the write, already-patched detection first
m = re.search(r"static bool RixRtApplyOne\(RixRtPatch\* p\)(.*?)\n\}", src,
              re.S)
body = m.group(1) if m else ""
check("apply: SEH read of live bytes", "memcpy(cur, target, p->sigLen)" in body
      and "EXCEPTION_EXECUTE_HANDLER" in body)
check("apply: ALREADY branch before sig branch",
      body.find("p->to, p->toLen) == 0") < body.find("p->sig, p->sigLen) != 0"))
check("apply: sig mismatch touches NOTHING (returns before VirtualProtect)",
      body.find("p->sig, p->sigLen) != 0") < body.find("VirtualProtect"))
check("apply: VirtualProtect + write + FlushInstructionCache",
      "PAGE_EXECUTE_READWRITE" in body and
      "memcpy(target, p->to, p->toLen)" in body and
      "FlushInstructionCache" in body)
check("apply: host-base gate for the rix.exe patch",
      "p->onHost && (DWORD)hMod != kRixImageBase" in body)

m2 = re.search(r"static void RixRuntimePatchesRestore\(\)(.*?)\n\}\n",
               src, re.S)
body2 = m2.group(1) if m2 else ""
check("restore: only RT_APPLIED (never ALREADY/SKIP)",
      "p->state != RT_APPLIED) continue" in body2)
check("restore: identity check before writing back",
      "memcmp(target, p->to, p->toLen) == 0" in body2)
check("restore: writes the sig prefix (stock bytes) back",
      "memcpy(target, p->sig, p->toLen)" in body2)
check("restore: honors restore_on_detach=0", "if (!cfg_rtRestore)" in body2)

print("== 3. source: command surface ==")
check("/rix parches dispatcher (3 aliases)",
      re.search(r'RixEqI\(cl\.cmd, "parches"\) \|\| RixEqI\(cl\.cmd, '
                r'"patches"\) \|\|\s*\n\s*RixEqI\(cl\.cmd, "runtime"\)\)'
                r'\s*\n\s*RixCmdPatches\(\);', src) is not None)
check("RixCmdPatches shows all 3 + restore flag",
      "static void RixCmdPatches()" in src and
      "RixRtStateName(p->state)" in src)
check("help mentions parches",
      'RixReply("parches - estado de los parches runtime GM-only (FASE 6c)")'
      in src)
check("status line runtime: N/3",
      '"runtime: %d/3 parches GM-only vivos' in src)

print("== 4. binary truth: STOCK signatures (what RiXGM expects) ==")
check("stock entitiesmp.dll is the mapped v48",
      md5(ENT_STOCK) == MD5_STOCK, md5(ENT_STOCK))
check("v49 md5 matches S92 delivery", md5(ENT_V49) == MD5_V49)
check("v50 md5 matches S93 delivery", md5(ENT_V50) == MD5_V50)
check("stock rix.exe md5", md5(RIX_STOCK) == MD5_RIX)
check("rix-v93-LIMITE3.exe md5", md5(RIX_L3) == MD5_RIX_L3)

cur = read_at(ENT_STOCK, ent_off(RVA_SUMMON), len(SIG_SUMMON))
check("stock @RVA 0x27EE85 == sig summon_gate", cur == SIG_SUMMON, cur.hex())
cur = read_at(ENT_STOCK, ent_off(RVA_STAGE), len(SIG_STAGE))
check("stock @RVA 0x2E8B90 == sig stage_cellclear", cur == SIG_STAGE, cur.hex())
cur = read_at(RIX_STOCK, RVA_LIMIT, len(SIG_LIMIT))
check("stock rix @RVA 0x15B823 == sig room_limit3 (17B)", cur == SIG_LIMIT,
      cur.hex())

print("== 5. binary truth: runtime bytes == the PROVEN file patches ==")
cur = read_at(ENT_V49, ent_off(RVA_SUMMON), len(TO_SUMMON))
check("v49 @gate == runtime write (90 90)", cur == TO_SUMMON, cur.hex())
cur = read_at(ENT_V50, ent_off(RVA_STAGE), len(TO_STAGE))
check("v50 @executor == runtime write (C2 0C 00)", cur == TO_STAGE, cur.hex())
cur = read_at(RIX_L3, RVA_LIMIT, len(TO_LIMIT))
check("LIMITE3 @0x15B823 == runtime write (17B)", cur == TO_LIMIT, cur.hex())

# cross-checks: v50 keeps the v49 gate; v49 does NOT have the stage patch
cur = read_at(ENT_V50, ent_off(RVA_SUMMON), len(TO_SUMMON))
check("v50 ALSO carries the S92 gate (cumulative)", cur == TO_SUMMON)
cur = read_at(ENT_V49, ent_off(RVA_STAGE), len(TO_STAGE))
check("v49 does NOT carry the stage patch (stock there)",
      cur == SIG_STAGE[:len(TO_STAGE)])


def byte_diffs(a, b):
    da = open(a, "rb").read()
    db = open(b, "rb").read()
    assert len(da) == len(db)
    return [i for i in range(len(da)) if da[i] != db[i]]


d = byte_diffs(ENT_STOCK, ENT_V49)
check("stock vs v49: EXACTLY 2 bytes (the gate)",
      d == [ent_off(RVA_SUMMON), ent_off(RVA_SUMMON) + 1], str(d))
d = byte_diffs(ENT_V49, ENT_V50)
check("v49 vs v50: EXACTLY 3 bytes (the executor)",
      d == [ent_off(RVA_STAGE), ent_off(RVA_STAGE) + 1, ent_off(RVA_STAGE) + 2],
      str(d))
d = byte_diffs(RIX_STOCK, RIX_L3)
expected_d = [RVA_LIMIT + i for i in (6, 12, 13, 14, 15, 16)]
check("rix vs LIMITE3: the 6 changing bytes inside the 17-byte rewrite",
      d == expected_d, str(d))

print("== 6. ini: [runtime] section ==")
ini = open(INI, encoding="utf-8", errors="replace").read()
check("[runtime] section present", "[runtime]" in ini)
for key in ("patch_summon_gate=1", "patch_stage_cellclear=1",
            "patch_room_limit3=1", "restore_on_detach=1"):
    check(f"ini {key}", key in ini)

print("== 7. decision logic simulation (pure-python RixRtApplyOne) ==")


def decide(cur_bytes, p):
    """Port of RixRtApplyOne's decision tree (no writes)."""
    if cur_bytes[:p["toLen"]] == p["to"]:
        return "ALREADY"
    if cur_bytes[:p["sigLen"]] != p["sig"]:
        return "SIGSKIP"
    return "APPLY"


patches = [
    {"tag": "summon_gate", "sigLen": len(SIG_SUMMON), "sig": SIG_SUMMON,
     "toLen": len(TO_SUMMON), "to": TO_SUMMON},
    {"tag": "stage_cellclear", "sigLen": len(SIG_STAGE), "sig": SIG_STAGE,
     "toLen": len(TO_STAGE), "to": TO_STAGE},
    {"tag": "room_limit3", "sigLen": len(SIG_LIMIT), "sig": SIG_LIMIT,
     "toLen": len(TO_LIMIT), "to": TO_LIMIT},
]
stock_sources = [(ENT_STOCK, ent_off(RVA_SUMMON), ent_off(RVA_STAGE)),
                 (RIX_STOCK, None, None)]
for idx, p in enumerate(patches):
    if idx < 2:
        rva = RVA_SUMMON if idx == 0 else RVA_STAGE
        cur = read_at(ENT_STOCK, ent_off(rva), p["sigLen"])
    else:
        cur = read_at(RIX_STOCK, RVA_LIMIT, p["sigLen"])
    check(f"sim {p['tag']}: stock -> APPLY",
          decide(cur, p) == "APPLY")

cur = read_at(ENT_V50, ent_off(RVA_SUMMON), len(SIG_SUMMON))
check("sim summon_gate: v49/v50 bytes -> ALREADY (file-level detected)",
      decide(cur, patches[0]) == "ALREADY")
cur = read_at(RIX_L3, RVA_LIMIT, len(SIG_LIMIT))
check("sim room_limit3: LIMITE3 bytes -> ALREADY",
      decide(cur, patches[2]) == "ALREADY")
check("sim summon_gate: foreign bytes -> SIGSKIP (nothing touched)",
      decide(b"\xCC\xCC\xCC\xCC\xCC\xCC\xCC\xCC\xCC\xCC", patches[0])
      == "SIGSKIP")
check("sim stage_cellclear: foreign -> SIGSKIP",
      decide(b"\x90\x90\x90\x90\x90\x90\x90\x90\x90\x90\x90", patches[1])
      == "SIGSKIP")

print("== 8. S84-S93 regression markers ==")
for marker in ("Guard_exit", "PatchBuddy2ExpectedHash", "kSigChatSender",
               "RixInstallDetour", "RixRemoveDetour", "Hook_SendChannelChat",
               "RixSpawnCreatureExecute", "RixHookRxPump", "kSigRxPump",
               "RixCmdSpawn", "RixCmdKick", "RixCmdCreatures",
               "RixPanelStart", "RixpGuiThread", "kPanelCtrls",
               "RixRefreshCreatureApi", "RixCmdPatches"):
    check(f"marker {marker}", marker in src)
# the panel layout is UNTOUCHED this session (39 controls, 352x470)
n_ctrls = len(re.findall(r'\{ "(?:BUTTON|EDIT|STATIC|LISTBOX)",', src))
check(f"panel control table intact (found {n_ctrls} rows)", n_ctrls >= 39)

print("== 9. g++ full-file syntax (winstub) ==")
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-I", WINSTUB,
                    "-w", SRC], capture_output=True, text=True)
check("g++ -fsyntax-only whole file", r.returncode == 0, r.stderr[:600])

print()
print(f"S94 VERIFY: {len(passes)} pass, {len(fails)} fail")
if fails:
    print("FAILED:", *fails, sep="\n  - ")
sys.exit(1 if fails else 0)
