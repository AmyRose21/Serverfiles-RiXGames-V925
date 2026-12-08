#!/usr/bin/env python3
"""S100k: GetInitData team-conditional serialization + BG_Red.tex usage +
npc+0x37C identification. Looking for write/read asymmetry or team-gated
resource loads."""
import pefile, capstone

DLL = "/home/z/my-project/repo/entitiesmp.dll"
pe = pefile.PE(DLL)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
ib = pe.OPTIONAL_HEADER.ImageBase
data = pe.get_memory_mapped_image()
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

exps = {e.address: (e.name or b"?").decode() for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.address}
iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        if imp.address:
            nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
            iat[imp.address] = f"{dll}!{nm}"

def annotate(i):
    s = f"{i.mnemonic} {i.op_str}"
    # resolve call targets
    if i.mnemonic == "call":
        if i.op_str.startswith("dword ptr ["):
            try:
                va = int(i.op_str.split("[")[1].rstrip("]"), 16)
                if va in iat: s += f"   ; {iat[va]}"
            except Exception: pass
        else:
            try:
                t = int(i.op_str, 16)
                if t in exps: s += f"   ; {exps[t].split('@')[0]}"
            except Exception: pass
    if "push 0x35" in s or "push 0x34" in s:
        try:
            va = int(i.op_str.replace("push ", ""), 16)
            off = va - ib
            if 0 <= off < len(data):
                z = data[off:off+64].split(b"\0")[0]
                if all(32 <= c < 127 for c in z[:8]) and len(z) > 3:
                    s += f'   ; "{z.decode()}"'
        except Exception: pass
    return s

def win(rva, back, fwd, label):
    print(f"\n===== {label} =====")
    # align
    for b in range(0, 0x40):
        start = rva - back - b
        insns = list(md.disasm(data[start:rva + fwd], start))
        if any(i.address == rva - back for i in insns) or b > 0:
            ok = any(i.address == rva for i in insns)
            if ok:
                for i in insns:
                    if i.address < rva - back: continue
                    print(f"0x{i.address:08X}: {annotate(i)}")
                return
    print("(align failed)")

# 1) GetInitData team branch at 0x35165343
win(0x165343, 0x30, 0x60, "GetInitData@CNpcBase team branch")
# 2) IsHaveMasterPlayer at 0x35165402
win(0x165402, 0x10, 0x70, "IsHaveMasterPlayer@CNpcBase team branch")
