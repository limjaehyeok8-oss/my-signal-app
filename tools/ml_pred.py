# [현재 예측 저장] 방향 맞히는 확률을 더 올릴 수 있나: 단순 특징(수익률·200일선 위치·RSI·변동성·낙폭)으로 학습한 모델 vs 늘 '상승' 찍기. 해마다 앞 해까지만 학습해서 다음 해를 맞힘(미래를 안 봄). 구글 호출 없음
import yfinance as yf, pandas as pd, numpy as np, warnings, urllib.request, random, time, traceback
warnings.filterwarnings("ignore")
T0 = time.time(); LIMIT = 24 * 60
def univ():
    out = []
    for u, etf in (("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", 6), ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", 4)):
        try:
            for ln in urllib.request.urlopen(u, timeout=30).read().decode().splitlines()[1:]:
                p = ln.split("|")
                if len(p) < 7 or p[0].startswith("File"): continue
                sym = p[0]; test = p[3] if u.endswith("nasdaqlisted.txt") else p[6]
                if p[etf] == "Y" or test == "Y" or not sym.isalpha() or len(sym) > 5: continue
                out.append(sym)
        except Exception as ex: print("목록 실패", repr(ex))
    return out
def feats(c):
    s = pd.Series(c); r = s.pct_change(); d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean(); rsi = 100 - 100 / (1 + up / (dn + 1e-12))
    F = pd.DataFrame({"r1": s / s.shift(21) - 1, "r3": s / s.shift(63) - 1, "r6": s / s.shift(126) - 1, "r12": s / s.shift(252) - 1,
                      "g200": s / s.rolling(200).mean() - 1, "g50": s / s.rolling(50).mean() - 1, "rsi": rsi, "vol": r.rolling(60).std() * np.sqrt(252),
                      "dd": s / s.rolling(252).max() - 1, "pos": (s - s.rolling(252).min()) / (s.rolling(252).max() - s.rolling(252).min() + 1e-9)})
    return F
def main():
    import json, os
    from sklearn.ensemble import HistGradientBoostingClassifier
    U = univ(); random.seed(5); T = random.sample(U, min(900, len(U)))
    extra = set()
    try: extra |= set(json.load(open("data/heat.json")).get("q", {}).keys())
    except Exception as e: print("heat 없음", e)
    try: extra |= set(open("data/px_extra.txt").read().split())
    except Exception: pass
    extra = {x for x in extra if x.isalpha() and len(x) <= 5}
    ALL = list(dict.fromkeys(T + sorted(extra))); rows = []; cur = {}
    for b in range(0, len(ALL), 100):
        if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
        part = ALL[b:b + 100]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, group_by="ticker", threads=True, progress=False)
        except Exception as e: print("묶음 실패", b, e); continue
        for s in part:
            try:
                d = (df[s] if len(part) > 1 else df).dropna(subset=["Close"]); c = d["Close"].values.astype(float); ix = d.index
                if len(c) < 300: continue
            except Exception: continue
            F = feats(c); H = 63; fw = pd.Series(c).shift(-H) / pd.Series(c) - 1
            if not F.iloc[-1].isna().any() and (pd.Timestamp.now() - ix[-1]).days < 7: cur[s] = (F.iloc[-1].values, ix[-1].strftime("%m/%d"))
            if len(c) < 600 or s not in T: continue
            me = pd.Series(range(len(ix)), index=ix).groupby([ix.year, ix.month]).last().values
            for i in me:
                if i + H >= len(c) or F.iloc[i].isna().any(): continue
                rows.append([s, ix[i].year, *F.iloc[i].values, fw.iloc[i]])
    cols = ["s", "y"] + list(feats(np.arange(1, 400.0)).columns) + ["f"]
    X = pd.DataFrame(rows, columns=cols); print("학습 표본 %d (종목-월) 종목 %d, 현재값 종목 %d" % (len(X), X.s.nunique(), len(cur)))
    X["k"] = np.where(X.f > 0.06, 2, np.where(X.f < -0.06, 0, 1)); fn = [c for c in cols if c not in ("s", "y", "f")]
    # 검증(앞 해까지만 학습): 예측 종류 x 확신도별 적중
    R = []
    for y in range(2012, 2026):
        tr, te = X[X.y < y], X[X.y == y]
        if len(tr) < 5000 or len(te) < 500: continue
        m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, l2_regularization=1.0, random_state=0).fit(tr[fn], tr.k)
        P = m.predict_proba(te[fn]); R.append(pd.DataFrame({"ok": P.argmax(1) == te.k.values, "pr": P.argmax(1), "conf": P.max(1), "k": te.k.values, "f": te.f.values}))
    Z = pd.concat(R); print("\n[검증] n=%d 전체 적중 %.1f%%" % (len(Z), Z.ok.mean() * 100))
    for nm, k in (("하락", 0), ("횡보", 1), ("상승", 2)):
        for lo, hi in ((0, .5), (.5, .6), (.6, 1.01)):
            w = Z[(Z.pr == k) & (Z.conf >= lo) & (Z.conf < hi)]
            if len(w) > 50: print("  %s 예측 확신 %d~%d%% n=%d 적중 %.1f%% 중앙수익 %+.1f%% 하락(-6%%↓) %.0f%%" % (nm, lo * 100, min(hi, 1) * 100, len(w), w.ok.mean() * 100, w.f.median() * 100, (w.k == 0).mean() * 100))
    m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, l2_regularization=1.0, random_state=0).fit(X[fn], X.k)
    out = {}
    if cur:
        sy = list(cur); P = m.predict_proba(pd.DataFrame([cur[k][0] for k in sy], columns=fn))
        for k, p in zip(sy, P): out[k] = {"p": [round(float(x), 2) for x in p], "d": cur[k][1]}
    print("\n[지금 확신 60%%↑ 종목] 총 %d 중" % len(out))
    for nm, k in (("하락", 0), ("횡보", 1), ("상승", 2)):
        L = sorted([(v["p"][k], s) for s, v in out.items() if int(np.argmax(v["p"])) == k and max(v["p"]) >= .6], reverse=True)
        print("  %s %d개: %s" % (nm, len(L), " ".join("%s(%d%%)" % (s, p * 100) for p, s in L[:40])))
    print("JSON:" + json.dumps({"at": time.strftime("%Y-%m-%d", time.gmtime(time.time() + 9 * 3600)), "n": len(X), "m": out}, separators=(",", ":")))
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
