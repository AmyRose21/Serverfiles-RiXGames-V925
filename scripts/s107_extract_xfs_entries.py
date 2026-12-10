#!/usr/bin/env python3
"""S107 — STREAMING extraction of the big Inno data entries (rakion.xfs etc.)
without loading slices/chunks fully into RAM: LZMA1 raw stream fed piecewise.
Entries: {app}\Rakion.xfs (loc 4), rakion0.xfs (5), fetch\868_bin.xfs (82),
fetch\868_classes.xfs (83), fetch\868_datasetup.xfs (84), fetch\texturessv.xfs (85).
"""
import hashlib
import lzma
import os
import sys

sys.path.insert(0, "/home/z/my-project/scripts")
import s107_inno_extract as IX

WANT = {
    4: "Rakion.xfs",
    5: "rakion0.xfs",
    82: "fetch/868_bin.xfs",
    83: "fetch/868_classes.xfs",
    84: "fetch/868_datasetup.xfs",
    85: "fetch/texturessv.xfs",
}
OUTROOT = "/home/z/my-project/rakion-work/game1085"

def stream_chunk_bytes(first, last, off, size):
    """Yield `size` bytes across slices without loading whole slices into RAM."""
    remaining = size
    cur = first
    first_flag = True
    while remaining > 0 and cur <= last:
        path = IX.SLICES[cur]
        with open(path, "rb") as f:
            f.seek(0, 2)
            fend = f.tell()
            start = off if first_flag else 12
            first_flag = False
            f.seek(start)
            left = min(remaining, fend - start)
            while left > 0:
                b = f.read(min(1 << 20, left))
                if not b:
                    break
                left -= len(b)
                remaining -= len(b)
                yield b
        cur += 1
    if remaining > 0:
        raise ValueError(f"chunk underflow: {remaining} bytes missing")

def extract_streaming(loc, comp, out_path):
    e = loc
    if e["encrypted"]:
        raise RuntimeError("ARC4 chunk (password) unsupported")
    if comp == 0:
        with open(out_path, "wb") as out:
            for b in stream_chunk_bytes(e["first_slice"], e["last_slice"], e["chunk_offset"], e["chunk_size"] + 4):
                out.write(b)
        return
    it = stream_chunk_bytes(e["first_slice"], e["last_slice"], e["chunk_offset"], e["chunk_size"] + 4)
    # header: 'zlb\x1a' (4) + lzma props (5: lzma1=props+u32, lzma2=1 prop byte)
    head = b""
    hlen = 9 if comp == 3 else 5
    while len(head) < hlen:
        b = next(it)
        head += b
    if head[:4] != b"zlb\x1a":
        raise ValueError(f"bad chunk magic {head[:4]!r}")
    leftover = head[hlen:]
    if comp == 3:
        props = head[4]
        if props > 225:
            raise ValueError(f"lzma props {props}")
        pb, lp, lc = props // 45, (props % 45) // 9, props % 9
        dsz = int.from_bytes(head[5:9], "little")
        flt = [{"id": lzma.FILTER_LZMA1, "dict_size": max(dsz, 4096), "lc": lc, "lp": lp, "pb": pb}]
    else:
        prop = head[4]
        if prop > 40:
            raise ValueError(f"lzma2 prop {prop}")
        dsz = 0xFFFFFFFF if prop == 40 else ((2 | (prop & 1)) << (prop // 2 + 11))
        flt = [{"id": lzma.FILTER_LZMA2, "dict_size": dsz}]
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=flt)
    sub = e["file_suboffset"]
    total = e["file_size"]
    sha = hashlib.sha1()
    written_file = 0
    pending = leftover
    with open(out_path, "wb") as out:
        while written_file < total:
            if d.eof:
                raise ValueError(f"lzma eof early: {written_file}/{total}")
            if not pending:
                pending = next(it, None)
                if pending is None:
                    raise ValueError(f"stream end at {written_file}/{total}")
            outb = d.decompress(pending)
            pending = b""
            if not outb:
                continue
            if sub > 0:
                if len(outb) <= sub:
                    sub -= len(outb)
                    continue
                outb = outb[sub:]
                sub = 0
            outb = outb[: total - written_file]
            out.write(outb)
            sha.update(outb)
            written_file += len(outb)
    got = sha.digest()
    ok = got == e["sha1"]
    print(f"  {out_path}: {written_file:,} B  sha1 {'OK' if ok else 'MISMATCH ' + got.hex() + ' vs ' + e['sha1'].hex()}")
    return ok

if __name__ == "__main__":
    captured = {}
    def noop(loc, comp, verify=True):
        return b""
    IX.extract_file = noop
    out = IX.main()
    IX.extract_file = None
    files, data_entries, h, tail = out
    comp = tail["compression"]
    print(f"files={len(files)} data_entries={len(data_entries)}")
    for f in files:
        if f["location"] in WANT and f["location"] != 4294967295:
            loc = data_entries[f["location"]]
            dest = f["dest"].decode("latin1", "replace")
            outp = os.path.join(OUTROOT, WANT[f["location"]])
            os.makedirs(os.path.dirname(outp), exist_ok=True)
            print(f"extracting {dest} -> {outp} (size {loc['file_size']:,}, suboff {loc['file_suboffset']:,})")
            try:
                extract_streaming(loc, comp, outp)
            except Exception as ex:
                print(f"  FAIL: {ex}")
