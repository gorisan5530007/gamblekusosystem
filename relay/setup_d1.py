# -*- coding: utf-8 -*-
"""2026-12-12: 中継の保存先を D1(無料で1日10万行まで書ける)にするための準備。1回だけ動かせばよい(何度動かしても同じ結果)。
1) D1 のデータベース kyotei を作る(あれば使う)  2) 表 kv を作る  3) 中継(kyotei-proxy)に D1 を DB という名前で結びつける(今の結びつきはそのまま)
必要: CLOUDFLARE_API_TOKEN に「D1 編集」と「Workers スクリプト編集」の権限"""
import json, os, sys, urllib.request, uuid
API = "https://api.cloudflare.com/client/v4"
TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip(); ACC = os.environ.get("CF_ACCOUNT_ID", "").strip(); NAME = "kyotei-proxy"


def call(method, path, data=None, ctype="application/json"):
    req = urllib.request.Request(API + path, data=data, method=method, headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:600]
        sys.exit(f"Cloudflare がエラーを返しました({e.code}) {method} {path.split('?')[0]}: {body}")


dbs = call("GET", f"/accounts/{ACC}/d1/database?name=kyotei").get("result") or []
db = next((d for d in dbs if d.get("name") == "kyotei"), None)
if not db:
    db = call("POST", f"/accounts/{ACC}/d1/database", json.dumps({"name": "kyotei"}).encode())["result"]; print("D1 kyotei を作りました")
else: print("D1 kyotei はもうあります")
dbid = db.get("uuid") or db.get("id")
call("POST", f"/accounts/{ACC}/d1/database/{dbid}/query", json.dumps({"sql": "CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT, exp INTEGER)"}).encode())
print("表 kv: OK")
st = call("GET", f"/accounts/{ACC}/workers/scripts/{NAME}/settings")["result"]
binds = st.get("bindings") or []
print("今の結びつき:", [(b.get("type"), b.get("name")) for b in binds])
if any(b.get("type") == "d1" and b.get("name") == "DB" for b in binds):
    print("D1 はもう結びついています")
    r = call("POST", f"/accounts/{ACC}/d1/database/{dbid}/query", json.dumps({"sql": "SELECT count(*) AS n, group_concat(substr(k,1,24), ' ') AS ks FROM (SELECT k FROM kv ORDER BY k LIMIT 40)"}).encode())
    print("D1 の中身(キーの名前だけ):", json.dumps((r.get("result") or [{}])[0].get("results"), ensure_ascii=False)[:900])
    sys.exit(0)
keep = []
for b in binds:
    if b.get("type") in ("secret_text", "secret_key"): keep.append({"type": "inherit", "name": b["name"]})
    else: keep.append(b)
keep.append({"type": "d1", "name": "DB", "id": dbid})
bd = "----kyotei" + uuid.uuid4().hex
body = (f'--{bd}\r\nContent-Disposition: form-data; name="settings"\r\nContent-Type: application/json\r\n\r\n{json.dumps({"bindings": keep})}\r\n--{bd}--\r\n').encode()
r = call("PATCH", f"/accounts/{ACC}/workers/scripts/{NAME}/settings", body, f"multipart/form-data; boundary={bd}")
print("結びつけました:", [(b.get("type"), b.get("name")) for b in (r.get("result") or {}).get("bindings", [])])
