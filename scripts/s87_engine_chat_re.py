#!/usr/bin/env python3
"""S87 — engine.dll chat-path RE.

Goal: explain why RiXGM 1.2-fase2 'send-chat ok' lines never show in the
in-game chat window (user report: 'aparece en el log pero no en el juego').

Facts feeding this:
  * server Op_FieldChat (opcode 71) = BroadcastField(71, [seat, text]) with
    NO 'except' -> the sender IS included in the broadcast. So a visible
    line needs only: client really SENDS the packet (server echoes it back).
  * client real calls captured by our hook: flag=1 (user chat AND the golem
    event line 'Let's move to our territory...').
  * our synthesized calls used flag=0 -> logged 'ok' but invisible.

This script:
  1. dumps every engine.dll export matching chat/session/printer keywords,
  2. disassembles CNet::SendChatDataInGame in full (flag semantics!),
  3. disassembles CSessionState::PrintChatMessage (local-display candidate).
"""
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ENG = "/home/z/my-project/repo/engine.dll"

pe = pefile.PE(ENG)
base = pe.OPTIONAL_HEADER.ImageBase
print(f"engine.dll image base = 0x{base:08X}")

# ---- 1. export table -----------------------------------------------------
exports = {}
if hasattr(pe, "DIRECTORY_ENTRY_EXPORT"):
    for exp in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if exp.name:
            exports[exp.address] = exp.name.decode(errors="replace")

rva_by_name = {n: r for r, n in exports.items()}
name_by_rva = {r: n for n, r in rva_by_name.items()}


def show(pat):
    hits = sorted((r, n) for r, n in exports.items() if pat.lower() in n.lower())
    for r, n in hits:
        print(f"  0x{r:06X}  {n}")
    return hits


print("\n== exports: chat ==")
chat_syms = show("chat")
print("\n== exports: Print ==")
print_syms = show("print")
print("\n== exports: SessionState ==")
sess_syms = show("sessionstate")

# ---- 2. disassembly helper ----------------------------------------------
md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

data = open(ENG, "rb").read()


def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - s.VirtualAddress)
    return None


def disasm(name, max_insn=260, max_bytes=1600):
    rva = rva_by_name.get(name)
    if rva is None:
        print(f"\n### {name}: NOT EXPORTED")
        return
    off = rva2off(rva)
    print(f"\n### {name}  RVA=0x{rva:06X} VA=0x{base + rva:08X}")
    code = data[off:off + max_bytes]
    count = 0
    for ins in md.disasm(code, base + rva):
        tgt = ""
        if ins.mnemonic in ("call", "jmp") and ins.op_str.startswith("0x"):
            try:
                t = int(ins.op_str, 16) - base
                if t in name_by_rva:
                    tgt = f"   ; {name_by_rva[t]}"
            except ValueError:
                pass
        print(f"  0x{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}{tgt}")
        count += 1
        if ins.mnemonic == "ret" and count > 4:
            # keep going a bit past first ret to catch branches, stop at budget
            pass
        if count >= max_insn:
            print("  ... (budget reached)")
            break


disasm("?SendChatDataInGame@CNet@@QAEXPADH@Z")

# exact PrintChatMessage mangled name: find it case-insensitively
pcm = next((n for n in exports.values()
            if "PrintChatMessage" in n and "CSessionState" in n), None)
if pcm:
    disasm(pcm)
else:
    print("\n### no CSessionState::PrintChatMessage export found; candidates:")
    for r, n in sorted(exports.items()):
        if "print" in n.lower() and "chat" in n.lower():
            print(f"  0x{r:06X}  {n}")
