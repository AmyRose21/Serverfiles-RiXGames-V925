#!/usr/bin/env python3
"""
v14 — HITBOX DE LAS ESPADAS DE LA HABILIDAD (la lluvia de espadas alcanza al aire).

USER REPORT: "me referia a la habilidad del angel. La que invoca unas espadas...
la hitbox solo esta cuando la espada impacta al suelo... no puede golpear a los
del aire."

ROOT CAUSE (disasm de la cadena completa):
  Attack_02 (0x1586b0) = la lluvia de espadas: por espada,
  CreateEntity(0x45f01) = CFreeFallModel (FreeFall.ecl) en pos = target +
  rand*4 horizontal + 7.5 ALTURA (cae vertical).
  La espada cae (Main slot73 0xfa650, estado [0x384]==1 -> tick 0xfa2e0):
    - cast ray Blade_Start->Blade_End: SOLO para en MUNDO (GetRenderType==4);
      las entidades NO la detienen.
    - al parar: DamageAround (0xf9fe0) = caja 3.0^3 centrada en el PUNTO DE
      PARADA (el suelo).
  => Enemigos volando (altura > 3 sobre el punto de impacto) quedan fuera de
     la caja: la espada "no tiene hitbox" mientras cae. EXACTO el reporte.

FIX (v14, slot-gated por OWNER):
  Hook del 'call 0xfa2e0' (Main estado-1, @0xfa6e8) -> stub .exp2 0x9a9900:
    latch [sword+0x3a4]!=0 -> retail.
    owner=[sword+0x364]; owner==0 o [owner+0x38ac]!=156 -> retail (las espadas
      de OTROS knights quedan 100% retail).
    nuestro angel: box 3.0^3 en la posicion ACTUAL de la espada ->
    FindEntitiesInRange -> si hay candidatos: DamageAround(x,y,z) + latch=1
    (una sola area-hit en vuelo por espada; el daño de suelo retail intacto).
    Si no hay nadie: sigue cayendo (reintenta por tick).
  CFreeFallModel solo lo usa la familia AngelKnight (spawners 0x1588a4 +
  XCU 0x4987a0/0x498809) — nadie más cambia.

Stack map del stub (ver offsets simulados en la sesión):
  B = esp tras 'sub esp,0x38':
    [B+0x00..0x18) box 24B | [B+0x18..0x28) container 16B zero
    [B+0x28/0x2c/0x30) x/y/z | [B+0x34) half(3.0f bits)
  FindEntitiesRange: push 0 -> cont=esp+0x1c ; push cont ; box=esp+0x08 ; push box ;
    ecx=sword ; call IAT (ret 0xC)
  count: lea ecx,[B+0x18]; call 0xb0a0 (eax=[ecx+8])
  DamageAround: sub esp,0x0c ; copy x,y,z desde [esp+0x34/0x38/0x3c] ; ecx=sword ;
    call 0xf9fe0 (ret 0xC)
  salida retail: add esp,0x38 ; mov ecx,esi ; pop ebx/edi/esi ; jmp 0xfa2e0
  (0xfa30f hace 'mov esi,ecx' -> ecx debe ser la espada).
"""
import struct, hashlib, shutil
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = 'entitiesmp.dll'
shutil.copy(DLL, 'entitiesmp.dll.v13bak')
data = bytearray(open(DLL, 'rb').read())
pe = pefile.PE(DLL, fast_load=False)

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return rva - s.VirtualAddress + s.PointerToRawData
    return None

STUB_RVA  = 0x9a9900
FALL_TICK = 0xfa2e0
DAMAGE_AR = 0xf9fe0
GETPLACE  = 0x354be070
FINDRANGE = 0x354be4b8
COUNT_FN  = 0xb0a0
CLEAR_FN  = 0x15b10
HOOKSITE  = 0xfa6e8

buf = bytearray()

# ---- prologue + gates ------------------------------------------------------
buf += b'\x56'                                        # push esi
buf += b'\x57'                                        # push edi
buf += b'\x53'                                        # push ebx
buf += b'\x8b\xf1'                                    # mov esi, ecx
buf += b'\x83\xbe\xa4\x03\x00\x00\x00'                # cmp [esi+0x3a4], 0
o_jlatch = len(buf); buf += b'\x0f\x85\x00\x00\x00\x00'   # jne retail
buf += b'\x8b\x86\x64\x03\x00\x00'                    # mov eax,[esi+0x364] (owner)
buf += b'\x85\xc0'                                    # test eax,eax
o_jnull  = len(buf); buf += b'\x0f\x84\x00\x00\x00\x00'   # je retail
buf += b'\x81\xb8\xac\x38\x00\x00\x9c\x00\x00\x00'    # cmp [eax+0x38ac],156
o_jslot  = len(buf); buf += b'\x0f\x85\x00\x00\x00\x00'   # jne retail

# ---- posicion actual -------------------------------------------------------
buf += b'\x8b\xce'                                    # mov ecx, esi
buf += b'\xff\x15' + struct.pack('<I', GETPLACE)      # call [GetPlacement]
buf += b'\x8b\x10'                                    # mov edx,[eax]   x
buf += b'\x8b\x48\x04'                                # mov ecx,[eax+4] y
buf += b'\x8b\x58\x08'                                # mov ebx,[eax+8] z
buf += b'\x8b\xbe\xb8\x03\x00\x00'                    # mov edi,[esi+0x3b8]

# ---- frame: box + container + temps ----------------------------------------
buf += b'\x81\xec\x38\x00\x00\x00'                    # sub esp,0x38   (B)
buf += b'\x89\x54\x24\x28'                            # [B+0x28]=x
buf += b'\x89\x4c\x24\x2c'                            # [B+0x2c]=y
buf += b'\x89\x5c\x24\x30'                            # [B+0x30]=z
buf += b'\x89\x7c\x24\x34'                            # [B+0x34]=half
for src, dst, op in [(0x28,0x00,'s'),(0x28,0x0c,'a'),
                     (0x2c,0x04,'s'),(0x2c,0x10,'a'),
                     (0x30,0x08,'s'),(0x30,0x14,'a')]:
    buf += b'\xd9\x44\x24' + bytes([src])              # fld [esp+src]
    buf += (b'\xd8\x64\x24\x34' if op=='s' else b'\xd8\x44\x24\x34')
    buf += b'\xd9\x5c\x24' + bytes([dst])              # fstp [esp+dst]
for i in range(4):                                     # container zero
    buf += b'\xc7\x44\x24' + bytes([0x18+i*4]) + struct.pack('<I', 0)

# ---- FindEntitiesInRange(this, box, cont, 0) --------------------------------
buf += b'\x6a\x00'                                    # push 0           (esp=B-4)
buf += b'\x8d\x44\x24\x1c'                            # lea eax,[esp+0x1c] = B+0x18 cont
buf += b'\x50'                                        # push eax         (esp=B-8)
buf += b'\x8d\x44\x24\x08'                            # lea eax,[esp+0x08] = B+0x00 box
buf += b'\x50'                                        # push eax         (esp=B-12)
buf += b'\x8b\xce'                                    # mov ecx, esi
buf += b'\xff\x15' + struct.pack('<I', FINDRANGE)     # call IAT (ret 0xC -> esp=B)
# count
buf += b'\x8d\x4c\x24\x18'                            # lea ecx,[esp+0x18] cont
o_call_count = len(buf); buf += b'\xe8\x00\x00\x00\x00'   # call COUNT_FN
buf += b'\x85\xc0'                                    # test eax,eax
o_jno   = len(buf); buf += b'\x0f\x8e\x00\x00\x00\x00'   # jle -> retail (sin victims)

# ---- DamageAround(x,y,z) ----------------------------------------------------
buf += b'\x81\xec\x0c\x00\x00\x00'                    # sub esp,0x0c  (esp=B-12)
buf += b'\x8b\x44\x24\x34'                            # mov eax,[esp+0x34]=B+0x28 x
buf += b'\x89\x04\x24'                                # mov [esp],eax
buf += b'\x8b\x44\x24\x38'                            # mov eax,[esp+0x38]=B+0x2c y
buf += b'\x89\x44\x24\x04'                            # mov [esp+4],eax
buf += b'\x8b\x44\x24\x3c'                            # mov eax,[esp+0x3c]=B+0x30 z
buf += b'\x89\x44\x24\x08'                            # mov [esp+8],eax
buf += b'\x8b\xce'                                    # mov ecx, esi
o_call_dm = len(buf); buf += b'\xe8\x00\x00\x00\x00'   # call DAMAGE_AR (ret 0xC -> B)
buf += b'\xc7\x86\xa4\x03\x00\x00\x01\x00\x00\x00'    # mov [esi+0x3a4],1  (latch)
# clear container
buf += b'\x8d\x4c\x24\x18'                            # lea ecx,[esp+0x18]
o_call_cl = len(buf); buf += b'\xe8\x00\x00\x00\x00'   # call CLEAR_FN

# ---- retail tail ------------------------------------------------------------
o_jmp = len(buf)
buf += b'\x81\xc4\x38\x00\x00\x00'                    # add esp,0x38
buf += b'\x8b\xce'                                    # mov ecx,esi (sword p/ fall tick)
buf += b'\x5b'                                        # pop ebx
buf += b'\x5f'                                        # pop edi
buf += b'\x5e'                                        # pop esi
o_jmp2 = len(buf); buf += b'\xe9\x00\x00\x00\x00'     # jmp FALL_TICK (frame path)

# ---- early-exit tail (gate paths: frame 0x38 NUNCA se reservo) -----------------
o_gate = len(buf)
buf += b'\x8b\xce'                                    # mov ecx, esi
buf += b'\x5b'                                        # pop ebx
buf += b'\x5f'                                        # pop edi
buf += b'\x5e'                                        # pop esi
o_jmp3 = len(buf); buf += b'\xe9\x00\x00\x00\x00'     # jmp FALL_TICK (gate path)

# ---- branch/call fixups ------------------------------------------------------
def p32(off, val):
    buf[off:off+4] = struct.pack('<i', val)
p32(o_jlatch+2, (STUB_RVA + o_gate) - (STUB_RVA + o_jlatch + 6))
p32(o_jnull+2,  (STUB_RVA + o_gate) - (STUB_RVA + o_jnull + 6))
p32(o_jslot+2,  (STUB_RVA + o_gate) - (STUB_RVA + o_jslot + 6))
p32(o_jno+2,    (STUB_RVA + o_jmp) - (STUB_RVA + o_jno + 6))  # frame tail: jle ocurre con frame activo
p32(o_call_count+1, COUNT_FN - (STUB_RVA + o_call_count + 5))
p32(o_call_dm+1,    DAMAGE_AR - (STUB_RVA + o_call_dm + 5))
p32(o_call_cl+1,    CLEAR_FN  - (STUB_RVA + o_call_cl + 5))
p32(o_jmp2+1,       FALL_TICK - (STUB_RVA + o_jmp2 + 5))
p32(o_jmp3+1,       FALL_TICK - (STUB_RVA + o_jmp3 + 5))

stub = bytes(buf)
open('/tmp/stub_v14.bin','wb').write(stub)
md = Cs(CS_ARCH_X86, CS_MODE_32)
print(f'stub {len(stub)}B @ {STUB_RVA:#x}:')
for ins in md.disasm(stub, STUB_RVA):
    print(f'  {ins.address:08x}  {ins.mnemonic:<8s} {ins.op_str}')

# ---- verify hook site + free space -------------------------------------------
o = rva2off(HOOKSITE)
assert bytes(data[o:o+5]) == b'\xe8' + struct.pack('<i', FALL_TICK-(HOOKSITE+5)), \
    f'hook site bytes unexpected: {bytes(data[o:o+5]).hex()}'
so = rva2off(STUB_RVA)
assert data[so:so+len(stub)] == bytes(len(stub)), 'stub area not empty'
print('hook site verified (call 0xfa2e0); stub area is zeros')

# ---- apply ------------------------------------------------------------------
data[so:so+len(stub)] = stub
data[o:o+5] = b'\xe8' + struct.pack('<i', STUB_RVA-(HOOKSITE+5))
open(DLL,'wb').write(bytes(data))
print('written; MD5:', hashlib.md5(bytes(data)).hexdigest())

# ---- re-verify ---------------------------------------------------------------
chk = open(DLL,'rb').read()
assert chk[o:o+5] == b'\xe8' + struct.pack('<i', STUB_RVA-(HOOKSITE+5))
assert chk[so:so+len(stub)] == stub
print('patch verified in file')
