# -*- coding: utf-8 -*-
"""2026-12-23: 1マーク予想の動画を、配信パソコンではなく GitHub Actions で作る。
・配信パソコン(メモリ約4GB)が、ライブ画面の中で1マーク予想を計算するたびに固まったため。
・中継の公開データ(?live=1)を見て、予想が出たレース(締切前)を見つけたら、ライブ画面と同じ手順で1周を計算し、
  絵を1コマずつ写して webm の動画にして中継へ置く。ライブ画面はその動画を流すだけにする。
・シミュ12点のもと(1周の1〜5着の着順)も、ここから締切前に中継へ送る(?simpick。後出しは中継がはじく)。
・AIの単勝(デスクの「単勝(試し)」)も、ここで計算して締切前に中継へ送る(2026-12-28)。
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
  if (!ok) { let why = ""; try { why = W.eval(`JSON.stringify({sim: typeof SIM === "undefined" ? "none" : SIM === null ? "null" : Object.keys(SIM).length, t: document.body.innerText.replace(/\\s+/g, " ").slice(0, 400)})`); } catch (e) { why = String(e); } throw new Error("no sim " + why); }   // 2027-01-01: 理由も記録に残す
  const cv = W.document.getElementById("sim");
  W.document.documentElement.style.background = "#0b1220";
  cv.style.cssText = "position:fixed;left:109px;top:56px;width:1062px;height:664px;z-index:99999;background:#0b1220";
  f.style.visibility = "visible";
  await new Promise(r => setTimeout(r, 600));
  const S = W.eval("SIM"); try { W.simPause(); } catch (e) {}
  W.lapExtend(1);
  const c = (S.lapRes || []).slice(0, 3).map(x => x.b).join("-");
  const c5 = (S.lapRes || []).slice(0, 5).map(x => x.b).join("-");   // 2026-12-29: シミュ12点(1着1・2位/2着1〜3位/3着1〜5位)
  const t1 = S.t1; S.t = Math.max(S.t0, -5);
  const frames = []; let guard = 0;
  while (guard++ < 600) { W.simDraw(); frames.push(cv.toDataURL("image/jpeg", 0.88)); if (S.t >= t1) break; S.t = Math.min(t1, S.t + 0.18); }
  return { c, c5, frames, w: cv.width, h: cv.height, sec: (Date.now() - t0) / 1000 };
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


# ── 2026-12-28: AIの単勝。公開版デスクの「単勝(試し)」をそのまま動かして計算し、締切前に中継へ送る。
#    ページ(出走表・直前情報・オッズ・オリ展)は、中継が判定したときに残したものを使うので、公式サイトには読みに行かない
DESK = os.environ.get("M1_DESK") or "https://kyotei-site.gorisan5530007.workers.dev/kyotei-analysis-desk.html?scan=1"
TAN_JS = r"""async (p) => {
  const S = (id, v) => { document.getElementById(id).value = v; };
  S("proxyUrl", p.relay); S("proxyKey", "x"); try { document.getElementById("notifyToggle").checked = false; } catch (e) {}
  S("comboVenue", p.ven); S("comboRno", String(p.r)); S("comboDate2", p.date);
  window.saveProxy = () => {};
  await autoFetchCombo(true);
  const A = window.__lastAuto || {}; for (const k of ["prog", "choku", "odds"]) if (A[k] !== "ok") throw new Error(k + ": " + A[k]);
  let m = tanshoMaterial(); if (typeof m === "string") return { skip: m };
  await tanshoLoad(); m = tanshoMaterial(); if (typeof m === "string") return { skip: m };
  const o = tanshoCalc(window.TANSHO_M, m.X, m.RC, m.Op, p.mb, p.mb >= 8 ? "T11" : "T5");
  if (!o.ai.every(x => x >= 0 && x <= 1)) throw new Error("数字がおかしい");
  return { ai: o.ai, mk: o.mk, L: [0, 1, 2, 3, 4, 5].filter(i => o.ai[i] / o.mk[i] >= TANSHO.W && o.mk[i] >= TANSHO.P).map(i => [i + 1, +(o.ai[i] / o.mk[i]).toFixed(3), +o.ai[i].toFixed(4), +o.mk[i].toFixed(4)]) };
}"""


DESKDATA = {"t": 0, "d": None}


def desk_data(key):
    """2026-12-28: 公開版デスクの係数は昼すぎまで昨日のことがあるので、パソコンが朝に送った今日のデータを使う(1時間おきに読み直す)"""
    if time.time() - DESKDATA["t"] > 3600:
        try: DESKDATA.update(t=time.time(), d=get_json(f"{RELAY}?key={key}&deskdata=1&_={int(time.time())}"))
        except Exception as e: DESKDATA["t"] = time.time() - 3300; print("今日のデータを読めず:", type(e).__name__, flush=True)
    return DESKDATA["d"]


G8 = {"t": 0, "ymd": "", "d": None, "m": None, "mf": None, "tf": 0}


def g8_picks(key, x, mat):
    """2026-12-31: 単勝(8年)。[[号艇, 見込み, 1着率, 勝ったときの払戻(倍)]]。材料がない・失敗したら None(AIの単勝はそのまま送る)"""
    ymd = now().strftime("%Y%m%d")
    if G8["ymd"] != ymd: G8.update(ymd=ymd, d=None, t=0)
    try:
        import g8
        if not G8["d"]:
            if time.time() - G8["t"] < 600: return None
            G8["t"] = time.time(); d = get_json(f"{RELAY}?key={key}&g8=1&_={int(time.time())}")
            if not d.get("R"): print("単勝(8年): 今日の材料がまだありません", flush=True); return None
            if not G8["m"]: G8["m"] = g8.load(*(get_json(f"{RELAY}?key={key}&g8=m{i}")["gz"] for i in (0, 1)))
            G8["d"] = d; print(f"単勝(8年): 今日の材料 {len(d['R'])}レース", flush=True)
        S = G8["d"]["R"].get(x["k"])
        if not S: return None
        v, r = map(int, x["k"].split("-")); return g8.picks(G8["m"], G8["d"]["names"], S, v, r, now().month, mat.get("b8"))
    except Exception as e: print(now().strftime("%H:%M:%S"), f"単勝(8年) {x['k']} できず:", type(e).__name__, str(e).replace(key, "***")[:120], flush=True); return None


def fu_picks(key, x, mat, G, out=None):
    """2026-12-31: 複勝(8年)。単勝(8年)が計算できたレースだけ。失敗しても単勝には影響しない(None を返す)"""
    if G is None or not G8["d"] or not G8["m"]: return None
    try:
        import g8
        if not G8["mf"]:
            if time.time() - G8["tf"] < 900: return None
            G8["tf"] = time.time(); z = [get_json(f"{RELAY}?key={key}&g8=m{i}").get("gz") for i in (2, 3)]
            if not all(z): print("複勝(8年): モデルがまだありません", flush=True); return None
            G8["mf"] = g8.load_fu(*z); print("複勝(8年): モデルを読みました", flush=True)
        v, r = map(int, x["k"].split("-")); return g8.fu_picks(G8["m"], G8["mf"], G8["d"]["names"], G8["d"]["R"][x["k"]], v, r, now().month, mat.get("b8"), out)
    except Exception as e: print(now().strftime("%H:%M:%S"), f"複勝(8年) {x['k']} できず:", type(e).__name__, str(e).replace(key, "***")[:120], flush=True); return None


ASA = {"ymd": "", "t": 0}


def asa(key):
    """2027-01-03: 今日の妙味レース(朝に分かる材料だけで10艇)。1日1回。最初のレースの前に送る。失敗したら5分後にやり直す"""
    ymd = now().strftime("%Y%m%d")
    if not key or ASA["ymd"] == ymd or time.time() - ASA["t"] < 300 or now().hour >= 12: return
    ASA["t"] = time.time()
    try:
        import g8
        d = get_json(f"{RELAY}?key={key}&g8=1&_={int(time.time())}"); z = [get_json(f"{RELAY}?key={key}&g8=m{i}").get("gz") for i in (4, 5)]
        if not d.get("R") or not all(z): print("妙味レース: 材料かモデルがまだありません", flush=True); return
        L = g8.asa(g8.load_asa(*z), d["names"], d["R"], now().month); req = urllib.request.Request(f"{RELAY}?key={key}&asaput=1", data=json.dumps({"L": L}).encode(), method="POST", headers={**UA, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r: a = json.loads(r.read())
        if a.get("ok"): ASA["ymd"] = ymd
        print(now().strftime("%H:%M:%S"), f"妙味レース {len(L)}艇 中継:{a}", flush=True)
    except Exception as e: print(now().strftime("%H:%M:%S"), "妙味レース できず:", type(e).__name__, str(e).replace(key, "***")[:160], flush=True)


def tan_calc(br, x, mat, blk=None):
    """x = {k, ven, mb}、mat = {prog, choku, odds, ori}。中継への読み込みを、残してあるページに差し替えてデスクを動かす"""
    import urllib.parse
    v, r = x["k"].split("-"); pg = br.new_page()
    def h(route):
        u = urllib.parse.parse_qs(urllib.parse.urlparse(route.request.url).query).get("url", [""])[0]
        t = mat["prog"] if "racelist" in u else mat["choku"] if "beforeinfo" in u else mat["odds"] if "odds3t" in u else mat.get("ori") if "bc_oriten" in u else None
        if t: route.fulfill(status=200, body=t, headers={"Content-Type": "text/html; charset=utf-8", "Access-Control-Allow-Origin": "*", "Access-Control-Expose-Headers": "X-Upstream-Status, X-Final-Url, X-Proxy-Version", "X-Upstream-Status": "200", "X-Final-Url": u, "X-Proxy-Version": "cloud"})
        else: route.fulfill(status=502, body="none", headers={"Access-Control-Allow-Origin": "*", "X-Upstream-Status": "404"})
    try:
        pg.route(RELAY + "**", h); pg.goto(DESK, wait_until="load"); pg.wait_for_timeout(500)
        if blk: pg.evaluate("b=>typeof deskApply==='function'?deskApply(b):null", blk)
        return pg.evaluate(TAN_JS, {"relay": RELAY, "ven": x["ven"], "r": int(r), "date": now().strftime("%Y-%m-%d"), "mb": x["mb"]})
    finally: pg.close()


TAN_FAIL = {}


def tansho(br, key):
    """計算していないレースを、締切の近い順に3つまで"""
    if not key: return
    try: L = get_json(f"{RELAY}?key={key}&tanq=1&_={int(time.time())}").get("list") or []
    except Exception as e: print("単勝の一覧が読めず:", type(e).__name__, getattr(e, "code", ""), flush=True); return   # 鍵が入った URL を出さない
    for x in [x for x in L if TAN_FAIL.get(x["k"], 0) < 3][:3]:
        try:
            t0 = time.time(); mat = get_json(f"{RELAY}?key={key}&tanm={x['k']}"); o = tan_calc(br, x, mat, desk_data(key)); G = g8_picks(key, x, mat); P = {}; F = fu_picks(key, x, mat, G, P)
            if o.get("skip"): print(now().strftime("%H:%M:%S"), f"単勝 {x['k']} 対象外: {o['skip'][:60]}", flush=True)
            req = urllib.request.Request(f"{RELAY}?key={key}&tanput={x['k']}", data=json.dumps({"L": o.get("L") or [], "G": G, "F": F, "P1": P.get("p1")}).encode(), method="POST", headers={**UA, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r: a = json.loads(r.read())
            print(now().strftime("%H:%M:%S"), f"単勝 {x['ven']}{x['k'].split('-')[1]}R {len(o.get('L') or [])}点 8年{'-' if G is None else len(G)}点 複勝{'-' if F is None else len(F)}点 計算{time.time() - t0:.0f}秒 中継:{'OK' if a.get('ok') else a.get('error')}", flush=True)
        except Exception as e:
            TAN_FAIL[x["k"]] = TAN_FAIL.get(x["k"], 0) + 1; print(now().strftime("%H:%M:%S"), f"単勝 {x['k']} できず:", str(e).replace(key, "***")[:160], flush=True)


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
            if not once: asa(key)   # 2027-01-03
            try:
                L = get_json(RELAY + f"?live=1&_={int(time.time())}")
            except Exception as e:
                print("live 読めず:", e); time.sleep(30); continue
            if not once: tansho(br, key)   # 2026-12-28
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
                    if vr not in done and vr not in have and q.get("dl") and 2 <= tomin(q["dl"]) - nm <= 13: todo.append({"v": q["v"], "r": q["r"], "ven": q.get("ven", ""), "dl": q["dl"]})
                todo = [q for q in todo if nxt.get(f"{q['v']}-{q['r']}", 0) <= time.time()]
                todo.sort(key=lambda q: tomin(q["dl"]))
            for p in todo[:1]:
                vr = f"{p['v']}-{p['r']}"
                if not once and tomin(p["dl"]) - nm > 4 and not saved(vr): nxt[vr] = time.time() + 30; continue   # まだ材料がない
                try:
                    rec = record(page, p)
                    pick = simpick(vr, rec["c5"]) if re.fullmatch(r"\d(-\d){4}", rec.get("c5") or "") and not once else "-"
                    out = os.path.join(tempfile.gettempdir(), f"m1_{vr}.webm"); size = encode(rec, out)
                    up = upload(key, vr, out, rec["c"]) if key else "(送らない)"
                    done.add(vr)
                    print(now().strftime("%H:%M:%S"), f"{p['ven']}{p['r']}R 締切{p['dl']} 着順{rec.get('c5')} 計算{rec['sec']:.0f}秒 コマ{len(rec['frames'])} {size//1024}KB 中継:{up[:60]} 12点:{pick[:60]}", flush=True)
                except Exception as e:
                    fails[vr] = fails.get(vr, 0) + 1
                    nxt[vr] = time.time() + 40   # 2026-12-27: すぐやり直しても同じ理由で断られるので、少しおく
                    if fails[vr] >= 4: done.add(vr)   # 4回だめなら、あきらめて次へ
                    print(now().strftime("%H:%M:%S"), f"{vr} できず({fails[vr]}回目):", str(e)[:700], flush=True)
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
