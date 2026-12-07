#!/usr/bin/env python3
"""S89o — For each 0x45F710 caller, disasm the preceding window and find
which opcode constant it writes (any encoding: mov reg,imm / mov word,dword
store / push). Build the full caller->opcode map. Print opcode 34 hits."""
import pefile, struct
from capstone import *

PE = "/home/z/my-project/repo/work/s89/rix.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.decode().rstrip('\x00'), s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData)
        for s in pe.sections]
data = open(PE, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - base
    for n, r, vs, pr, sz in secs:
        if r <= rva < r + max(vs, sz):
            return pr + (rva - r)
    return None

text = [s for s in secs if s[0] == '.text'][0]
tdata = data[text[3]:text[3] + text[4]]
tva = base + text[1]

callers = []
for i in range(len(tdata) - 5):
    if tdata[i] == 0xE8:
        rel = struct.unpack('<i', tdata[i + 1:i + 5])[0]
        if tva + i + 5 + rel == 0x45F710:
            callers.append(tva + i)

def find_func_start(va, maxback=0x3000):
    off = va2off(va)
    for back in range(0, maxback):
        o = off - back
        if o < 1:
            break
        if data[o - 1] == 0xCC and data[o] != 0xCC:
            return va - back
    return None

# window = from enclosing function start (capped 0x400) to the call
from collections import defaultdict
fn_ops = defaultdict(set)
fn_calls = defaultdict(list)
for c in callers:
    fs = find_func_start(c)
    if not fs:
        fs = c - 0x150
    key = fs
    fn_calls[key].append(c)
    off = va2off(fs)
    end = va2off(c)
    # disasm linearly; note instructions writing imm constants <= 400
    try:
        for ins in md.disasm(data[off:end], fs):
            s = ins.op_str
            # immediates like '0x22' at end of operand string
            for part in s.split(','):
                part = part.strip()
                if part.startswith('0x') and len(part) <= 6:
                    try:
                        v = int(part, 16)
                    except ValueError:
                        continue
                    if 0 < v <= 400 and ins.mnemonic in (
                            'mov', 'push', 'cmp', 'sub', 'add'):
                        fn_ops[key].add(v)
    except Exception:
        pass

print("=== functions calling 0x45F710 with their immediates (<=400) ===")
known = {34: 'ChannelChat', 22: 'Whisper', 71: 'FieldChat', 5: 'AdminNotice',
         3: 'GmServerOpenClose', 8: 'GmSetVars', 9: 'GmQueryEntry',
         10: 'GmGetVars', 11: 'GmSetClientMd5', 100: 'GmOperation',
         12: 'Login', 15: 'KeepAlive', 54: 'FieldList', 56: 'FieldEnter',
         57: 'FieldQuickEnter', 58: 'FieldExit', 59: 'FieldCreate',
         61: 'weapon change', 62: 'change team', 63: 'close', 64: 'kick',
         65: 'change rule', 66: 'slot status', 67: 'game start',
         69: 'game enter', 70: 'game exit', 110: 'potion'}
for fs in sorted(fn_ops):
    ops = sorted(fn_ops[fs])
    tags = [known.get(o, '') for o in ops]
    tagstr = ' '.join('OP%d=%s' % (o, t) for o, t in zip(ops, tags) if t)
    print("fn ~0x%08X calls=%d imms=%s %s" %
          (fs, len(fn_calls[fs]), ops, tagstr))
