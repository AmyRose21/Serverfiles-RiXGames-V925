#!/usr/bin/env python3
"""S100l: RenderStatusBar@CNpcBase team branches - the HP bar that renders
immediately on spawn. Find team-gated texture loads."""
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
    if i.mnemonic == "push" and i.op_str.startswith("0x3"):
        try:
            va = int(i.op_str, 16)
            off = va - ib
            if 0 <= off < len(data):
                z = data[off:off+64].split(b"\0")[0]
                if len(z) > 3 and all(32 <= c < 127 for c in z[:8]):
                    s += f'   ; "{z.decode()}"'
        except Exception: pass
    return s

def win(center, back, fwd, label):
    print(f"\n===== {label} =====")
    for b in range(0, 0x40):
        start = center - back - b
        insns = list(md.disasm(data[start:center + fwd], start))
        if any(i.address == center for i in insns):
            for i in insns:
                if i.address < center - back: continue
                print(f"0x{i.address:08X}: {annotate(i)}")
            return
    print("(align failed)")

win(0x16B80A, 0x40, 0x50, "RenderStatusBar branch 1 (IsRedTeam)")
win(0x16BD2A, 0x30, 0x60, "RenderStatusBar branch 2 (IsRedTeam)")
