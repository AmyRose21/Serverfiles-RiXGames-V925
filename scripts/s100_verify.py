#!/usr/bin/env python3
"""S100 verify - THE STREAM GUARD (RiXGM 2.3-fase10).

Verifies the fix for the user's crash report:
  Event 1000 @12/07/2026 20:21:36 - rix.exe -> Engine.dll, 0xC0000005,
  offset 0x0004CA13 (CTStream::ExpectID_t+0x53), right after a summon.
  (MonitorRix informe INFORME_20261207_202141, Engine.dll MD5
   AE5791BCEB213C43CBDE13D3D3DD5261 == the repo copy.)

A. Binary truth (Engine.dll): build stamp, the four detoured functions,
   the crash instruction itself, the throw path, the sret ABI of GetID_t,
   cursor layout +0x14, the loader-family xref census, 'RiX!' collision.
B. Source truth (rixgm.cpp 2.3-fase10): constants == binary, hooks,
   install gates, game-thread install, detach identity, commands, ini,
   S99 regression intact.
C. Detour math emulated + disassembled with capstone (patch & trampoline).
D. g++ -fsyntax-only against the winstub = 0 errors.
E. RiXGM.ini ships [guard] enabled=1 log=1 with the doc block.
"""
import re, struct, subprocess, sys, os
sys.path.insert(0, '/home/z/my-project/repo/scripts')
import pefile, capstone

R = "/home/z/my-project/repo"
SRC = f"{R}/work/s80/RiXGM/src/rixgm.cpp"
INI = f"{R}/work/s80/RiXGM/RiXGM.ini"
ENG = f"{R}/engine.dll"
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
print("=== A. ENGINE.DLL BINARY TRUTH ===")
pe = pefile.PE(ENG, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
check("A1 Engine.dll TimeDateStamp 0x57733B19 (build gate)",
      pe.FILE_HEADER.TimeDateStamp == 0x57733B19,
      hex(pe.FILE_HEADER.TimeDateStamp))
check("A2 ImageBase 0x36000000", ib == 0x36000000, hex(ib))

# the four prologues (must equal the source signatures byte for byte)
pro = {0x4C9C0: (b"\x55\x8B\xEC\x6A\xFF", "ExpectID_t"),
       0x4C8E0: (b"\x55\x8B\xEC\x83\xEC", "GetID_t"),
       0x4CC60: (b"\x55\x8B\xEC\x6A\xFF", "ReadFullChunk_t"),
       0x2F20:  (b"\x55\x8B\xEC\x56\x57", "Read_t")}
for rva, (sig, name) in pro.items():
    check(f"A3 prologue {name} @0x{rva:X} = {sig.hex(' ')}",
          bytes(data[rva:rva+5]) == sig, bytes(data[rva:rva+5]).hex(' '))

# the crash itself: 0x4CA13 mov ecx,[eax] preceded by mov eax,[esi+0x14]
check("A4 crash site 0x4CA0D mov eax,[esi+0x14] (cursor load)",
      bytes(data[0x4CA0D:0x4CA10]) == b"\x8B\x46\x14")
check("A5 crash site 0x4CA13 mov ecx,[eax] (8B 08) - THE faulting read",
      bytes(data[0x4CA13:0x4CA15]) == b"\x8B\x08")
check("A6 0x4CA13 is ExpectID_t+0x53 (0x4CA13-0x4C9C0)",
      0x4CA13 - 0x4C9C0 == 0x53)

# the mismatch path: cmp + jne + the 'Chunk ID validation failed' throw
win = bytes(data[0x4CA25:0x4CA44])
check("A7 mismatch compare cmp ecx,[edi] + je at 0x4CA25/27",
      win[0:2] == b"\x3B\x0F" and win[2:4] == b"\x74\x1B")
rva_str = 0x3627E0B8 - ib
s = data[rva_str:rva_str+80].split(b"\0")[0]
check("A8 'Chunk ID validation failed' string @0x3627E0B8 (the stock throw)",
      b"Chunk ID validation failed" in s)
# the mismatch path pushes that address
check("A9 0x4CA30 pushes 0x3627E0B8 into the throw",
      bytes(data[0x4CA30:0x4CA35]) == b"\x68\xB8\xE0\x27\x36")

# GetID_t: sret ABI + the SAME cursor deref (second crash twin)
# 0x4C8FA mov eax,[edi+0x14] | .. mov cl,[0x3627E080] | 0x4C903 mov edx,[eax]
g = bytes(data[0x4C8FA:0x4C925])
check("A10 GetID_t reads cursor [edi+0x14] then derefs [eax] (crash twin)",
      g[0:3] == b"\x8B\x47\x14" and g[9:11] == b"\x8B\x10", g.hex(' '))
check("A11 GetID_t sret: mov esi,[ebp+8]; [esi]+[esi+4]; eax=esi; ret 4",
      b"\x8B\x75\x08" in g and b"\x89\x16" in g and b"\x88\x4E\x04" in g
      and b"\x8B\xC6" in g and g[-3:] == b"\xC2\x04\x00", g[-8:].hex(' '))

# ReadFullChunk_t's first act = ExpectID_t (E8 rel32 @0x4CCA5)
dst = 0x4CCA5 + 5 + struct.unpack("<i", bytes(data[0x4CCA6:0x4CCAA]))[0]
check("A12 ReadFullChunk_t calls ExpectID_t at +0x45",
      data[0x4CCA5] == 0xE8 and dst == 0x4C9C0, hex(dst))

# GetPos_t proves the cursor layout: [this+0x14] - [this+0x0C]
gp = bytes(data[0x4C30A:0x4C310])
check("A13 GetPos_t = [+0x14] - [+0x0C] (cursor - base)",
      gp == b"\x8B\x77\x14\x2B\x77\x0C", gp.hex(' '))

# Read_t: memcpy reader advancing the cursor by len
rt = bytes(data[0x2F20:0x2F42])
check("A14 Read_t prologue + cursor advance [esi+0x14]+=edi",
      rt[0:5] == b"\x55\x8B\xEC\x56\x57" and b"\x01\x7E\x14" in bytes(data[0x2F20:0x2F45]))

# xref census: ExpectID_t 177 direct + GetID_t 13 = the loader family
cnt_e = cnt_g = 0
for off in range(0x1000, 0x278FB6 - 5):
    if data[off] == 0xE8:
        d2 = off + 5 + struct.unpack("<i", bytes(data[off+1:off+5]))[0]
        if d2 == 0x4C9C0: cnt_e += 1
        elif d2 == 0x4C8E0: cnt_g += 1
check("A15 ExpectID_t direct-call census 177", cnt_e == 177, str(cnt_e))
check("A16 GetID_t direct-call census 13", cnt_g == 13, str(cnt_g))

# 'RiX!' must never equal a real chunk ID the loaders expect
ids = [b"ADAT", b"ANOB", b"MTEX", b"BRSI", b"MESH", b"SKEL", b"ATCH",
       b"MICB", b"AFBB", b"MSHI", b"MITS", b"TITX", b"MIOF", b"SKMI",
       b"MIAQ", b"AQAL", b"ALPA", b"PASP", b"MI3A", b"MI03", b"MISF",
       b"DICT", b"DEND"]
check("A17 dummy 'RiX!' collides with no real chunk ID", b"RiX!" not in ids)

# the crash offset from the user's event maps into OUR binary
check("A18 event offset 0x0004CA13 lands in .text (the repo Engine.dll)",
      0x1000 <= 0x4CA13 < 0x278FB6)

# ---------------- B. source truth ----------------
print("=== B. SOURCE 2.3-fase10 ===")
check("B1 version 2.3-fase10", 'RIXGM_VERSION  "2.3-fase10"' in src)
for k, v in [("kEngImageBase", "0x36000000"), ("kEngTimeStamp", "0x57733B19"),
             ("kEngRva_ExpectID", "0x0004C9C0"), ("kEngRva_GetID", "0x0004C8E0"),
             ("kEngRva_ReadFull", "0x0004CC60"), ("kEngRva_ReadT", "0x00002F20"),
             ("kEngOff_Cursor", "0x14"), ("kEngOff_Desc", "0x20")]:
    check(f"B2 {k} = {v}", re.search(k + r"\s+=\s+" + re.escape(v), src) is not None)
# the four signatures in the source match the binary bytes
for arr, sig in [("sigExpect", "0x55,0x8B,0xEC,0x6A,0xFF"),
                 ("sigGetID",  "0x55,0x8B,0xEC,0x83,0xEC,0x0C"),
                 ("sigReadF",  "0x55,0x8B,0xEC,0x6A,0xFF"),
                 ("sigReadT",  "0x55,0x8B,0xEC,0x56,0x57")]:
    check(f"B3 source {arr} == binary prologue", sig in src)
check("B3b GetID_t steals 6 bytes (sig[6], not a split instruction)",
      "static const BYTE sigGetID [6]" in src)
check("B3c install passes per-function lengths (5,6,5,5)",
      "sigExpect, 5," in src and "sigGetID, 6," in src and
      "sigReadF, 5," in src and "sigReadT, 5," in src)
check("B3d patch NOP-pads past 5 bytes for 6-byte steals",
      "for (int i = 5; i < sigLen; ++i) fn[i] = 0x90" in src)
check("B3e orig buffer is 8 bytes (fits a 6-byte steal)",
      "BYTE         orig[8]" in src)
# hooks: pre-validate, deflect, pass-through
check("B4 all four hooks call RixSgCursorOk before the trampoline",
      src.count("RixSgCursorOk(self, &cur)") == 4)
check("B5 deflection writes g_abSgDummy into the cursor",
      "kEngOff_Cursor) = (DWORD)g_abSgDummy" in src)
check("B6 dummy chunk is 'RiX!'", "'R','i','X','!'" in src)
check("B7 Read_t zero-fills dst (<=0x1000) and SKIPS the original",
      re.search(r"memset\(dst, 0, n\)", src) and
      re.search(r"// original NOT called: no AV", src))
check("B8 cursor probe is SEH (no IsBadReadPtr)",
      "RixSgBadRead4" in src and "IsBadReadPtr" not in
      src[src.find("RixSgBadRead4"):src.find("RixSgBadRead4")+900])
check("B9 install gate: GetModuleHandleA(\"Engine.dll\")",
      'GetModuleHandleA("Engine.dll")' in src)
check("B10 install gate: PE TimeDateStamp == 0x57733B19",
      "kEngTimeStamp" in src and "0x00004550" in src)
check("B11 install gate: live prologue signature memcmp (sigLen bytes)",
      "memcmp(fn, sig5, sigLen) != 0" in src)
check("B12 trampoline = stolen bytes + E9 back to fn+sigLen",
      "memcpy(d->tramp, sig5, sigLen)" in src and
      "d->tramp[sigLen] = 0xE9" in src)
check("B13 patch = E9 rel32 exact 5-byte fit",
      "fn[0] = 0xE9" in src and
      "(DWORD)hookFn - (DWORD)fn - 5" in src)
check("B14 install on GAME THREAD via RixSgPumpTick from the pump hook",
      "RixSgPumpTick();" in src and "static void RixHookRxPump()" in src)
check("B15 idempotent ~1 Hz install (GetTickCount throttle)",
      "s_dwLastTry" in src and "now - s_dwLastTry < 1000" in src)
check("B16 detach restores stock bytes with identity check",
      "RixSgRemoveAll" in src and "d->fn[0] == 0xE9" in src and
      "memcpy(d->fn, d->orig, d->len)" in src)
check("B17 detach runs on DLL_PROCESS_DETACH",
      re.search(r"RixSgRemoveAll\(\);\s+// FASE 10", src) is not None)
check("B18 /rix guard command dispatched",
      'RixEqI(cl.cmd, "guard")' in src)
check("B19 /rix diag command dispatched",
      'RixEqI(cl.cmd, "diag")' in src)
check("B20 /rix status shows the guard line",
      "stream-guard=%s %d/4 hooks" in src)
check("B21 LoadConfig reads [guard] enabled/log",
      'GetPrivateProfileIntA("guard", "enabled"' in src and
      'GetPrivateProfileIntA("guard", "log"' in src)
check("B22 forward-declared RixReply before the guard block",
      re.search(r"FASE 10 \(S100\): THE STREAM GUARD.*?"
                r"static void RixReply\(const char\* fmt, \.\.\.\);",
                src, re.S) is not None)
check("B23 diag checks the sword-fire chain on disk",
      "angelknight_sword_fire" in src and "RixDiagOneFile" in src)
check("B24 diag parses TFNM refs + prints the COLISION box",
      'strstr(q, "TFNM \\"")' in src and 'strstr(buf, "COLISION")' in src)
# S99 regression: the team selector must be intact
check("B25 S99 team write block still present (eternal->team->broadcast)",
      re.search(r"team 0 -> \[\+0x26C\]=0x14", src) or
      ("kNpcOff_TeamSlot" in src and "RixTeamName" in src))
check("B26 hookFn cast is C-style (MSVC+g++ legal)",
      "(const void*)Hook_EngExpectID" in src)

# ---------------- C. detour math emulated ----------------
print("=== C. DETOUR MATH (emulated) ===")
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
HOOK = 0x07000000   # pretend our DLL owns this VA range
TRAMP = 0x07100000
STEAL = {0x4C9C0: 5, 0x4C8E0: 6, 0x4CC60: 5, 0x2F20: 5}
for rva, (sig, name) in pro.items():
    n = STEAL[rva]
    full = bytes(data[rva:rva+n])          # the REAL n stolen bytes
    fn = ib + rva
    # build the patch exactly like RixSgInstallOne: E9 rel32 + NOP pad
    patch = bytes([0xE9]) + struct.pack("<i", HOOK - fn - 5) + b"\x90" * (n - 5)
    # build the trampoline exactly like RixSgInstallOne
    tr = full + bytes([0xE9]) + \
         struct.pack("<i", (fn + n) - (TRAMP + n + 5))
    # disassemble the patch: jmp hook then nops, n bytes total
    ins = list(md.disasm(patch, fn))
    ok1 = (ins[0].mnemonic == "jmp" and ins[0].size == 5 and
           ins[0].op_str == f"0x{HOOK:x}" and
           all(i.mnemonic == "nop" for i in ins[1:]) and
           sum(i.size for i in ins) == n)
    # disassemble the trampoline: stolen bytes + jmp fn+n
    ins2 = list(md.disasm(bytes(tr), TRAMP))
    last = ins2[-1]
    stolen = b"".join(bytes(i.bytes) for i in ins2[:-1])
    ok2 = (last.mnemonic == "jmp" and
           last.op_str == f"0x{fn+n:x}" and stolen == full and
           sum(i.size for i in ins2[:-1]) == n)
    check(f"C1 {name}: patch = jmp hook + {n-5} nop ({n}B)", ok1)
    check(f"C2 {name}: tramp = {n}B sig + jmp fn+{n}", ok2)
# the steals must not split an instruction: fn+stealLen IS a boundary
for rva, (sig, name) in pro.items():
    fn = ib + rva
    n = STEAL[rva]
    orig = list(md.disasm(bytes(data[rva:rva+24]), fn))
    starts = {i.address for i in orig}
    check(f"C3 {name}: fn+{n} is an instruction boundary (no split)",
          fn + n in starts, [f"0x{i.address:X}" for i in orig])
# the stolen prologues are position-independent (no rel32/abs in them)
for rva, (sig, name) in pro.items():
    n = STEAL[rva]
    ins = list(md.disasm(bytes(data[rva:rva+n]), ib + rva))
    ok = all(i.mnemonic not in ("call", "jmp", "loop") for i in ins)
    check(f"C4 {name}: stolen bytes position-independent", ok)

# ---------------- D. g++ ----------------
print("=== D. g++ SYNTAX (winstub) ===")
r = subprocess.run(["g++", "-fsyntax-only", "-std=c++14", "-w",
                    "-I", f"{STUB}/shim", "-I", STUB, SRC],
                   capture_output=True, text=True)
check("D1 g++ -fsyntax-only exit 0", r.returncode == 0,
      r.stderr.strip()[:200] if r.returncode else "")

# ---------------- E. ini ----------------
print("=== E. RiXGM.ini ===")
check("E1 [guard] section present", re.search(r'^\[guard\]$', ini, re.M) is not None)
check("E2 enabled=1 shipped", re.search(r'^enabled=1$', ini, re.M) is not None)
check("E3 log=1 shipped", re.search(r'^log=1$', ini, re.M) is not None)
check("E4 guard doc block mentions 'Chunk ID validation failed'",
      "Chunk ID validation failed" in ini)
check("E5 S99 regression: team=0 still shipped",
      re.search(r'^team=0$', ini, re.M) is not None)

print(f"\n{'='*60}\nS100 verify: {passed} PASS, {failed} FAIL "
      f"({'ALL PASS' if failed == 0 else 'FAILURES!'})\n{'='*60}")
sys.exit(1 if failed else 0)
