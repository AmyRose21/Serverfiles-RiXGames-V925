#!/usr/bin/env python3
"""
Parallel, resumable MEGA downloader for RIS_Ver190715_ver1085.zip.

Crypto (verified against meganz/sdk src/crypto/cryptopp.cpp + empirically):
  - AES-128-CTR over the whole file (chunking only affects MACs, not keystream)
  - key      = urlkey[0:16] ^ urlkey[16:32]
  - ctrblk   = urlkey[16:24] (8 raw bytes) || BE64(absolute_block_index)
  - a block at file offset p uses counter block index p//16

Download: N threads, 16 MiB pieces (16-byte aligned), Range requests,
URL auto-refresh on expiry (403/timeout), progress bitmap persisted to JSON.
"""
import base64
import json
import os
import sys
import threading
import time

import requests
from Crypto.Cipher import AES
from Crypto.Util import Counter

FILE_ID = "sQMFFRxD"
URL_KEY = "4bLhcce8cq87cUqwNXLIcc33ryllAL1UnTN6dFX6LN0"
API = "https://g.api.mega.co.nz/cs?id=0&n=" + FILE_ID
WORK = "/home/z/my-project/rakion-work"
OUT = os.path.join(WORK, "RIS_Ver190715_ver1085.zip")
PROG = OUT + ".progress.json"

NTHREADS = 6
PIECE = 16 << 20  # 16 MiB, 16-byte aligned


def b64d(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


KEY = b64d(URL_KEY)
KXOR = bytes(a ^ b for a, b in zip(KEY[:16], KEY[16:32]))
NONCE = KEY[16:24]


def cipher_at(offset):
    ctr = Counter.new(64, prefix=NONCE, initial_value=offset // 16)
    return AES.new(KXOR, AES.MODE_CTR, counter=ctr)


def fresh_url():
    r = requests.post(API, json=[{"a": "g", "g": 1, "p": FILE_ID, "n": FILE_ID}], timeout=30)
    d = r.json()[0]
    return d["g"], d["s"]


class DL:
    def __init__(self):
        url, total = fresh_url()
        self.url = url
        self.total = total
        self.npieces = (total + PIECE - 1) // PIECE
        self.lock = threading.Lock()
        self.ulock = threading.Lock()
        self.done = [False] * self.npieces
        self.next_piece = 0
        self.fd = os.open(OUT, os.O_RDWR | os.O_CREAT)
        # resume
        if os.path.exists(PROG):
            try:
                st = json.load(open(PROG))
                if st.get("total") == total:
                    self.done = st["done"]
                    print(f"resuming: {sum(self.done)}/{self.npieces} pieces done")
            except Exception:
                pass

    def save_progress(self):
        with open(PROG + ".tmp", "w") as f:
            json.dump({"total": self.total, "done": self.done}, f)
        os.replace(PROG + ".tmp", PROG)

    def refresh_url(self):
        with self.ulock:
            try:
                url, _ = fresh_url()
                self.url = url
                return True
            except Exception as e:
                print("url refresh failed:", e, flush=True)
                return False

    def worker(self, tid):
        session = requests.Session()
        while True:
            with self.lock:
                if self.next_piece >= self.npieces:
                    return
                idx = self.next_piece
                self.next_piece += 1
            if self.done[idx]:
                continue
            start = idx * PIECE
            end = min(start + PIECE, self.total) - 1
            for attempt in range(12):
                try:
                    r = session.get(
                        self.url,
                        headers={"Range": f"bytes={start}-{end}"},
                        timeout=(30, 180),
                    )
                    if r.status_code in (403, 410, 429):
                        if not self.refresh_url():
                            time.sleep(5 * (attempt + 1))
                        continue
                    r.raise_for_status()
                    data = r.content
                    if len(data) != end - start + 1:
                        raise IOError(f"short read {len(data)} != {end-start+1}")
                    data = cipher_at(start).decrypt(data)
                    os.pwrite(self.fd, data, start)
                    with self.lock:
                        self.done[idx] = True
                    self.save_progress()
                    break
                except Exception as e:
                    if attempt % 3 == 2:
                        self.refresh_url()
                    time.sleep(2 * (attempt + 1))
            else:
                print(f"PIECE {idx} FAILED permanently", flush=True)
                with self.lock:
                    self.next_piece = self.npieces  # abort all
                return

    def run(self):
        threads = [threading.Thread(target=self.worker, args=(i,)) for i in range(NTHREADS)]
        for t in threads:
            t.start()
        last = 0
        while any(t.is_alive() for t in threads):
            time.sleep(10)
            nd = sum(self.done)
            mb = nd * PIECE / 1e6
            rate = (nd * PIECE - last) / 10 / 1e6
            last = nd * PIECE
            print(f"progress: {nd}/{self.npieces} pieces  {mb:.0f}/{self.total/1e6:.0f} MB  {rate:.1f} MB/s", flush=True)
        for t in threads:
            t.join()
        os.fsync(self.fd)
        os.close(self.fd)
        if all(self.done):
            print("ALL PIECES DONE ->", OUT, flush=True)
            return 0
        print("INCOMPLETE", flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(DL().run())
