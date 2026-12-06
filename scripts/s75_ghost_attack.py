#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
s75_ghost_attack.py — S75: diagnose the GHOST ATTACK bug (attack sound plays,
creature keeps WALKING for the whole attack window, no attack anim, no hit).

Chain to dissect (wolf):
  [state entry] fn 0x3517d5d0 (ev 0x052C000B): [0x7cc]=0 [0x7c4]=0,
      CAVE_A(anim Attack_01) + SetTimerAfter(len) + Jump(...)
  [in progress?] fn 0x3517d700 (ev 0x052C000C) — ???
  [strike] fns 0x3517fd80/0x3517fec0 (sound+anim D+hit timer), called from
      0x3518108d/0x35181099 (container fn ???)
  [walk/run] D-site 0x35180a31 (Run) in container fn ??? — plays movement anim
  [guards] variant A: lea ecx,[esi+0x3920]; call F1 / lea ecx,[esi+0x3948];
      call F2; test eax; jne BAIL  — identify F1/F2 and the bail semantics.

Questions:
  Q1 what are F1/F2 (reject path of ChangeAnimation A)?
  Q2 does the in-progress fn move/attack?
  Q3 who plays Run/Walk and under what condition (is the creature still
     moving during the attack state)?
"""
import capstone, pefile, struct

DLL = "/home/z/my-project/work/s74/entitiesmp_v44.dll"   # superset de v42
data = open(DLL, "rb").read()
pe = pefile.PE(data=data)
IB = pe.OPTIONAL_HEADER.ImageBase

def va2off(va):
    for s in pe.sections:
        base = s.VirtualAddress + IB
        if base <= va < base + max(s.Misc_VirtualSize, s.SizeOfRawData):
            if va - base < s.SizeOfRawData:
                return s.PointerToRawData + (va - base)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def disasm(start, span, note=""):
    print("=" * 76)
    print(f"FN/REGION {hex(start)} (+{hex(span)}) {note}")
    print("=" * 76)
    o = va2off(start)
    for ins in md.disasm(data[o:o + span], start):
        t = f"  {hex(ins.address)}: {ins.mnemonic} {ins.op_str}"
        if ins.mnemonic == "call":
            try:
                tgt = int(ins.op_str, 16)
                if tgt == 0x3515f8b0: t += "  <<< GetAnimLength"
                elif tgt == 0x3515ef30: t += "  <<< GetAnimID"
                elif tgt == 0x3517fd80: t += "  <<< D-fn1 (strike 1: sound+anim+hit)"
                elif tgt == 0x3517fec0: t += "  <<< D-fn2 (strike 2)"
                elif 0x359BB400 <= tgt <= 0x359BBA42: t += "  <<< CAVE"
            except ValueError:
                pass
        print(t)
        if ins.mnemonic in ("ret", "ret 4", "ret 8", "ret 0xc", "ret 0x14") and \
           data[va2off(ins.address) + ins.size] == 0xCC:
            break

def fn_start2(va):
    """walk back from va to the cc-cc padding separator, then to the first
    real byte; .text file_off = VA - 0x35000C00"""
    o = va2off(va)
    for back in range(0, 0x2000):
        p = o - back
        if p <= 0x400: return None
        if data[p-1] == 0xCC and data[p] != 0xCC:
            q = p
            while data[q] == 0x90:  # skip align padding
                q += 1
            return q + 0x35000C00
    return None

# ---- Q1: the variant-A guard calls (decode CAVE_A prologue region) ----
print("### Q1: variant A guard calls (CAVE_A @0x359BB400) ###")
o = va2off(0x359BB400)
for ins in md.disasm(data[o:o+0x80], 0x359BB400):
    if ins.mnemonic == "call" and not ins.op_str.startswith("dword"):
        tgt = int(ins.op_str, 16)
        print(f"  {hex(ins.address)}: call {hex(tgt)}")
        disasm(tgt, 0x50, "GUARD FUNCTION")
    if ins.mnemonic in ("jne",):
        print(f"  {hex(ins.address)}: jne {ins.op_str}   <- BAIL if guard != 0")
    if ins.address > 0x359BB430: break

# ---- Q2: wolf attack-in-progress fn ----
print("\n### Q2: wolf in-progress fn 0x3517d700 (ev 0x052C000C) ###")
disasm(0x3517d700, 0xC0, "wolf attack-in-progress")

# ---- Q3a: container of the strike (D-fn callers) ----
print("\n### Q3a: container fn of 0x3518108d / 0x35181099 (strike callers) ###")
fs = fn_start2(0x3518108d)
print("fn start approx:", hex(fs) if fs else None)
if fs:
    disasm(fs, 0x3518108d - fs + 0x30, "strike caller fn")

# ---- Q3b: container of the Run D-site ----
print("\n### Q3b: container fn of Run D-site 0x35180a31 ###")
fs2 = fn_start2(0x35180a31)
print("fn start approx:", hex(fs2) if fs2 else None)
if fs2:
    disasm(fs2, 0x35180a31 - fs2 + 0x40, "run/walk player fn")
