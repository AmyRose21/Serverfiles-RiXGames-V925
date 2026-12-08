#!/usr/bin/env python3
# S100 helper: read component filename strings + resolve IAT import names.
import struct, sys

data = open("/home/z/my-project/repo-rix925/entitiesmp.dll", "rb").read()
print("loaded", len(data), flush=True)

def rdstr_file(off):
    end = data.find(b"\x00", off, off + 300)
    return data[off:end].decode("latin1", "replace")

for va in (0x354E49F4, 0x354C1270, 0x354B8B80, 0x354B8B90):
    off = va - 0x35000000 - 0x1200
    print(hex(va), repr(rdstr_file(off)), flush=True)

pe = struct.unpack_from("<I", data, 0x3C)[0]
imp_rva = struct.unpack_from("<I", data, pe + 0x80)[0]
print("import dir rva", hex(imp_rva), flush=True)

def r2o(rva):
    for va, raw in ((0x1000, 0x400), (0x4be000, 0x4bce00),
                    (0x625000, 0x623a00), (0x9a9000, 0x6dcc00)):
        if va <= rva and rva - va < 0x180000:
            return raw + (rva - va)
    return None

want = {0x354BE218: "?", 0x354BE21C: "?", 0x354BE5A4: "?"}
off = r2o(imp_rva)
print("imp off:", hex(off) if off else None, flush=True)

i = 0
while i < 40 and off is not None:
    oft, ts, fc, name_rva, iat = struct.unpack_from("<IIIII", data, off + i * 20)
    if name_rva == 0:
        break
    dll = rdstr_file(r2o(name_rva))
    thunk = r2o(oft or iat)
    j = 0
    while thunk is not None and j < 1100:
        t = struct.unpack_from("<I", data, thunk + j * 4)[0]
        if t == 0:
            break
        if not (t & 0x80000000):
            noff = r2o(t)
            fn = rdstr_file(noff + 2)
            slot = 0x35000000 + iat + j * 4
            if slot in want:
                want[slot] = dll + "!" + fn
        j += 1
    i += 1
    print("processed dll", dll, flush=True)

for s, v in want.items():
    print(f"IAT 0x{s:08X} = {v}", flush=True)
print("ALL DONE", flush=True)
