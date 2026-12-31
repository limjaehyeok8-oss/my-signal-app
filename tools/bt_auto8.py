# 새 매매 방식 후보 5차: 재료 17가지를 섞어 종목 순위를 매기는 식을 과거로만 배우고(2년마다 다시), 바로 뒤 안 본 기간에서 위 20개를 사서 5·21·63일 들었을 때. 직선식과 2차식(재료끼리 곱). 견줄 것 = 같은 날 조건 맞는 종목 전부, 나스닥100. 구글 호출 없음. 앱 변경 없음
from bt_auto1 import *
from bt_auto6 import get
H = (5, 21, 63); K = "r1 r5 r21 r63 r126 r252 hi lo g20 g50 g200 rsi2 rsi14 vol vr dvr gap".split()
def feats(x):
    f = (x["Adj Close"] / x["Close"]).values; o, h, l, c = [pd.Series(x[k].values * f) for k in ("Open", "High", "Low", "Close")]; v = x.Volume.reset_index(drop=True).astype(float); d = c.pct_change(); r = lambda n: c / c.shift(n) - 1; ma = lambda n: c / c.rolling(n).mean() - 1; s = d.rolling(126).std()
    F = np.column_stack([r(1), r(5), r(21), r(63), r(126), r(252), c / h.rolling(252).max(), c / l.rolling(252).min(), ma(20), ma(50), ma(200), rsi(c.values, 2), rsi(c.values, 14), s, d.rolling(20).std() / s, v.rolling(5).mean() / v.rolling(60).mean(), (o / c.shift(1) - 1).rolling(21).max()])
    return o.values, c.values, F
def ridge(X, y, lam): A = X.T @ X; return np.linalg.solve(A + lam * len(X) * np.eye(len(A)), X.T @ y)
def quad(X): i, j = np.triu_indices(X.shape[1]); return np.hstack([X, (X[:, i] * X[:, j] - (i == j) / 12) * 2])
def ranks(z, cols): return z.groupby("k")[cols].rank(pct=True) - .5
def main():
    sys.stdout.reconfigure(encoding="utf-8"); q = get("QQQ"); ix = q.index; qo = (q.Open * q["Adj Close"] / q.Close).values; days = np.arange(260, len(ix) - 2, 21); R = []; n = 0
    for t, x in fetch(names()):
        n += 1
        try:
            o, c, F = feats(x); N = len(c); at = x.index.get_indexer(ix[days]); dv = (x.Close * x.Volume).rolling(60).median().values; j = np.r_[1, c[1:] / c[:-1]]; bad = np.r_[0, np.cumsum((j > 6) | (j < 1 / 6))]
            for k, i in enumerate(at):
                if i < 253 or i + 1 >= N or not dv[i] >= 2e7 or not x.Close.values[i] >= 5 or bad[min(N, i + 65)] - bad[i-252] > 0 or not np.isfinite(F[i]).all(): continue
                R.append([n, k] + list(F[i]) + [o[i+1+h] / o[i+1] - 1 if i + 1 + h < N else np.nan for h in H])
        except Exception as e: print("  계산 실패 %s %s" % (t, repr(e)[:80])) if n < 50 else None
    z = pd.DataFrame(np.array(R), columns=["t", "k"] + K + ["y%d" % h for h in H]); z = z[z.groupby("k").t.transform("size") >= 60].reset_index(drop=True); X = ranks(z, K).values.astype(np.float32); yr = pd.DatetimeIndex(ix[days]).year.values; kk = z.k.values.astype(int); print("종목 %d개 · 표본 %d · 21일마다 · 하루 2천만 달러↑·5달러↑ · 왕복 0.25%% 뺌 · ⚠ 상장폐지 종목 없음" % (n, len(z)))
    for h in H:
        y = z["y%d" % h].values; ok = np.isfinite(y); ty = np.full(len(z), np.nan); ty[ok] = z[ok].groupby("k")["y%d" % h].rank(pct=True).values - .5; print("===== %d일 들기" % h)
        for nm, Q, lam in (("직선식", X, .01), ("2차식", quad(X), .03)):
            S = np.full(len(z), np.nan)
            for a in range(2007, yr[-1] + 1, 2):
                k0 = int(np.argmax(yr >= a)); tr = ok & (kk < k0 - (h + 1) // 21 - 1); te = (yr[kk] >= a) & (yr[kk] < a + 2)
                if tr.sum() < 5000 or not te.any(): continue
                w = ridge(Q[tr].astype(float), ty[tr], lam); S[te] = Q[te] @ w
            for per, a, b in (("2007~2014", 2007, 2015), ("2015~2020", 2015, 2021), ("2021~", 2021, 2100)):
                g = pd.DataFrame(dict(k=kk, s=S, y=y, r=ty))[np.isfinite(S) & ok & (yr[kk] >= a) & (yr[kk] < b)]
                if not len(g): continue
                T = g.sort_values("s", ascending=False).groupby("k"); top = T.head(20).groupby("k").y.apply(lambda v: v.clip(upper=2).mean()) - COST; bot = T.tail(20).groupby("k").y.apply(lambda v: v.clip(upper=2).mean()); al = g.groupby("k").y.apply(lambda v: v.clip(upper=2).mean()); qq = pd.Series({k: qo[days[k]+1+h] / qo[days[k]+1] - 1 for k in top.index}); e = top - al; e2 = top - qq; ic = g.groupby("k").apply(lambda v: np.corrcoef(v.s, v.r)[0, 1]); tv = lambda v: v.mean() / (v.std() / (len(v) / max(1, h / 21)) ** .5)
                print("  %-5s %-10s %3d번 | 순위 맞음 %.3f | 위 20개 %+.2f%% 오른 때 %d%% | 전부 %+.2f%% | 나스닥100 %+.2f%% | 전부보다 %+.2f%% (t %.1f) | 나스닥보다 %+.2f%% (t %.1f) 나은 때 %d%% | 아래 20개 %+.2f%% | 최악 %+.0f%%" % (nm, per, len(top), ic.mean(), top.mean() * 100, (top > 0).mean() * 100, al.mean() * 100, qq.mean() * 100, e.mean() * 100, tv(e), e2.mean() * 100, tv(e2), (e2 > 0).mean() * 100, bot.mean() * 100, top.min() * 100))
            if nm == "직선식": print("     마지막 식에서 큰 재료: " + " ".join("%s%+.3f" % (K[i], w[i]) for i in np.argsort(-abs(w))[:8]))
if __name__ == "__main__": main()
