#!/usr/bin/env python3
"""S85f — the Buddy2 entry block, the per-pair verdict fn 0x43AB60, the
verdict finalization 0x43E930..0x43EA10, the real file hasher 0x438820,
the transform 0x43E4B0 (full), and function starts inside 0x43F2B0..0x43EA10."""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

R = "/home/z/my-project/repo"
BASE = 0x400000
data = open(f"{R}/rix.exe", "rb").read()
pe = pefile.PE(f"{R}/rix.exe")
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

iat = {}
for entry in pe.DIRECTORY_ENTRY_IMPORT:
    dll = entry.dll.decode()
    for imp in entry.imports:
        nm = imp.name.decode() if imp.name else f"ORD{imp.ordinal}"
        iat[imp.address] = f"{dll}!{nm}"

def rva_str(rva):
    end = data.find(b"\x00", rva)
    if end < 0: end = rva + 64
    return data[rva:end].decode(errors="replace")

def dis(off, length, title, mark=()):
    print(f"\n=== {title} ===")
    pos = 0
    while pos < length:
        got = 0
        for insn in md.disasm(data[off+pos:off+length], BASE+off+pos):
            ann = ""
            if insn.mnemonic in ("call", "jmp") and "dword ptr [0x" in insn.op_str:
                try:
                    va = int(insn.op_str.split("[")[1].rstrip("]"), 16)
                    if va in iat: ann = f"   ; {iat[va]}"
                except Exception: pass
            for tok in insn.op_str.replace(",", " ").split():
                if tok.startswith("0x"):
                    try:
                        v = int(tok, 16)
                        if 0x601000 <= v < 0x601760:
                            s = rva_str(v - BASE)
                            if s and len(s) >= 3 and all(32 <= ord(c) < 127 for c in s[:44]):
                                ann += f'   ; "{s[:44]}"'
                    except Exception: pass
            m = " <<<" if any(abs(insn.address - x) < 6 for x in mark) else ""
            print(f"  0x{insn.address:08X}  {insn.bytes.hex():<16} {insn.mnemonic:<7} {insn.op_str}{ann}{m}")
            got += insn.size
        if got == 0: pos += 1
        else: pos += got

# 0) correct table entry VAs: recompute from the raw table
print("=== table entry layout (correct VAs) ===")
tbl = data[0x201274:0x201720]
off = 0
while off < len(tbl) - 0x30:
    # hash pattern: 32 hex chars followed by 4 zeros then "Bin\..." or name
    seg = tbl[off:off+32]
    if len(seg) == 32 and all(c in b"0123456789ABCDEF" for c in seg):
        h = seg.decode()
        p_off = off + 32
        # skip zeros
        while p_off < len(tbl) and tbl[p_off] == 0:
            p_off += 1
        end = tbl.find(b"\x00", p_off)
        if end < 0: break
        path = tbl[p_off:end].decode(errors="replace")
        print(f"  hash@VA 0x{BASE+0x201274+off:08X} = {h}  ->  path@VA 0x{BASE+0x201274+p_off:08X} = {path!r}")
        off = end + 1
    else:
        off += 1

# 1) xrefs to the REAL Buddy2 path/hash VAs
for va, lbl in [(0x601390, "PATH Bin\\Buddy2.dll"), (0x60136C, "HASH A03A9A44...")]:
    pat = struct.pack("<I", va)
    text = data[0x1000:0x1FD600]
    start = 0
    print(f"\n=== xrefs to {lbl} (0x{va:08X}) ===")
    while True:
        i = text.find(pat, start)
        if i < 0: break
        print(f"  code 0x{BASE+0x1000+i:08X}")
        start = i + 1

# 2) function starts between 0x43F2B0 and 0x43EA10 (E8/E9 targets)
print("\n=== E8/E9 call targets inside (0x43F2B0, 0x43EA10) ===")
targets = set()
for i in range(len(text) - 5):
    if text[i] in (0xE8, 0xE9):
        rel = struct.unpack("<i", text[i+1:i+5])[0]
        tgt = BASE + 0x1000 + i + 5 + rel
        if 0x43F2B1 <= tgt < 0x43EA10:
            targets.add(tgt)
for t in sorted(targets):
    print(f"  function start ~0x{t:08X}")

# 3) the Buddy2 block (between the amp11lib group ~0x43F543 and BugTrap ~0x43F7D4)
dis(0x3F5F0, 0x200, "BUDDY2 ENTRY BLOCK 0x43F5F0..0x43F7F0 (guess window)")

# 4) verdict finalization
dis(0x3E930, 0xE0, "VERDICT FINAL 0x43E930..0x43EA10")

# 5) per-pair fn
dis(0x3AB60, 0xC0, "fn 0x43AB60 (per-pair verdict fn)")
