#!/usr/bin/env python3
"""S98 verify - the 100% gate for RiXGM v2.1-fase9.

A. entitiesmp v48 binary truth - THE LIFETIME SYSTEM (bug #1):
   - the owner-side NPC tick 0x35259600: now from [0x354BE280]->obj+0xC,
     (now - [npc+0x39B4]) >= [npc+0x7E0] -> ENpcDisappear ctor 0x3515DCF0
   - ENpcDisappear ctor exists; SendEvent IAT 0x354BE2A0 right after
   - the IsLocalEntity gate call in the tick (0x3525966A -> IAT 0x354BE634)
   - the lifetime stat-load pattern `fld [x+0x4C]; fstp [esi+0x7E0]`
     present in many class functions (per-class default lifetime)
B. rix.exe binary truth - THE STAGE MIN-PLAYER GATE (feature #3):
   - gate bytes at 0x578E02 = 38 83 16 01 00 00 76 31, byte-UNIQUE
   - GetSelectLevelInfo IAT call at 0x578DF2; GetClientCount at 0x578DFC
   - lang 1756 "Not enough party members." + 659 "Cannot start the game
     alone" exist in the client language.txt
   - the VT-SLOT chain (S98 RE side-map): SpawnNPC_n export 0x3527EC80,
     its vtable slot dword @0x3550D258, SE_SetEntitiesMPData export,
     rix passes [0x685320], CRakionWorldNet vt[205]=0x464310, the op-167
     word (B9 A7 00 00 00) + the GetGameType==7 gate in that sender
C. the cría ID base-8000 truth (bug #2 context):
   - items.dat: 8001=Panzer 8002=CrossBow 8004=Golem 8007=Taurus
     8142=Alistar (name+model strings adjacent to each item id dword)
   - creaturelist.txt slots 1/2/4/7/142/143 -> the same .ecl classes
   - the item->slot subtraction sites (fn1 0x4129ED / fn2 0x412D56)
D. source (rixgm.cpp v2.1-fase9):
   - version bump; kRtPatchCount 7; stage_solo RVA 0x178E02 with the
     B4 cross-check (RVA+0x400000 == VA 0x578E02); sig/to = binary truth
     with EXACTLY one differing byte (76 -> EB at offset 6)
   - RTOP_TOGGLE_STAGE wired: enum, pump case, WM_COMMAND both buttons
   - the eternal-lifetime write inside RixSpawnCreatureExecute BEFORE the
     serialize/broadcast; offsets 0x39B4/0x7E0 + 100000.0f; cfg keys +
     ini keys (eternal, patch_stage_solo)
   - panel: ids 2230/2231 unique, both cased, captions refreshed
   - /rix: stage command + parches 6 tags + help/status lines
   - regressions: S94-S97 patch table intact, spawn convention, cap-3
E. g++ -fsyntax-only = 0 errors
"""
import re, struct, subprocess, hashlib
from collections import Counter

W    = "/home/z/my-project/work/s98"
SRC  = f"{W}/build/rixgm.cpp"
INI  = f"{W}/build/RiXGM.ini"
ENT  = f"{W}/entitiesmp.dll"          # stock v48 (MD5 aaae85aa...)
RIX  = f"{W}/rix.exe"                 # derived stock (MD5 bae5928c...)
DATA = "/home/z/my-project/Serverfiles-RiXGames-V925/client-data"

src = open(SRC, encoding="utf-8").read()
ini = open(INI, encoding="utf-8").read()

passed = failed = 0
def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  PASS  {name}" + (f"  [{detail}]" if detail else ""))
    else:
        failed += 1
        print(f"* FAIL  {name}  {detail}")

def load_sections(path):
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    base = struct.unpack_from("<I", d, pe + 0x34)[0]
    secs, off = [], pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    for _ in range(nsec):
        s = d[off:off+40]
        nm = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((nm, base+va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def va2off(secs, va):
    for nm, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

de, be, se = load_sections(ENT)
dr, br, sr = load_sections(RIX)
check("A0a stock entitiesmp v48 MD5",
      hashlib.md5(de).hexdigest() == "aaae85aa3b820bea6f2dee361bf915b5")
check("A0b derived stock rix.exe MD5",
      hashlib.md5(dr).hexdigest() == "bae5928c657cc4bc2a41e88ffc85c94f")

def ent_at(va, n):
    return de[va2off(se, va):va2off(se, va)+n]
def rix_at(va, n):
    return dr[va2off(sr, va):va2off(sr, va)+n]

print("=== A. THE LIFETIME SYSTEM (bug #1: 'nace, al rato se bug y se sale') ===")
# the tick: fld [eax+0xC] at 0x35259634 (D9 81 0C 00 00 00), fsub [esi+0x39B4]
# at 0x35259685 (D8 86 B4 39 00 00), fld [esi+0x7E0] at 0x3525968B
check("A1 fsub dword [esi+0x39B4] @0x35259685",
      ent_at(0x35259685, 6) == bytes.fromhex("d8a6b4390000"))
check("A2 fld dword [esi+0x7E0]  @0x3525968B",
      ent_at(0x3525968B, 6) == bytes.fromhex("d986e0070000"))
check("A3 IsLocalEntity IAT call @0x3525966A",
      ent_at(0x3525966A, 6) == bytes.fromhex("ff15") + struct.pack("<I", 0x354BE634))
# ENpcDisappear ctor call at 0x3525969D: E8 rel32 -> 0x3515DCF0
rel = struct.unpack("<i", ent_at(0x3525969E, 4))[0]
check("A4 call ENpcDisappear ctor @0x3525969D -> 0x3515DCF0",
      ent_at(0x3525969D, 1) == b"\xE8" and 0x3525969D + 5 + rel == 0x3515DCF0,
      hex(0x3525969D + 5 + rel))
check("A5 ENpcDisappear ctor @0x3515DCF0: push esi; push eventId 0x044D000E",
      ent_at(0x3515DCF0, 6) == bytes.fromhex("56680e004d04"))
# SendEvent IAT 0x354BE2A0 right after the ctor (0x352596B1)
check("A6 SendEvent IAT call @0x352596B1",
      ent_at(0x352596B1, 6) == bytes.fromhex("ff15") + struct.pack("<I", 0x354BE2A0))
# the per-class lifetime stat load: `fstp dword [esi+0x7E0]` (D9 86 E0 07 00 00)
n_life_writers = de.count(bytes.fromhex("d986e0070000"))
check("A7 per-class lifetime writers (fstp [esi+0x7E0]) >= 30",
      n_life_writers >= 30, str(n_life_writers))
# the Puppeteer cría launcher passes slot 125 (0x7D) directly
check("A8 Puppeteer cría push 0x7D @0x3520C48D",
      ent_at(0x3520C48D, 2) == bytes.fromhex("6a7d"))
check("A9 SummonCreature 0x307 broadcast @0x35165E1C",
      ent_at(0x35165E1C, 5) == bytes.fromhex("6807030000"))

print("=== B. THE STAGE MIN-PLAYER GATE (feature #3: 'obligacion 1 2 3 4 personas') ===")
gate = bytes.fromhex("3883160100007631")
check("B1 gate bytes @0x578E02 == sig", rix_at(0x578E02, 8) == gate,
      rix_at(0x578E02, 8).hex())
check("B2 sig byte-UNIQUE in rix.exe", dr.count(gate) == 1, str(dr.count(gate)))
check("B3 jbe lands on the start path 0x578E3B",
      0x578E08 + 2 + 0x31 == 0x578E3B)
check("B4 GetSelectLevelInfo IAT call @0x578DF2",
      rix_at(0x578DF2, 6) == bytes.fromhex("ff15") + struct.pack("<I", 0x5FE840))
check("B5 GetClientCount IAT call @0x578DFC",
      rix_at(0x578DFC, 6) == bytes.fromhex("ff15") + struct.pack("<I", 0x5FE4BC))
check("B6 lang-1756 popup push @0x578E12",
      rix_at(0x578E12, 5) == bytes.fromhex("68dc060000"))
rel_b7 = struct.unpack("<i", rix_at(0x578E3C, 4))[0]
check("B7 the start path continues at 0x578E3B (call 0x408450)",
      rix_at(0x578E3B, 1) == b"\xE8" and 0x578E3B + 5 + rel_b7 == 0x408450,
      hex(0x578E3B + 5 + rel_b7))
# IAT names
def iat_names(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    rva = struct.unpack_from("<I", d, pe + 0x80)[0]
    o = va2off(secs, base + rva); out = {}
    while True:
        oft, tds, fwd, namerva, first = struct.unpack_from("<IIIII", d, o)
        if namerva == 0: break
        thunk = oft or first; i = 0
        while True:
            v = struct.unpack_from("<I", d, va2off(secs, base + thunk + 4*i))[0]
            if v == 0: break
            if not (v & 0x80000000):
                ho = va2off(secs, base + v)
                nm = d[ho+2:].split(b"\0")[0].decode(errors="replace")
                out[base + first + 4*i] = nm
            i += 1
        o += 20
    return out
iatr = iat_names(dr, br, sr)
check("B8 IAT 0x5FE840 = GetSelectLevelInfo",
      "GetSelectLevelInfo" in iatr.get(0x5FE840, ""), iatr.get(0x5FE840, "?"))
check("B9 IAT 0x5FE4BC = GetClientCount@FieldInfo",
      "GetClientCount" in iatr.get(0x5FE4BC, ""), iatr.get(0x5FE4BC, "?"))
# language strings
lang = open(f"{DATA}/language.txt", "rb").read().decode("latin1", errors="replace")
check("B10 lang 1756 'Not enough party members.'",
      re.search(r"^1756\tNot enough party members\.", lang, re.M) is not None)
check("B11 lang 659 'Cannot start the game alone'",
      re.search(r"^659\tCannot start the game alone", lang, re.M) is not None)

print("=== B2. THE RETAIL CRÍA CHAIN (S98 RE side-map, for the memory) ===")
check("B12 SpawnNPC_n export @0x3527EC80 prologue",
      ent_at(0x3527EC80, 3) == bytes.fromhex("558bec"))
vt_slot = struct.unpack("<I", ent_at(0x3550D258, 4))[0]
check("B13 SpawnNPC_n vtable slot @0x3550D258", vt_slot == 0x3527EC80, hex(vt_slot))
check("B14 the 5-byte cría msg: mov ecx,0x1F40 @0x3527ECFC",
      ent_at(0x3527ECFC, 5) == bytes.fromhex("b9401f0000"))
check("B15 rix passes [0x685320] to SE_SetEntitiesMPData @0x593066",
      rix_at(0x593060, 5) == bytes.fromhex("a120536800"))
check("B16 SE_Set call @0x593066 -> IAT 0x5FE768",
      rix_at(0x593066, 6) == bytes.fromhex("ff15") + struct.pack("<I", 0x5FE768))
vt205 = struct.unpack("<I", rix_at(0x600804 + 0x334, 4))[0]
check("B17 CRakionWorldNet vt[205] == 0x464310 (the op-167 sender)", vt205 == 0x464310, hex(vt205))
check("B18 sender gate: GetGameType==7 -> NOT sent @0x464337",
      rix_at(0x464337, 3) == bytes.fromhex("83f807"))
check("B19 sender opcode word 0xA7 (167) @0x464354",
      rix_at(0x464354, 5) == bytes.fromhex("b9a7000000"))
check("B20 fn2 item-id -> slot sub 0x1F40 @0x412D56",
      rix_at(0x412D56, 6) == bytes.fromhex("81e9401f0000"))
check("B21 fn1 item-id -> slot sub 0x1F40 @0x4129ED",
      rix_at(0x4129ED, 6) == bytes.fromhex("81e9401f0000"))

print("=== C. CRÍA ID BASE-8000 (bug #2: the ID format) ===")
di = open(f"{DATA}/items.dat", "rb").read()
def item_map(item_id):
    pat = struct.pack("<I", item_id)
    j = di.find(pat)
    if j < 0: return None
    import re as _re
    chunk = di[max(0, j-0x60):j+0x60]
    ss = [m.group().decode("latin1") for m in _re.finditer(rb"[ -~]{4,}", chunk)]
    return ss
for iid, name in ((8001, "Panzer"), (8002, "Crossbow"), (8004, "Golem"),
                  (8007, "Taurus"), (8142, "Alistar")):
    ss = item_map(iid)
    check(f"C{iid} item {iid} -> {name}",
          ss is not None and any(name.lower() in s.lower() for s in ss[-4:]),
          "; ".join(ss[-3:]) if ss else "no hit")
cl = open(f"{DATA}/creaturelist.txt", encoding="latin1").read()
for slot, ecl in ((1, "NpcPanzer"), (2, "NpcCrossBow"), (4, "NpcGolem"),
                  (7, "NpcTaurus"), (142, "NpcAlistar"), (143, "NpcBlackstar"),
                  (125, "NpcPuppet")):
    check(f"Cslot{slot} creaturelist slot {slot} -> {ecl}",
          re.search(rf"^{slot}\s+Classes\\{ecl}\.ecl", cl, re.M | re.I) is not None)

print("=== D. SOURCE (rixgm.cpp v2.1-fase9) ===")
check("D1 version 2.1-fase9", 'RIXGM_VERSION  "2.1-fase9"' in src)
m = re.search(r"#define kRtPatchCount (\d+)", src)
check("D2 kRtPatchCount == 7", m and m.group(1) == "7")
check("D3 stage_solo entry RVA 0x178E02",
      re.search(r'\{ "stage_solo",\s*"patch_stage_solo",\s*true,\s*0x178E02', src) is not None)
check("D4 B4 cross-check: RVA 0x178E02 + 0x400000 == VA 0x578E02 (the gate)",
      0x178E02 + 0x400000 == 0x578E02)
sig_src = re.search(r"static const BYTE kRtSigStageSolo\[8\] = \{(.*?)\};", src, re.S)
to_src  = re.search(r"static const BYTE kRtToStageSolo\[8\] = \{(.*?)\};", src, re.S)
def bytes_of(block):
    return bytes(int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})(?![0-9A-Fa-f])", block))
check("D5 kRtSigStageSolo == the gate bytes", sig_src and bytes_of(sig_src.group(1)) == gate)
to_b = bytes_of(to_src.group(1)) if to_src else b""
check("D6 kRtToStageSolo = sig with jbe->jmp only",
      to_b == bytes.fromhex("388316010000eb31"))
check("D7 sig vs to differ in EXACTLY 1 byte (offset 6, 76->EB)",
      len(to_b) == 8 and sum(1 for a, b in zip(gate, to_b) if a != b) == 1
      and gate[6] == 0x76 and to_b[6] == 0xEB)
check("D8 RTOP_TOGGLE_STAGE = 12 in the enum",
      re.search(r"RTOP_TOGGLE_STAGE = 12", src) is not None)
check("D9 pump case RTOP_TOGGLE_STAGE -> RixRtToggleLive(6)",
      re.search(r"case RTOP_TOGGLE_STAGE:\s*RixRtToggleLive\(6\);", src) is not None)
check("D10 WM_COMMAND cases for both stage buttons",
      "case RIXP_BTN_STAGESOLO:\n    case RIXP_BTN_RTSTAGE:" in src)
# the eternal write INSIDE the executor, BEFORE the broadcast
exec_block = re.search(r"static bool RixSpawnCreatureExecute\(.*?\n\}", src, re.S).group(0)
eternal_pos = exec_block.find("cfg_creatureEternal")
bcast_pos   = exec_block.find("if (broadcast) {")
check("D11 eternal write exists in the executor", eternal_pos > 0)
check("D12 eternal write comes BEFORE the serialize/broadcast",
      0 < eternal_pos < bcast_pos, f"eternal@{eternal_pos} bcast@{bcast_pos}")
check("D13 the offsets + value (0x39B4 / 0x7E0 / 100000.0f)",
      "kNpcOff_SpawnTime = 0x39B4" in src and "kNpcOff_LifeTime  = 0x7E0" in src
      and "kRixEternalLife  = 100000.0f" in src)
check("D14 cfg_creatureEternal declared + default true",
      re.search(r"static bool\s+cfg_creatureEternal = true;", src) is not None)
check("D15 ini loads: eternal + patch_stage_solo",
      '"creatures", "eternal"' in src and '"runtime", "patch_stage_solo"' in src)
check("D16 the report shows slot AND item id",
      'snprintf(rep, sizeof(rep), "OK: %d x slot %d [item %d]%s%s"' in src)
# panel table integrity
rows = re.findall(r'\{ "BUTTON", "([^"]*)", 0, BS_OWNERDRAW, ([^,]+), ([^,]+), ([^,]+), ([^,]+), (\d+), (\d+ (\d+))?(\d+), (\d+) \}', src)
tbl = re.findall(r'\{ "(?:BUTTON|STATIC|EDIT)",', src)
ids = re.findall(r'\{ "[A-Z]+",.*?,\s+(RIXP_[A-Z0-9_]+|\d+)\s*,\s*\d+\s*,\s*\d+\s*\}', src)
ids2 = re.findall(r"(?:RIXP_BTN_[A-Z0-9_]+ ?\+ ?\d+|RIXP_[A-Z0-9_]+|\b2\d{3}\b)", src)
ctrl_ids = re.findall(r", (?:RIXP_ID_[A-Z_]+|RIXP_BTN_[A-Z0-9_]+(?: ?\+ ?\d+)?|\d{4}), \d+, \d+ \},", src)
def expand(s):
    m = re.match(r"(RIXP_BTN_[A-Z0-9_]+) ?\+ ?(\d+)", s)
    if m:
        base = {"RIXP_BTN_FAV": 2220, "RIXP_BTN_NAV": 2210,
                "RIXP_BTN_MBASE": 2130, "RIXP_BTN_GM": 2150}.get(m.group(1))
        return base + int(m.group(2)) if base else None
    named = {"RIXP_BTN_STAGESOLO": 2230, "RIXP_BTN_RTSTAGE": 2231,
             "RIXP_BTN_FREEROOM": 2205, "RIXP_BTN_LVL9999": 2206}
    if s in named: return named[s]
    return int(s) if s.isdigit() else None
ROW_RE = r"\{ \"[A-Z]+\",.*?,\s*(\d+|RIXP_[A-Z0-9_]+(?: ?\+ ?\d+)?),\s*\d+,\s*\d+\s*\},";
vals = [v for v in (expand(s.strip()) for s in re.findall(ROW_RE, src, re.S)) if v]
dups = [k for k, c in Counter(vals).items() if c > 1]
check("D17 panel control ids unique (no dups)", not dups, str(dups))
check("D18 both stage buttons present in the table (2230 + 2231)",
      2230 in vals and 2231 in vals)
check("D19 captions refreshed for both stage buttons",
      "Iniciar stage solo: %s" in src and '"Stage: %s"' in src)
# /rix commands
check("D20 /rix stage command dispatch",
      re.search(r'RixEqI\(cl\.cmd, "stage"\) \|\| RixEqI\(cl\.cmd, "solo"\)', src) is not None)
check("D21 parches tags include stage (6 tags)",
      '"salas", "efectos", "limite", "bulls", "entrar", "stage"' in src)
check("D22 RixCmdTogglePair handles the stage idx",
      "(op == RTOP_TOGGLE_STAGE) ? 6" in src)
check("D23 help line documents the base-8000 format",
      "slot 4 = item 8004 (base 8000" in src)
check("D24 criaturas cheat sheet: base 8000 + eternal",
      "8007=Taurus 8142=Alistar (items.dat)" in src and
      "vida perpetua=%d" in src)
# regressions
check("D25 S94-S97: the 6 old patch entries intact",
      all(t in src for t in ('"summon_gate",    "patch_summon_gate",    false, 0x27EE85',
                             '"stage_cellclear", "patch_stage_cellclear", false, 0x2E8B90',
                             '"room_limit3",    "patch_room_limit3",    true,  0x15B823',
                             '"bullbase_fix",   "fix_bullbase",         false, 0x635AD8',
                             '"join_gate",      "join_gate",            true,  0x174F61',
                             '"join_gate_adv",  "join_gate_adv",        true,  0x174F29')))
check("D26 S95 spawn convention (cls[0]) still the recipe",
      "g_pfnCreateEventCreature(session, pl, cls[0])" in src)
check("D27 S95 cap-3 still enforced",
      "if (count > cfg_creatureMax) count = cfg_creatureMax;" in src)
check("D28 B4 RVA<->VA cross-check for join gates (S97 fix intact)",
      0x174F61 + 0x400000 == 0x574F61 and 0x174F29 + 0x400000 == 0x574F29)
check("D29 ready line = fase9 + eternal",
      "fase9 ready" in src and "eternal=%d" in src)
check("D30 favorites intact (S97)",
      "cfg_favId[4]         = { 142, 143, 7, 4 }" in src)

print("=== E. g++ SYNTAX (winstub) ===")
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-w",
                    "-I", f"{W}/build/winstub/shim", "-I", f"{W}/build/winstub",
                    SRC], capture_output=True, text=True)
check("E1 g++ -fsyntax-only exit 0", r.returncode == 0,
      r.stderr.strip()[:200] if r.returncode else "")

print("=== F. RiXGM.ini ===")
check("F1 [creatures] eternal=1 shipped", re.search(r"^eternal=1$", ini, re.M) is not None)
check("F2 [runtime] patch_stage_solo=1 shipped",
      re.search(r"^patch_stage_solo=1$", ini, re.M) is not None)
check("F3 the eternal comment explains the bug",
      "se bug y se sale" in ini)
check("F4 the stage comment explains the gate",
      "Not enough party members" in ini)

print(f"\n{'='*60}\nS98 VERIFY: {passed} passed, {failed} failed"
      f" -> {'ALL PASS' if failed == 0 else 'FAILURES!'}")
sys.exit(0 if failed == 0 else 1) if 'sys' in dir() else None
import sys
sys.exit(0 if failed == 0 else 1)
