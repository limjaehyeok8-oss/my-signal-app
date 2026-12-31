# 방향 맞히는 확률을 더 올릴 수 있나: 단순 특징(수익률·200일선 위치·RSI·변동성·낙폭)으로 학습한 모델 vs 늘 '상승' 찍기. 해마다 앞 해까지만 학습해서 다음 해를 맞힘(미래를 안 봄). 구글 호출 없음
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
    from sklearn.ensemble import HistGradientBoostingClassifier
    U = univ(); random.seed(5); T = random.sample(U, min(900, len(U))); rows = []
    for b in range(0, len(T), 100):
        if time.time() - T0 > LIMIT: print("시간 제한으로 중단"); break
        part = T[b:b + 100]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, group_by="ticker", threads=True, progress=False)
        except Exception as e: print("묶음 실패", b, e); continue
        for s in part:
            try:
                d = (df[s] if len(part) > 1 else df).dropna(subset=["Close"]); c = d["Close"].values.astype(float); ix = d.index
                if len(c) < 600: continue
            except Exception: continue
            F = feats(c); H = 63; fw = pd.Series(c).shift(-H) / pd.Series(c) - 1
            me = pd.Series(range(len(ix)), index=ix).groupby([ix.year, ix.month]).last().values
            for i in me:
                if i + H >= len(c) or F.iloc[i].isna().any(): continue
                rows.append([s, ix[i].year, *F.iloc[i].values, fw.iloc[i]])
    cols = ["s", "y"] + list(feats(np.arange(1, 400.0)).columns) + ["f"]
    X = pd.DataFrame(rows, columns=cols); print("표본 %d (종목-월) 종목 %d" % (len(X), X.s.nunique()))
    X["k"] = np.where(X.f > 0.06, 2, np.where(X.f < -0.06, 0, 1)); fn = [c for c in cols if c not in ("s", "y", "f")]
    print("12주(±6%%) 실제 비율 하락 %.0f%% 횡보 %.0f%% 상승 %.0f%%" % tuple((X.k == k).mean() * 100 for k in (0, 1, 2)))
    R = []
    for y in range(2012, 2026):
        tr, te = X[X.y < y], X[X.y == y]
        if len(tr) < 5000 or len(te) < 500: continue
        m = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, l2_regularization=1.0, random_state=0).fit(tr[fn], tr.k)
        P = m.predict_proba(te[fn]); pr = P.argmax(1); conf = P.max(1)
        R.append(pd.DataFrame({"y": y, "ok": (pr == te.k.values), "up": (te.k.values == 2), "conf": conf, "pr": pr, "k": te.k.values, "pu": P[:, 2], "f": te.f.values}))
    Z = pd.concat(R); print("\n[해마다 앞 해까지만 학습 → 다음 해 맞히기, 12주 3가지(하락/횡보/상승)]  n=%d" % len(Z))
    print("  모델 적중 %.1f%% | 늘 '상승' 찍기 %.1f%% | 늘 '횡보' 찍기 %.1f%%" % (Z.ok.mean() * 100, Z.up.mean() * 100, (Z.k == 1).mean() * 100))
    for lo, hi in ((0, .4), (.4, .5), (.5, .6), (.6, 1.01)):
        w = Z[(Z.conf >= lo) & (Z.conf < hi)]
        if len(w) > 100: print("  모델 확신 %2d~%3d%% n=%6d 적중 %.1f%%" % (lo * 100, min(hi, 1) * 100, len(w), w.ok.mean() * 100))
    for nm, k in (("하락", 0), ("횡보", 1), ("상승", 2)):
        w = Z[Z.pr == k]
        if len(w) > 100: print("  '%s' 예측 n=%d 적중 %.1f%%" % (nm, len(w), w.ok.mean() * 100))
    print("\n[상승 확률이 높다고 한 상위 20% vs 하위 20%: 12주 뒤 실제 +6%↑ 비율 · 중앙 수익률]")
    q = Z.pu.quantile([.2, .8]).values; lo, hi = Z[Z.pu <= q[0]], Z[Z.pu >= q[1]]
    print("  상위 20%%: 오름 %.1f%% 중앙 %+.1f%%   하위 20%%: 오름 %.1f%% 중앙 %+.1f%%   전체: 오름 %.1f%% 중앙 %+.1f%%" % (hi.up.mean() * 100, hi.f.median() * 100, lo.up.mean() * 100, lo.f.median() * 100, Z.up.mean() * 100, Z.f.median() * 100))
    print("\n[연도별 모델 적중 vs 늘 상승]")
    for y, g in Z.groupby("y"): print("  %d n=%5d 모델 %.1f%% 늘상승 %.1f%%" % (y, len(g), g.ok.mean() * 100, g.up.mean() * 100))
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
