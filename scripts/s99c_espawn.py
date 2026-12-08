#!/usr/bin/env python3
"""S99c: disassemble around key +0x26C sites + find ESpawnNpc handler."""
import capstone
import pefile

PATH = '/home/z/my-project/repo/entitiesmp.dll'
data = open(PATH, 'rb').read()
pe = pefile.PE(PATH, fast_load=True)
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().rstrip('\x00')) for s in pe.sections]
BASE = pe.OPTIONAL_HEADER.ImageBase

def va2off(va):
    rva = va - BASE
    for (srva, vsz, raw, name) in secs:
        if srva <= rva < srva + max(vsz, 0x1000):
            return raw + (rva - srva)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def dis_at(va, back=0x40, fwd=0x80, label=''):
    """disassemble a window around va (raw linear disasm from va-back)"""
    off = va2off(va - back)
    code = data[off:off + back + fwd]
    print(f'===== {label} (window @ {hex(va)}) =====')
    for ins in md.disasm(code, va - back):
        mark = ' <<<' if ins.address == va else ''
        print(f'{ins.address:08X}  {ins.mnemonic:8s} {ins.op_str}{mark}')
    print()

def find_pattern(pattern, base_va, region='text'):
    res = []
    for (srva, vsz, raw, name) in secs:
        if name != '.text':
            continue
        seg = data[raw:raw + vsz]
        i = 0
        while True:
            i = seg.find(pattern, i)
            if i < 0:
                break
            res.append(base_va + srva + i)
            i += 1
    return res

if __name__ == '__main__':
    # 1. the function right after SummonCreature (0x35165e90) — owner/team reads
    dis_at(0x35165f07, back=0x60, fwd=0x80, label='post-Summon fn 0x35165E90 (owner team copy?)')
    # 2. the DEREG region
    dis_at(0x3515eb34, back=0x40, fwd=0x60, label='DEREG region 0x3515EB3C')
    # 3. find ESpawnNpc event id 0x044D000A immediates
    for pat, lbl in [
        (bytes([0x68, 0x0A, 0x00, 0x4D, 0x04]), 'push 0x044D000A'),
        (bytes([0x3D, 0x0A, 0x00, 0x4D, 0x04]), 'cmp eax,0x044D000A'),
        (bytes([0x81, 0xF8, 0x0A, 0x00, 0x4D, 0x04]), 'cmp eax,0x044D000A(81)'),
    ]:
        sites = find_pattern(pat, BASE)
        print(f'{lbl}: {len(sites)} sites: ' + ' '.join(hex(s) for s in sites))
    print()
    # 4. find cmp with 0x044D000A via 0x81 /r variants: 81 F8-FF
    for b in range(0xF8, 0x100):
        pat = bytes([0x81, b, 0x0A, 0x00, 0x4D, 0x04])
        sites = find_pattern(pat, BASE)
        if sites:
            print(f'cmp r32,0x044D000A (81 {b:02X}): ' + ' '.join(hex(s) for s in sites))
