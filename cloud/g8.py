# -*- coding: utf-8 -*-
"""2026-12-31: 「単勝(8年)」。8年分の成績で学習した勾配ブースティングで、オッズを見ずに単勝の見込み(1着率×勝ったときの払戻)を出す。
・材料はパソコンが毎朝つくって中継に置く(kyotei_g8.py)。ここで展示タイム・風・波を足して計算する
・モデルも材料も中継から鍵つきで読む(このリポジトリには置かない)。見込み1.15以上を中継へ渡す。線は 2023年で決めたもので、結果を見て変えない"""
import base64, gzip, math
import numpy as np

EV_MIN = 1.15
REL = ["nat", "n2", "loc", "m2", "b2", "w", "ex", "st_40", "st_150", "rw_40", "rw_150", "r3_40", "r3_150", "exr_10", "exr_40", "mex30", "mw90", "m390", "lw100", "lst30", "pt6", "g"]
nan = float("nan")


def load(gz0, gz1):
    import lightgbm as lgb
    a, b = (gzip.decompress(base64.b64decode(x)).decode() for x in (gz0, gz1)); b, s2 = b.rsplit("\ns2=", 1)
    m0, m1 = lgb.Booster(model_str=a), lgb.Booster(model_str=b)
    if m0.num_feature() != 86 or m1.num_feature() != 86: raise ValueError("モデルの材料の数が違います")
    return m0, m1, float(s2)


def matrix(names, S, v, r, month, ex, ws, wv, arrow):
    A = {n: np.array([nan if e[j] is None else e[j] for e in S["E"]], float) for j, n in enumerate(names)}; A["ex"] = np.array(ex, float)
    def sh(a, s): o = np.full(6, nan); (o.__setitem__(slice(1, None), a[:-1]) if s < 0 else o.__setitem__(slice(None, -1), a[1:])); return o
    def mean(a): f = a[np.isfinite(a)]; return f.mean() if len(f) else nan
    order = ["rw_10", "rw_40", "rw_150", "r3_10", "r3_40", "r3_150", "st_10", "st_40", "st_150", "exr_10", "exr_40", "exr_150", "mk150", "sa150", "bad150", "pt3", "pt6", "lw30", "l330", "lst30", "lw100", "c1mk", "vr3", "mw30", "m330", "mex30", "mw90", "m390", "mex90", "Fn", "nat", "n2", "loc", "m2", "b2", "age", "w", "ex", "g"]
    C = [(n, A[n]) for n in order] + [("R_" + n, A[n] - mean(A[n])) for n in REL] + [("I_" + n, A[n] - A[n][0]) for n in ("nat", "st_40", "ex", "mk150", "rw_150")] + [(n + "_1", np.full(6, A[n][0])) for n in ("c1mk", "st_40")]
    C += [(f"N{s}_{n}", sh(A[n], s)) for s in (-1, 1) for n in ("nat", "st_40", "mk150", "ex")]
    a = math.radians((arrow - 13) * 22.5) if 1 <= arrow <= 16 else None   # 13番=向かい風・5番=追い風
    rc = dict(ven=v, rno=r, ws=ws, wv=wv, hw=ws * math.cos(a) if a is not None else 0, sw=ws * math.sin(a) if a is not None else 0, grd=S["grd"], mon=month, vw=nan if S["vw"] is None else S["vw"])
    C += [(k, np.full(6, float(x))) for k, x in rc.items()] + [("lane", np.arange(6.))]
    return [n for n, _ in C], np.stack([x for _, x in C], 1).astype(np.float32)


def calc(M, names, S, v, r, month, ex, ws, wv, arrow):
    """→ [(1着率, 勝ったときの払戻, 見込み)]×6"""
    X = matrix(names, S, v, r, month, ex, ws, wv, arrow)[1]; s = M[0].predict(X, raw_score=True); s = np.exp(s - s.max()); p = s / s.sum(); h = np.exp(M[1].predict(X) + M[2] / 2)
    return [(float(a), float(b), float(a * b)) for a, b in zip(p, h)]


# ── 2026-12-31夜: 複勝(8年)。2着以内に入る確率(1着率 + 誰かが勝ったときの2着率)×当たったときの複勝の払戻。見込み1.2以上 ──
FU_MIN = 1.2
KEY = ["nat", "rw_40", "rw_150", "r3_40", "r3_150", "st_40", "st_150", "mk150", "sa150", "ex", "m2", "g", "lw100", "l330", "pt6", "mex30", "lane"]
CTX = ["ven", "rno", "ws", "wv", "hw", "sw", "grd", "mon", "vw"]


def load_fu(gz2, gz3):
    import lightgbm as lgb
    a, b = (gzip.decompress(base64.b64decode(x)).decode() for x in (gz2, gz3)); b, s2 = b.rsplit("\ns2=", 1); m2, m3 = lgb.Booster(model_str=a), lgb.Booster(model_str=b)
    if m2.num_feature() != 113 or m3.num_feature() != 57: raise ValueError(f"複勝のモデルの材料の数が違います({m2.num_feature()}・{m3.num_feature()})")
    return m2, m3, float(s2)


def fuku(MF, nm, X, p):
    """→ [(2着以内の確率, 当たったときの払戻, 見込み)]×6。nm・X は matrix の戻り値、p は1着率"""
    j = {n: i for i, n in enumerate(nm)}; K = [j[n] for n in KEY]; C = [j[n] for n in CTX]; SF = [i for i, n in enumerate(nm) if not n.startswith("I_") and n not in ("c1mk_1", "st_40_1")]; q = np.array(p, float).copy()
    for a in range(6):
        c = [x for x in range(6) if x != a]; A = np.repeat(X[[a]][:, K], 5, 0); s = MF[0].predict(np.concatenate([X[c][:, SF], A, X[c][:, K] - A], 1).astype(np.float32), raw_score=True); s = np.exp(s - s.max()); q[c] += p[a] * s / s.sum()
    top = lambda n: np.repeat(np.sort(np.nan_to_num(X[:, j[n]]))[::-1][None], 6, 0); F = np.concatenate([X[:, K], X[:, [j["R_nat"], j["R_rw_40"]]], np.repeat(X[[0]][:, C], 6, 0), np.repeat(X[[0]][:, K], 6, 0), top("nat"), top("rw_40")], 1).astype(np.float32)
    h = np.exp(MF[1].predict(F) + MF[2] / 2); return [(float(a), float(b), float(a * b)) for a, b in zip(q, h)]


def fu_picks(M, MF, names, S, v, r, month, b8, out=None):
    """[[号艇, 見込み, 2着以内の確率, 当たったときの払戻(倍)]]。材料の確かめは picks と同じ(先に picks が通っていること)"""
    a = (names, S, v, r, month, b8["ex"], float(b8["ws"]), float(b8["wv"]), int(b8.get("wi") or 0)); nm, X = matrix(*a); p = [x[0] for x in calc(M, *a)]
    if out is not None: out["p1"] = round(float(p[0]), 4)   # 2027-01-02: 1号艇の1着率(「1号艇弱め」の印用)
    return [[i + 1, round(e, 3), round(q, 4), round(h, 2)] for i, (q, h, e) in enumerate(fuku(MF, nm, X, p)) if e >= FU_MIN]


def picks(M, names, S, v, r, month, b8):
    """b8 = 中継が直前情報から読んだ {ex: 展示6艇, ws: 風速, wv: 波, wi: 矢印の番号}"""
    if not b8 or len(b8.get("ex") or []) != 6 or any(not x or not 6 <= x <= 8 for x in b8["ex"]) or b8.get("ws") is None or b8.get("wv") is None: raise ValueError("展示か風・波が読めない")
    o = calc(M, names, S, v, r, month, b8["ex"], float(b8["ws"]), float(b8["wv"]), int(b8.get("wi") or 0))
    return [[i + 1, round(e, 3), round(p, 4), round(h, 2)] for i, (p, h, e) in enumerate(o) if e >= EV_MIN]


# ── 2027-01-03: 今日の妙味レース。展示・風・波を使わずに学習した同じ形のモデルで、朝のうちに見込みの高い10艇を選ぶ ──
ASA_N = 10
ASA_OUT = {"ex", "R_ex", "I_ex", "N-1_ex", "N1_ex", "ws", "wv", "hw", "sw"}


def load_asa(gz4, gz5):
    import lightgbm as lgb
    a, b = (gzip.decompress(base64.b64decode(x)).decode() for x in (gz4, gz5)); b, s2 = b.rsplit("\ns2=", 1); m0, m1 = lgb.Booster(model_str=a), lgb.Booster(model_str=b)
    if m0.num_feature() != 77 or m1.num_feature() != 77: raise ValueError("朝のモデルの材料の数が違います")
    return m0, m1, float(s2)


def asa(M, names, R, month):
    """→ [[場-R, 号艇, 見込み, 1着率, 勝ったときの払戻(倍)]] 見込みの高い順に10艇"""
    L = []; i = names.index("nat")
    for k, S in R.items():
        if len(S["E"]) != 6 or any(e[i] is None for e in S["E"]): continue
        v, r = map(int, k.split("-"))
        if v == 3: continue   # 江戸川はオリジナル展示がなく、展示のあとの「残った/消えた」が出せない。10艇の枠をほかの会場に回す
        n, X = matrix(names, S, v, r, month, [nan] * 6, nan, nan, 0); X = X[:, [j for j, q in enumerate(n) if q not in ASA_OUT]]
        s = M[0].predict(X, raw_score=True); s = np.exp(s - s.max()); p = s / s.sum(); h = np.exp(M[1].predict(X) + M[2] / 2); L += [[k, l + 1, round(float(p[l] * h[l]), 3), round(float(p[l]), 4), round(float(h[l]), 2)] for l in range(6)]
    return sorted(L, key=lambda x: -x[2])[:ASA_N]
