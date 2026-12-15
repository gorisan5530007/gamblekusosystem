# -*- coding: utf-8 -*-
"""2026-12-15: スマホ版デスク(GitHub の kyotei-analysis-desk.html)のデータの部分だけを、パソコン版と同じにする。
・パソコンが毎朝、下ごしらえデータ(digest)と一緒に STADIUM・RATING・EDGE のブロックを中継へ送る
・ここでは中継(?deskdata=1)から読み、デスクの /*X_BEGIN*/…/*X_END*/ の中身だけを入れ替える(画面やしくみには触らない)
・パソコン版の方が新しいときだけ入れ替える。鍵は Cloudflare から読み、ログに出さない
必要な Secrets: CLOUDFLARE_API_TOKEN"""
import email, json, os, re, sys, urllib.request, urllib.parse, urllib.error

API = "https://api.cloudflare.com/client/v4"
TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
ACC = os.environ.get("CF_ACCOUNT_ID", "").strip()
RELAY = os.environ.get("RELAY_URL", "https://kyotei-proxy.gorisan5530007.workers.dev").rstrip("/")
DESK = os.path.join(os.path.dirname(__file__), "..", "kyotei-analysis-desk.html")
NAMES = ("STADIUM", "RATING", "EDGE")
if not TOKEN: sys.exit("CLOUDFLARE_API_TOKEN が登録されていません")


def relay_key():
    req = urllib.request.Request(API + f"/accounts/{ACC}/workers/scripts/kyotei-proxy/content/v2", headers={"Authorization": f"Bearer {TOKEN}"})
    with urllib.request.urlopen(req, timeout=60) as r: body = r.read(); ct = r.headers.get("Content-Type", "")
    text = body.decode("utf-8", "replace")
    if "multipart" in ct:
        msg = email.message_from_bytes(b"Content-Type: " + ct.encode() + b"\r\n\r\n" + body)
        text = "\n".join(p.get_payload(decode=True).decode("utf-8", "replace") for p in msg.walk() if not p.is_multipart())
    m = re.search(r'const KEY = "([^"]+)"', text)
    if not m: sys.exit("中継から鍵を読めませんでした")
    print(f"::add-mask::{m.group(1)}")
    return m.group(1)


def asof(block):
    m = re.search(r'"asof":"([\d-]+)"', block); return m.group(1) if m else ""


key = relay_key()
req = urllib.request.Request(RELAY + "/?" + urllib.parse.urlencode({"key": key, "deskdata": 1}), headers={"User-Agent": "kyotei-desk-sync/1.0"})
try:
    with urllib.request.urlopen(req, timeout=60) as r: blk = json.loads(r.read().decode("utf-8"))
except urllib.error.HTTPError as e:
    print(f"中継にまだデータがありません({e.code})。何もしません"); sys.exit(0)
h = open(DESK, encoding="utf-8").read(); h0 = h
for n in NAMES:
    new = blk.get(n) or ""
    pat = re.compile(r"/\*%s_BEGIN\*/.*?/\*%s_END\*/" % (n, n), re.S)
    if not new.startswith(f"/*{n}_BEGIN*/") or not new.endswith(f"/*{n}_END*/"): print(f"{n}: 中継のデータの形が違うので入れ替えません"); continue
    m = pat.search(h)
    if not m: print(f"{n}: デスクに区切りがありません"); continue
    a, b = asof(m.group(0)), asof(new)
    if b <= a: print(f"{n}: いまのデスク {a} / パソコン版 {b} → そのまま"); continue
    try: json.loads(re.search(r"const %s=(.*);/\*%s_END\*/" % (n, n), new, re.S).group(1))
    except Exception as e: print(f"{n}: データを読めないので入れ替えません: {e}"); continue
    h = h[:m.start()] + new + h[m.end():]; print(f"{n}: {a} → {b} に入れ替え")
if h != h0:
    open(DESK, "w", encoding="utf-8").write(h)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a") as f: f.write("changed=1\n")
