#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_deep6.py — S75: (1) census ALL callers of variant C (0x3516ab20) and the
wolf D wrapper (0x35172190); (2) full disasm of the ANGEL attack handlers
looking for their sound+anim coupling and variants; (3) census the hopping
setter import calls (xHoppingMemory::set IAT 0x354be700) + nearby property
lea; (4) the angel family's D-variant wrapper (calls C with speed).
"""
import capstone, pefile, struct

DLL = "/home/z/my-project/work/s74/entitiesmp_v44.dll"
data = open(DLL, "rb").read()
pe = pefile.PE(data=data)
IB = pe.OPTIONAL_HEADER.ImageBase

def va2off(va):
    for s in pe.sections:
        if s.Name.decode().strip(chr(0)) == ".text":
            base = s.VirtualAddress + IB
            if base <= va < base + s.SizeOfRawData:
                return s.PointerToRawData + (va - base)
    # fall back any section
    for s in pe.sections:
        base = s.VirtualAddress + IB
        if base <= va < base + max(s.Misc_VirtualSize, s.SizeOfRawData):
            if va - base < s.SizeOfRawData:
                return s.PointerToRawData + (va - base)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

tsec = [s for s in pe.sections if s.Name.decode().strip(chr(0)) == ".text"][0]
T_VA, T_RAW, T_SZ = tsec.VirtualAddress + IB, tsec.PointerToRawData, tsec.SizeOfRawData
blob = data[T_RAW:T_RAW+T_SZ]

def callers_of(target):
    out = []
    for j in range(len(blob) - 5):
        if blob[j] == 0xE8:
            rel = struct.unpack_from("<i", blob, j + 1)[0]
            if T_VA + j + 5 + rel == target:
                out.append(T_VA + j)
    return out

print("=== 1) callers of variant C 0x3516ab20 (by-NAME anim path) ===")
for c in callers_of(0x3516ab20):
    print(f"  {hex(c)}")
print("\n=== 1b) callers of wolf D wrapper 0x35172190 ===")
for c in callers_of(0x35172190):
    print(f"  {hex(c)}")

# 2) angel attack handler 0x35158540 full — find sound + variants
IAT = {0x354be278: "SetTimerAfter", 0x354be050: "Jump", 0x354be2a0: "SendEvent",
       0x354be5c4: "IsAnimationPlaying", 0x354be264: "Set3DParameters",
       0x354be524: "PlaySoundA", 0x354be634: "?check634", 0x354be07c: "IsOfClass",
       0x354be060: "ChangeAnim?"}
CALLS = {0x3516ab20: "variant C", 0x35172190: "D-wolf", 0x3515f8b0: "GetAnimLen",
         0x3515ef30: "GetAnimID", 0x3516ac00: "variant A", 0x3515dbc0: "mkDamage"}
def disasm(start, end, note=""):
    print("=" * 74)
    print(f"DISASM {hex(start)}..{hex(end)} {note}")
    print("=" * 74)
    o = va2off(start)
    for ins in md.disasm(data[o:o + (end - start)], start):
        t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "call":
            op = ins.op_str
            if op.startswith("dword ptr [0x"):
                try:
                    slot = int(op.split("[")[1].rstrip("]"), 16)
                    if slot in IAT: t += f"   < {IAT[slot]}"
                except ValueError: pass
            else:
                try:
                    tgt = int(op, 16)
                    if tgt in CALLS: t += f"   <<< {CALLS[tgt]}"
                    elif 0x359bb400 <= tgt <= 0x359bbd00: t += "   <<< CAVE"
                except ValueError: pass
        if ins.mnemonic == "push":
            try:
                v = int(ins.op_str, 16)
                oo = va2off(v)
                if oo and 0x35400000 <= v < 0x35600000:
                    s = data[oo:oo+20].split(b"\x00")[0]
                    if 3 <= len(s) <= 19 and all(32 <= c < 127 for c in s):
                        t += f'   ; "{s.decode()}"'
            except ValueError: pass
        print(t)

disasm(0x35158740, 0x35158960, "ANGEL Attack_02 mid/tail (sound? more anims?)")

# 3) hopping setter census: FF 15 00 E7 4B 35 (call [0x354be700])
print("\n=== 3) xHoppingMemory::set import call sites (FF 15 00 E7 4B 35) ===")
pat = bytes.fromhex("ff1500e74b35")
i = 0
while True:
    i = blob.find(pat, i)
    if i < 0: break
    va = T_VA + i
    # look back 0x20 bytes for a lea ecx,[reg+off]
    ctx = blob[i-0x24:i]
    lea_off = None
    for ins in md.disasm(ctx, va - 0x24):
        if ins.mnemonic == "lea" and "ecx" in ins.op_str and "0x" in ins.op_str:
            lea_off = ins.op_str
    print(f"  {hex(va)}  (prev lea: {lea_off})")
    i += 1
