#!/usr/bin/env python3
"""
rix.exe patch CP1 — "model-only 0xE7 path" for Rakion v925 client.

WHAT IT DOES (one sentence): makes the client accept the storage-box snapshot
(op 231 / 0xE7) at ANY menu state by writing ONLY the inventory data model
(net-embedded records) when the current screen is not an inventory-ish UI,
so the server can synchronize the character at login/char-select WITHOUT
opening the storage room (no flash, no "Move Item. Not Inventory" modal).

BACKGROUND (RE facts, session S12 — see CACHE.md §6.8):
- Real lobby dispatch: router 0x46f850; ops 13..360 jump table 0x470930.
- op 231 (0xE7) handler 0x46ca60 parses {u8 count, records[57B]} and calls
  net-object vmethod [vtable+0x53c] = sink 0x40fa10.
- The sink 0x40fa10 gate: state [menu+4] in {0x19,0x1A,0x1B,0x1D,0x1E,0x21}
  → full body (model writes at model+0x92+slot*56 + inventory UI updates);
  otherwise RETURN — the whole snapshot is dropped (this is why items only
  load while an inventory-ish screen is current).
- CP1: the "otherwise" branch now runs a stub that writes the model records
  ONLY (no UI derefs — safe at char-select state 0x17 / lobby state 0x00 /
  any transition state), then jumps to the sink epilogue.

PATCH:
1. 0x40fa43: `jne 0x40fb1e` (0F 85 D5 01 00 00) → `jne <stub>` (rel32 edit,
   4 bytes) — inventory-ish states keep the ORIGINAL full path (unchanged).
2. Cave at 0x4ebef1 (79 int3 bytes verified) gets the 49-byte stub.

The patched rix.exe must be approved on the server (approve-fingerprint /
config/huellas-v925.txt) because its MD5 changes (EnforceMD5).

Usage:
  python3 rix_patch_cp1.py <in-rix.exe> <out-rix.exe> [--restore-none]
Exit code 0 = patched + verified. Prints before/after MD5.
"""
import hashlib
import sys

import pefile  # noqa: F401  (kept: environment carries it; not strictly needed)

GATE_VA = 0x40FA43
GATE_ORIG = bytes.fromhex("0f85d5000000")     # jne 0x40fb1e
EPILOGUE_VA = 0x40FB1E                         # sink epilogue (mov esp,ebp; pop ebp; ret 4)
CAVE_VA = 0x4EBEF1
CAVE_LEN = 79

def build_stub() -> bytes:
    """Assemble the model-only stub with correct short-jump offsets."""
    # prologue: read struct, count, records array
    code = bytes.fromhex(
        "8b5508"                 # 0: mov edx, [ebp+8]
        "0fb61a"                 # 3: movzx ebx, byte [edx]      ; count
        "8b5201"                 # 6: mov edx, [edx+1]          ; records array
        "84db"                   # 9: test bl, bl
    )
    je_off = len(code)          # 11: je done (2 bytes)
    code += bytes([0x74, 0x00])  # placeholder
    code += bytes.fromhex("89d6")  # 13: mov esi, edx             ; esi = record cursor
    loop_start = len(code)      # 15
    loop = bytes.fromhex(
        "0fb606"                # movzx eax, byte [esi]          ; slot
        "8b7df0"                # mov edi, [ebp-0x10]           ; model object
        "89c1"                  # mov ecx, eax
        "6bc938"                # imul ecx, ecx, 0x38            ; slot*56
        "8dbc0f92000000"        # lea edi, [edi+ecx+0x92]        ; dest record
        "46"                    # inc esi                        ; source = record+1
        "b90e000000"            # mov ecx, 0x0e                 ; 14 dwords
        "f3a5"                  # rep movsd                      ; copy 56 bytes (esi += 56)
        "4b"                    # dec ebx
    )
    loop += bytes([0x75, 0x00])  # jne loop_start (placeholder)
    done = len(code) + len(loop)
    # patch the short jumps
    code = bytearray(code + loop)
    code[je_off + 1] = (done - (je_off + 2)) & 0xFF                                    # je -> done
    jne_end = loop_start + len(loop)                                                    # end of loop code
    code[jne_end - 1] = (loop_start - jne_end) & 0xFF                                   # jne -> loop_start
    body = bytes(code)
    tail = bytes([0xE9]) + (EPILOGUE_VA - (CAVE_VA + done + 5)).to_bytes(4, "little", signed=True)
    stub = body + tail
    return stub


def va_to_off(pe: "pefile.PE", va: int) -> int:
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    raise ValueError(f"VA {va:#x} not mapped")


def main() -> int:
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
    assert all(b == 0xCC for b in data[cave_off:cave_off + CAVE_LEN]), \
        f"cave at {CAVE_VA:#x} is not {CAVE_LEN} int3 bytes"
    stub = build_stub()
    assert len(stub) <= CAVE_LEN, f"stub too big: {len(stub)} > {CAVE_LEN}"

    # 1) retarget the gate's jne to the stub (keep conditional!)
    new_rel = CAVE_VA - (GATE_VA + 6)
    patched_gate = bytes([0x0F, 0x85]) + new_rel.to_bytes(4, "little", signed=True)
    data[gate_off:gate_off + 6] = patched_gate
    # 2) write the stub into the cave
    data[cave_off:cave_off + len(stub)] = stub

    open(dst, "wb").write(bytes(data))
    md5a = hashlib.md5(open(src, "rb").read()).hexdigest()
    md5b = hashlib.md5(open(dst, "rb").read()).hexdigest()
    print(f"CP1 patched OK: {src} -> {dst}")
    print(f"  gate 0x40fa43: jne 0x40fb1e -> jne 0x{CAVE_VA:x} (4 bytes changed)")
    print(f"  stub  written at 0x{CAVE_VA:x} ({len(stub)}/{CAVE_LEN} bytes)")
    print(f"  MD5 before: {md5a}")
    print(f"  MD5 after : {md5b}")
    print(f"  >>> approve this MD5 on the server: ./servidor.ps1 approve-fingerprint {md5b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
