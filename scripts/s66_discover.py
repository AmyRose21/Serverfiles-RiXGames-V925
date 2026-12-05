import sys, struct
src=open('scripts/v37_unicorn_battery.py').read().replace('main()\n','')
g={'__name__':'b'}
exec(src, g)
build=g['build']; SCRATCH=g['SCRATCH']
import pefile
pe=pefile.PE(data=open('work/s66/entitiesmp_v37.dll','rb').read())
iatnames={}
for e in pe.DIRECTORY_ENTRY_IMPORT:
    for imp in e.imports:
        if imp.address: iatnames[imp.address]=imp.name.decode() if imp.name else '#'+str(imp.ordinal)
mu, base, real_slot68, env = build(0x35000000)
boss_vt, npc_vt, ent_boss, ent_att, RET0 = env
di = SCRATCH + 0x20000
mu.mem_write(di, b'\x00'*0x80)
mu.mem_write(di+2, struct.pack('<H',100)); mu.mem_write(di+4, struct.pack('<H',50))
mu.mem_write(di+0x50, struct.pack('<I',0x72))
for o in (0xc,0x10,0x14): mu.mem_write(di+o, struct.pack('<f',1.0))
STACK=SCRATCH+0x700000; RETADDR=SCRATCH+0x780000
mu.mem_write(STACK, b'\x00'*0x2000)
mu.mem_write(RETADDR, b'\xf4\xc3')
sp=STACK+0x1000-12
mu.mem_write(sp+0, struct.pack('<I',RETADDR)); mu.mem_write(sp+4,struct.pack('<I',di)); mu.mem_write(sp+8,struct.pack('<I',ent_att))
from unicorn import *
from unicorn.x86_const import *
mu.reg_write(UC_X86_REG_ECX, ent_boss); mu.reg_write(UC_X86_REG_ESP, sp)
unmocked_seen=set()
def is_mocked(slotva):
    v=struct.unpack('<I', mu.mem_read(slotva,4))[0]
    return 0x50000000 <= v < 0x50100000
def mem_hook(uc, access, address, size, value, ud):
    if 0x354be000 <= address < 0x354bf030 and (address & 3)==0:
        if not is_mocked(address): unmocked_seen.add(address)
mu.hook_add(UC_HOOK_MEM_READ, mem_hook, begin=0x354be000, end=0x354bf030)
try:
    mu.emu_start(real_slot68, RETADDR, timeout=30*1000000)
    print('RETURNED OK')
except UcError as e:
    print('ERR', e, 'pc', hex(mu.reg_read(UC_X86_REG_EIP)))
for s in sorted(unmocked_seen): print(f'  UNMOCKED [{s:#x}] {iatnames.get(s)}')
