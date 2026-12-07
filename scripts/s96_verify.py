#!/usr/bin/env python3
"""S96 verify - 100% gate for RiXGM v1.11-fase7b.

A. The Alistar/Blackstar crash root cause + fix bytes (entitiesmp):
   - CNpcBullBase_DLLClass @ RVA 0x635AC0: +0x18 = NULL, +0x1C = 2
     (the ONLY broken class among all 419 *_DLLClass exports)
   - the WER crash site math: Engine.dll+0x145970 == the cmp inside
     ?ComponentForTypeAndID@CDLLEntityClass @ 0x36145950
   - our patch: 8-byte sig {0,0,0,0, 2,0,0,0} at RVA 0x635AB8 -> zeros
   - children of BullBase = exactly {Alistar, Blackstar, Bull1-4}
B. The join gate (rix.exe): stock bytes at RVA 0x14F61 (jb/jbe) and
   0x14F29 (the advanced check), and our jmp replacements EMULATED with
   capstone to prove they land on the exact join-continue targets.
C. The room record layout: every offset constant the new code uses,
   verified against the binary sites that read/write them.
D. The source: 6 patches, new RTOPs, panel controls (unique ids, all
   handled), /rix commands, ini keys, version bump, S95 regressions.
"""
import struct, sys, os, re

REPO = "/home/z/my-project/Serverfiles-RiXGames-V925"
SRC  = os.path.join(REPO, "work/s80/RiXGM/src/rixgm.cpp")
ENT  = os.path.join(REPO, "entitiesmp.dll")
RIX  = os.path.join(REPO, "rix.exe")
ENG  = os.path.join(REPO, "engine.dll")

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
    secs = []
    off = pe + 24 + optsz
    for i in range(nsec):
        s = d[off:off+40]
        name = s[:8].rstrip(b"\0").decode()
        vsz, va, rsz, ro = struct.unpack_from("<IIII", s, 8)
        secs.append((name, base+va, vsz, ro, rsz))
        off += 40
    return d, base, secs

def va2off(secs, va):
    for name, sva, vsz, ro, rsz in secs:
        if sva <= va < sva + max(vsz, rsz):
            return ro + (va - sva)
    return None

def exports_of(path):
    d, base, secs = load_sections(path)
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    exp_rva = struct.unpack_from("<I", d, pe + 0x78)[0]
    off = va2off(secs, base + exp_rva)
    nfun, nnam = struct.unpack_from("<II", d, off + 0x14)
    aof = struct.unpack_from("<I", d, off + 0x1C)[0]
    aon = struct.unpack_from("<I", d, off + 0x20)[0]
    aoo = struct.unpack_from("<I", d, off + 0x24)[0]
    out = {}
    for i in range(nnam):
        nrva = struct.unpack_from("<I", d, va2off(secs, base + aon + 4*i))[0]
        orda = struct.unpack_from("<H", d, va2off(secs, base + aoo + 2*i))[0]
        frva = struct.unpack_from("<I", d, va2off(secs, base + aof + 4*orda))[0]
        nm = d[va2off(secs, base + nrva):].split(b"\0")[0].decode(errors="replace")
        out[nm] = base + frva
    return out

print("=== A. THE ALISTAR/BLACKSTAR CRASH (BullBase) ===")
dE, baseE, secsE = load_sections(ENT)
expE = exports_of(ENT)

# A1: the crash site math - Engine.dll + 0x145970 lands INSIDE
# ?ComponentForTypeAndID@CDLLEntityClass
dG, baseG, secsG = load_sections(ENG)
expG = exports_of(ENG)
comp_va = expG.get("?ComponentForTypeAndID@CDLLEntityClass@@QAEPAVCEntityComponent@@W4EntityComponentType@@J@Z")
check("A1 engine export ComponentForTypeAndID @0x36145950",
      comp_va == 0x36145950, hex(comp_va or 0))
wer_va = 0x36000000 + 0x145970
check("A2 WER offset Engine+0x145970 == 0x36145970 inside the export",
      comp_va and comp_va <= wer_va < comp_va + 0x70, hex(wer_va))
# the exact crashing cmp: 0x36145970
o = va2off(secsG, 0x36145970)
check("A3 the crash instruction bytes @0x36145970 = 39 39 (cmp [ecx],edi)",
      dG[o:o+2] == b"\x39\x39", dG[o:o+2].hex())

# A4: BullBase is the ONLY *_DLLClass with NULL array + count>0
bull_va = expE.get("CNpcBullBase_DLLClass")
check("A4 CNpcBullBase_DLLClass exported @0x35635AC0",
      bull_va == 0x35635AC0, hex(bull_va or 0))
broken = []
children = []
for nm, va in expE.items():
    if not nm.endswith("_DLLClass"):
        continue
    off2 = va2off(secsE, va)
    p = struct.unpack_from("<I", dE, off2 + 0x18)[0]
    c = struct.unpack_from("<I", dE, off2 + 0x1c)[0]
    par = struct.unpack_from("<I", dE, off2 + 0x2c)[0]
    if p == 0 and c > 0:
        broken.append(nm)
    if par == bull_va:
        children.append(nm)
check("A5 BullBase is the ONLY class with NULL-array+count>0 (of 419)",
      broken == ["CNpcBullBase_DLLClass"], str(broken))
check("A6 BullBase children = exactly Alistar/Blackstar/Bull1-4",
      sorted(children) == sorted(["CNpcAlistar_DLLClass",
                                  "CNpcBlackstar_DLLClass",
                                  "CNpcBull1_DLLClass", "CNpcBull2_DLLClass",
                                  "CNpcBull3_DLLClass", "CNpcBull4_DLLClass"]),
      str(sorted(children)))
# A7: the patch sig + target: DLLClass+0x18 = VA 0x35635AD8 (RVA 0x635AD8)
oBull = va2off(secsE, 0x35635AD8)
sig = dE[oBull:oBull+8]
check("A7 sig bytes @RVA 0x635AD8 (+0x18 NULL, +0x1C count=2)",
      sig == bytes.fromhex("0000000002000000"), sig.hex())
# A7b: sanity - the object header right before (name ptr @+0x20 field)
oName = va2off(secsE, 0x35635AE0)
nameP = struct.unpack_from("<I", dE, oName)[0]
nm = dE[va2off(secsE, nameP):va2off(secsE, nameP)+12].split(b"\0")[0]
check("A7b the class at this VA is literally 'NpcBullBase'",
      nm == b"NpcBullBase", str(nm))
# A8: working classes' parents have REAL arrays (Taurus path intact)
for cls, expect in (("CNpcBase_DLLClass", 0x35634A68),
                    ("CNpcAngelKnightBase_DLLClass", 0x35633B20)):
    va = expE.get(cls)
    off2 = va2off(secsE, va)
    p = struct.unpack_from("<I", dE, off2 + 0x18)[0]
    c = struct.unpack_from("<I", dE, off2 + 0x1c)[0]
    check(f"A8 {cls} array intact (ptr!=0, count={c})", p != 0 and c > 0,
          f"ptr={hex(p)}")

print("=== B. THE JOIN GATE (level limit bypass) ===")
dR, baseR, secsR = load_sections(RIX)
# B1: stock bytes at the min/max check
oJ = va2off(secsR, 0x574F61)
jbytes = dR[oJ:oJ+11]
check("B1 join gate stock @0x574F61 (72 09 3A 47 0A 0F 86 62 04 00 00)",
      jbytes == bytes.fromhex("72093A470A0F86620400 00".replace(" ","")),
      jbytes.hex())
# B2: the advanced check bytes
oA = va2off(secsR, 0x574F29)
abytes = dR[oA:oA+9]
check("B2 join adv stock @0x574F29 (80 B8 FA 12 00 00 00 74 26)",
      abytes == bytes.fromhex("80B8FA120000007426"), abytes.hex())
# B3: emulate our jmp replacements with capstone
import capstone
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True
patched = bytearray(dR[oJ:oJ+11])
patched[0:2] = b"\x90\x90"
patched[5:11] = b"\xe9\x63\x04\x00\x00\x90"
insns = list(md.disasm(bytes(patched), 0x574F61))
jmp = [i for i in insns if i.mnemonic == "jmp"]
check("B3 patched jbe->jmp lands on 0x5753CE (join continue)",
      jmp and jmp[0].operands and jmp[0].operands[0].type == 2 and
      jmp[0].operands[0].imm == 0x5753CE,
      hex(jmp[0].operands[0].imm) if jmp else "no jmp")
patchedA = bytearray(dR[oA:oA+9])
patchedA[7:9] = b"\xeb\x26"
insnsA = list(md.disasm(bytes(patchedA), 0x574F29))
jmpA = [i for i in insnsA if i.mnemonic == "jmp"]
check("B4 patched je->jmp lands on 0x574F58 (level check)",
      jmpA and jmpA[0].operands[0].imm == 0x574F58,
      hex(jmpA[0].operands[0].imm) if jmpA else "no jmp")
# B5: the browser record offsets the gate reads: [edi+9]/[edi+0xA]
oGate = va2off(secsR, 0x574F5E)
check("B5 gate reads [edi+9]/[edi+0xA] (3A 47 09 ... 3A 47 0A)",
      dR[oGate:oGate+3] == b"\x3a\x47\x09" and
      dR[oGate+5:oGate+8] == b"\x3a\x47\x0a")

print("=== C. THE ROOM RECORD LAYOUT (the S96 offset constants) ===")
# C1: the 260-byte rep movsd copy: roomUI+0x44A4 -> FI+0x34
oCopy = va2off(secsR, 0x42AB6E)
check("C1 rep movsd count 0x41 dwords (260B) @0x42AB6E",
      dR[oCopy] == 0xB9 and struct.unpack_from("<I", dR, oCopy+1)[0] == 0x41,
      f"mov ecx,{hex(struct.unpack_from('<I', dR, oCopy+1)[0])}")
# C2: esi = [0x6AA49C] + 0x44A4 just before
oBase = va2off(secsR, 0x42AB5F)
check("C2 record base [0x6AA49C]+0x44A4 loaded @0x42AB5F",
      dR[oBase:oBase+2] == b"\x8b\x35" and
      struct.unpack_from("<I", dR, oBase+2)[0] == 0x6AA49C and
      dR[oBase+6:oBase+8] == b"\x81\xc6" and
      struct.unpack_from("<I", dR, oBase+8)[0] == 0x44A4)
# C3: the option bytes written by the OK handler
# [eax+0x45A8]=ecx (dword: kind+limit+[262]+[263]), [eax+0x45AC]=edx,
# [eax+0x45B0]=cl  @ 0x55A149/0x55A155/0x55A164
# (opcode, modrm): 0x45A8 = 89 88 (ecx), 0x45AC = 89 90 (edx),
# 0x45B0 = 88 88 (cl byte)
for site, disp, tag, opc, modrm in (
        (0x55A149, 0x45A8, "Kind dword", 0x89, 0x88),
        (0x55A155, 0x45AC, "[264] dword", 0x89, 0x90),
        (0x55A164, 0x45B0, "[268] byte", 0x88, 0x88)):
    oS = va2off(secsR, site)
    got = dR[oS:oS+6]
    okc = got[0] == opc and got[1] == modrm and \
          struct.unpack_from("<I", got, 2)[0] == disp
    check(f"C3 OK-handler writes {tag} @0x{site:X} (disp 0x{disp:X})",
          okc, got.hex())
# C4: MinLevel/MaxLevel written by the OK handler @0x55A0F2/0x55A104
oMn = va2off(secsR, 0x55A0F2)
oMx = va2off(secsR, 0x55A104)
check("C4 OK writes [ecx+0x45A6] (MinLevel) and [edx+0x45A7] (MaxLevel)",
      dR[oMn:oMn+2] == b"\x88\x81" and
      struct.unpack_from("<I", dR, oMn+2)[0] == 0x45A6 and
      dR[oMx:oMx+2] == b"\x88\x82" and
      struct.unpack_from("<I", dR, oMx+2)[0] == 0x45A7)
# C5: constant arithmetic the source uses
check("C5 kRoomRec arithmetic (0x45A6-0x44A4=0x102=258 MinLevel etc.)",
      0x45A6-0x44A4 == 258 and 0x45A7-0x44A4 == 259 and
      0x45A9-0x44A4 == 261 and 0x45AA-0x44A4 == 262 and
      0x45AB-0x44A4 == 263 and 0x45AC-0x44A4 == 264 and
      0x45AD-0x44A4 == 265)
# C6: FI mirrors - records[0..259] land at FI+0x34+i (rep movsd); the tail
# goes through the dword copies: FI+0x139+dword-byte = records[260..263],
# FI+0x13D+dword-byte = records[264..267].
def fi_mirror(i):
    if i <= 259: return 0x34 + i
    if i <= 263: return 0x139 + (i - 260)
    return 0x13D + (i - 264)
check("C6 FI mirror math (258->0x136, 259->0x137, 261->0x13A, 265->0x13E)",
      fi_mirror(258) == 0x136 and fi_mirror(259) == 0x137 and
      fi_mirror(261) == 0x13A and fi_mirror(262) == 0x13B and
      fi_mirror(263) == 0x13C and fi_mirror(264) == 0x13D and
      fi_mirror(265) == 0x13E)

print("=== D. THE SOURCE (v1.11-fase7b) ===")
src = open(SRC, encoding="latin-1").read()
def src_has(pat, name):
    check(name, re.search(pat, src) is not None)

src_has(r'#define RIXGM_VERSION\s+"1\.11-fase7b"', "D1 version 1.11-fase7b")
src_has(r'kRtSigBullBase\[8\]', "D2 bullbase sig present")
src_has(r'\{\s*"bullbase_fix",\s*"fix_bullbase",\s*false,\s*0x635AD8', "D3 bullbase patch entry (RVA 0x635AD8)")
src_has(r'\{\s*"join_gate",\s+"join_gate",\s+true,\s+0x14F61', "D4 join_gate entry")
src_has(r'\{\s*"join_gate_adv",\s+"join_gate_adv",\s+true,\s+0x14F29', "D5 join_gate_adv entry")
src_has(r'#define kRtPatchCount 6', "D6 kRtPatchCount 6")
src_has(r'RTOP_ROOMBYTE\s+=\s+7', "D7 RTOP_ROOMBYTE")
src_has(r'RTOP_LEVELLIMIT\s+=\s+8', "D8 RTOP_LEVELLIMIT")
src_has(r'RTOP_TOGGLE_BULL\s+=\s+9', "D9 RTOP_TOGGLE_BULL")
src_has(r'RTOP_TOGGLE_JOIN\s+=\s+10', "D10 RTOP_TOGGLE_JOIN")
src_has(r'case RTOP_ROOMBYTE:\s+RixOpApplyRoomByte\(arg, arg2\)', "D11 drain ROOMBYTE")
src_has(r'case RTOP_LEVELLIMIT:\s+RixOpApplyLevelLimit\(arg, arg2\)', "D12 drain LEVELLIMIT")
src_has(r'kRoomUiOff_Record\s*=\s*0x44A4', "D13 record base constant")
src_has(r'kRoomRec_NoSummon\s*=\s*0x45AA - 0x44A4', "D14 NoSummon [262]")
src_has(r'kRoomRec_NoPotion\s*=\s*0x45AB - 0x44A4', "D15 NoPotion [263]")
src_has(r'kRoomRec_NoAdvW\s*=\s*0x45AC - 0x44A4', "D16 NoAdvW [264]")
src_has(r'kRoomRec_NoRandom\s*=\s*0x45AD - 0x44A4', "D17 NoRandom [265]")
# the S95 kind dword->byte fix
src_has(r'// S96: BYTE write only\. FI\+0x139 is byte 0 of the dword',
        "D18 KIND byte-write fix (S95 dword clobbered limit)")
# panel controls
for btn in ("RIXP_BTN_ROLIMIT", "RIXP_BTN_ROSUMMON", "RIXP_BTN_ROPOTION",
            "RIXP_BTN_ROADVW", "RIXP_BTN_RORANDOM", "RIXP_BTN_LVL150",
            "RIXP_BTN_LVL199", "RIXP_BTN_LVL5199", "RIXP_BTN_JOIN",
            "RIXP_BTN_BULLS", "RIXP_ID_ROOMOPTS"):
    src_has(rf'#define {btn}\s+2\d\d\d', f"D19 panel id {btn}")
# unique control IDs in the table
ids = [int(m) for m in re.findall(r'"(?:STATIC|EDIT|BUTTON)",.*?,\s*(\d{4,4}),\s*(?:true|false)\s*}', src)]
check("D20 panel control ids unique",
      len(ids) == len(set(ids)), f"{len(ids)} ctrls, {len(ids)-len(set(ids))} dups")
for btn in ("RIXP_BTN_ROLIMIT", "RIXP_BTN_ROSUMMON", "RIXP_BTN_ROPOTION",
            "RIXP_BTN_ROADVW", "RIXP_BTN_RORANDOM", "RIXP_BTN_LVL150",
            "RIXP_BTN_LVL199", "RIXP_BTN_LVL5199", "RIXP_BTN_JOIN",
            "RIXP_BTN_BULLS"):
    src_has(rf'case {btn}:', f"D21 WM_COMMAND {btn}")
src_has(r'RIXP_BTN_JOIN:\s*\n\s*if \(RixQueueRtOp\(RTOP_TOGGLE_JOIN\)\)',
        "D22 JOIN queues RTOP_TOGGLE_JOIN")
src_has(r'RIXP_BTN_BULLS:\s*\n\s*if \(RixQueueRtOp\(RTOP_TOGGLE_BULL\)\)',
        "D23 BULLS queues RTOP_TOGGLE_BULL")
# /rix commands
src_has(r'RixEqI\(cl\.cmd, "sala"\)', "D24 /rix sala")
src_has(r'RixEqI\(cl\.cmd, "nivel"\)', "D25 /rix nivel")
src_has(r'RixEqI\(cl\.cmd, "entrar"\)', "D26 /rix entrar")
src_has(r'RixEqI\(cl\.cmd, "bulls"\)', "D27 /rix bulls")
# ini keys
for key in ("fix_bullbase", "join_gate", "join_gate_adv"):
    src_has(rf'GetPrivateProfileIntA\("runtime", "{key}"', f"D28 ini {key}")
# the window grew
src_has(r'SetRect\(&rc, 0, 0, 352, 796\)', "D29 panel 352x796")
# S95 regressions: the 3 old patches intact
src_has(r'\{ "summon_gate",\s+"patch_summon_gate",\s+false, 0x27EE85',
        "D30 summon_gate regression")
src_has(r'\{ "stage_cellclear", "patch_stage_cellclear", false, 0x2E8B90',
        "D31 stage_cellclear regression")
src_has(r'\{ "room_limit3",\s+"patch_room_limit3",\s+true,\s+0x15B823',
        "D32 room_limit3 regression")
# the old S95 sigs still byte-true in the binaries
o92 = va2off(secsE, 0x3527EE85)
check("D33 summon_gate sig still stock (74 2D 8D 4D E4)",
      dE[o92:o92+5] == bytes.fromhex("742D8D4DE4"))
o93 = va2off(secsE, 0x352E8B90)
check("D34 stage_cellclear sig still stock (55 8B EC 53 E8)",
      dE[o93:o93+5] == bytes.fromhex("558BEC53E8"))
o95 = va2off(secsR, 0x55B823)
check("D35 room_limit3 sig still stock (8B 15 9C A4 6A 00)",
      dR[o95:o95+6] == bytes.fromhex("8B159CA46A00"))
# the spawn executor regression (S95 fix intact)
src_has(r'g_pfnCreateEventCreature\(session, pl, cls\[0\]\)',
        "D36 S95 spawn convention (cls[0] by value) intact")
src_has(r'count > cfg_creatureMax', "D37 S95 cap-3 intact")

# the pump drain still drains spawn + ops
src_has(r'RixRtDrainOp\(\);', "D38 pump drains rt ops")

print(f"\n{'='*60}\nS96 verify: {passed} PASS, {failed} FAIL "
      f"({'ALL PASS' if failed == 0 else 'FAILURES!'})\n{'='*60}")
sys.exit(1 if failed else 0)
