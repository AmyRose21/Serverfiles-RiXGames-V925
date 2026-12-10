#!/usr/bin/env python3
"""
S110 — Extract the FULL runtime property descriptors from the 1085 originals
(the user's upload) by statically parsing the ECC-generated array builders,
WITH register-value tracking (the builders preload regs: xor r,r=0; mov r,imm).

Output: scripts/s110_props.json  — the v60 build input.
"""
import pefile, json, re
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/upload/entitiesmp.dll'
BASE = 0x35000000
pe = pefile.PE(DLL, fast_load=True)
data = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

BUILDERS = {
    'npcbase': (0x572D70, 125, 0x3577EF08),   # start ~before the first block
    'base':    (0x575130, 7,   0x35780C08),
}

def rd32(va):
    o = pe.get_offset_from_rva(va - BASE)
    import struct
    return struct.unpack_from('<I', data, o)[0]

def cstr(va):
    o = pe.get_offset_from_rva(va - BASE)
    e = data.find(b'\0', o)
    return data[o:e].decode('latin1')

out = {}
for name, (start_rva, expected_n, first_entry) in BUILDERS.items():
    i = pe.get_offset_from_rva(start_rva)
    regs = {}          # reg name -> int value (None = unknown)
    push_vals = []
    entries = []
    guard = expected_n * 0x60 + 0x200
    stop = i + guard
    while i < stop:
        rva = pe.get_rva_from_offset(i)
        ins = next(md.disasm(data[i:i+16], rva), None)
        if ins is None:
            i += 1
            continue
        m = ins.mnemonic
        op = ins.op_str
        if m == 'push':
            if op in ('eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp'):
                push_vals.append(regs.get(op, 'UNK'))
            else:
                mm = re.fullmatch(r'(?:0x([0-9a-fA-F]+)|(\d+))', op)
                if mm:
                    push_vals.append(int(mm.group(1), 16) if mm.group(1) else int(mm.group(2)))
                elif op.startswith('dword ptr [0x'):
                    va = int(re.search(r'0x([0-9a-fA-F]+)', op).group(1), 16)
                    push_vals.append(rd32(va))
                else:
                    push_vals.append('UNK:' + op)
            i += ins.size
            continue
        # THE DEST-FLUSH MARKER: mov ecx, imm32 followed by call [ctor]
        if (m == 'mov') and re.fullmatch(r'ecx, 0x[0-9a-fA-F]+', op):
            dest = int(op.split(', ')[1], 16)
            i += ins.size
            nxt = next(md.disasm(data[i:i+12], pe.get_rva_from_offset(i)), None)
            if nxt and nxt.mnemonic == 'call' and '0x3559b224' in nxt.op_str:
                a = push_vals[:]
                a.reverse()
                entries.append({'entry_va': dest, 'args': a})
                push_vals = []
                i += nxt.size
                continue
            continue
        if m == 'xor' and re.fullmatch(r'(e[a-d]x|esi|edi|ebx|ebp), \1', op):
            regs[op.split(',')[0]] = 0
            i += ins.size
            continue
        if m == 'mov':
            mm = re.fullmatch(r'(e[a-d]x|esi|edi|ebx|ebp), 0x([0-9a-fA-F]+)', op)
            if mm:
                regs[mm.group(1)] = int(mm.group(2), 16)
            else:
                mm2 = re.fullmatch(r'(e[a-d]x|esi|edi|ebx|ebp), (.+)', op)
                if mm2 and mm2.group(2) in regs:
                    regs[mm2.group(1)] = regs[mm2.group(2)]
                elif mm2:
                    regs.pop(mm2.group(1), None)
            i += ins.size
            continue
        if m == 'ret':
            if len(entries) >= expected_n:
                break
        i += ins.size

    out[name] = entries
    print(f'== {name}: {len(entries)} entries (expected {expected_n})')
    bad = 0
    for e in entries:
        a = e['args']
        if len(a) != 8 or any(v == 'UNK' or isinstance(v, str) for v in a):
            bad += 1
            print('  BAD:', hex(e['entry_va']), a)
    print(f'  bad: {bad}')
    for e in entries[:6] + entries[-3:]:
        a = e['args']
        try:
            nm = cstr(a[4]) if a[4] else ''
        except Exception:
            nm = '<oob>'
        print(f"   0x{e['entry_va']:08X} type={a[0]:<3} enum=0x{a[1]:08X} id=0x{a[2]:06X} off=0x{a[3]:04X} name={nm!r} a6={a[5]} a7={a[6]} a8={a[7]}")
    print()

json.dump(out, open('/home/z/my-project/scripts/s110_props.json', 'w'), indent=1)
print('saved -> scripts/s110_props.json')
