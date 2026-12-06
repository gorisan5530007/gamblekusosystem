# -*- coding: utf-8 -*-
"""GitHub Actions から中継(kyotei-proxy)のプログラムだけを差し替える(2026-12-06)。
・今動いている中継から鍵(KEY)を読み、relay/kyotei-proxy-worker.template.js の __KYOTEI_KEY__ に入れて送る
・設定(KV・Cron・変数など)はそのまま。鍵はログに出さない
必要な Secrets: CLOUDFLARE_API_TOKEN(Workers スクリプトの編集)。CF_ACCOUNT_ID は無ければ自動で探す"""
import email, json, os, re, sys, urllib.request, uuid

API = "https://api.cloudflare.com/client/v4"
TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
NAME = os.environ.get("WORKER_NAME", "kyotei-proxy")
if not TOKEN: sys.exit("CLOUDFLARE_API_TOKEN が登録されていません")


def call(method, path, data=None, ctype=None, raw=False):
    req = urllib.request.Request(API + path, data=data, method=method, headers={"Authorization": f"Bearer {TOKEN}"})
    if ctype: req.add_header("Content-Type", ctype)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read(); ct = r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        sys.exit(f"Cloudflare がエラーを返しました({e.code}) {path}: {e.read().decode('utf-8', 'replace')[:400]}")
    return (body, ct) if raw else json.loads(body)


acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
if not acc:
    accs = call("GET", "/accounts").get("result") or []
    if len(accs) != 1: sys.exit(f"アカウントを1つに決められません({len(accs)}件)。Secrets に CF_ACCOUNT_ID を入れてください")
    acc = accs[0]["id"]

body, ct = call("GET", f"/accounts/{acc}/workers/scripts/{NAME}/content/v2", raw=True)
text = body.decode("utf-8", "replace")
if "multipart" in ct:
    msg = email.message_from_bytes(b"Content-Type: " + ct.encode() + b"\r\n\r\n" + body)
    text = "\n".join(p.get_payload(decode=True).decode("utf-8", "replace") for p in msg.walk() if not p.is_multipart())
m = re.search(r'const KEY = "([^"]+)"', text)
if not m or m.group(1) == "__KYOTEI_KEY__": sys.exit("今の中継から鍵を読めませんでした(差し替えはしていません)")
key = m.group(1)
print(f"::add-mask::{key}")

src = open(os.path.join(os.path.dirname(__file__), "kyotei-proxy-worker.template.js"), encoding="utf-8").read()
if src.count("__KYOTEI_KEY__") != 1: sys.exit("テンプレートの __KYOTEI_KEY__ が1か所ではありません")
src = src.replace("__KYOTEI_KEY__", key)
ver = re.search(r'const VER_STAR = "([^"]+)"', src)

b = "----kyotei" + uuid.uuid4().hex
parts = [
    f'--{b}\r\nContent-Disposition: form-data; name="metadata"\r\nContent-Type: application/json\r\n\r\n{json.dumps({"main_module": "worker.js"})}\r\n'.encode(),
    f'--{b}\r\nContent-Disposition: form-data; name="worker.js"; filename="worker.js"\r\nContent-Type: application/javascript+module\r\n\r\n'.encode() + src.encode("utf-8") + b"\r\n",
    f"--{b}--\r\n".encode(),
]
r = call("PUT", f"/accounts/{acc}/workers/scripts/{NAME}/content", data=b"".join(parts), ctype=f"multipart/form-data; boundary={b}")
if not r.get("success"): sys.exit("差し替えに失敗しました: " + json.dumps(r.get("errors"), ensure_ascii=False)[:400])

body, ct = call("GET", f"/accounts/{acc}/workers/scripts/{NAME}/content/v2", raw=True)
ok = ver and ver.group(1) in body.decode("utf-8", "replace")
print(f"中継を差し替えました: {NAME} 版 {ver.group(1) if ver else '?'} 確認={'OK' if ok else '版の文字が見つからない'}")
if not ok: sys.exit(1)
