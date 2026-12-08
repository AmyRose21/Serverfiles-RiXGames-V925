#!/usr/bin/env python3
"""
S100 — MEGA stage-2: download + decrypt RIS_Ver190715_ver1085.zip (2.11 GB).
Proven API call: [{"a":"g","v":2,"p":HANDLE,"ssl":2,"g":1}] -> g = ARRAY of urls.
Real file key = urlkey[0:16] XOR urlkey[16:32] (verified by attr decrypt).
Data = AES-128-CTR; counter scheme verified against ZIP magic before bulk.
Parallel range download across the multiple g URLs, then decrypt + verify.
"""
import base64, hashlib, json, os, sys, threading, time, urllib.request

HANDLE = "sQMFFRxD"
KEYB64 = "4bLhcce8cq87cUqwNXLIcc33ryllAL1UnTN6dFX6LN0"
OUTDIR = "/home/z/my-project/uploads-1085"
PART   = os.path.join(OUTDIR, "ris1085.bin.enc")
FINAL  = os.path.join(OUTDIR, "RIS_Ver190715_ver1085.zip")

def b64u_dec(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def get_urls():
    body = json.dumps([{"a": "g", "v": 2, "p": HANDLE, "ssl": 2, "g": 1}]).encode()
    req = urllib.request.Request("https://g.api.mega.co.nz/cs?id=1", data=body,
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    info = data[0]
    urls = info["g"] if isinstance(info["g"], list) else [info["g"]]
    return int(info["s"]), urls

def real_key():
    k = b64u_dec(KEYB64)
    return bytes(a ^ b for a, b in zip(k[0:16], k[16:32]))

def fetch(url, start, end, out, retries=6):
    """Fetch byte range [start, end] inclusive into file object/name out."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            req.add_header("Range", f"bytes={start}-{end}")
            req.add_header("User-Agent", "Mozilla/5.0")
            with urllib.request.urlopen(req, timeout=300) as r:
                with open(out, "wb") as f:
                    while True:
                        buf = r.read(1 << 20)
                        if not buf:
                            break
                        f.write(buf)
            want = end - start + 1
            if os.path.getsize(out) == want:
                return True
        except Exception as e:
            print(f"  range {start}-{end} attempt {attempt}: {e}", flush=True)
            time.sleep(3 * (attempt + 1))
    return False

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    size, urls = get_urls()
    print(f"size={size:,} urls={len(urls)}")
    key = real_key()
    print(f"real key={key.hex()}")

    if os.path.exists(FINAL) and os.path.getsize(FINAL) == size:
        print("already done:", FINAL); return

    # --- probe: first 32 bytes, verify CTR scheme via ZIP magic ---
    probe_enc = os.path.join(OUTDIR, "probe.enc")
    ok = fetch(urls[0], 0, 31, probe_enc)
    if not ok:
        raise SystemExit("probe fetch failed")
    enc = open(probe_enc, "rb").read()
    k = b64u_dec(KEYB64)
    from Crypto.Cipher import AES
    from Crypto.Util import Counter
    cands = {
      "CTR(key=xor,128bit ctr@0)": (key, Counter.new(128, initial_value=0)),
      "CTR(key=k0,nonce=k16:24)": (k[0:16], Counter.new(64, prefix=k[16:24], initial_value=0)),
      "CTR(key=k0,128bit ctr@0)": (k[0:16], Counter.new(128, initial_value=0)),
      "CBC(key=xor)": (key, None),
    }
    scheme = None
    for name, (ck, ctr) in cands.items():
        if ctr is None:
            pt = AES.new(ck, AES.MODE_CBC, b"\0" * 16).decrypt(enc[:16])
        else:
            pt = AES.new(ck, AES.MODE_CTR, counter=ctr).decrypt(enc[:16])
        print(f"  {name}: {pt[:6].hex()} {pt[:4]!r}")
        if pt[:4] == b"PK\x03\x04":
            scheme = (name, ck, ctr)
            print("*** DATA SCHEME:", name)
            break
    if not scheme:
        # zip64/multipart? check for RAR/7z too
        for name, (ck, ctr) in cands.items():
            pt = AES.new(ck, AES.MODE_CTR, counter=ctr).decrypt(enc[:16]) if ctr else \
                 AES.new(ck, AES.MODE_CBC, iv=b"\0"*16).decrypt(enc[:16])
            if pt[:4] in (b"Rar!", b"7z\xbc\xaf"):
                scheme = (name, ck, ctr); print("*** DATA SCHEME:", name); break
    if not scheme:
        raise SystemExit("no scheme produced a known archive magic")

    # --- bulk: 4 parallel workers, each a contiguous span; resume-safe chunks ---
    NWORK = min(4, len(urls))
    span = size // NWORK + 1
    parts = []
    threads, errors = [], []
    t0 = time.time()
    def worker(i, start, end, url):
        # split span into 64 MB subchunks for resumability
        CH = 64 << 20
        pos = start
        pfile = os.path.join(OUTDIR, f"part{i}.enc")
        mode = "wb"
        # resume: if existing part file covers from `start`, keep appending
        if os.path.exists(pfile):
            done = os.path.getsize(pfile)
            if done and done <= (end - start + 1):
                pos = start + done
                mode = "ab"
        with open(pfile, mode) as f:
            while pos <= end:
                sub_end = min(pos + CH - 1, end)
                ok = fetch(url, pos, sub_end, os.path.join(OUTDIR, f"part{i}.tmp"))
                if not ok:
                    errors.append(i); return
                with open(os.path.join(OUTDIR, f"part{i}.tmp"), "rb") as t:
                    while True:
                        buf = t.read(1 << 20)
                        if not buf: break
                        f.write(buf)
                pos = sub_end + 1
                pct = (pos - start) / max(end - start + 1, 1) * 100
                print(f"  w{i}: {pct:.0f}% ({pos-start:,}/{end-start+1:,})", flush=True)
        parts.append((start, pfile))
    spans = [(i, i * span, min((i + 1) * span - 1, size - 1)) for i in range(NWORK)]
    for i, s, e in spans:
        th = threading.Thread(target=worker, args=(i, s, e, urls[i % len(urls)]))
        th.start(); threads.append(th)
    for th in threads:
        th.join()
    if errors:
        raise SystemExit(f"workers failed: {errors} — rerun to resume")
    parts.sort()
    with open(PART, "wb") as out:
        for _, pf in parts:
            with open(pf, "rb") as f:
                while True:
                    buf = f.read(1 << 22)
                    if not buf: break
                    out.write(buf)
    assert os.path.getsize(PART) == size, "assembled size mismatch"
    print(f"assembled {size:,} bytes in {time.time()-t0:.0f}s")

    # --- decrypt ---
    name, ck, ctr = scheme
    ctr2 = Counter.new(128, initial_value=0) if "128bit" in name else \
           Counter.new(64, prefix=k[16:24], initial_value=0)
    cipher = AES.new(ck, AES.MODE_CTR, counter=ctr2)
    h = hashlib.md5()
    with open(PART, "rb") as fi, open(FINAL, "wb") as fo:
        while True:
            buf = fi.read(1 << 22)
            if not buf: break
            d = cipher.decrypt(buf)
            fo.write(d); h.update(d)
    print(f"decrypted -> {FINAL}  md5={h.hexdigest()}")
    with open(FINAL, "rb") as f:
        magic = f.read(8)
    print("magic:", magic.hex())
    for pf in parts:
        os.remove(pf[1])
    os.remove(PART)
    print("DONE")

if __name__ == "__main__":
    main()
