#!/usr/bin/env python3
"""S106: Finish the 1085 client extraction (Golden Rule: finish the download).
Streaming extractor for the remaining installer entries: fetch/*.xfs,
rakion0.xfs, NyxLauncherEnc.xfs, ControlsSV, Scripts/PersistentSymbols.ini.
Based on repo/scripts/s101_extract_xfs_stream.py (proven for Rakion.xfs),
paths adapted to the current sandbox layout."""
import hashlib
import importlib.util
import lzma
import os
import sys

BASE = "/home/z/my-project"
INNO = f"{BASE}/repo/scripts/inno_extract.py"
EXEDIR = f"{BASE}/uploads-1085/extracted/RKIS_Ver190715_ver1085"
EXE = f"{EXEDIR}/RKIS_Ver190715_ver1085.exe"
SLICES = {0: f"{EXEDIR}/RKIS_Ver190715_ver1085-1a.bin", 1: f"{EXEDIR}/RKIS_Ver190715_ver1085-1b.bin"}
OUTROOT = f"{BASE}/rakion-work/xfs1085"

spec = importlib.util.spec_from_file_location("inno", INNO)
inno = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inno)

exe = open(EXE, "rb").read()
idx = exe.rfind(b"Inno Setup Setup Data (5.4.2)")
print("setup-0 at", idx)
r = inno.R(exe, idx + 64)
blocks = []
while True:
    b = inno.read_block(r)
    if b is None:
        break
    blocks.append(b)
print("blocks:", [len(b) for b in blocks])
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
print(f"files={len(files)} data_entries={len(data_entries)}")


class ChunkReader2:
    """Sequential chunk reader across slices (offset 12 continuation)."""

    def __init__(self, first, off, size, buf=1 << 20):
        self.cur = first
        self.f = open(SLICES[first], "rb")
        self.f.seek(0, 2)
        self.end = self.f.tell()
        self.pos = off
        self.remaining = size

    def read(self, n):
        out = b""
        while n > 0 and self.remaining > 0:
            take = min(n, self.remaining, self.end - self.pos)
            if take <= 0:
                self.f.close()
                self.cur += 1
                self.f = open(SLICES[self.cur], "rb")
                self.f.seek(0, 2)
                self.end = self.f.tell()
                self.pos = 12
                continue
            self.f.seek(self.pos)
            data = self.f.read(take)
            if not data:
                raise IOError("short slice read")
            out += data
            n -= len(data)
            self.remaining -= len(data)
            self.pos += len(data)
        return out

    def close(self):
        self.f.close()


def extract_streaming(e, out_path):
    need = e["file_size"]
    skip = e["file_suboffset"]
    if not e["compressed"]:
        raise NotImplementedError("uncompressed chunk")
    if e["call_filtered"]:
        raise NotImplementedError("call filter streaming")
    cr = ChunkReader2(e["first_slice"], e["chunk_offset"], e["chunk_size"] + 4)
    magic = cr.read(4)
    assert magic == b"zlb\x1a", magic[:16]
    prop = cr.read(1)[0]
    assert prop <= 40, prop
    dsz = 0xFFFFFFFF if prop == 40 else ((2 | (prop & 1)) << (prop // 2 + 11))
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                                filters=[{"id": lzma.FILTER_LZMA2, "dict_size": dsz}])
    hsh = hashlib.sha1()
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
                    hsh.update(got[:n])
                    written += n
                    got = got[n:]
                    continue
                got = b""
            if dec.eof:
                break
    cr.close()
    if written != need:
        raise ValueError(f"short: {written} of {need}")
    if hsh.digest() != e["sha1"]:
        raise ValueError(f"sha1 mismatch for {out_path}")
    return need


# Rakion.xfs (2 GB) is already extracted at rakion-work/Rakion.xfs — link it in
# so the skip-check uses it instead of re-extracting.
os.makedirs(f"{OUTROOT}", exist_ok=True)
big = f"{OUTROOT}/Rakion.xfs"
if not os.path.exists(big):
    os.symlink(f"{BASE}/rakion-work/Rakion.xfs", big)

n_ok, n_skip, fails = 0, 0, []
for f in files:
    if f["location"] == 4294967295:
        continue
    dest = f["dest"].decode("latin1", "replace")
    low = dest.lower()
    want = low.endswith(".xfs") or "\\controlssv\\" in low or "scripts\\persist" in low
    if not want:
        continue
    e = data_entries[f["location"]]
    rel = dest.replace("{app}\\", "").replace("\\", "/")
    out = os.path.join(OUTROOT, rel)
    if os.path.exists(out) and os.path.getsize(out) == e["file_size"]:
        print(f"SKIP (exists) {rel}  {e['file_size']:,} B")
        n_skip += 1
        continue
    try:
        sz = extract_streaming(e, out)
        print(f"EXTRACTED {rel}  {sz:,} B  sha1 OK")
        n_ok += 1
    except Exception as ex:
        fails.append((rel, str(ex)))
        print(f"FAIL {rel}: {ex}")
print(f"\ndone: extracted={n_ok} skipped={n_skip} failed={len(fails)}")
for rel, ex in fails:
    print("  FAIL:", rel, ex)
