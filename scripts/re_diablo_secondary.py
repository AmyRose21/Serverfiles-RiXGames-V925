#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
re_diablo_secondary.py — Decodifica la región secundaria de creatures.dat
(363 B por slot = 11 skills x 33 B) para los 4 Diablos + angel + nak + king.

Layout por skill (33 B), decodificado del parser 0x3a9990 (ReadNpcDataFromFile):
  file u16 #1 -> DmgParam+4  (hit2)
  file u16 #2 -> DmgParam+2  (hit1 -> DamageInfo+2 = daño HP)
  file u16 #3 -> DmgParam+8  (hit4)
  file u16 #4 -> DmgParam+6  (hit3)
  file u8     -> DmgParam+0x24 (flag)
  file f32 x6 -> DmgParam+0x0c,+0x10,+0x14,+0x18,+0x1c,+0x20 (efecto/escala)
En memoria: DmgParam[skill] = NPCData + skill*80 + 0x3390 (0x3710/slot).
Daño final = hitN * 0.01 * STR(s2, por nivel)  (GetDamageInfoParam 0x168af0).
"""
import struct

d = open("/home/z/my-project/repo/creatures.dat", "rb").read()

def parse(slot):
    sec = d[1330560 + slot * 363: 1330560 + slot * 363 + 363]
    skills = []
    for k in range(11):
        r = sec[k * 33:(k + 1) * 33]
        o = 0
        h2 = struct.unpack_from("<H", r, o)[0]; o += 2
        h1 = struct.unpack_from("<H", r, o)[0]; o += 2
        h4 = struct.unpack_from("<H", r, o)[0]; o += 2
        h3 = struct.unpack_from("<H", r, o)[0]; o += 2
        flag = r[o]; o += 1
        fl = struct.unpack_from("<6f", r, o)
        skills.append(dict(h1=h1, h2=h2, h3=h3, h4=h4, flag=flag, fl=fl))
    return skills

def show(slot, label):
    print(f"===== slot {slot} ({label}) — región secundaria: 11 skills =====")
    sk = parse(slot)
    for k, s in enumerate(sk):
        nz = s["h1"] or s["h2"] or s["h3"] or s["h4"] or s["flag"] or any(x for x in s["fl"])
        if not nz:
            print(f"  skill {k:2d}: (todo cero)")
            continue
        fl = " ".join(f"{x:g}" for x in s["fl"])
        print(f"  skill {k:2d}: hit1(DI+2)={s['h1']:4d} hit2(DI+4)={s['h2']:4d} "
              f"hit3(DI+6)={s['h3']:4d} hit4(DI+8)={s['h4']:4d} flag={s['flag']} floats=[{fl}]")
    print()
    return sk

out = []
for slot, lab in ((103, "AngelKnight retail"), (147, "Diablo"), (148, "BlackDiablo"),
                  (149, "BlueDiablo"), (150, "YellowDiablo"), (0, "Nak"), (52, "slot52 king?")):
    show(slot, lab)

# daño efectivo nv1/nv50/nv99 para diablo: hit * STR * 0.01
print("===== DAÑO EFECTIVO (hit1..hit4 x STR x 0.01) del Diablo 147 =====")
sk = parse(147)
for slot, lab in ((147, "Diablo"), (148, "Black"), (149, "Blue"), (150, "Yellow")):
    s2 = [struct.unpack_from("<H", d, slot * 8316 + 792 + lv * 2)[0] for lv in range(99)]
    skx = parse(slot)
    print(f"--- {lab} (STR nv1={s2[0]}, nv50={s2[49]}, nv99={s2[98]}) ---")
    for k in range(11):
        s = skx[k]
        if not (s["h1"] or s["h2"] or s["h3"] or s["h4"]):
            continue
        f = lambda h, lv: round(h * 0.01 * s2[lv], 1)
        print(f"  skill {k:2d}: nv1 H={f(s['h1'],0)} S={f(s['h2'],0)} | nv50 H={f(s['h1'],49)} | nv99 H={f(s['h1'],98)}  (hit1..4={s['h1']},{s['h2']},{s['h3']},{s['h4']})")
