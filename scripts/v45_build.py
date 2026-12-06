#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v45_build.py — S75: GHOSTFIX — el ataque fantasma (suena el ataque, la
criatura camina, no pega) del LOBO y del PALADIN.

PEDIDO (S75): "hay ocasiones que se escucha el sonido del ataque pero la
criatura no hace su animacion de ataque si no que camina... se la pasa
caminando hasta que pasa el tiempo el timer exacto de un ataque".

CAUSA RAIZ (S75, todo byte-probado):
  La variante C de ChangeAnimation (0x3516ab20 — la unica ruta by-NAME,
  usada SOLO por el wrapper D 0x35172190 que comparten TODAS las familias:
  64 sites en .text) hace:
     xHoppingMemory::get(npc+0x3920) != 0 -> BAIL   (lock freeze/stun — OK)
     xHoppingMemory::get(npc+0x3948) != 0 -> BAIL   (lock freeze/stun — OK)
     GetAnimID(name) -> animID
     IsAnimationPlaying(animID,-1) != 0 -> BAIL    <<< EL FANTASMA
     NewClearState(speed,-1); vt[0xB](animID, str, 1.0, 0.05f, speed, M, 0x29, -1)
  Los bloques de GOLPE del lobo (giant-Main 0x3517fd80/0x3517fec0: 'Attack_01/
  02' via CAVE_D->C + PlaySoundA + timers de golpe) y del boss (Exp AI
  0x351a96c7/0x351a9940: 'Attack_01/02' via D wrapper RETAIL->C) piden la
  anim POR NOMBRE => si una instancia previa de la MISMA anim sigue en el
  set "playing" (ataque tras ataque sin frame de persecucion en medio que la
  reemplace con 'Run'), el pedido se DESCARTA EN SILENCIO: el SONIDO y los
  timers corren igual => ataque fantasma (camina, suena, no pega).
  La cadencia apretada de v44 (timer de estado = len/MULT) + los timers de
  agresion rapidos hacen que el proximo golpe caiga DENTRO de la ventana de
  la anim previa mucho mas seguido. NO es el recovery time (s15/[0x7e0] solo
  pacea CUANDO viene la siguiente decision).

FIX (misma disciplina de siempre — SOLO las rutas de ataque de nuestras 2
criaturas pasan por el clon; todo lo demas byte-retail):
  1) CAVE_C_NDEDUP @ VA 0x359BBC00 (file 0x6EF800): clon de la variante C
     con el chequeo IsAnimationPlaying OMITIDO (los locks freeze/stun se
     CONSERVAN; SEH omitido estilo CAVE_D; thunks para los imports IAT;
     constante 0.05f como inmediato estilo CAVE_A). El anim de ataque
     SIEMPRE arranca fresco (NewClearState + add = el restart del engine).
  2) CAVE_D (lobo, v41): su call interno a C (VA 0x359BB4CC) se redirige a
     CAVE_C_NDEDUP => los 2 sites de golpe del lobo ya no se deduplican.
  3) CAVE_D_ANGEL @ VA 0x359BBE00 (file 0x6EFA00): clon del wrapper D con
     gate [npc+0x38ac]==0x9C: boss => speed=[0x814]xMULT(1.35f, leido del
     MISMO dword de tuneo del angel via truco EIP) + C_NDEDUP; NO-boss =>
     tail-jmp al wrapper D retail (0x35172190) = retail exacto.
  4) 2 sites del boss redirigidos: 0x351A96C7 ('Attack_01') y 0x351A9940
     ('Attack_02') — E8 rel32, MISMO tamano, sin padding.
  NOTA: los sites King_Attack/Idle/Run del boss y TODOS los de los retail
  knights quedan en el wrapper retail (dedup retail, sin cambios). Los
  stores [0x39d0]/[0x39cc] (deadlines de golpe) NO se tocan (6 refs el
  lobo / 17 el boss — fuera de alcance, documentado).

CAMBIOS AL PE (todo lo demas BYTE-IDENTICO a v44):
  .exp2 VSize/RawSize 0x12C00 -> 0x13000; +0x400 al final (2 caves);
  2 sites E8 (5B c/u) + 1 E8 interno de CAVE_D (4B del rel32).

Produce: v45 (entrega). Rollback = v44 (el zip anterior).
"""
import struct, hashlib
import pefile

SRC = "/home/z/my-project/work/s74/entitiesmp_v44.dll"
OUT = "/home/z/my-project/work/s75"
BASE_V44_MD5 = "ca2a2d8e9a85cfe8078586474273f408"

H_VIRTSIZE_OFF, H_RAWSIZE_OFF = 0x290, 0x298
OLD_VSZ = OLD_RSZ = 0x12C00          # v44
NEW_VSZ = NEW_RSZ = 0x13000          # v45
EXTEND = 0x400

EXP2_RAW, EXP2_VA = 0x6DCC00, 0x359A9000
CAVE_C_VA = 0x359BBC00               # file 0x6EF800
CAVE_DA_VA = 0x359BBE00              # file 0x6EFA00
MULT_ANGEL_VA = 0x359BB668           # dword 1.35f compartido (anim+timer+strike)

THUNK_CTSTR_COPY = 0x353FD5CC        # jmp [0x354be308] (proven in-game por CAVE_D)
THUNK_NEWCLEAR = 0x353FD9B6          # jmp [0x354be5c0]
THUNK_CTSTR_DTOR = 0x354BD8B5        # jmp [0x354be248] (proven in-game por CAVE_D)
RETAIL_D_WRAPPER = 0x35172190
HOPGET = 0x35029AF0                  # thunk obfuscado -> jmp [0x354be584] xHoppingMemory::get
GETANIMID = 0x3515EF30

GATE_ANGEL = 0x9C
SITES_BOSS = [0x351A96C7, 0x351A9940]          # E8 5B -> CAVE_D_ANGEL
CAVE_D_INTERNAL_C = 0x359BB4CC                  # e8 rel32 (5B) -> CAVE_C_NDEDUP


class Asm:
    """Mini-ensamblador 2 pasadas con labels (los mide el assembler SIEMPRE)."""
    def __init__(self):
        self.items = []
    def raw(self, h):
        self.items.append(("raw", bytes.fromhex(h.replace(" ", "").replace("\n", ""))))
    def label(self, n):
        self.items.append(("label", n))
    def call_rel32(self, n):
        self.items.append(("rel32", n, 0xE8))
    def jmp_rel32(self, n):
        self.items.append(("rel32", n, 0xE9))
    def jcc8(self, opcode, n):
        self.items.append(("rel8", n, opcode))
    def assemble(self, start_va, externals):
        externals = dict(externals)
        addr, labels = start_va, {}
        for it in self.items:
            k = it[0]
            if k == "label": labels[it[1]] = addr
            elif k == "raw": addr += len(it[1])
            elif k == "rel32": addr += 5
            elif k == "rel8": addr += 2
            else: raise RuntimeError(k)
        out, addr = bytearray(), start_va
        for it in self.items:
            k = it[0]
            if k == "label": continue
            if k == "raw":
                out += it[1]; addr += len(it[1])
            elif k == "rel32":
                tgt = labels.get(it[1], externals.get(it[1]))
                out += bytes([it[2]]) + struct.pack("<i", tgt - (addr + 5)); addr += 5
            elif k == "rel8":
                tgt = labels.get(it[1], externals.get(it[1]))
                d = tgt - (addr + 2)
                assert -128 <= d <= 127, f"rel8 {it[1]}: {d}"
                out += bytes([it[2], d & 0xFF]); addr += 2
        return bytes(out), labels


def build_cave_c_ndedup():
    """Clon de la variante C (0x3516ab20) sin IsAnimationPlaying.
    Firma identica: thiscall(this, CTString@+8 8B, M@+0x10, speed@+0x14,
    P@+0x18) ret 0x14. Prologo SIN SEH (estilo CAVE_D), constante 0.05f
    inmediata (estilo CAVE_A), imports via thunks."""
    a = Asm()
    a.raw("55 8B EC")                       # push ebp; mov ebp,esp
    a.raw("50 56 57 51")                    # push eax(discard[-4]); esi[-8]; edi[-c]; ecx[-10]
    a.raw("8B F1")                          # mov esi, ecx
    # guard 1 (freeze/stun lock) — SE CONSERVA (retail)
    a.raw("8D 8E 20 39 00 00")              # lea ecx,[esi+0x3920]
    a.raw("C7 45 FC 00 00 00 00")           # mov [ebp-4], 0
    a.call_rel32("hopget")                   # call xHoppingMemory::get
    a.raw("85 C0")                           # test eax,eax
    a.jcc8(0x75, "epilogue")                # jne -> bail (retail)
    # guard 2 — SE CONSERVA (retail)
    a.raw("8D 8E 48 39 00 00")              # lea ecx,[esi+0x3948]
    a.call_rel32("hopget")
    a.raw("85 C0")
    a.jcc8(0x75, "epilogue")
    # CTString copy (por valor) — identico retail
    a.raw("51")                             # push ecx
    a.raw("8D 45 08")                       # lea eax,[ebp+8]
    a.raw("8B CC")                          # mov ecx, esp
    a.raw("89 45 F0")                       # mov [ebp-0x10], esp
    a.raw("50")                             # push eax
    a.call_rel32("thunk_ctcopy")            # CTString::CTString(const&)
    a.raw("8B CE")                          # mov ecx, esi
    a.call_rel32("getanimid")               # GetAnimID -> edi
    a.raw("8B F8")                          # mov edi, eax
    # <<< IsAnimationPlaying(animID,-1) OMITIDO — EL FIX DEL FANTASMA
    a.raw("D9 45 14")                       # fld [ebp+0x14] (speed)
    a.raw("6A FF")                          # push -1
    a.raw("51")                             # push ecx
    a.raw("8B CE")                          # mov ecx, esi
    a.raw("D9 1C 24")                       # fstp [esp]
    a.call_rel32("thunk_newclear")          # NewClearState(speed, -1)
    # 0.05f como inmediato (estilo CAVE_A — reemplaza fld [0x354c145c])
    a.raw("68 CD CC 4C 3D")                 # push 0x3D4CCCCD
    a.raw("D9 04 24")                       # fld [esp]
    a.raw("83 C4 04")                       # add esp, 4
    a.raw("8B 45 0C")                       # mov eax,[ebp+0xc] (char* del CTString)
    a.raw("8B 16")                          # mov edx,[esi]
    a.raw("8B 52 2C")                       # mov edx,[edx+0x2c] (vt slot 0xB)
    a.raw("6A 29")                          # push 0x29
    a.raw("83 EC 08")                       # sub esp, 8
    a.raw("D9 5C 24 04")                    # fstp [esp+4]  (0.05f)
    a.raw("D9 45 18")                       # fld [ebp+0x18] (P)
    a.raw("D9 1C 24")                       # fstp [esp]
    a.raw("6A FF")                          # push -1
    a.raw("D9 E8")                          # fld1
    a.raw("6A 01")                          # push 1
    a.raw("51")                             # push ecx
    a.raw("D9 1C 24")                       # fstp [esp]    (1.0)
    a.raw("50")                             # push eax      (char*)
    a.raw("57")                             # push edi      (animID)
    a.raw("8B CE")                          # mov ecx, esi
    a.raw("FF D2")                          # call edx      <- el ChangeAnimation real
    a.label("epilogue")
    a.raw("8D 4D 08")                       # lea ecx,[ebp+8]
    a.raw("C7 45 FC FF FF FF FF")           # mov [ebp-4], -1
    a.call_rel32("thunk_ctdtor")            # CTString::~CTString
    a.raw("59 5F 5E")                       # pop ecx (discard); pop edi; pop esi
    a.raw("8B E5 5D")                       # mov esp,ebp; pop ebp
    a.raw("C2 14 00")                       # ret 0x14
    ext = {"hopget": HOPGET, "getanimid": GETANIMID,
           "thunk_ctcopy": THUNK_CTSTR_COPY, "thunk_newclear": THUNK_NEWCLEAR,
           "thunk_ctdtor": THUNK_CTSTR_DTOR}
    return a, ext


def build_cave_d_angel():
    """Clon del wrapper D para el boss: gate 0x9C; boss => speed=[0x814]xMULT
    (truco EIP, MISMO dword de tuneo del angel) + CAVE_C_NDEDUP; no-boss =>
    tail-jmp al wrapper D RETAIL (byte-exacto). Firma: thiscall(this,
    CTString@+8 8B, M@+0x10) ret 0xc — igual que CAVE_D (v41, probado)."""
    a = Asm()
    a.raw("55 8B EC 56 8B F1")              # prologo estilo CAVE_D
    a.raw(f"81 BE AC 38 00 00 {GATE_ANGEL:02X} 00 00 00")  # cmp [esi+0x38ac],0x9C
    a.jcc8(0x75, "retail")                  # jne .retail
    # --- boss: speed = [0x814] * MULT (EIP trick, dword compartido) ---
    a.raw("D9 86 14 08 00 00")              # fld [esi+0x814]
    a.raw("E8 00 00 00 00")                 # call $+5
    a.label("pop_marker")                   # eax == esta VA (la de 'pop eax')
    a.raw("58")                             # pop eax
    a.raw("8B 80 00 00 00 00")              # mov eax,[eax+delta32] (placeholder)
    a.raw("50")                             # push eax (bits de MULT)
    a.raw("D8 0C 24")                       # fmul [esp]
    a.raw("83 C4 04")                       # add esp, 4
    # --- resto identico a CAVE_D (v41, probado en juego) ---
    a.raw("8B 45 0C")                       # mov eax,[ebp+0xc]  (char*)
    a.raw("83 EC 0C")                       # sub esp, 0xc
    a.raw("D9 5C 24 08")                    # fstp [esp+8]       (speed)
    a.raw("8D 55 08")                       # lea edx,[ebp+8]
    a.raw("D9 45 10")                       # fld [ebp+0x10]     (M)
    a.raw("D9 5C 24 04")                    # fstp [esp+4]       (M)
    a.raw("D9 E8 D9 1C 24")                 # fld1; fstp [esp]   (1.0)
    a.raw("50 51 8B CC 89 65 10 52")        # push eax; push ecx; mov ecx,esp;
                                            #   mov [ebp+0x10],esp (marker); push edx
    a.call_rel32("thunk_ctcopy")
    a.raw("8B CE")                          # mov ecx, esi
    a.call_rel32("cave_c")                  # <<< CAVE_C_NDEDUP (no-dedup)
    a.raw("8D 4D 08")                       # lea ecx,[ebp+8]
    a.call_rel32("thunk_ctdtor")
    a.raw("5E 8B E5 5D C2 0C 00")           # pop esi; mov esp,ebp; pop ebp; ret 0xc
    a.label("retail")
    a.raw("5E 5D")                         # pop esi; pop ebp — DESHACE mi prologo
                                            # (el wrapper retail debe ver el stack intacto!)
    a.jmp_rel32("retail_d")                 # jmp 0x35172190 (pasa TODO tal cual)
    ext = {"thunk_ctcopy": THUNK_CTSTR_COPY, "thunk_ctdtor": THUNK_CTSTR_DTOR,
           "cave_c": CAVE_C_VA, "retail_d": RETAIL_D_WRAPPER}
    return a, ext


def resolve_eip_delta(blob, pop_eax_off, mult_va, cave_va):
    """Parchea el disp32 del 'mov eax,[eax+disp]' (que sigue al 'pop eax' en
    pop_eax_off): eax == VA del 'pop eax' => disp = mult_va - esa VA."""
    p = pop_eax_off + 1
    assert blob[p:p+2] == b"\x8B\x80", blob[p:p+2].hex()
    delta = mult_va - (cave_va + pop_eax_off)
    struct.pack_into("<i", blob, p + 2, delta)
    return delta


def build(dst):
    base = open(SRC, "rb").read()
    assert hashlib.md5(base).hexdigest() == BASE_V44_MD5, "base != v44"
    data = bytearray(base) + b"\x00" * EXTEND

    # 1) header
    assert struct.unpack_from("<I", data, H_VIRTSIZE_OFF)[0] == OLD_VSZ
    assert struct.unpack_from("<I", data, H_RAWSIZE_OFF)[0] == OLD_RSZ
    struct.pack_into("<I", data, H_VIRTSIZE_OFF, NEW_VSZ)
    struct.pack_into("<I", data, H_RAWSIZE_OFF, NEW_RSZ)

    # 2) CAVE_C_NDEDUP
    a, ext = build_cave_c_ndedup()
    blob, labels = a.assemble(CAVE_C_VA, ext)
    off = EXP2_RAW + (CAVE_C_VA - EXP2_VA)
    assert all(b == 0 for b in data[off:off + len(blob)])
    data[off:off + len(blob)] = blob
    print(f"[+] CAVE_C_NDEDUP @VA 0x{CAVE_C_VA:08X} (file 0x{off:X}) = {len(blob)}B "
          f"(sin IsAnimationPlaying; locks freeze/stun conservados)")
    # decodifica lineal (sanity)
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    ins = list(md.disasm(blob, CAVE_C_VA))
    assert len(ins) >= 40 and ins[-1].mnemonic == "ret", "cave C no decodifica"

    # 3) CAVE_D_ANGEL
    a2, ext2 = build_cave_d_angel()
    blob2, labels2 = a2.assemble(CAVE_DA_VA, ext2)
    off2 = EXP2_RAW + (CAVE_DA_VA - EXP2_VA)
    assert all(b == 0 for b in data[off2:off2 + len(blob2)])
    # parchear el delta EIP: el label pop_marker esta justo DESPUES del 'mov eax,[eax+delta]'
    blob2 = bytearray(blob2)                     # parche EN el blob real (no en una copia!)
    delta = resolve_eip_delta(blob2, labels2["pop_marker"] - CAVE_DA_VA,
                              MULT_ANGEL_VA, CAVE_DA_VA)
    blob2 = bytes(blob2)
    data[off2:off2 + len(blob2)] = blob2
    print(f"[+] CAVE_D_ANGEL @VA 0x{CAVE_DA_VA:08X} (file 0x{off2:X}) = {len(blob2)}B "
          f"gate 0x{GATE_ANGEL:02X} MULT<-VA 0x{MULT_ANGEL_VA:08X} (delta {delta:+d}) "
          f"retail-jmp 0x{RETAIL_D_WRAPPER:08X}")
    ins2 = list(md.disasm(blob2, CAVE_DA_VA))
    assert any(i.mnemonic == "jmp" for i in ins2)

    # 4) los 2 sites del boss (E8 rel32, mismo tamano)
    for site in SITES_BOSS:
        o = site - 0x35000C00
        cur = data[o:o+5]
        assert cur[0] == 0xE8, f"site {hex(site)} no es E8: {cur.hex()}"
        tgt = site + 5 + struct.unpack("<i", cur[1:5])[0]
        assert tgt == RETAIL_D_WRAPPER, f"site {hex(site)} -> {hex(tgt)} != retail D"
        data[o+1:o+5] = struct.pack("<i", CAVE_DA_VA - (site + 5))
        print(f"[+] site {hex(site)}: call {hex(RETAIL_D_WRAPPER)} -> call CAVE_D_ANGEL")

    # 5) CAVE_D interno: C retail -> CAVE_C_NDEDUP
    o = CAVE_D_INTERNAL_C - 0x35000C00 if False else EXP2_RAW + (CAVE_D_INTERNAL_C - EXP2_VA)
    cur = bytes(data[o:o+5])
    assert cur[0] == 0xE8, cur.hex()
    tgt = CAVE_D_INTERNAL_C + 5 + struct.unpack("<i", cur[1:5])[0]
    assert tgt == 0x3516AB20, f"CAVE_D interno -> {hex(tgt)} != C retail"
    data[o+1:o+5] = struct.pack("<i", CAVE_C_VA - (CAVE_D_INTERNAL_C + 5))
    print(f"[+] CAVE_D interno {hex(CAVE_D_INTERNAL_C)}: call C retail -> call CAVE_C_NDEDUP")

    open(dst, "wb").write(bytes(data))
    print(f"[OK] v45 MD5 {hashlib.md5(bytes(data)).hexdigest()} ({len(data)} bytes)")
    return bytes(data)


if __name__ == "__main__":
    v45 = build(f"{OUT}/entitiesmp_v45.dll")
    # auditoria propia: diff v44 -> v45
    base = open(SRC, "rb").read()
    regs = [i for i in range(len(base)) if v45[i] != base[i]]
    merged = []
    for i in regs:
        if merged and i - merged[-1][1] <= 8:
            merged[-1] = (merged[-1][0], i + 1)
        else:
            merged.append((i, i + 1))
    site_offs = [s - 0x35000C00 for s in SITES_BOSS]
    cav_off = EXP2_RAW + (CAVE_D_INTERNAL_C - EXP2_VA)
    allowed = [(o, o + 5) for o in site_offs] + [(cav_off, cav_off + 5)] + \
              [(H_VIRTSIZE_OFF, H_RAWSIZE_OFF + 4), (len(base), len(v45))]
    ok = True
    for a0, b0 in merged:
        if not any(wa <= a0 and b0 <= wb for wa, wb in allowed):
            ok = False
            print(f"  [!!] diff inesperado: 0x{a0:X}..0x{b0:X}")
    print(f"[AUDIT] diff v44->v45 == 2 sites (5B) + 1 E8 interno (5B) + 2 dwords header "
          f"+ cola nueva: {'OK' if ok else 'FAIL'}")
    assert ok
