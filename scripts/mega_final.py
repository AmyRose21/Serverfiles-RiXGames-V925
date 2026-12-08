#!/usr/bin/env python3
"""
S100 FINAL — Parallel download + decrypt of RIS_Ver190715_ver1085.zip (2.11 GB).

PROVEN SCHEME (documented in LEARNING):
  * API:  POST g.api.mega.co.nz/cs?id=1  [{"a":"g","g":1,"ssl":2,"p":HANDLE}]
          -> response.g = single CDN url (string), response.s = size
  * RANGES: <g_url>/<start>-<end>  (PATH SUFFIX, inclusive; HTTP Range ignored!)
  * KEY:   urlkey k (32 B): X = k[0:16] ^ k[16:32]  (also the attr key)
  * DATA:  AES-128-CTR, initial IV = k[16:24] || 8 zero bytes, 128-bit counter.
          Per-chunk decrypt = fresh cipher, counter = IV + start//16.
          Chunk starts must be 16-aligned.
Resume: chunk bitmap in .state.json (base64), missing chunks re-fetched.
"""
import base64, json, os, sys, threading, time, urllib.request
from Crypto.Cipher import AES
from Crypto.Util import Counter

HANDLE = "sQMFFRxD"
KEYB64 = "4bLhcce8cq87cUqwNXLIcc33ryllAL1UnTN6dFX6LN0"
OUTDIR = "/home/z/my-project/uploads-1085"
FINAL  = os.path.join(OUTDIR, "RIS_Ver190715_ver1085.zip")
STATE  = os.path.join(OUTDIR, "chunks.state.json")
CHUNK  = 32 << 20          # 32 MiB chunks (16-aligned)
NWORK  = 6

def b64u_dec(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def api_g():
    body = json.dumps([{"a": "g", "g": 1, "ssl": 2, "p": HANDLE}]).encode()
    req = urllib.request.Request("https://g.api.mega.co.nz/cs?id=1", data=body,
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())[0]
    g, size = data["g"], int(data["s"])
    if not isinstance(g, str):
        raise RuntimeError("g is not a string: %r" % g)
    return g, size

def keys():
    k = b64u_dec(KEYB64)
    X = bytes(a ^ b for a, b in zip(k[0:16], k[16:32]))
    iv0 = k[16:24] + b"\x00" * 8
    return X, iv0

def decrypt_chunk(key, iv0, start, data):
    """Decrypt a 16-aligned chunk: fresh CTR with counter = start//16."""
    ctr = Counter.new(128, initial_value=int.from_bytes(iv0, "big") + start // 16)
    return AES.new(key, AES.MODE_CTR, counter=ctr).decrypt(data)

def fetch_range(g, start, end, retries=5):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(f"{g}/{start}-{end}",
                  headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=600) as r:
                return r.read()
        except Exception as e:
            print(f"    fetch {start}-{end} try{attempt}: {e}", flush=True)
            time.sleep(2 * (attempt + 1))
    return None

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    key, iv0 = keys()
    g, size = api_g()
    nchunks = (size + CHUNK - 1) // CHUNK
    print(f"size={size:,} chunks={nchunks} (chunk={CHUNK:,})", flush=True)

    done = [False] * nchunks
    if os.path.exists(STATE):
        st = json.load(open(STATE))
        done = [bool(x) for x in st.get("done", [])] or done
        if len(done) < nchunks:
            done += [False] * (nchunks - len(done))
    missing = [i for i in range(nchunks) if not done[i]]
    print(f"missing chunks: {len(missing)}", flush=True)
    if not missing:
        print("all chunks already done")
        finalize(size); return

    if not os.path.exists(FINAL) or os.path.getsize(FINAL) != size:
        with open(FINAL, "wb") as f:
            f.truncate(size)

    lock = threading.Lock()
    idxq = list(range(nchunks))
    stats = {"done": 0, "fail": 0}
    t0 = time.time()

    def save_state():
        with lock:
            json.dump({"done": done}, open(STATE, "w"))

    def worker(wid):
        while True:
            with lock:
                if not idxq: return
                i = idxq.pop(0)
                if done[i]: continue
            start = i * CHUNK
            end = min(start + CHUNK, size) - 1
            data = fetch_range(g, start, end)
            if data is None or len(data) != end - start + 1:
                with lock: stats["fail"] += 1
                if data is not None and len(data) != end - start + 1:
                    print(f"  w{wid} chunk{i}: BAD LEN {len(data)} want {end-start+1}", flush=True)
                with lock: idxq.append(i)   # requeue
                time.sleep(2)
                continue
            pt = decrypt_chunk(key, iv0, start, data)
            with lock:
                with open(FINAL, "r+b") as f:
                    f.seek(start); f.write(pt)
                done[i] = True
                stats["done"] += 1
                n = stats["done"]
                if n % 8 == 0 or n == nchunks:
                    rate = (n * CHUNK) / max(time.time() - t0, 1) / 1e6
                    print(f"  chunk {n}/{nchunks} ({rate:.1f} MB/s avg)", flush=True)
                if n % 16 == 0:
                    json.dump({"done": done}, open(STATE, "w"))
        # unreachable

    threads = [threading.Thread(target=worker, args=(w,)) for w in range(NWORK)]
    for t in threads: t.start()
    for t in threads: t.join()
    save_state()
    if not all(done):
        print("INCOMPLETE — rerun to resume:", sum(1 for d in done if not d), "missing")
        sys.exit(1)
    finalize(size)

def finalize(size):
    assert os.path.getsize(FINAL) == size, "size mismatch"
    with open(FINAL, "rb") as f:
        head, tail = f.read(8), None
        f.seek(-32, 2); tail = f.read(32)
    import hashlib
    h = hashlib.md5(open(FINAL, "rb").read()).hexdigest()  # 2.11GB md5 ~10s
    print("magic:", head.hex(), "| tail:", tail.hex())
    print("md5:", h)
    print("DONE:", FINAL)

if __name__ == "__main__":
    main()
