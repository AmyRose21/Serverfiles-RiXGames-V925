#!/usr/bin/env python3
"""
S100 — MEGA downloader for the Rakion v1085 international files.
Link: https://mega.nz/file/sQMFFRxD#4bLhcce8cq87cUqwNXLIcc33ryllAL1UnTN6dFX6LN0

MEGA protocol (file links):
  1) API POST  https://g.api.mega.co.nz/cs?id=1&n=<handle>
     body [{"a":"g","p":"<handle>","n":""}]  ->  [{s:size, at:attrs_b64, g:dl_url}]
  2) Download the 'g' URL (binary, AES-128-CTR encrypted)
  3) Key from URL fragment: 43-char base64url = 32 bytes
       key[0:16]  = AES-128 data key
       key[16:24] = CTR nonce (top half of counter block)
       key[24:32] = integrity check = key[0:8] XOR key[16:24]
  4) Attributes ('at') = base64url blob, AES-128-ECB decrypt with key[0:16]
     -> JSON {"n":"filename", ...}
Resumable: appends with HTTP Range when the target part-file exists.
"""
import base64, json, os, sys, time, urllib.request

HANDLE  = "sQMFFRxD"
KEYB64  = "4bLhcce8cq87cUqwNXLIcc33ryllAL1UnTN6dFX6LN0"
OUTDIR  = "/home/z/my-project/uploads-1085"
PART    = os.path.join(OUTDIR, "mega_download.bin")
CHUNK   = 1 << 20  # 1 MiB

def b64u_dec(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def api_get_file_info():
    body = json.dumps([{"a": "g", "p": HANDLE, "n": ""}]).encode()
    last_err = None
    for host in ("g.api.mega.co.nz", "api.mega.co.nz"):
        url = f"https://{host}/cs?id=1&n={HANDLE}"
        try:
            req = urllib.request.Request(url, data=body, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "Content-Type": "application/json",
            })
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode())
            if isinstance(data, list) and data and not isinstance(data[0], int):
                return data[0]
            last_err = f"{host} returned error payload: {data!r}"
        except Exception as e:
            last_err = f"{host}: {e}"
    raise SystemExit(f"MEGA API failed: {last_err}")

def derive_keys():
    raw = b64u_dec(KEYB64)
    if len(raw) == 16:          # legacy 22-char link key: zero-IV CTR
        return raw, None, None
    if len(raw) != 32:
        raise SystemExit(f"unexpected key length {len(raw)}")
    aes_key, nonce, check = raw[0:16], raw[16:24], raw[24:32]
    ok = bytes(a ^ b for a, b in zip(aes_key[:8], nonce)) == check
    print(f"key integrity (xor check): {'OK' if ok else 'MISMATCH (continuing)'}")
    return aes_key, nonce, check

def decrypt_attrs(at_b64: str, aes_key: bytes):
    from Crypto.Cipher import AES
    blob = b64u_dec(at_b64)
    if len(blob) % 16:
        blob = blob[: len(blob) - (len(blob) % 16)]  # trim to block
    plain = AES.new(aes_key, AES.MODE_ECB).decrypt(blob)
    try:
        s = plain.decode("utf-8", "replace")
        i, j = s.find("{"), s.rfind("}")
        if i >= 0 and j > i:
            return json.loads(s[i : j + 1])
    except Exception:
        pass
    return {"_raw": plain[:64].hex()}

def download(info):
    g, size = info["g"], int(info["s"])
    have = os.path.getsize(PART) if os.path.exists(PART) else 0
    if have > size:
        os.remove(PART); have = 0
    if have == size:
        print(f"already fully downloaded ({size} bytes)")
        return
    t0 = time.time()
    while have < size:
        req = urllib.request.Request(g)
        if have:
            req.add_header("Range", f"bytes={have}-")
        req.add_header("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)")
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                if have and r.status == 200:  # server ignored Range -> restart
                    print("server ignored Range, restarting from 0")
                    have = 0
                    os.remove(PART)
                    continue
                with open(PART, "ab" if have else "wb") as f:
                    while True:
                        buf = r.read(CHUNK)
                        if not buf:
                            break
                        f.write(buf); have += len(buf)
                        done = have / size
                        if int(done * 100) % 5 == 0:
                            rate = have / max(time.time() - t0, 1e-6) / 1024
                            print(f"\r{have}/{size} bytes ({done:.1%}, {rate:.0f} KiB/s)",
                                  end="", flush=True)
        except Exception as e:
            print(f"\ntransient error at {have}: {e}; retrying in 5s")
            time.sleep(5)
    print(f"\ndownload complete: {have} bytes in {time.time()-t0:.0f}s")

def decrypt_file(aes_key, nonce, size, out_path):
    from Crypto.Cipher import AES
    from Crypto.Util import Counter
    import hashlib
    if nonce is not None:
        ctr = Counter.new(64, prefix=nonce, initial_value=0)
    else:
        ctr = Counter.new(128, initial_value=0)
    cipher = AES.new(aes_key, AES.MODE_CTR, counter=ctr)
    h = hashlib.md5()
    with open(PART, "rb") as fi, open(out_path, "wb") as fo:
        while True:
            buf = fi.read(CHUNK)
            if not buf:
                break
            d = cipher.decrypt(buf)
            fo.write(d); h.update(d)
    print(f"decrypted -> {out_path}")
    print(f"size={os.path.getsize(out_path)} md5={h.hexdigest()}")
    with open(out_path, "rb") as f:
        magic = f.read(16)
    print("magic:", magic[:8].hex(), repr(magic[:8]))

def main():
    os.makedirs(OUTDIR, exist_ok=True)
    print("== S100 MEGA download: Rakion v1085 international ==")
    aes_key, nonce, check = derive_keys()
    print(f"aes_key={aes_key.hex()} nonce={nonce.hex() if nonce else '(zero IV)'}")
    info = api_get_file_info()
    print(f"API: size={info.get('s')} bytes")
    attrs = decrypt_attrs(info.get("at", ""), aes_key)
    print(f"attributes: {attrs}")
    download(info)
    name = str(attrs.get("n", "mega_download.bin"))
    name = name.replace("/", "_").replace("\\", "_")
    out = os.path.join(OUTDIR, name)
    decrypt_file(aes_key, nonce, int(info["s"]), out)
    print("DONE — file:", out)

if __name__ == "__main__":
    main()
