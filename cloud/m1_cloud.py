# -*- coding: utf-8 -*-
"""2026-12-23: 1マーク予想の動画を、配信パソコンではなく GitHub Actions で作る。
・配信パソコン(メモリ約4GB)が、ライブ画面の中で1マーク予想を計算するたびに固まったため。
・中継の公開データ(?live=1)を見て、予想が出たレース(締切前)を見つけたら、ライブ画面と同じ手順で1周を計算し、
  絵を1コマずつ写して webm の動画にして中継へ置く。ライブ画面はその動画を流すだけにする。
・シミュの1点(1周の着順)も、ここから締切前に中継へ送る(?simpick。後出しは中継がはじく)。
・鍵(KEY)は中継から読み、ログには出さない。
使い方: python cloud/m1_cloud.py [--once v-r] [--minutes 345]"""
import base64, email, json, os, re, subprocess, sys, tempfile, time, urllib.request
from datetime import datetime, timedelta, timezone

RELAY = "https://kyotei-proxy.gorisan5530007.workers.dev/"
LIVE = os.environ.get("M1_LIVE") or "https://kyotei-site.gorisan5530007.workers.dev/kyotei-live.html?m1=0"
JST = timezone(timedelta(hours=9))
UA = {"User-Agent": "kyotei-m1-cloud"}


def now(): return datetime.now(JST)


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r: return json.loads(r.read())


def relay_key():
    tok = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip(); acc = os.environ.get("CF_ACCOUNT_ID", "").strip()
    if not tok or not acc: sys.exit("CLOUDFLARE_API_TOKEN / CF_ACCOUNT_ID がありません")
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4/accounts/{acc}/workers/scripts/kyotei-proxy/content/v2", headers={"Authorization": f"Bearer {tok}"})
    with urllib.request.urlopen(req, timeout=60) as r: body = r.read(); ct = r.headers.get("Content-Type", "")
    text = body.decode("utf-8", "replace")
    if "multipart" in ct:
        msg = email.message_from_bytes(b"Content-Type: " + ct.encode() + b"\r\n\r\n" + body)
        text = "\n".join(p.get_payload(decode=True).decode("utf-8", "replace") for p in msg.walk() if not p.is_multipart())
    m = re.search(r'const KEY = "([^"]+)"', text)
    if not m: sys.exit("中継から鍵を読めませんでした")
    if os.environ.get("GITHUB_ACTIONS"): print(f"::add-mask::{m.group(1)}")
    return m.group(1)


REC_JS = r"""async (p) => {
  const t0 = Date.now();
  const [j, src] = await Promise.all([fetch(M1API + `${p.v}-${p.r}&_=` + Date.now()).then(r => r.json()), m1Page()]);
  if (j.error) throw new Error("m1: " + j.error);
  const prog = m1Text(j.prog), choku = m1Text(j.choku), date = jstNow().toISOString().slice(0, 10);
  const w = $("m1"), f = document.createElement("iframe");
  f.srcdoc = src.replace("<head>", "<head><script>window.__M1EMBED=1;window.MC_OFF=1;window.__M1LIVE=1<\/script>");
  w.style.display = "block";
  await new Promise((res, rej) => { const to = setTimeout(() => rej(new Error("ready timeout")), 30000);
    const on = e => { if (e.source === f.contentWindow && e.data && e.data.type === "kyotei1m-ready") { clearTimeout(to); removeEventListener("message", on); res(); } };
    addEventListener("message", on); w.appendChild(f); });
  const W = f.contentWindow;
  W.postMessage({ type: "kyotei1m", prog, choku, odds: "", venue: p.ven, rno: String(p.r), date, night: ["桐生", "蒲郡", "住之江", "丸亀", "下関", "若松", "大村"].includes(p.ven) }, "*");
  let ok = false; for (let i = 0; i < 120 && !ok; i++) { await new Promise(r => setTimeout(r, 250)); try { const S = W.eval("SIM"); ok = !!(S && S.boats && S.boats.length && W.document.getElementById("sim")); } catch (e) {} }
  if (!ok) throw new Error("no sim");
  const cv = W.document.getElementById("sim");
  W.document.documentElement.style.background = "#0b1220";
  cv.style.cssText = "position:fixed;left:109px;top:56px;width:1062px;height:664px;z-index:99999;background:#0b1220";
  f.style.visibility = "visible";
  await new Promise(r => setTimeout(r, 600));
  const S = W.eval("SIM"); try { W.simPause(); } catch (e) {}
  W.lapExtend(1);
  const c = (S.lapRes || []).slice(0, 3).map(x => x.b).join("-");
  const t1 = S.t1; S.t = Math.max(S.t0, -5);
  const frames = []; let guard = 0;
  while (guard++ < 600) { W.simDraw(); frames.push(cv.toDataURL("image/jpeg", 0.88)); if (S.t >= t1) break; S.t = Math.min(t1, S.t + 0.18); }
  return { c, frames, w: cv.width, h: cv.height, sec: (Date.now() - t0) / 1000 };
}"""


def record(page, p):
    page.goto(LIVE, wait_until="load"); page.wait_for_timeout(1500)
    return page.evaluate(REC_JS, p)


def encode(rec, out):
    d = tempfile.mkdtemp()
    fr = rec["frames"]; fr = fr + [fr[-1]] * 25   # 最後の形を2.5秒見せる
    for i, u in enumerate(fr):
        open(os.path.join(d, f"{i:04d}.jpg"), "wb").write(base64.b64decode(u.split(",", 1)[1]))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "10", "-i", os.path.join(d, "%04d.jpg"),
                    "-vf", "scale=960:600:flags=lanczos,format=yuv420p", "-c:v", "libvpx", "-b:v", "700k", "-crf", "12",
                    "-deadline", "realtime", "-cpu-used", "8", "-an", out], check=True)
    return os.path.getsize(out)


def upload(key, vr, path, c):
    data = open(path, "rb").read()
    url = f"{RELAY}?key={key}&m1vidput={vr}&c={c}"
    req = urllib.request.Request(url, data=data, method="POST", headers={**UA, "Content-Type": "video/webm"})
    with urllib.request.urlopen(req, timeout=60) as r: return r.read().decode()


def simpick(vr, c):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{RELAY}?simpick={vr}&c={c}", headers=UA), timeout=20) as r: return r.read().decode()
    except Exception as e: return str(e)


def saved(vr):
    """2026-12-27: 中継が判定のついでに残した出走表・直前情報があるか(公式を読みに行かずに済む)"""
    try: return not get_json(f"{RELAY}?m1={vr}&kv=1&_={int(time.time())}").get("error")
    except Exception: return False


def next_run():
    """2026-12-27: 終わる前に次の回を頼む(決まった時刻の起動は来ないことが多く、12/26 は 20:06〜20:53 が空いた)。
    concurrency で、この回が終わるまで待ってから始まる"""
    tok = os.environ.get("GH_TOKEN", "").strip(); repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not tok or not repo: return
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/actions/workflows/m1-cloud.yml/dispatches", data=b'{"ref":"main"}', method="POST",
                                 headers={**UA, "Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: print("次の回を頼みました", r.status, flush=True)
    except Exception as e: print("次の回を頼めませんでした:", str(e)[:120], flush=True)


def tomin(hm): h, m = hm.split(":"); return int(h) * 60 + int(m)


def main():
    a = sys.argv[1:]
    once = a[a.index("--once") + 1] if "--once" in a else None
    minutes = float(a[a.index("--minutes") + 1]) if "--minutes" in a else 345
    key = relay_key() if not os.environ.get("M1_NOUPLOAD") else ""
    from playwright.sync_api import sync_playwright
    end = time.time() + minutes * 60
    done = set(); fails = {}; nxt = {}; finished = False
    h = now().hour + now().minute / 60
    if not once and 2.0 <= h < 7.8:   # 早く起動したら、レースが始まるまで待つ(2026-12-27: 5時から → 2時から。12/26 は 3:56 の回がすぐ終わり、次が 8:54 だった)
        w = min((7.8 - h) * 3600, end - time.time()); print(f"レースの時間まで {w / 60:.0f} 分待ちます", flush=True); time.sleep(w); h = now().hour + now().minute / 60
        if h < 7.4: next_run(); return
    if not once and not (7.4 <= h < 23.3): print("レースの時間外なので何もしない"); return
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--disable-dev-shm-usage"])
        page = br.new_page(viewport={"width": 1280, "height": 720})
        page.on("pageerror", lambda e: None)
        while time.time() < end:
            try:
                L = get_json(RELAY + f"?live=1&_={int(time.time())}")
            except Exception as e:
                print("live 読めず:", e); time.sleep(30); continue
            nm = now().hour * 60 + now().minute
            todo = []
            if once:
                v, r = once.split("-"); x = next((q for q in (L.get("picks") or []) + (L.get("races") or []) if f"{q.get('v')}-{q.get('r')}" == once), None)
                todo = [{"v": int(v), "r": int(r), "ven": (x or {}).get("ven", ""), "dl": (x or {}).get("dl", "")}]
            else:
                for q in (L.get("picks") or [])[:6]:
                    vr = f"{q['v']}-{q['r']}"
                    if vr in done or q.get("win") or not q.get("dl"): continue
                    if tomin(q["dl"]) - nm < 2: done.add(vr); continue
                    todo.append({"v": q["v"], "r": q["r"], "ven": q.get("ven", ""), "dl": q["dl"]})
                # 2026-12-27: オリ展の遅い場は判定が締切3分前になり、計算が間に合わないことがあった。締切9分前から、判定を待たずに計算する
                have = {f"{q['v']}-{q['r']}" for q in todo}
                for q in L.get("races") or []:
                    vr = f"{q['v']}-{q['r']}"
                    if vr not in done and vr not in have and q.get("dl") and 2 <= tomin(q["dl"]) - nm <= 9: todo.append({"v": q["v"], "r": q["r"], "ven": q.get("ven", ""), "dl": q["dl"]})
                todo = [q for q in todo if nxt.get(f"{q['v']}-{q['r']}", 0) <= time.time()]
                todo.sort(key=lambda q: tomin(q["dl"]))
            for p in todo[:1]:
                vr = f"{p['v']}-{p['r']}"
                if not once and tomin(p["dl"]) - nm > 4 and not saved(vr): nxt[vr] = time.time() + 30; continue   # まだ材料がない
                try:
                    rec = record(page, p)
                    pick = simpick(vr, rec["c"]) if re.fullmatch(r"\d-\d-\d", rec["c"] or "") and not once else "-"
                    out = os.path.join(tempfile.gettempdir(), f"m1_{vr}.webm"); size = encode(rec, out)
                    up = upload(key, vr, out, rec["c"]) if key else "(送らない)"
                    done.add(vr)
                    print(now().strftime("%H:%M:%S"), f"{p['ven']}{p['r']}R 締切{p['dl']} 着順{rec['c']} 計算{rec['sec']:.0f}秒 コマ{len(rec['frames'])} {size//1024}KB 中継:{up[:60]} 1点:{pick[:60]}", flush=True)
                except Exception as e:
                    fails[vr] = fails.get(vr, 0) + 1
                    nxt[vr] = time.time() + 40   # 2026-12-27: すぐやり直しても同じ理由で断られるので、少しおく
                    if fails[vr] >= 4: done.add(vr)   # 4回だめなら、あきらめて次へ
                    print(now().strftime("%H:%M:%S"), f"{vr} できず({fails[vr]}回目):", str(e)[:200], flush=True)
                    try: page.close()
                    except Exception: pass
                    page = br.new_page(viewport={"width": 1280, "height": 720})
            if once: break
            races = L.get("races") or []
            if races and all(tomin(r.get("dl", "00:00")) < nm + 2 for r in races) and nm > 20 * 60:
                print("今日のレースは終わり"); finished = True; break
            if not todo: time.sleep(15)
        br.close()
    if not once and not finished and now().hour + now().minute / 60 < 22.5: next_run()


if __name__ == "__main__":
    main()
