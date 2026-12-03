#!/usr/bin/env python3
"""Réplica EXACTA del parser del CLIENTE (EntitiesMP.dll ?Initialize@CConstItemData 0x3a59b0).
Layout verificado contra el binario:
  u16 id / u32 / u32 / u32 / str(nombre) / u32 / str(desc) / str(modelo) /
  b b b / u32 x5 / b x25 (el 14o -> rec+0x59 = TIPO) / u32 x7 / b b b /
  [por tipo: 0xA=sets 8*u16 | 0xC=pociones 8*u16 | else 8*u16 saneadas] /
  f32 x3 / b b / f32 / b / str x5  == 114 B + 5 str tras el modelo (== server)
Saneo para ids 8000..9000: f1..f4>20->0, f5>10->0, f6,f7>30->0, f8>1500->0.
"""
import struct, sys

def parse(path, dump_ids=(8103, 8156)):
    d = open(path, "rb").read()
    limit = struct.unpack_from("<H", d, 0)[0]
    n = 2
    recs = {}
    dup = []
    stop_at = None
    while n < len(d):
        start = n
        def u16():
            nonlocal n
            v = struct.unpack_from("<H", d, n)[0]; n += 2; return v
        def u32():
            nonlocal n
            v = struct.unpack_from("<I", d, n)[0]; n += 4; return v
        def b8():
            nonlocal n
            v = d[n]; n += 1; return v
        def rs():
            nonlocal n
            j = d.find(b"\x00", n)
            if j < 0: raise EOFError
            v = d[n:j]; n = j + 1; return v
        try:
            rec = {}
            rec["id"] = u16()
            rec["u32_a"], rec["u32_b"], rec["u32_c"] = u32(), u32(), u32()
            rec["name"] = rs()
            rec["u32_d"] = u32()
            rec["desc"] = rs()
            rec["model"] = rs()
            rec["bA"], rec["bB"], rec["bC"] = b8(), b8(), b8()
            rec["u32s5"] = [u32() for _ in range(5)]
            rec["run25"] = [b8() for _ in range(25)]     # rec+0x4C..+0x64; run25[13] = TIPO
            rec["u32s7"] = [u32() for _ in range(7)]
            rec["bD"], rec["bE"], rec["bF"] = b8(), b8(), b8()
            t = rec["run25"][13]
            rec["tipo"] = t
            if t in (0xA, 0xC):
                rec["blk16"] = [u16() for _ in range(8)]
            else:
                f = [u16() for _ in range(8)]
                # saneo ids 8000..9000
                if 8000 <= rec["id"] <= 9000:
                    lim = [20, 20, 20, 20, 10, 30, 30, 1500]
                    f = [0 if f[i] > lim[i] else f[i] for i in range(8)]
                rec["blk16"] = f
            rec["f1"], rec["f2"], rec["f3"] = u32(), u32(), u32()
            rec["b1"], rec["b2"] = b8(), b8()
            rec["f4"] = u32()
            rec["b3"] = b8()
            rec["tail"] = [rs() for _ in range(5)]
        except EOFError:
            print(f"[walk] truncado @ {n:#x}")
            break
        if rec["id"] == 0 or n > len(d):
            pass
        else:
            if rec["id"] in recs:
                dup.append(rec["id"])
            recs[rec["id"]] = rec
        if rec["id"] >= limit:
            stop_at = (rec["id"], start)
            break
    return recs, dup, stop_at, limit, n

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "datos de rakion/datasetup/items.dat"
    recs, dup, stop_at, limit, endn = parse(path)
    print(f"{path}: {len(recs)} registros; duplicados: {dup[:6]}{'...' if len(dup)>6 else ''} ({len(dup)});")
    print(f"  límite={limit}; stop={stop_at and (stop_at[0], hex(stop_at[1]))}; consumido hasta {endn:#x} / {len(open(path,'rb').read()):#x}")
    for tid in (8103, 8156):
        r = recs.get(tid)
        if not r:
            print(f"\n===== ítem {tid} AUSENTE del mapa del cliente ====="); continue
        print(f"\n===== ítem {tid} '{r['name'].decode(errors='replace')}' =====")
        print(f"  u32_a/b/c = {r['u32_a']:#x} {r['u32_b']:#x} {r['u32_c']:#x}   u32_d = {r['u32_d']:#x}")
        print(f"  desc   = {r['desc'][:70]!r}")
        print(f"  model  = {r['model']!r}")
        print(f"  bA={r['bA']}  bB(CLASE)={r['bB']}  bC={r['bC']}")
        print(f"  u32s5  = {[hex(x) for x in r['u32s5']]}")
        print(f"  run25  = {r['run25']}   -> TIPO(raw@[13]) = {r['tipo']}")
        print(f"  u32s7  = {[hex(x) for x in r['u32s7']]}")
        print(f"  bD,bE,bF = {r['bD']},{r['bE']},{r['bF']}")
        print(f"  blk16  = {r['blk16']} (saneadas p/ criaturas)")
        print(f"  f1..f3(bits) = {[hex(x) for x in (r['f1'], r['f2'], r['f3'])]}"
              f"  = floats {[struct.unpack('<f', struct.pack('<I', x))[0] for x in (r['f1'], r['f2'], r['f3'])]}")
        print(f"  b1,b2={r['b1']},{r['b2']}  f4={struct.unpack('<f', struct.pack('<I', r['f4']))[0]}  b3={r['b3']}")
        for i, s in enumerate(r["tail"]):
            print(f"  tail[{i}] = {s[:70]!r}")
    if 8103 in recs and 8156 in recs:
        a, b = recs[8103], recs[8156]
        print("\n===== DIFERENCIAS 8103 vs 8156 =====")
        dif = []
        for k in a:
            if k not in ("name", "id", "u32_b"):   # id + su copia interna difieren POR DISEÑO
                if a[k] != b[k]:
                    dif.append(k); print(f"  {k}: 8103={a[k]!r}  8156={b[k]!r}")
        print(f"  name: {a['name']!r} vs {b['name']!r}")
        if not dif:
            print("  -> CLON PERFECTO: solo difieren id, su copia interna (u32_b) y el nombre")
        else:
            print(f"  -> {len(dif)} campos de verdad distintos además del id/nombre")
