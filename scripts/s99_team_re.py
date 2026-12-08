#!/usr/bin/env python3
"""S99: TEAM SYSTEM RE — why hitting a teamless creature crashes.
Binary truth: entitiesmp.dll v48 (aaae85aa), engine.dll, rix.exe stock.
Goal: find the team field offset in CMovableEntity/CNpcBase, how retail
SummonCreature/ESpawnNpc assigns it, and what IsEnemy reads."""
import sys
import capstone
import pefile

data = b''

def rva2off_sections(path):
    pe = pefile.PE(path, fast_load=True)
    secs = []
    for s in pe.sections:
        secs.append((s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.Name.decode().rstrip('\x00')))
    return secs, pe.OPTIONAL_HEADER.ImageBase

def va2off(va, secs, base):
    rva = va - base
    for (srva, vsz, raw, name) in secs:
        if srva <= rva < srva + max(vsz, 0x1000):
            off = raw + (rva - srva)
            if off < len(data):
                return off
    return None

def dis(path, va, length=220, base=None, label=''):
    global data
    data = open(path, 'rb').read()
    secs, ib = rva2off_sections(path)
    if base is None:
        base = ib
    off = va2off(va, secs, base)
    if off is None:
        print(f'!! {label} VA {hex(va)} not mapped')
        return
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    code = data[off:off+length]
    print(f'===== {label} VA {hex(va)} (file {hex(off)}) =====')
    for ins in md.disasm(code, va):
        print(f'{ins.address:08X}  {ins.mnemonic:8s} {ins.op_str}')
    print()

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'isenemy'):
        dis(EMU := '/home/z/my-project/repo/entitiesmp.dll', 0x3533d9f0, 160, label='IsEnemy@entitiesmp')
    if which in ('all', 'summon'):
        dis('/home/z/my-project/repo/entitiesmp.dll', 0x35165c30, 420, label='SummonCreature@CNpcBase')
    if which in ('all', 'spawnnpc_evt'):
        dis('/home/z/my-project/repo/entitiesmp.dll', 0x3515dae0, 160, label='ESpawnNpc ctor')
    if which in ('all', 'mgolem'):
        dis('/home/z/my-project/repo/engine.dll', 0x36125f80, 320, label='CreateMasterGolem@CSessionState')
