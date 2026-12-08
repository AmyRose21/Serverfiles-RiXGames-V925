#!/usr/bin/env python3
"""S99a: team-system disassembly — IsRedTeam/IsBlueTeam/IsGrayTeam/IsZombieTeam
(entitiesmp.dll v48, MD5 aaae85aa3b820bea6f2dee361bf915b5).
Goal: find the TEAM storage on CMovableEntity + every reader/writer."""
import pefile, capstone, sys

DLL = '/home/z/my-project/repo/entitiesmp.dll'
pe = pefile.PE(DLL, fast_load=True)
img = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.VirtualAddress, s.Misc_VirtualSize, s.Name.decode().strip('\0')) for s in pe.sections]
data = open(DLL, 'rb').read()

def va2off(va):
    rva = va - img
    for r, vs, nm in secs:
        if r <= rva < r + vs:
            raw = None
            for s in pe.sections:
                if s.VirtualAddress == r:
                    raw = s.PointerToRawData
            return raw + (rva - r)
    return None

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def dis(va, n=80, label=''):
    print('=' * 70)
    print(f'{label} @ VA {hex(img + va)}')
    print('=' * 70)
    off = va2off(img + va)
    code = data[off:off + 400]
    count = 0
    for ins in md.disasm(code, img + va):
        print(f'  {ins.address:08X}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}')
        count += 1
        if ins.mnemonic in ('ret',) or (ins.mnemonic == 'jmp' and not ins.op_str.startswith('dword')):
            break
        if count >= n:
            break

# Team predicate functions (RVAs from exports)
dis(0x33d950, 30, 'IsRedTeam(CMovableEntity*)')
dis(0x33d980, 30, 'IsBlueTeam(CMovableEntity*)')
dis(0x33d9c0, 30, 'IsGrayTeam(CMovableEntity*)')
dis(0x343ca0, 30, 'IsZombieTeam(CMovableEntity*)')
dis(0x33d970, 30, 'IsRedTeam(uint slot)')
dis(0x33d9a0, 30, 'IsBlueTeam(uint slot)')
