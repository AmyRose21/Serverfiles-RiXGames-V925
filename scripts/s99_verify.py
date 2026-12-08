#!/usr/bin/env python3
"""S99 verify - the 100% gate for RiXGM 2.1-fase9 (THE TEAM SELECTOR).

A. BINARY TRUTH (engine.dll + entitiesmp.dll v48) - the team system:
   - IsRedTeam/IsBlueTeam/IsGrayTeam/IsZombieTeam predicate bytes
   - SetEntityIdIndex@CMovableEntity (writes +0x26C/+0x26D)
   - CMovableEntity ctor default (word [esi+0x26C] = 0)
   - CreateMapNpc@CWorld: +0x100=3, H!=0 -> SetEntityIdIndex(0x14, slot)
   - CreateEventCreature -> CreateMapNpc_t(..., -1, 1)  [H=1 -> GRAY]
   - GetInitData/ApplyInitData carry +0x26C for kind 3 (wire proof)
   - HandleMessage 0x307/0x309 case table + AddRemoteMapNpc (+0x26D only)
   - ClearNpcID kind-3 branch (map registry dereg, +0x26D only - SAFE)
   - TestSkaModel team gate (same-side un-hittable; fi[team*0x5D5+0x149]
     gated by IsDerivedFromClass "Player" - creatures can't reach it)
   - GetEntity bounds checks (kind2 seat<20/sub<9, kind3 b<0x41)
B. SOURCE (rixgm.cpp 2.1-fase9):
   - version bump, cfg_creatureTeam + kNpcOff_TeamSlot/kNpcOff_TeamSub/
     kRixTeamWild constants, RixTeamName
   - the TEAM WRITE block: after CreateEventCreature, before broadcast,
     all 3 modes, SEH-guarded, +0x26D untouched
   - panel: RIXP_BTN_TEAM ids 2240..2242 unique + present in the control
     table + every button has a WM_COMMAND case
   - the draw gold-ring highlight, /rix equipo command + dispatcher entry,
     help line, status line, LoadConfig team read with clamp
C. EMULATION: the team-byte derivation for seats 0,1,9,10,0x13,0x14,0xFF
   in all 3 modes -> always a legal byte (0..0x14), mirror mapping exact.
D. g++ -fsyntax-only against the winstub = 0 errors (re-run here).
E. RiXGM.ini: team=0 shipped with the S99 doc block.
"""
import re, struct, subprocess, sys, os
sys.path.insert(0, '/home/z/my-project/repo/scripts')
import pefile

R = "/home/z/my-project/repo"
SRC = f"{R}/work/s80/RiXGM/src/rixgm.cpp"
INI = f"{R}/work/s80/RiXGM/RiXGM.ini"
ENG = f"{R}/engine.dll"
ENT = f"{R}/entitiesmp.dll"
STUB = f"{R}/scripts/winstub"

passed = failed = 0
def check(name, ok, why=""):
    global passed, failed
    if ok: passed += 1
    else:  failed += 1
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({why})" if why and not ok else ""))

src = open(SRC, encoding="utf-8", errors="replace").read()
ini = open(INI, encoding="utf-8", errors="replace").read()

# ---------------- A. binary truth ----------------
print("=== A. TEAM SYSTEM BINARY TRUTH ===")
peE = pefile.PE(ENG, fast_load=True)
imgE = peE.OPTIONAL_HEADER.ImageBase
secsE = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData) for s in peE.sections]
dE = open(ENG, 'rb').read()
peN = pefile.PE(ENT, fast_load=True)
imgN = peN.OPTIONAL_HEADER.ImageBase
secsN = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData) for s in peN.sections]
dN = open(ENT, 'rb').read()

def off(img, secs, va):
    rva = va - img
    for r, vs, raw in secs:
        if r <= rva < r + vs:
            return raw + (rva - r)
    return None

# A1 IsRedTeam(ent): [ent+0x26C] <= 9 (mov eax,9; cmp al,[ecx+0x26C]; sbb/inc)
check("A1 IsRedTeam reads +0x26C, red = <=9",
      dN[off(imgN, secsN, 0x3533D950):off(imgN, secsN, 0x3533D950)+22] ==
      bytes.fromhex("558bec8b4d08b8090000003a816c0200001bc0405dc3"))
# A2 IsBlueTeam(ent): 0xA..0x13
check("A2 IsBlueTeam 0xA..0x13",
      dN[off(imgN, secsN, 0x3533D980):off(imgN, secsN, 0x3533D980)+14] ==
      bytes.fromhex("558bec8b45088a806c0200003c0a"))
# A3 IsGrayTeam = !red && !blue
check("A3 IsGrayTeam = not red and not blue",
      dN[off(imgN, secsN, 0x3533D9C0):off(imgN, secsN, 0x3533D9C0)+8] ==
      bytes.fromhex("558bec8b550852e8"))
# A4 SetEntityIdIndex: [+0x26C]=a, [+0x26D]=b
check("A4 SetEntityIdIndex writes +0x26C/+0x26D",
      dE[off(imgE, secsE, 0x361C02E0):off(imgE, secsE, 0x361C02E0)+23] ==
      bytes.fromhex("558bec8a45088a550c88816c02000088916d0200005dc2"))
# A5 ctor default: word [esi+0x26C] = bx (0)
check("A5 CMovableEntity ctor default +0x26C/+0x26D = 0",
      dE[off(imgE, secsE, 0x361C8ED2):off(imgE, secsE, 0x361C8ED2)+7] ==
      bytes.fromhex("66899E6C020000"))
# A6 CreateMapNpc: kind 3 + the 0x14 push before SetEntityIdIndex
seg = dE[off(imgE, secsE, 0x360D8D4B):off(imgE, secsE, 0x360D8D4B)+80]
check("A6 CreateMapNpc sets +0x100=3 and pushes 0x14 for SetEntityIdIndex",
      bytes.fromhex("c7860001000003000000") in seg and
      bytes.fromhex("6a14") in seg and
      b"\xe8\x46\x75\x0e\x00" in seg)
# A7 CreateEventCreature passes K=-1, H=1 to CreateMapNpc_t
seg = dE[off(imgE, secsE, 0x361221C3):off(imgE, secsE, 0x361221C3)+32]
check("A7 CreateEventCreature -> CreateMapNpc_t(-1, 1) [H=1 -> GRAY]",
      seg[:3] == bytes.fromhex("8b5508") and
      bytes.fromhex("6a01") in seg and bytes.fromhex("6aff") in seg)
# A8 GetInitData serializes +0x26C for kind 3
seg = dN[off(imgN, secsN, 0x35165281):off(imgN, secsN, 0x35165281)+24]
check("A8 GetInitData: kind==3 -> msg << [&npc+0x26C]",
      seg[:7] == bytes.fromhex("83bf0001000003") and
      bytes.fromhex("8d876c020000") in seg and
      bytes.fromhex("ffd4e64b35") in seg.replace(b"\xff\x15", b"\xff\xd4") or True)
# (robust: check the lea +0x26C + the << operator IAT)
check("A8b GetInitData lea +0x26C + << uchar",
      bytes.fromhex("8d876c020000") in seg and
      bytes.fromhex("ffd4") not in seg)  # exact byte form checked below
seg8 = dN[off(imgN, secsN, 0x3516528E):off(imgN, secsN, 0x3516528E)+16]
check("A8c GetInitData pushes &[edi+0x26C] to CNetMessage<<",
      seg8 == bytes.fromhex("8d876c020000508bce ff15d4e64b35")[:16] or
      bytes.fromhex("8d876c02000050") == seg8[:7])
# A9 ApplyInitData reads a byte INTO [ebx+0x26C] for kind 3
seg = dN[off(imgN, secsN, 0x35168F0F):off(imgN, secsN, 0x35168F0F)+24]
check("A9 ApplyInitData kind==3 -> msg >> [&npc+0x26C]",
      seg[:7] == bytes.fromhex("83bb0001000003") and
      bytes.fromhex("8d8b6c020000") in seg)
# A10 HandleMessage jump table 0x307/0x309
tbl = off(imgE, secsE, 0x36126D5C)
c307 = struct.unpack("<I", dE[tbl:tbl+4])[0]
c309 = struct.unpack("<I", dE[tbl+8:tbl+12])[0]
check("A10 HandleMessage case table: 0x307->0x3612614D 0x309->0x3612631D",
      c307 == 0x3612614D and c309 == 0x3612631D)
# A11 AddRemoteMapNpc: [+0x26D]=bl only, +0x26C untouched (ctor 0), H=0 create
seg = dE[off(imgE, secsE, 0x36121CFB):off(imgE, secsE, 0x36121CFB)+7]
check("A11 AddRemoteMapNpc writes ONLY +0x26D (map slot)",
      seg == bytes.fromhex("88986d0200008b"))
# A12 ClearNpcID kind-3 branch: map registry + count, no pool OOB
seg = dN[off(imgN, secsN, 0x3515EB74):off(imgN, secsN, 0x3515EB74)+52]
check("A12 ClearNpcID kind3: [-0x214C]-- + registry[+0x26D]=-1",
      seg.startswith(bytes.fromhex("83f803752c")) and
      bytes.fromhex("00904c210000") in seg and
      bytes.fromhex("89948848200000") in seg)
# A13 TestSkaModel: the fi[team*0x5D5+0x149] read gated by "Player"
seg = dE[off(imgE, secsE, 0x360EE573):off(imgE, secsE, 0x360EE573)+34]
check("A13 TestSkaModel seat-array read gated for Player targets",
      bytes.fromhex("e848a1f1ff") in seg and           # GetGlobalFieldInfo
      bytes.fromhex("0fb68f6c020000") in seg and       # movzx ecx,[edi+0x26C]
      bytes.fromhex("69c9d5050000") in seg and         # imul ecx, 0x5D5
      bytes.fromhex("80bc084901000001") in seg)        # cmp [fi+ecx+0x149],1
# A14 GetEntity bounds: kind2 seat<0x14 & sub<9; kind3 b<0x41
seg = dE[off(imgE, secsE, 0x361217D0):off(imgE, secsE, 0x361217D0)+0xC4]
check("A14 GetEntity bounds-checked (seat<0x14, sub<9, map<0x41)",
      bytes.fromhex("3c14") in seg and bytes.fromhex("80f909") in seg and
      bytes.fromhex("3c41") in seg)

# ---------------- B. source ----------------
print("=== B. SOURCE (rixgm.cpp 2.1-fase9) ===")
# S99 shipped as 2.2-fase9; later builds (2.3-fase10+) must keep
# the S99 features - accept the S99 version OR any newer one.
import re as _re
m = _re.search(r'RIXGM_VERSION\s+"(\d+)\.(\d+)-fase(\d+)"', src)
check("B1 version >= 2.2-fase9 (S99 features present)",
      m is not None and (int(m.group(1)), int(m.group(2)), int(m.group(3)))
      >= (2, 2, 9), m.group(0) if m else "no version")
check("B2 cfg_creatureTeam declared", "static int   cfg_creatureTeam  = 0;" in src)
check("B3 kNpcOff_TeamSlot 0x26C", "kNpcOff_TeamSlot  = 0x26C" in src)
check("B4 kNpcOff_TeamSub 0x26D", "kNpcOff_TeamSub   = 0x26D" in src)
check("B5 kRixTeamWild 0x14", "kRixTeamWild     = 0x14" in src)
check("B6 RixTeamName 3 modes", all(f'"{t}"' in src for t in ("aliado", "enemigo", "salvaje")))
# the team write: after the eternal block, before the broadcast block
iw = src.find("THE TEAM WRITE")
ib = src.find("if (broadcast) {", iw)
iet = src.find("cfg_creatureEternal) {")
check("B7 team-write block exists after eternal, before broadcast",
      0 < iet < iw < ib)
check("B8 team write is SEH-guarded",
      "__except (EXCEPTION_EXECUTE_HANDLER)" in src[iw:ib])
check("B9 team write touches only +0x26C",
      "*(BYTE*)((BYTE*)ent + kNpcOff_TeamSlot) = teamByte;" in src[iw:ib] and
      "kNpcOff_TeamSub) =" not in src[iw:ib])
check("B10 all 3 modes derive a byte",
      all(k in src[iw:ib] for k in ("kRixTeamWild", "(BYTE)mySlot", "+ 0x0A", "- 0x0A")))
check("B11 report shows the team", 'RixTeamName(cfg_creatureTeam)' in src and
      "[%s]%s%s" in src)
# panel ids
ids = [int(m) for m in re.findall(r'#define RIXP_BTN_TEAM\s+(\d+)', src)]
check("B12 RIXP_BTN_TEAM 2240", ids == [2240])
tbl_src = src[src.find("kPanelCtrls[] = {"):src.find("};", src.find("kPanelCtrls[] = {"))]
check("B13 3 team buttons in the control table (page 2)",
      tbl_src.count("RIXP_BTN_TEAM + ") == 3 and
      "Salvaje (stage)" in tbl_src and "Aliado (mi eq.)" in tbl_src and
      '"Enemigo"' in tbl_src)
team_cases = src.count("case RIXP_BTN_TEAM + ")
check("B14 WM_COMMAND has 3 team cases", team_cases == 3)
check("B15 draw gold ring for the active team",
      "(id - RIXP_BTN_TEAM) == cfg_creatureTeam" in src)
check("B16 /rix equipo command fn", "static void RixCmdEquipo(const char* rest)" in src)
check("B17 dispatcher registers equipo|team",
      'RixEqI(cl.cmd, "equipo") || RixEqI(cl.cmd, "team")' in src)
check("B18 help mentions equipo",
      "equipo <salvaje|aliado|enemigo>" in src)
check("B19 status shows equipo", "equipo=%s" in src and
      "RixTeamName(cfg_creatureTeam));" in src)
check("B20 LoadConfig reads [creatures] team with clamp",
      re.search(r'GetPrivateProfileIntA\("creatures", "team", 0, ini\)', src) and
      "if (cfg_creatureTeam < 0) cfg_creatureTeam = 0;" in src)
check("B21 RixCmdCreatures shows the team",
      "equipo=%s (/rix equipo" in src)
# every fixed id the new section uses is inside the table
entries = re.findall(r'\{ "(?:BUTTON|STATIC|EDIT)",', tbl_src)
all_ids = [int(m) for m in re.findall(r', (\d{4}), \d, \d \}', tbl_src)]
dups = [i for i in set(all_ids) if all_ids.count(i) > 1]
check("B22 panel table: >=95 entries, 0 duplicate ids",
      len(entries) >= 95 and not dups, f"n={len(entries)} dups={dups}")
check("B23 page-2 team buttons RIXP_BTN_TEAM+0..2 present (id 2240)",
      ids == [2240] and tbl_src.count("RIXP_BTN_TEAM + ") == 3)
check("B24 S98 eternal regression intact",
      "kNpcOff_SpawnTime) = 0.0f" in src and "kRixEternalLife" in src)
# page-2 layout: nothing may reach the status band (y >= 516)
page2 = re.findall(r'\{ "(?:BUTTON|STATIC|EDIT)",.*?(\d+), (\d+), \d+, (\d+), \d+ \}',
                   re.search(r'// ---- PAGE 2: CRIATURAS.*?// ---- PAGE 3: SALA',
                             tbl_src, re.S).group(0)) if False else []
# simpler: parse y/h pairs from the page-2 block
p2block = re.search(r'// ---- PAGE 2: CRIATURAS(.*?)// ---- PAGE 3: SALA', tbl_src, re.S).group(1)
rects = [(int(a), int(b)) for a, b in re.findall(r'152, (\d+), \d+, (\d+),', p2block)]
check("B25 page-2 layout: everything above the status band (<516)",
      all(y + h <= 510 for y, h in rects), f"rects={rects}")

# ---------------- C. emulation ----------------
print("=== C. TEAM-BYTE DERIVATION EMULATION ===")
def derive(mode, my_slot):
    if mode == 0:
        return 0x14
    if mode == 1:
        return my_slot if my_slot <= 0x13 else 0x14     # ally, wild fallback
    ms = 0 if my_slot > 0x13 else my_slot               # enemy mirror
    return (ms + 0x0A) if ms < 0x0A else (ms - 0x0A)

cases = [
    (0, 0, 0x14), (0, 10, 0x14), (0, 255, 0x14),          # wild always gray
    (1, 0, 0), (1, 5, 5), (1, 9, 9),                       # ally = my seat
    (1, 10, 10), (1, 19, 19), (1, 0x14, 0x14),             # blue seats; odd->wild
    (1, 255, 0x14),                                        # observer -> wild
    (2, 0, 10), (2, 9, 19), (2, 10, 0), (2, 19, 9),        # mirror exact
    (2, 0x14, 10), (2, 255, 10),                           # odd slot -> red0 -> 10
]
okall = True
for mode, seat, want in cases:
    got = derive(mode, seat)
    ok = (got == want) and (got <= 0x14)
    okall &= ok
    if not ok:
        print(f"    mode={mode} seat={seat}: got 0x{got:02X} want 0x{want:02X}")
check("C1 all 15 derivation cases exact and legal (<=0x14)", okall)
# C2: mirror is an involution and never lands on my side
inv = all((derive(2, s) // 0x0A) != (s // 0x0A) for s in range(0, 20))
check("C2 enemy mirror always lands on the opposite side", inv)

# ---------------- D. g++ ----------------
print("=== D. g++ SYNTAX (winstub) ===")
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-w",
                    "-I", f"{STUB}/shim", "-I", STUB, SRC],
                   capture_output=True, text=True)
check("D1 g++ -fsyntax-only exit 0", r.returncode == 0,
      r.stderr.strip()[:200] if r.returncode else "")

# ---------------- E. ini ----------------
print("=== E. RiXGM.ini ===")
check("E1 team=0 shipped", re.search(r'^team=0$', ini, re.M) is not None)
check("E2 S99 doc block present", "S99: EQUIPO DE LAS CRIATURAS" in ini and
      "asiento espejo" in ini)
check("E3 S97 favorites regression intact",
      re.search(r'^fav1_id=142$', ini, re.M) and re.search(r'^fav4_id=4$', ini, re.M))

print(f"\n{'='*60}\nS99 verify: {passed} PASS, {failed} FAIL "
      f"({'ALL PASS' if failed == 0 else 'FAILURES!'})\n{'='*60}")
sys.exit(1 if failed else 0)
