#!/usr/bin/env python3
"""
v13 — HITBOX VERTICAL DEL ANGEL (la espada alcanza a los del aire).

USER REPORT: "la hitbox solo esta cuando la espada impacta al suelo pero la
propia espada el modelo no tiene hitbox y no puede golpear a los del aire".

ROOT CAUSE (disasm): FireOrHit_01 (0x172ee0) y FireOrHit_13 (0x1730b0) hacen:
    CollisionDist(this, enemy) <= [this+0x580]        (3D — INCLUYE la altura)
    && CanAttackEnemy(this, enemy, Cos(30))           (0x170300)
CanAttackEnemy -> IsInPlaneFrustum(enemy, 0.866) = CONO de 30 alrededor del
heading del angel. Un enemigo VOLADOR sobre la cabeza queda a 60-90 del eje
de mirada -> FUERA del cono -> el golpe NUNCA cae aunque la distancia 3D
sobra. (El 'hitbox al suelo' que ve el usuario = los FireOrHit con angulo
estrecho que solo conectan con enemigos pegados al plano.)

FIX (v13, slot-gated como el veneno v11):
  Stub en .exp2 0x9a9800 (VA 0x359a9800): CanAttackEnemyWide
  (this=ecx, enemy=[esp+4] tras ret, cosf=[esp+8] tras ret):
    - si [this+0x38ac] != 156 (no es el angel Exp): pop esi; jmp
      CNpcBase::CanAttackEnemy 0x170300 (tail-jmp rel32, pila ya compatible,
      comportamiento retail intacto).
    - si es el angel Exp (slot 156):
        wide = IsInPlaneFrustum(this, enemy, 0.0)  (0x16f800 — cos 0 = acepta
              hasta 90 del eje frontal: todo enemigo en rango 3D del hemisferio
              frontal, INCLUSO MUY ARRIBA)
        si wide && IsVisibleCheckAll(this, enemy) (0x166880): eax=1, si no eax=0
      ret 8 (callee cleanup, igual que la original 0x17030c 'ret 8').
  Los DOS call sites (FireOrHit_01 0x172f7b, FireOrHit_13 0x173114) pasan de
  'call 0x170300' a 'call 0x359a9800' (rel32, inmune a ASLR; .reloc intacto).

Resultado: la espada conecta con enemigos del AIRE dentro del rango de golpe
(18 = boss) siempre que esten en el hemisferio frontal y con linea de vision
— sin tocar a NINGUNA otra criatura del juego.

Esp math (verificado a mano arriba):
 entry: [esp]=ret, [esp+4]=enemy, [esp+8]=cosf, ecx=this
 push esi                 -> [0]=esi [4]=ret [8]=enemy [c]=cosf
 push 0                   -> [0]=0.0 [4]=esi [8]=ret [c]=enemy [10]=cosf
 push [esp+0xc] (enemy)   -> [0]=enemy [4]=0.0 [8]=esi [c]=ret [10]=enemy [14]=cosf
 mov ecx,esi; call FRUSTUM (thiscall, callee ret 8) -> vuelve a [0]=esi [4]=ret [8]=enemy [c]=cosf
 test eax; je fail
 push [esp+8] (enemy)     -> [0]=enemy [4]=esi [8]=ret [c]=cosf
 mov ecx,esi; call VISIBLE (ret 4)   -> [0]=esi [4]=ret [8]=enemy [c]=cosf
 pop esi; ret 8
"""
import struct, hashlib, shutil, os
import pefile

DLL = 'entitiesmp.dll'
shutil.copy(DLL, 'entitiesmp.dll.v12bak')
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL, fast_load=False)
IB = pe.OPTIONAL_HEADER.ImageBase

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None

STUB_RVA  = 0x9a9800
ORIG_FN   = 0x170300      # CNpcBase::CanAttackEnemy
FRUSTUM   = 0x16f800      # CNpcBase::IsInPlaneFrustum(this, enemy, float)
VISIBLE   = 0x166880      # CNpcBase::IsVisibleCheckAll(this, enemy)
CALLSITES = [0x172f7b, 0x173114]

def rel32(from_rva, to_rva, after_instr_len):
    # displacement measured from END of the instruction
    return struct.pack('<i', to_rva - (from_rva + after_instr_len))

# ---- build stub -----------------------------------------------------------
buf = bytearray()
fix = {}   # name -> (offset_in_buf, target_rva, kind)

buf += b'\x56'                                   # push esi
buf += b'\x8b\xf1'                               # mov esi, ecx
# gate: [esi+0x38ac] == 156 ?
buf += b'\x81\xbe\xac\x38\x00\x00' + struct.pack('<i', 156)   # cmp dword [esi+0x38ac], 156
jne_off = len(buf)
buf += b'\x0f\x85\x00\x00\x00\x00'              # jne rel32 -> original_path
# --- wide path (angel) ---
buf += b'\x6a\x00'                               # push 0 (0.0f threshold)
buf += b'\xff\x74\x24\x0c'                       # push [esp+0xc] = enemy
buf += b'\x8b\xce'                               # mov ecx, esi
call1_off = len(buf)
buf += b'\xe8\x00\x00\x00\x00'                   # call FRUSTUM
buf += b'\x85\xc0'                               # test eax, eax
je_off = len(buf)
buf += b'\x0f\x84\x00\x00\x00\x00'              # je -> fail
buf += b'\xff\x74\x24\x08'                       # push [esp+8] = enemy
buf += b'\x8b\xce'                               # mov ecx, esi
call2_off = len(buf)
buf += b'\xe8\x00\x00\x00\x00'                   # call VISIBLE
buf += b'\x5e'                                   # pop esi
buf += b'\xc2\x08\x00'                           # ret 8   (eax = VISIBLE result)
fail_off = len(buf)
buf += b'\x31\xc0'                               # xor eax, eax
buf += b'\x5e'                                   # pop esi
buf += b'\xc2\x08\x00'                           # ret 8
orig_off = len(buf)
buf += b'\x5e'                                   # pop esi
jmp_off = len(buf)
buf += b'\xe9\x00\x00\x00\x00'                   # jmp ORIG_FN

# patch branches (disp starts at +2 for 0f85/0f84 six-byte forms, +1 for e8/e9)
buf[jne_off+2:jne_off+6] = struct.pack('<i', orig_off - (jne_off + 6))
buf[je_off+2:je_off+6]   = struct.pack('<i', fail_off - (je_off + 6))
buf[call1_off+1:call1_off+5] = rel32(STUB_RVA + call1_off, FRUSTUM, 5)
buf[call2_off+1:call2_off+5] = rel32(STUB_RVA + call2_off, VISIBLE, 5)
buf[jmp_off+1:jmp_off+5]     = rel32(STUB_RVA + jmp_off, ORIG_FN, 5)

stub = bytes(buf)
assert len(stub) < 0x800, len(stub)
open('/tmp/stub_v13.bin', 'wb').write(stub)
print(f'stub {len(stub)} bytes at RVA {STUB_RVA:#x}:')
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)
for ins in md.disasm(stub, STUB_RVA):
    print(f'  {ins.address:08x}  {ins.mnemonic:<8s} {ins.op_str}')

# verify the two call sites contain the expected 'call rel32 -> 0x170300'
for cs in CALLSITES:
    o = rva2off(cs)
    exp_disp = struct.pack('<i', ORIG_FN - (cs + 5))
    got = bytes(data[o:o+5])
    assert got == b'\xe8' + exp_disp, (hex(cs), got.hex(), (b'\xe8'+exp_disp).hex())
print('call sites verified (both are call 0x170300)')

# ---- apply ----------------------------------------------------------------
so = rva2off(STUB_RVA)
assert data[so:so+len(stub)] == bytes(len(stub))   # target area must be zeros
data[so:so+len(stub)] = stub
for cs in CALLSITES:
    o = rva2off(cs)
    data[o:o+5] = b'\xe8' + rel32(cs, STUB_RVA, 5)   # call 0x359a9800
open(DLL, 'wb').write(bytes(data))
print('written. MD5:', hashlib.md5(bytes(data)).hexdigest())

# ---- re-verify the patched bytes -----------------------------------------
chk = open(DLL, 'rb').read()
for cs in CALLSITES:
    o = rva2off(cs)
    got = chk[o:o+5]
    want = b'\xe8' + rel32(cs, STUB_RVA, 5)
    assert got == want, (hex(cs), got.hex(), want.hex())
    # decode target
    disp = struct.unpack('<i', got[1:5])[0]
    print(f'  call site {cs:#x} -> {hex(cs+5+disp)}')
so = rva2off(STUB_RVA)
assert chk[so:so+len(stub)] == stub
print('patch applied + verified')
