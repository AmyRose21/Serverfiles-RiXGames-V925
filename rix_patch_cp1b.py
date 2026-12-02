#!/usr/bin/env python3
"""
rix.exe patch CP1b — "model-only 0xE7 path v2" for the Rakion v925 client.

WHAT IT DOES: extends CP1 so the op-231 (0xE7) snapshot writes BOTH model
areas at ANY menu state, WITHOUT any UI touch:
  * slots with bit7 CLEAR (box cells 0..119)  -> box area   model+0x92+slot*56
    (net+0x2c embedded inventory model)  — exactly like CP1.
  * slots with bit7 SET (0x80|cell, 0..22)   -> ACTIVE area net+0x242D1+cell*56
    (net+0x241df + 0xF2 + cell*56, the equip/creature/potion cells the
    char-select preview and the channel lobby render from) AND the mirror
    [net+0x25530]+0xF2+cell*56 — the same two writes the client's own op-49
    move handler performs.
The v2.1 0x31-move path needed an open inventory UI (state 0x19) or the
client popped "Move Item. Not Invenotry"; CP1b writes the actives directly,
flashless, at char-select (0x17) / login transitions / lobby (0x00).

CP1 BUG FIXED HERE: the old stub clobbered ebx/esi/edi (callee-saved) and
never restored them — CP1b pushes/pops them around the whole stub.

PATCH (from PRISTINE rix.exe, 4388881e23b1...):
 1. 0x40fa43: `jne 0x40fb1e` -> `jne <cave stub>` (4 bytes of rel32).
 2. Cave 0x4ebef1 (79 CC bytes): main stub — count loop, box branch, exit.
 3. .text tail slack 0x5FD5CA (54 zero bytes, in-file, same section):
    the ACTIVE branch (too big for the cave; reached via jmp trampoline).
Unpatched clients: gate drops the frame silently at non-inventory states
(unchanged v925 behavior) — zero risk.

Usage: python3 rix_patch_cp1b.py <in> <out>
"""
import hashlib
import sys

import pefile

GATE_VA = 0x40FA43
GATE_ORIG = bytes.fromhex("0f85d5000000")       # jne 0x40fb1e
EPILOGUE_VA = 0x40FB1E                           # mov esp,ebp; pop ebp; ret 4
CAVE_VA = 0x4EBEF1
CAVE_LEN = 79
TAIL_VA = 0x5FD5CA
TAIL_LEN = 54
NET_GLOBAL = 0x68B698                            # net object global
ACTIVE_BASE_OFF = 0x242D1                        # net+0x241df+0xF2
MIRROR_OFF = 0x25530                             # [net+0x25530] + 0xF2 + cell*56


def build_stubs():
    """Assemble the cave stub + tail stub; return (cave_bytes, tail_bytes).

    Cave layout (labels are offsets within the cave):
      push ebx/esi/edi; mov edx,[ebp+8]; movzx ebx,[edx]; mov edx,[edx+1];
      test bl,bl; je exit; mov esi,edx
    loop:
      movzx eax,[esi]; test al,0x80; jne tramp
      (box) mov edi,[ebp-0x10]; imul ecx,eax,0x38; lea edi,[edi+ecx+0x92];
            inc esi; push 0xE; pop ecx; rep movsd; dec ebx; jne loop
    tramp: jmp tail_active
    exit: pop edi/esi/ebx; jmp epilogue
    """
    c = bytearray()

    def emit(hexstr):
        c.extend(bytes.fromhex(hexstr))

    emit("53")                       # push ebx
    emit("56")                       # push esi
    emit("57")                       # push edi
    emit("8b5508")                   # mov edx,[ebp+8]
    emit("0fb61a")                   # movzx ebx,byte[edx]
    emit("8b5201")                   # mov edx,[edx+1]
    emit("84db")                     # test bl,bl
    je_exit_at = len(c)
    emit("7400")                     # je exit (patched)
    emit("89d6")                     # mov esi,edx

    loop_at = len(c)
    emit("0fb606")                   # movzx eax,byte[esi]
    emit("a880")                     # test al,0x80
    jne_tramp_at = len(c)
    emit("7500")                     # jne tramp (patched)
    emit("8b7df0")                   # mov edi,[ebp-0x10]   ; model = net+0x2c
    emit("6bc838")                   # imul ecx,eax,0x38
    emit("8dbc0f92000000")           # lea edi,[edi+ecx+0x92]
    emit("46")                       # inc esi
    emit("6a0e")                     # push 0xE
    emit("59")                       # pop ecx
    emit("f3a5")                     # rep movsd
    emit("4b")                       # dec ebx
    jne_loop_at = len(c)
    emit("7500")                     # jne loop (patched)

    tramp_at = len(c)
    # jmp tail_active (E9 rel32)
    c.extend(b"\xe9" + (0).to_bytes(4, "little", signed=True))
    tramp_jmp_at = tramp_at + 1

    exit_at = len(c)
    emit("5f5e5b")                   # pop edi; pop esi; pop ebx
    # jmp epilogue (E9 rel32)
    c.extend(b"\xe9" + (0).to_bytes(4, "little", signed=True))
    exit_e9_at = exit_at + 3          # offset of the E9 opcode itself

    # patch relative offsets
    c[je_exit_at + 1] = (exit_at - (je_exit_at + 2)) & 0xFF
    c[jne_tramp_at + 1] = (tramp_at - (jne_tramp_at + 2)) & 0xFF
    c[jne_loop_at + 1] = (loop_at - (jne_loop_at + 2)) & 0xFF
    tail_target = TAIL_VA
    rel = tail_target - (CAVE_VA + tramp_jmp_at + 4)
    c[tramp_jmp_at:tramp_jmp_at + 4] = rel.to_bytes(4, "little", signed=True)
    rel = EPILOGUE_VA - (CAVE_VA + exit_e9_at + 5)
    c[exit_e9_at + 1:exit_e9_at + 5] = rel.to_bytes(4, "little", signed=True)

    # ---------------- tail stub ----------------
    t = bytearray()

    def temit(hexstr):
        t.extend(bytes.fromhex(hexstr))

    tail_loop_at = 0
    temit("83e07f")                   # and eax,0x7F            ; cell
    temit("8b15" + struct_pack_le32(NET_GLOBAL))   # mov edx,[0x68b698]  ; net obj
    temit("6bc838")                   # imul ecx,eax,0x38        ; cell*56
    temit(f"8dbc0a{struct_pack_le32(ACTIVE_BASE_OFF)}")   # lea edi,[edx+ecx+0x242D1]
    temit("46")                       # inc esi
    temit("6a0e")                     # push 0xE
    temit("59")                       # pop ecx
    temit("f3a5")                     # rep movsd                ; main copy
    temit("83ee38")                   # sub esi,0x38             ; rewind source
    temit("8b92" + struct_pack_le32(MIRROR_OFF))           # mov edx,[edx+0x25530]
    temit("8dbc0a" + struct_pack_le32(0xF2))               # lea edi,[edx+ecx+0xF2]
    temit("b10e")                     # mov cl,0xE               ; ecx was 0 after rep
    temit("f3a5")                     # rep movsd                ; mirror copy
    temit("4b")                       # dec ebx
    tloop_jne_at = len(t)
    temit("7500")                     # jne tail_loop (patched)
    # jmp cave exit (E9 rel32)
    t.extend(b"\xe9" + (0).to_bytes(4, "little", signed=True))
    tjmp_at = tloop_jne_at + 2 + 1

    t[tloop_jne_at + 1] = (tail_loop_at - (tloop_jne_at + 2)) & 0xFF
    rel = (CAVE_VA + exit_at) - (TAIL_VA + tjmp_at + 4)
    t[tjmp_at:tjmp_at + 4] = rel.to_bytes(4, "little", signed=True)

    return bytes(c), bytes(t)


def struct_pack_le32(v):
    return v.to_bytes(4, "little").hex()


def va_to_off(pe, va):
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(f"VA {va:#x} not mapped")


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, "rb").read())
    pe = pefile.PE(src, fast_load=True)

    gate_off = va_to_off(pe, GATE_VA)
    assert bytes(data[gate_off:gate_off + 6]) == GATE_ORIG, \
        f"gate bytes mismatch at {GATE_VA:#x}: {bytes(data[gate_off:gate_off+6]).hex()}"
    cave_off = va_to_off(pe, CAVE_VA)
    assert all(b == 0xCC for b in data[cave_off:cave_off + CAVE_LEN]), "cave not int3"
    tail_off = va_to_off(pe, TAIL_VA)
    assert all(b == 0x00 for b in data[tail_off:tail_off + TAIL_LEN]), \
        f"tail slack at {TAIL_VA:#x} is not {TAIL_LEN} zero bytes"

    cave, tail = build_stubs()
    assert len(cave) <= CAVE_LEN, f"cave stub too big: {len(cave)} > {CAVE_LEN}"
    assert len(tail) <= TAIL_LEN, f"tail stub too big: {len(tail)} > {TAIL_LEN}"

    # 1) retarget the gate's jne to the cave stub (keep it conditional!)
    new_rel = CAVE_VA - (GATE_VA + 6)
    data[gate_off:gate_off + 6] = bytes([0x0F, 0x85]) + new_rel.to_bytes(4, "little", signed=True)
    # 2) cave stub
    data[cave_off:cave_off + len(cave)] = cave
    # 3) tail stub
    data[tail_off:tail_off + len(tail)] = tail

    open(dst, "wb").write(bytes(data))
    md5a = hashlib.md5(open(src, "rb").read()).hexdigest()
    md5b = hashlib.md5(open(dst, "rb").read()).hexdigest()
    print(f"CP1b patched OK: {src} -> {dst}")
    print(f"  gate 0x40fa43: jne 0x40fb1e -> jne 0x{CAVE_VA:x}")
    print(f"  cave stub 0x{CAVE_VA:x} ({len(cave)}/{CAVE_LEN} B) — box loop + exit")
    print(f"  tail stub 0x{TAIL_VA:x} ({len(tail)}/{TAIL_LEN} B) — active branch (main+mirror)")
    print(f"  MD5 before: {md5a}")
    print(f"  MD5 after : {md5b}")
    print(f"  >>> approve this MD5 on the server: ./servidor.ps1 approve-fingerprint {md5b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
