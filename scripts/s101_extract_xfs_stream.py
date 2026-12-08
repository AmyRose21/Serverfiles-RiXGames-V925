#!/usr/bin/env python3
"""S101: STREAMING extractor for the 1085 installer's .xfs files (no whole-slice
RAM loads — chunk reads via seek, LZMA2 streamed to disk, incremental SHA1)."""
import hashlib
import importlib.util
import lzma
import os
import struct
import sys

SRC = "/home/z/my-project/rakion-work/repo/scripts/inno_extract.py"
BASE = "/home/z/my-project/rakion-work"
OUTROOT = f"{BASE}/game1085"

spec = importlib.util.spec_from_file_location("inno", SRC)
inno = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inno)

SLICES = {
    0: f"{BASE}/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085-1a.bin",
    1: f"{BASE}/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085-1b.bin",
}

only = sys.argv[1:] if len(sys.argv) > 1 else None

exe = open(f"{BASE}/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085.exe", "rb").read()
EXE = f"{BASE}/RKIS_Ver190715_ver1085/RKIS_Ver190715_ver1085.exe"
idx = exe.rfind(b"Inno Setup Setup Data (5.4.2)")
r = inno.R(exe, idx + 64)
blocks = []
while True:
    b = inno.read_block(r)
    if b is None:
        break
    blocks.append(b)
stream1 = inno.R(blocks[0])
stream2 = inno.R(blocks[1])
h = inno.load_header(stream1)
inno.load_header_tail(stream1)
for _ in range(h["lang_count"]):
    inno.load_language(stream1)
for _ in range(h["msg_count"]):
    inno.load_message(stream1)
for _ in range(h["perm_count"]):
    stream1.str_()
for _ in range(h["type_count"]):
    inno.load_type(stream1)
for _ in range(h["comp_count"]):
    inno.load_component(stream1)
for _ in range(h["task_count"]):
    inno.load_task(stream1)
for _ in range(h["dir_count"]):
    inno.load_directory(stream1)
files = [inno.load_file(stream1) for _ in range(h["file_count"])]
data_entries = [inno.load_data_entry(stream2) for _ in range(h["data_count"])]


class ChunkReader:
    """Sequential reader over the chunk stream (slice[first]@off -> +12 in next
    slices). Never loads a whole slice into RAM."""

    def __init__(self, first, off, size, buf=1 << 20):
        self.remaining = size
        self.f = open(SLICES[first], "rb")
        self.pos = off
        self.buf = buf

    def read(self, n):
        out = b""
        while n > 0 and self.remaining > 0:
            self.f.seek(self.pos)
            take = min(n, self.remaining, self.buf)
            data = self.f.read(take)
            if not data:
                raise IOError("short slice read")
            out += data
            n -= len(data)
            self.remaining -= len(data)
            self.pos += len(data)
            if self.remaining > 0:
                self.f.seek(0, 2)
                end = self.f.tell()
                if self.pos >= end:
                    self.f.close()
                    nxt = 12  # continue at offset 12 of the next slice
                    # find next slice index
                    self.cur_slice = getattr(self, "cur_slice", 0) + 1 if hasattr(self, "cur_slice") else 0
                    raise NotImplementedError("cross-slice chunk: use open with next slice")
        return out

    def close(self):
        self.f.close()


class ChunkReader2:
    """Handles cross-slice continuation by tracking the current slice index."""

    def __init__(self, first, last, off, size, buf=1 << 20):
        self.slices = [first, last]
        self.cur = first
        self.f = open(SLICES[first], "rb")
        self.f.seek(0, 2)
        self.end = self.f.tell()
        self.pos = off
        self.remaining = size
        self.buf = buf

    def read(self, n):
        out = b""
        while n > 0 and self.remaining > 0:
            take = min(n, self.remaining, self.buf, self.end - self.pos)
            self.f.seek(self.pos)
            data = self.f.read(take)
            if not data:
                raise IOError("short slice read")
            out += data
            n -= len(data)
            self.remaining -= len(data)
            self.pos += len(data)
            if self.remaining <= 0:
                break
            if self.pos >= self.end:
                self.f.close()
                self.cur += 1
                self.f = open(SLICES[self.cur], "rb")
                self.f.seek(0, 2)
                self.end = self.f.tell()
                self.pos = 12
        return out

    def close(self):
        self.f.close()


def extract_streaming(e, comp, out_path):
    """Extract data-entry `e` to out_path, streaming; verify sha1 at the end."""
    need = e["file_size"]
    skip = e["file_suboffset"]
    if not e["compressed"]:
        raise NotImplementedError("uncompressed chunk")
    if e["call_filtered"]:
        raise NotImplementedError("call filter streaming")
    cr = ChunkReader2(e["first_slice"], e["last_slice"], e["chunk_offset"], e["chunk_size"] + 4)
    magic = cr.read(4)
    assert magic == b"zlb\x1a", magic[:16]
    prop = cr.read(1)[0]
    assert prop <= 40, prop
    dsz = 0xFFFFFFFF if prop == 40 else ((2 | (prop & 1)) << (prop // 2 + 11))
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                                filters=[{"id": lzma.FILTER_LZMA2, "dict_size": dsz}])
    h = hashlib.sha1()
    written = 0
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as out:
        while True:
            piece = cr.read(1 << 20)
            if not piece:
                break
            if not dec.eof:
                got = dec.decompress(piece)
            else:
                got = b""
            while got:
                if skip:
                    n = min(skip, len(got))
                    skip -= n
                    got = got[n:]
                    continue
                if written < need:
                    n = min(len(got), need - written)
                    out.write(got[:n])
                    h.update(got[:n])
                    written += n
                    got = got[n:]
                    continue
                got = b""
            if dec.eof:
                break
    cr.close()
    if written != need:
        raise ValueError(f"short: {written} of {need}")
    if h.digest() != e["sha1"]:
        raise ValueError(f"sha1 mismatch for {out_path}")
    return need


n_ok = 0
for f in files:
    if f["location"] == 4294967295:
        continue
    dest = f["dest"].decode("latin1", "replace")
    low = dest.lower()
    want = low.endswith(".xfs") or "\\controls\\" in low or "scripts\\persist" in low
    if not want:
        continue
    if only and not any(o.lower() in low for o in only):
        continue
    e = data_entries[f["location"]]
    rel = dest.replace("{app}\\", "").replace("\\", "/")
    out = os.path.join(OUTROOT, rel)
    if os.path.exists(out) and os.path.getsize(out) == e["file_size"]:
        print(f"SKIP (exists) {rel}")
        n_ok += 1
        continue
    sz = extract_streaming(e, 4, out)
    print(f"EXTRACTED {rel}  {sz:,} B  sha1 OK")
    n_ok += 1
print("done:", n_ok)
