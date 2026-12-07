#!/usr/bin/env python3
"""S91f — FASE 5 creature RE, pass 6.

1. rix.exe .rdata handler table around 0x600A9C (fn1/fn2/disp refs).
2. entitiesmp.dll: IAT slot of Engine!CreateEventCreature + all callers
   inside entitiesmp (the LOCAL summon path lives in CPlayer).
3. entitiesmp.dll: GetCreatureStr callers + 'cell' related exports.
"""
import re
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False


def load(path):
    pe = pefile.PE(path)
    base = pe.OPTIONAL_HEADER.ImageBase
    secs = []
    for s in pe.sections:
        name = s.Name.decode().rstrip("\x00")
        secs.append((name, s.PointerToRawData, s.SizeOfRawData,
                     s.VirtualAddress, s.Misc_VirtualSize))
    return pe, base, secs, open(path, "rb").read()


def rva2off(secs, rva):
    for name, raw, rsz, rva0, vsz in secs:
        if rva0 <= rva < rva0 + max(vsz, rsz):
            return raw + (rva - rva0)
    return None


def iat_map(pe, base):
    iat = {}
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        dll = entry.dll.decode()
        thunk = entry.struct.FirstThunk
        for i, imp in enumerate(entry.imports):
            slot = base + thunk + 4 * i
            nm = imp.name.decode() if imp.name else f"ord{imp.ordinal}"
            iat[slot] = f"{dll}!{nm}"
    return iat


# ---------------------------------------------------------------- rix table
pe, BASE, secs, data = load(f"{R}/rix.exe")
print("=== 1. rix.exe .rdata handler table 0x600A40..0x600B40 ===")
off = rva2off(secs, 0x600A40 - BASE)
blob = data[off:off + 0x100]
for i in range(0, len(blob), 4):
    v = struct.unpack("<I", blob[i:i + 4])[0]
    va = 0x600A40 + i
    tag = ""
    if 0x400000 <= v < 0x6C0000:
        # maybe a code pointer
        tag = " <code?>"
    print(f"  [0x{va:08X}] = 0x{v:08X}{tag}")

# ------------------------------------------------------- entitiesmp RE
pe2, BASE2, secs2, data2 = load(f"{R}/entitiesmp.dll")
iat2 = iat_map(pe2, BASE2)
tsec2 = [s for s in secs2 if s[0] == ".text"][0]
T2_RAW, T2_RSZ, T2_RVA = tsec2[1], tsec2[2], tsec2[3]
tdata2 = data2[T2_RAW:T2_RAW + T2_RSZ]

print("\n=== 2. entitiesmp.dll: engine creature imports ===")
cec_slot = None
gcs_slot = None
for slot, nm in iat2.items():
    if "CreateEventCreature" in nm:
        cec_slot = slot
        print(f"  CreateEventCreature slot 0x{slot:08X}: {nm}")
    if "GetCreatureStr" in nm:
        gcs_slot = slot
        print(f"  GetCreatureStr slot 0x{slot:08X}: {nm}")

# other creature-related engine imports
print("  other creature/cell engine imports in entitiesmp:")
for slot, nm in sorted(iat2.items()):
    if ("Creature" in nm or "Cell" in nm or "CellPoint" in nm) and "Engine" in nm:
        print(f"    0x{slot:08X}: {nm}")


def find_ff15_callers(slot, tdata, tva):
    pat = b"\xFF\x15" + struct.pack("<I", slot)
    out = []
    start = 0
    while True:
        i = tdata.find(pat, start)
        if i < 0:
            break
        out.append(tva + i)
        start = i + 1
    return out


if cec_slot:
    cs = find_ff15_callers(cec_slot, tdata2, BASE2 + T2_RVA)
    print(f"\n  CreateEventCreature callers in entitiesmp .text: "
          f"{len(cs)} sites")
    for v in cs:
        print(f"    0x{v:08X}")

if gcs_slot:
    cs = find_ff15_callers(gcs_slot, tdata2, BASE2 + T2_RVA)
    print(f"\n  GetCreatureStr callers in entitiesmp .text: {len(cs)} sites")
    for v in cs:
        print(f"    0x{v:08X}")

print("\nDONE")
