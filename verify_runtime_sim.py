#!/usr/bin/env python3
"""S107 - validate RixErrorPop runtime algorithms against the REAL game binaries.

1. IAT walk simulation: same algorithm as util.c IatHookModule, must find:
   - rix.exe   imports kernel32!SetUnhandledExceptionFilter  (filter block)
   - rix.exe   imports user32!MessageBoxA                    (mirror)
   - Engine.dll imports user32!MessageBoxA at thunk VA 0x3627957c (verified by objdump)
   - Engine.dll imports WINMM!timeGetTime  (proxy needs it)
2. Engine hook math: trampoline + springboard byte simulation against the
   real bytes at Engine.dll RVA 0x31810 (FatalError).
"""
import pefile, struct, sys

BIN = "/home/z/my-project/work/repo_bin"
ok = True

def check(cond, msg):
    global ok
    print(("PASS: " if cond else "FAIL: ") + msg)
    if not cond: ok = False

# ---------------- 1. IAT walker simulation (mirrors util.c) ----------------
def find_thunk(path, want_dll, want_func):
    """return (thunkVA, currentValue-or-None, found) using the same logic as C."""
    pe = pefile.PE(path, fast_load=True)
    pe.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        dll = entry.dll.decode()
        # C code compares base name without extension, case-insensitive
        b = dll.lower().rsplit(".", 1)[0]
        if b != want_dll.lower().rsplit(".", 1)[0]:
            continue
        for imp in entry.imports:
            if imp.name and imp.name.decode() == want_func:
                va = imp.address  # IAT slot VA
                pe.close()
                return va
    pe.close()
    return None

v = find_thunk(f"{BIN}/rix.exe", "kernel32.dll", "SetUnhandledExceptionFilter")
check(v is not None, f"rix.exe IAT has kernel32!SetUnhandledExceptionFilter (thunk {hex(v) if v else '-'})")
v = find_thunk(f"{BIN}/rix.exe", "user32.dll", "MessageBoxA")
check(v is not None, "rix.exe IAT has user32!MessageBoxA")
v = find_thunk(f"{BIN}/engine.dll", "user32.dll", "MessageBoxA")
check(v is not None, f"Engine.dll IAT has user32!MessageBoxA")
check(v == 0x3627957c, f"engine MessageBoxA thunk VA == 0x3627957c (disasm-verified), got {hex(v) if v else '-'}")
v = find_thunk(f"{BIN}/engine.dll", "WINMM.dll", "timeGetTime")
check(v is not None, f"Engine.dll IAT has WINMM!timeGetTime (thunk {hex(v) if v else '-'}) - proxy must export it")
v = find_thunk(f"{BIN}/rix.exe", "WINMM.dll", "timeGetTime")
check(v is not None, "rix.exe IAT has WINMM!timeGetTime by NAME")

# engine export check: FatalError bytes
pe = pefile.PE(f"{BIN}/engine.dll", fast_load=True)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
base = pe.OPTIONAL_HEADER.ImageBase
found = {}
for e in pe.DIRECTORY_ENTRY_EXPORT.symbols:
    if e.name:
        n = e.name.decode(errors="replace")
        if n in ("?FatalError@@YAXPBDZZ", "?WarningMessage@@YAXPBDZZ", "?InfoMessage@@YAXPBDZZ"):
            found[n] = (e.address, e.ordinal)
check("?FatalError@@YAXPBDZZ" in found and found["?FatalError@@YAXPBDZZ"][0] == 0x31810,
      f"engine export FatalError RVA == 0x31810 (got {hex(found.get('?FatalError@@YAXPBDZZ',(0,0))[0])})")
check(found.get("?WarningMessage@@YAXPBDZZ", (0,))[0] == 0x31920, "WarningMessage RVA == 0x31920")
check(found.get("?InfoMessage@@YAXPBDZZ", (0,))[0] == 0x319d0, "InfoMessage RVA == 0x319d0")
pe.close()

# ---------------- 2. trampoline math simulation ----------------
eng_base = 0x36000000
page = eng_base - 0x10000  # first VirtualAlloc attempt (simulation)
handler = 0x33003DA4       # RxFatal_hook VA from our built DLL
target = eng_base + 0x31810

# springboard: 68 <handler> C3
spring = page + 16
# patch: E9 rel32 ; rel = spring - (target+5)
rel = spring - (target + 5)
check(-0x80000000 <= rel <= 0x7FFFFFFF, f"rel32 fits: {rel}")
# trampoline: stolen bytes + 68 <target+5> C3
tramp = page + 0

# verify byte construction (exactly as engine_hook.c does)
patch_bytes = b"\xE9" + struct.pack("<i", rel)
check(len(patch_bytes) == 5, "patch is 5 bytes")
resolved = target + 5 + struct.unpack("<i", patch_bytes[1:5])[0]
check(resolved == spring, f"E9 resolves to springboard ({hex(resolved)})")
spring_bytes = b"\x68" + struct.pack("<I", handler) + b"\xC3"
pushed = struct.unpack("<I", spring_bytes[1:5])[0]
check(pushed == handler, "springboard pushes handler VA")
# trampoline: original 5 bytes from REAL engine.dll + push target+5 + ret
pe = pefile.PE(f"{BIN}/engine.dll")
data = open(f"{BIN}/engine.dll", "rb").read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + s.Misc_VirtualSize:
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None
orig5 = data[rva2off(0x31810):rva2off(0x31810)+5]
check(orig5 == bytes([0x55, 0x8B, 0xEC, 0x6A, 0xFF]), f"real FatalError prologue == 55 8b ec 6a ff (got {orig5.hex()})")
tramp_bytes = orig5 + b"\x68" + struct.pack("<I", target + 5) + b"\xC3"
check(tramp_bytes[5] == 0x68, "trampoline abs-jmp opcode")
back = struct.unpack("<I", tramp_bytes[6:10])[0]
check(back == target + 5, f"trampoline returns to orig+5 ({hex(back)})")
# instruction at target+5 must be the start of the MSVC SEH scope (push imm32)
next_insn = data[rva2off(0x31810)+5:rva2off(0x31810)+5+5]
check(next_insn[0] == 0x68, f"byte at orig+5 is push imm32 (SEH scope) - got {next_insn.hex()}")
print(f"        orig+5 bytes: {next_insn.hex()} -> push {hex(struct.unpack('<I', next_insn[1:5])[0])} (SEH handler)")
pe.close()

print()
print("RESULT:", "ALL PASS" if ok else "FAILURES PRESENT")
sys.exit(0 if ok else 1)
