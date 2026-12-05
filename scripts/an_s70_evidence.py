#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
an_s70_evidence.py — S70: volcar TODA la evidencia de la investigacion
anim-speed a work/s70/*.txt para el zip de research.
"""
import pefile, struct, re, os
from capstone import *

OUT = "/home/z/my-project/rakion/work/s70"
os.makedirs(OUT, exist_ok=True)
ENT = "/home/z/my-project/rakion/repo/entitiesmp.dll"
ENG = "/home/z/my-project/rakion/repo/engine.dll"
md = Cs(CS_ARCH_X86, CS_MODE_32)

def dis_file(path, rva, back, fwd, title, notes=None):
    pe = pefile.PE(path, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    data = open(path, "rb").read()
    off = None
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            break
    off = off - back
    lines = [f"=== {title} ===", f"binario: {os.path.basename(path)}  VA 0x{base+rva:08x} (RVA 0x{rva:x})", ""]
    if notes:
        lines += ["NOTAS:", *["  " + n for n in notes], ""]
    for i in md.disasm(data[off:off+fwd+back], base + rva - back):
        lines.append(f"0x{i.address:08x}: {i.mnemonic:9s} {i.op_str}")
    return "\n".join(lines)

# 1. ChangeAnimation A — el speed = [0x814] / gate [0x7dc]==2 -> 1.0
open(f"{OUT}/01_changeanimation_814.txt", "w").write(dis_file(
    ENT, 0x16ac00, 0, 0x70,
    "CNpcBase::ChangeAnimation(long animID, unsigned long flags) — RVA 0x16ac00 (VA 0x3516ac00)",
    ["[this+0x3920]/[this+0x3948] = guards (NoAnimation_Switch / stagger-guard): si !=0, NO cambia anim",
     "[this+0x7dc] == 2  =>  speed = 1.0 (forzado normal)",
     "[this+0x7dc] != 2  =>  speed = [this+0x814]  (fld [esi+0x814])",
     "const 0.354c145c = 0.05 (arg blend/umbral)",
     "llama vtable slot[11] = thunk -> ?AddAnimation@CEntity@@UAEXJKMJJMMJ@Z (ENGINE)",
     "   AddAnimation(animID, flags, 1.0, 1, modelIdx=-1, SPEED, 0.05, 41)"]))

# 2. engine AddAnimation -> 1/speed
open(f"{OUT}/02_engine_addanim.txt", "w").write(dis_file(
    ENG, 0x13a20a, 0, 0xa0,
    "ENGINE.dll ?AddAnimation@CEntity@@UAEXJKMJJMMJ@Z (RVA 0x13a1d0) + sub_36174940 — 1/speed",
    ["reenvia a sub_36174940(animObj, animID, flags, 1.0, modelIdx, speed)",
     "en sub_36174940 (VA 0x36174940):",
     "  fld [ebp+0x18] (speed) ; fld1 ; fdivrp  =>  time_scale = 1.0 / speed",
     "  -> el ARGUMENTO ES UN DIVISOR: 1.0 = normal, 1.5 = 50% mas rapido",
     "  se guarda en el slot de la cola de anims del modelo ([eax+0xc])"]))

# 3. CNpcBase::SetDefaultProperties: [0x814] = 1.0 hardcodeado
open(f"{OUT}/03_npc_setdefault_814_1p0.txt", "w").write(dis_file(
    ENT, 0x167ee3, 0x14, 0xa0,
    "CNpcBase::SetDefaultProperties — RVA 0x167650, zona 0x167ee3: [0x814] = 1.0f",
    ["fld1 ; fstp dword ptr [esi+0x814]  =>  TODA criatura NPC arranca con anim speed 1.0",
     "[0x7dc] = 0 (edi) ; [0x7f8]=0 (prior target) ; [0x818]=0xff0000ff ; [0x820]=0x48",
     "NINGUNA columna de creatures.dat alimenta [0x814] (verificado: cero escrituras en InitializeVar/SetLevel)",
     "unicos otros writers de [0x814] en entitiesmp: Read_t (restore de stream) y Fuss (RemoveFromFuss) — no son rutas de combate NPC"]))

# 4. FireOrHit: el timer con s8
open(f"{OUT}/04_fireorhit_s8_timer.txt", "w").write(dis_file(
    ENT, 0x172f5f, 0, 0x70,
    "CNpcBase::FireOrHit (RVA 0x172ee0) — zona 0x35172fbc: fmul [esi+0x588]",
    ["[esi+0x580] = rango de golpe (CollisionDist <= [0x580])",
     "timer: fdiv const ; fadd const ; fmul [esi+0x588]  (s8 ATTACK SPEED) ; fadd [ebp-0x10]",
     "=> [esi+0x5bc] = base_time * AttackSpeed + offset   (MENOR s8 = golpe ANTES = cadencia mas rapida)",
     "CONCLUSION: s8/s12 SOLO escalan el DELAY del siguiente golpe (FSM), nunca la animacion"]))

# 5. Deathblow: lua + reader
lua_7009 = open("/home/z/my-project/rakion/repo/datos de rakion/scripts/item/7009.lua", "rb").read()
open(f"{OUT}/05_deathblow_lua.txt", "w").write(
    "=== anillo Deathblow: definicion LUA (scripts/item/7009.lua, items 19542/19543; 19070.lua = 19070) ===\n"
    "(comentarios en coreano EUC-KR; traduccion: 0.2 = +20%; aplica a las fases swing_draw/swing_shoot)\n\n"
    + lua_7009.decode("cp949", "replace"))

open(f"{OUT}/06_swingshot_reserring.txt", "w").write(dis_file(
    ENT, 0x28b360, 0, 0x1a0,
    "CPlayer::SwingShotTimeResetRing (RVA 0x28b360, VA 0x3528b360) — lector del lua Deathblow",
    ["sprintf(buf, \"Deathblow%d\", itemid) — IAT 0x354bf10c",
     "lee campo SwingDrawSpeed -> suma con getter hopping -> setter 0x3504aa00 sobre [player+0x2f14]",
     "lee campo SwingShootSpeed -> idem sobre [player+0x2f1c]",
     "bucle: ebx += 0x38 (registro de item de equipo), hasta 0x3b8 => 17 slots de equipamiento",
     "llamado desde CPlayer::Main + 0xc8b (0x3529b96b)"]))

open(f"{OUT}/07_animator_consumer.txt", "w").write(dis_file(
    ENT, 0x3145d0, 0, 0xa0,
    "CSwordManAnimator::UpdateAttackStateChangeAnimationChild(long, float) — RVA 0x3145d0",
    ["lea ecx,[player+0x2f1c] ; call getter hopping 0x35029af0",
     "fld speed ; fld t(parametro fase) ; fmulp ; faddp  =>  t = t*(1+speed)",
     "la fase de swing AVANZA mas rapido => el player se ve golpear mas rapido",
     "clase hermana: CNinjaAnimator::UpdateAttackStateChangeAnimationChild (0x351502d0) — mismo patron"]))

# 6. wolf attack handler: call sites de ChangeAnimation
open(f"{OUT}/08_wolf_changeanimation_callsites.txt", "w").write(
    "=== call sites de ChangeAnimation@CNpcBase en la region BerserkerWolf/BerserkerWolfBase ===\n"
    "0x3517cb4d  (BerserkerWolfBase+0x31d)\n"
    "0x3517cf68  (BerserkerWolfBase+0x738)\n"
    "0x3517d27b  (BerserkerWolfBase+0xa4b)\n"
    "0x3517d62c  (BerserkerWolfBase+0xdfc)\n"
    "0x3517dfdc  (BerserkerWolfBase+0x17ac)\n"
    "(total en el binario: 242 callers, todos familia CNpcBase/CEnemyBase)\n")

# 7. resumen
open(f"{OUT}/09_resumen_cadena.txt", "w").write(
    """=== S70 — CADENA COMPLETA DE LA VELOCIDAD DE ANIMACION ===

JUGADOR (Deathblow 19542/19543/19070, tipo 7/6, Class 63):
  equip -> CPlayer::Main -> SwingShotTimeResetRing (0x3528b360)
    -> loop 17 slots equipo -> sprintf("Deathblow%d", itemid)
    -> scripts/item/<id>.lua: Deathblow<itemid> = { SwingDrawSpeed, SwingShootSpeed }
    -> acumula en hopping props [player+0x2f14] / [player+0x2f1c]
  -> CSwordManAnimator / CNinjaAnimator ::UpdateAttackStateChangeAnimationChild
       lee [0x2f14]/[0x2f1c] y hace t = t*(1+speed)
       => LA ANIMACION DEL SWING SE ACELERA (fase + pose del modelo).

NPC (berserker y TODAS las criaturas):
  creatures.dat s8 (Attack Speed) -> NpcData col +0x30 -> [npc+0x588]
  creatures.dat s12 (Atk Spd d.) -> NpcData col +0x40 -> [npc+0x58c]
  FireOrHit (0x35172ee0): [npc+0x5bc] = base * [0x588] + off   (CADENCIA)
  FireOrHit_13 (ranged): igual con [0x58c]
  => el stat decide CUANDO sale el siguiente golpe, NO la velocidad visual.
  ANIM: ChangeAnimation (0x3516ac00/0x3516ac70/0x3516ab20/0x35172190)
        -> speed = [npc+0x814] (excepto si [0x7dc]==2 -> 1.0)
        -> [npc+0x814] = 1.0 HARDCODEADO en CNpcBase::SetDefaultProperties (0x35167ee3)
        -> nunca se toca en juego para NPCs => anims SIEMPRE 1.0x
  ENGINE ?AddAnimation@CEntity (RVA 0x13a1d0) -> sub_36174940: time_scale = 1.0/speed.

PALANCA PARA ACELERAR LA ANIM DEL BERSERKER (diseno v40, NO aplicado):
  escribir [npc+0x814] = 1.3..1.7 (divisor) en el SetDefaultProperties del
  CNpcBerserkerWolf (RVA 0x3517c2f0, exclusivo del berserker) DESPUES de la
  llamada a CNpcBase::SetDefaultProperties. Stub sin reloc:
    push 0x3FA66666 (1.3f) ; fld dword [esp] ; fstp [esi+0x814] ; pop eax ; ret
  [0x814] es float plano (lectura directa fld, sin cifrado hopping).
  Caveats: [0x814] afecta TODAS las anims del lobo (idle/walk/attack/muerte);
  para acelerar SOLO el ataque habria que tocar los 5 call sites del handler.
""")
print("evidencia escrita:")
for f in sorted(os.listdir(OUT)):
    print("  ", f)
