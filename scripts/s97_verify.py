#!/usr/bin/env python3
"""S97 verify - the 100% gate for RiXGM v2.0-fase8 + entitiesmp v51-BULLFIX.

A. entitiesmp v51 (the DIRECT file patch the user asked for):
   - the stock v48 base (MD5 aaae85aa) derived and verified from v49
   - v51 = stock + EXACTLY 1 byte: BullBase count 02 -> 00 @ file 0x6344DC
   - census on v51: ZERO broken classes (stock had exactly 1)
   - BullBase children / TaurusBase proof / parent chain
   - the GM-only sigs (summon gate, stage clear) STILL STOCK on v51
B. rix.exe truth (on the LIMITE3 file, whose join-gate bytes are stock):
   - the join gate + advanced gate sigs the runtime patches target
C. the source (rixgm.cpp v2.0-fase8):
   - version, new ids unique, RTOP_FREEROOM wiring, panel table integrity
     (95 entries, 0 dups, every button has a case), the shared spawn
     executor, WM_PAINT/WM_DRAWITEM/CTLCOLOR theming, GuiThread v2,
     LoadConfig favorites, v51-aware ALREADY texts, help line
   - S94-S96 regressions: the 6-patch table with exact RVAs/sigs, the S95
     spawn convention, cap-3, pump drain, room-record constants
D. g++ -fsyntax-only against the rebuilt winstub = 0 errors
E. RiXGM.ini: the fav keys shipped
"""
import re, struct, subprocess, sys, os
from collections import Counter

W = "/home/z/my-project/work/s97"
SRC = "/home/z/my-project/Serverfiles-RiXGames-V925/work/s80/RiXGM/src/rixgm.cpp"
INI = "/home/z/my-project/Serverfiles-RiXGames-V925/work/s80/RiXGM/RiXGM.ini"
STOCK = f"{W}/entitiesmp-stock.dll"
V51   = f"{W}/entitiesmp-v51-BULLFIX.dll"
V49   = "/home/z/my-project/download/entitiesmp-v49-SUMMON.dll"
RIX   = "/home/z/my-project/download/rix-v93-LIMITE3.exe"

src = open(SRC, encoding="utf-8").read()   # (B4 needs it before section C)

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
    nsec = struct.unpack_from("<H", d, pe + 6)[0]
    optsz = struct.unpack_from("<H", d, pe + 20)[0]
    secs, off = [], pe + 24 + optsz
    for _ in range(nsec):
        s = d[off:off+40]
        nm = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((nm, base+va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def rva2off(secs, base, rva):
    for nm, sva, vsz, ro, rsz in secs:
        if sva - base <= rva < sva - base + max(vsz, rsz):
            return ro + (rva - (sva - base))
    return None

def va2off(secs, va):
    for nm, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

import hashlib
print("=== A. ENTITIESMP v51-BULLFIX (the direct file patch) ===")
ds, bs, ss = load_sections(STOCK)
dv, bv, sv = load_sections(V51)
md5s = hashlib.md5(ds).hexdigest()
md5v = hashlib.md5(dv).hexdigest()
check("A1 stock v48 MD5 (derived from v49)", md5s == "aaae85aa3b820bea6f2dee361bf915b5", md5s)
check("A2 v51 MD5", md5v == "49568ebd67e675062e48d792a1e2702d", md5v)
diffs = [i for i in range(len(ds)) if ds[i] != dv[i]]
check("A3 v51 = stock + EXACTLY 1 byte @ 0x6344DC", diffs == [0x6344DC], str([hex(x) for x in diffs]))
check("A4 the byte is the count 02 -> 00", ds[0x6344DC] == 0x02 and dv[0x6344DC] == 0x00)
check("A5 PE/sections/exports byte-identical",
      dv[:0x6344DC] == ds[:0x6344DC] and dv[0x6344DD:] == ds[0x6344DD:] and len(dv) == len(ds))

# census: every *_DLLClass export - broken (NULL array, count>0) classes
def census(d, base, secs):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
    eo = rva2off(secs, base, exp_rva)          # export dir fields are RVAs
    nfun, nnam = struct.unpack_from("<II", d, eo + 0x14)
    aof = struct.unpack_from("<I", d, eo + 0x1C)[0]
    aon = struct.unpack_from("<I", d, eo + 0x20)[0]
    aoo = struct.unpack_from("<I", d, eo + 0x24)[0]
    out, broken = {}, []
    for i in range(nnam):
        nrva = struct.unpack_from("<I", d, rva2off(secs, base, aon + 4*i))[0]
        orda = struct.unpack_from("<H", d, rva2off(secs, base, aoo + 2*i))[0]
        frva = struct.unpack_from("<I", d, rva2off(secs, base, aof + 4*orda))[0]
        nm = d[rva2off(secs, base, nrva):].split(b"\0")[0].decode(errors="replace")
        if not nm.endswith("_DLLClass"):
            continue                     # (2 BSS exports are not classes)
        o = rva2off(secs, base, frva)
        a, c = struct.unpack_from("<II", d, o + 0x18)
        p, = struct.unpack_from("<I", d, o + 0x2C)
        out[nm] = (base + frva, a, c, p)
        if a == 0 and c > 0:
            broken.append((nm, c))
    return out, broken

clsS, brokenS = census(ds, bs, ss)
clsV, brokenV = census(dv, bv, sv)
check("A6 stock census: exactly 1 broken class = BullBase",
      brokenS == [("CNpcBullBase_DLLClass", 2)], str(brokenS))
check("A7 v51 census: ZERO broken classes", brokenV == [], str(brokenV))
check("A8 419 DLLClass exports in both", len(clsS) == 419 and len(clsV) == 419)

# BullBase children + the Taurus proof (both files)
def children(cls, parentName):
    pv = cls[parentName][0]
    return sorted(n for n, (va, a, c, p) in cls.items() if p == pv)
kids = children(clsS, "CNpcBullBase_DLLClass")
check("A9 BullBase children = Alistar/Blackstar/Bull1-4",
      kids == ["CNpcAlistar_DLLClass", "CNpcBlackstar_DLLClass",
               "CNpcBull1_DLLClass", "CNpcBull2_DLLClass",
               "CNpcBull3_DLLClass", "CNpcBull4_DLLClass"], str(kids))
tS = clsS["CNpcTaurusBase_DLLClass"]; tV = clsV["CNpcTaurusBase_DLLClass"]
check("A10 TaurusBase ships count=0 (the working pattern we copy)",
      tS[2] == 0 and tV[2] == 0)
bbS = clsS["CNpcBullBase_DLLClass"]; bbV = clsV["CNpcBullBase_DLLClass"]
check("A11 stock BullBase NULL+2 / v51 NULL+0",
      bbS[1] == 0 and bbS[2] == 2 and bbV[1] == 0 and bbV[2] == 0)
check("A12 v51 BullBase parent intact (CNpcBase)",
      bbV[3] == clsV["CNpcBase_DLLClass"][0])

# the GM-only features stay STOCK on v51 (RiXGM runtime sigs still match)
check("A13 v51 summon-gate site still stock 74 2D (file 0x27E285)",
      dv[0x27E285:0x27E287] == b"\x74\x2D")
o93 = rva2off(sv, bv, 0x2E8B90)
check("A14 v51 stage-cellclear site still stock 55 8B EC",
      dv[o93:o93+3] == b"\x55\x8B\xEC", f"file 0x{o93:X}")

print("=== B. RIX.EXE TRUTH (join-gate sigs, stock bytes in LIMITE3) ===")
dr, br, sr = load_sections(RIX)
def va2offR(va):
    for nm, sva, vsz, ro, rsz in sr:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None
jr = va2offR(0x574F61)
check("B1 join gate stock @ VA 0x574F61 (72 09 3A 47 0A 0F 86 62 04 00 00)",
      dr[jr:jr+11] == bytes.fromhex("72093A470A0F8662040000"),
      dr[jr:jr+11].hex())
ar = va2offR(0x574F29)
check("B2 advanced gate stock @ VA 0x574F29 (80 B8 FA 12 00 00 00 74 26)",
      dr[ar:ar+9] == bytes.fromhex("80B8FA120000007426"),
      dr[ar:ar+9].hex())
lr = va2offR(0x55B823)
check("B3 LIMITE3 room_limit3 rewrite present @ VA 0x55B823 (C6 82 A9 45)",
      dr[lr+6:lr+13] == bytes.fromhex("C682A945000003"), dr[lr:lr+17].hex())
# THE S96 TYPO GATE: every host-patch RVA in the table must equal its
# documented VA - 0x400000 (v1.11 shipped join gates 0x30000 too low and
# they silently SKIPped forever; this cross-check makes that impossible).
for tag, rva, va in (("join_gate", 0x174F61, 0x574F61),
                     ("join_gate_adv", 0x174F29, 0x574F29),
                     ("room_limit3", 0x15B823, 0x55B823)):
    m = re.search(rf'\{{ "{tag}",.*?true,\s+(0x[0-9A-Fa-f]+)', src)
    check(f"B4 table RVA {tag} == VA-0x400000",
          m is not None and int(m.group(1), 16) == rva == va - 0x400000,
          m.group(1) if m else "no match")

print("=== C. SOURCE (rixgm.cpp v2.0-fase8) ===")
def src_has(pat, name, flags=0):
    check(name, re.search(pat, src, flags) is not None)

src_has(r'#define RIXGM_VERSION\s+"2\.0-fase8"', "C1 version 2.0-fase8")
for sym, val in (("RIXP_BTN_FREEROOM", 2205), ("RIXP_BTN_LVL9999", 2206),
                 ("RIXP_BTN_NAV", 2210), ("RIXP_BTN_FAV", 2220)):
    src_has(rf'#define {sym}\s+{val}', f"C2 id {sym}={val}")
# ids unique across defines + table
defs = {m.group(1): int(m.group(2)) for m in re.finditer(r'#define (RIXP_[A-Z_0-9]+)\s+(\d+)', src)}
vals = list(defs.values())
check("C3 define values unique", len(vals) == len(set(vals)))
# RTOP_FREEROOM wiring
src_has(r'RTOP_FREEROOM\s*=\s*11', "C4 RTOP_FREEROOM enum")
src_has(r'case RTOP_FREEROOM:', "C5 RTOP_FREEROOM drain case")
for fn in ("RixOpForceLimit3", "RixOpApplyRoomByte\\(1, 0\\)",
           "RixOpApplyRoomByte\\(2, 0\\)", "RixOpApplyRoomByte\\(3, 0\\)",
           "RixOpApplyRoomByte\\(4, 0\\)", "RixOpApplyLevelLimit\\(1, 99\\)"):
    src_has(fn, f"C6 FREEROOM calls {fn[:22]}")
# panel table integrity
i = src.index("static const RixpCtrl kPanelCtrls[]")
j = src.index("\n};", i)
tbl = src[i:j]
lines = tbl.split("\n")
cur, entries = None, []
for ln in lines:
    s = ln.strip()
    if s.startswith('{ "'):
        cur = s
    elif cur is not None:
        cur += " " + s
    if cur and cur.endswith("},"):
        entries.append(cur[:-1].rstrip()); cur = None
pat = re.compile(r'\{\s*"(\w+)",\s*(.+),\s*(\d+|BS_OWNERDRAW|ES_AUTOHSCROLL|0),\s*'
                 r'(\d+|BS_OWNERDRAW|ES_AUTOHSCROLL|0),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*'
                 r'(.+),\s*(\d),\s*(\d)\s*\}$', re.S)
def resolve(tok):
    tok = tok.strip()
    if tok.isdigit(): return int(tok)
    m = re.match(r'(RIXP_[A-Z_0-9]+)\s*\+\s*(\d+)$', tok)
    if m and m.group(1) in defs: return defs[m.group(1)] + int(m.group(2))
    return defs.get(tok)
rows = []
for e in entries:
    m = pat.match(e)
    if not m:
        check(f"C7 table row parses: {e[:40]}...", False); continue
    rows.append((resolve(m.group(9)), m.group(1), int(m.group(10)), int(m.group(11))))
check("C7 all 95 table rows parse", len(rows) == 95, f"{len(rows)}/95")
ids_t = [r[0] for r in rows]
check("C8 table ids unique", len(ids_t) == len(set(ids_t)),
      f"dups: {[k for k,v in Counter(ids_t).items() if v>1]}")
check("C9 no table id clashes a define range (nav/fav resolve)",
      all(x is not None for x in ids_t))
pages = Counter(r[2] for r in rows)
check("C10 pages populated 0..5", all(pages[p] > 0 for p in range(6)), str(dict(sorted(pages.items()))))
# every actionable button has a case (nav/fav handled by ranges)
cases = set()
for m in re.finditer(r'case (RIXP_[A-Z_0-9]+(?:\s*\+\s*\d+)?):', src):
    v = resolve(m.group(1))
    if v: cases.add(v)
btns = [r for r in rows if r[1] == "BUTTON" and r[3] != 4]
missing = [r for r in btns if r[0] not in cases and not (2220 <= (r[0] or 0) <= 2223)]
check("C11 every button wired to a WM_COMMAND case", missing == [], str(missing))
check("C12 nav buttons = 5 (kind 4)", sum(1 for r in rows if r[3] == 4) == 5)
check("C13 favorites = 4 (2220..2223)",
      sorted(r[0] for r in rows if 2220 <= (r[0] or 0) <= 2223) == [2220, 2221, 2222, 2223])
# the shared spawn executor
src_has(r'static void RixpDoSpawn\(int cid, int cnt\)', "C14 RixpDoSpawn defined")
src_has(r'RixpDoSpawn\(cid, \(id == RIXP_BTN_SPAWN3\)', "C15 SPAWN uses the executor")
src_has(r'RixpDoSpawn\(cfg_favId\[fi\], cfg_creatureCount\)', "C16 FAV uses the executor")
# theming
src_has(r'case WM_PAINT:', "C17 WM_PAINT painted chrome")
src_has(r'case WM_DRAWITEM:', "C18 WM_DRAWITEM owner-draw")
src_has(r'RoundRect\(dis->hDC', "C19 rounded flat buttons")
for col in ("kUiDeep", "kUiPrimaryHi", "kUiOn", "kUiErr", "kUiRail"):
    src_has(rf'static const COLORREF {col} ', f"C20 palette {col}")
src_has(r'cid == RIXP_ID_STATUS \|\| cid == RIXP_ID_CTX', "C21 status-band colors")
src_has(r'RixCaptionState\(dis->hwndItem\)', "C22 toggle color from caption")
src_has(r'g_iLiveGt = gt; g_iLiveKind = kind;', "C23 live-mode feed")
src_has(r'kGtVal\[i\] == g_iLiveGt', "C24 live GT gold ring")
# gui thread v2
src_has(r'SetRect\(&rc, 0, 0, kRixpW, kRixpH\);', "C25 client size via constants")
src_has(r'#define kRixpW\s+660', "C26 width 660")
src_has(r'#define kRixpH\s+600', "C27 height 600")
src_has(r'Segoe UI', "C28 Segoe UI fonts")
src_has(r'RixpSetPage\(0\);', "C29 initial page normalized")
src_has(r'panel v2 listo: %dx%d, %d controles, 5 paginas', "C30 v2 ready log")
src_has(r'if \(c->page > 0 && c->page != g_iPanelPage \+ 1\)', "C31 page visibility at create")
# loadconfig favorites
src_has(r'"fav1", "fav2", "fav3", "fav4"', "C32 ini fav keys parsed")
# v51-aware texts
src_has(r'v51-BULLFIX', "C33 ALREADY message mentions v51")
src_has(r'entitiesmp-v51-BULLFIX\.dll', "C34 v51 documented in the source")
src_has(r'panel \[on\|off\] - ventana GM v2: 5 paginas', "C35 help line v2")
# S94-S96 regressions
src_has(r'\{ "summon_gate",\s+"patch_summon_gate",\s+false, 0x27EE85', "C36 summon_gate regression")
src_has(r'\{ "stage_cellclear", "patch_stage_cellclear", false, 0x2E8B90', "C37 stage_cellclear regression")
src_has(r'\{ "room_limit3",\s+"patch_room_limit3",\s+true,\s+0x15B823', "C38 room_limit3 regression")
src_has(r'\{ "bullbase_fix",\s+"fix_bullbase",\s+false, 0x635AD8', "C39 bullbase_fix regression")
src_has(r'kRtSigBullBase\[8\]', "C40 bullbase 8-byte sig")
src_has(r'g_pfnCreateEventCreature\(session, pl, cls\[0\]\)', "C41 S95 spawn convention intact")
src_has(r'count > cfg_creatureMax', "C42 cap-3 intact")
src_has(r'RixRtDrainOp\(\);', "C43 pump drains rt ops")
src_has(r'RTOP_KIND\b', "C44 RTOP_KIND intact")
for k in ("fix_bullbase", "join_gate", "join_gate_adv"):
    src_has(rf'GetPrivateProfileIntA\("runtime", "{k}"', f"C45 ini {k}")
# S95 sigs still byte-true in the stock binary (regression of the live toggles)
o92 = va2off(ss, 0x3527EE85)
check("C46 summon_gate sig stock (74 2D 8D 4D E4)",
      ds[o92:o92+5] == bytes.fromhex("742D8D4DE4"))
o93b = va2off(ss, 0x352E8B90)
check("C47 stage_cellclear sig stock (55 8B EC 53 E8)",
      ds[o93b:o93b+5] == bytes.fromhex("558BEC53E8"))
o95 = rva2off(sr, br, 0x15B823) - 6 if False else rva2off(sr, br, 0x15B823)
check("C48 room_limit3 sig stock-side in rix (8B 15 9C A4 6A 00)",
      dr[o95:o95+6] == bytes.fromhex("8B159CA46A00"))
oBB = va2off(ss, 0x35635AD8)
check("C49 bullbase sig stock (00*4 02 00 00 00)",
      ds[oBB:oBB+8] == bytes.fromhex("0000000002000000"))

print("=== D. g++ SYNTAX (winstub) ===")
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-w",
                    "-I", f"{W}/shim", "-I", W, SRC],
                   capture_output=True, text=True)
check("D1 g++ -fsyntax-only exit 0", r.returncode == 0,
      r.stderr.strip()[:200] if r.returncode else "")

print("=== E. RiXGM.ini ===")
ini = open(INI, encoding="utf-8", errors="replace").read()
for k, v in (("fav1_id", "142"), ("fav2_id", "143"), ("fav3_id", "7"),
             ("fav4_id", "4"), ("fav1_name", "Alistar"), ("fav4_name", "Golem")):
    check(f"E1 ini {k}={v}", re.search(rf'^{k}={v}$', ini, re.M) is not None)

print(f"\n{'='*60}\nS97 verify: {passed} PASS, {failed} FAIL "
      f"({'ALL PASS' if failed == 0 else 'FAILURES!'})\n{'='*60}")
sys.exit(1 if failed else 0)
