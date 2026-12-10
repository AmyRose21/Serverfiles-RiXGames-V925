#!/usr/bin/env python3
"""S107 - static verification of built RixErrorPop.dll and winmm.dll proxy."""
import pefile, subprocess, sys, os

OUT = "/home/z/my-project/output"
ok = True

def fail(msg):
    global ok
    ok = False
    print("FAIL:", msg)

def check(cond, msg):
    print(("PASS: " if cond else "FAIL: ") + msg)
    if not cond:
        fail(msg)

# ---------- RixErrorPop.dll ----------
p = os.path.join(OUT, "RixErrorPop.dll")
pe = pefile.PE(p)
check(pe.FILE_HEADER.Machine == 0x14c, "RixErrorPop is 32-bit (0x14c)")
r = subprocess.run(["objdump", "-p", p], capture_output=True, text=True)
exps = [l.split()[-1] for l in r.stdout.splitlines() if "+base[" in l and l.strip().endswith(tuple("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"))]
need = {"SelfTest", "SelfTestCrash", "RixErrorPop_Uninstall"}
check(need.issubset(set(exps)), f"RixErrorPop exports present: {sorted(set(exps) & need)}")
check(not any("@" in x for x in exps), f"exports are undecorated: {exps}")
# imports sanity: needs kernel32/user32 at most, NO winmm dependency
imps = [d.dll.decode().lower() for d in pe.DIRECTORY_ENTRY_IMPORT]
check("winmm.dll" not in imps, f"RixErrorPop does not depend on winmm (imports: {imps})")
check("kernel32.dll" in imps and "user32.dll" in imps, "core imports kernel32+user32")
print("   RixErrorPop imports:", imps)

# ---------- winmm.dll ----------
p2 = os.path.join(OUT, "winmm.dll")
pe2 = pefile.PE(p2)
check(pe2.FILE_HEADER.Machine == 0x14c, "winmm proxy is 32-bit (0x14c)")
exps2 = [e.name.decode() for e in pe2.DIRECTORY_ENTRY_EXPORT.symbols if e.name]
check(len(exps2) >= 185, f"winmm proxy exports count = {len(exps2)}")
for need_name in ("timeGetTime", "mciSendStringA", "auxGetNumDevs", "waveOutOpen",
                  "PlaySoundA", "midiOutOpen", "joyGetDevCapsA", "mixerOpen"):
    check(need_name in exps2, f"winmm proxy exports {need_name}")
# imports: proxy must load system winmm at runtime (not statically)
imps2 = [d.dll.decode().lower() for d in pe2.DIRECTORY_ENTRY_IMPORT]
check("winmm.dll" not in imps2, "proxy does not statically import winmm")
print("   winmm proxy imports:", imps2)

# ---------- disassembly of our thunks/forwarders ----------
def disasm(path, start, stop):
    r = subprocess.run(["objdump", "-d", "-m", "i386", "-M", "intel",
                        "--start-address", hex(start), "--stop-address", hex(stop), path],
                       capture_output=True, text=True)
    return r.stdout

# RixErrorPop: find RxFatal_hook address via symbols
r = subprocess.run(["objdump", "-t", os.path.join(OUT, "RixErrorPop.dll")],
                   capture_output=True, text=True)
symtab = {}
for line in r.stdout.splitlines():
    parts = line.split()
    if len(parts) >= 6:
        try:
            symtab[parts[5]] = int(parts[0], 16)
        except (ValueError, IndexError):
            pass
for s in ("RxFatal_hook", "RixWarning_hook", "RixInfo_hook"):
    check(s in symtab, f"symbol {s} present")
if "RxFatal_hook" in symtab:
    addr = symtab["RxFatal_hook"]
    txt = disasm(os.path.join(OUT, "RixErrorPop.dll"), addr, addr + 0x40)
    check("call" in txt and "jmp" in txt, "RxFatal_hook has call+jmp tail")
    print(txt[txt.find(addr and f"{addr:08x}" or "    "):][:600] if txt else "")

# winmm: verify timeGetTime thunk jumps through g_ptrs with right index
if "timeGetTime" in {e.name.decode() for e in pe2.DIRECTORY_ENTRY_EXPORT.symbols}:
    tgt = None
    for e in pe2.DIRECTORY_ENTRY_EXPORT.symbols:
        if e.name == b"timeGetTime":
            tgt = pe2.OPTIONAL_HEADER.ImageBase + e.address
    txt = disasm(p2, tgt - 0x40000000, tgt - 0x40000000 + 0x20)  # objdump VAs use imagebase
    txt2 = disasm(p2, tgt, tgt + 0x20)
    combined = txt + txt2
    check("jmp    DWORD PTR" in combined, "timeGetTime thunk is an indirect jmp")
    print("\n".join(l for l in combined.splitlines() if "jmp" in l or "timeGetTime:" in l)[:400])

print()
print("RESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
sys.exit(0 if ok else 1)
