# [상승 적중·수익 올리기 2차: 방법·기간 비교] 매달 말 '다음 63일 수익 순위'를 학습해 상위 10개를 고름. 해마다 그 전에 결과가 끝난 표본만 학습. 구글 호출 없음
import time, warnings, traceback, random
import yfinance as yf, pandas as pd, numpy as np
from ml_large import univ, feats
warnings.filterwarnings("ignore")
T0 = time.time(); H = 63
HS = (63, 126, 252)
SEC = ["XLK", "XLF", "XLV", "XLE", "XLY", "XLP", "XLI", "XLB", "XLU", "XLRE", "XLC", "SMH", "IGV", "XBI"]
def main():
    import json
    from sklearn.ensemble import HistGradientBoostingRegressor, HistGradientBoostingClassifier
    U = univ(); random.seed(5); T = random.sample(U, min(1500, len(U)))
    try: T += [x for x in json.load(open("data/heat.json")).get("q", {}) if x.isalpha() and len(x) <= 5]
    except Exception as e: print("heat 없음", e)
    T = list(dict.fromkeys(T))
    m = yf.download(["SPY"] + SEC, period="max", interval="1d", auto_adjust=True, progress=False, threads=True)["Close"]
    spy = m["SPY"].dropna(); sr = m[SEC].pct_change(); s3 = m[SEC] / m[SEC].shift(63) - 1
    spyF = pd.DataFrame({"m200": spy / spy.rolling(200).mean() - 1, "m3": spy / spy.shift(63) - 1, "mvol": spy.pct_change().rolling(20).std() * np.sqrt(252)})
    rows = []
    for b in range(0, len(T), 100):
        if time.time() - T0 > 26 * 60: print("시간 제한으로 중단", b); break
        part = T[b:b + 100]
        try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, group_by="ticker", threads=True, progress=False)
        except Exception as e: print("묶음 실패", b, e); continue
        for s in part:
            try:
                d = df[s].dropna(subset=["Close"]); c = d["Close"]; v = d["Volume"].fillna(0)
                if len(c) < 600: continue
            except Exception: continue
            ix = c.index; F = feats(c.values); F.index = ix
            r = c.pct_change(); base = sr.reindex(ix)
            cr = pd.DataFrame({e: r.rolling(252, min_periods=200).corr(base[e]) for e in SEC}, index=ix)
            dv = (c * v).rolling(60).mean(); sp = spy.reindex(ix).ffill(); mk = spyF.reindex(ix).ffill(); S3 = s3.reindex(ix).ffill()
            me = pd.Series(range(len(ix)), index=ix).groupby([ix.year, ix.month]).last().values
            for i in me:
                if i + 21 >= len(c) or F.iloc[i].isna().any() or not (dv.iloc[i] >= 3e7) or c.iloc[i] < 5 or mk.iloc[i].isna().any(): continue
                q = cr.iloc[i].dropna(); sec3 = S3.iloc[i][q.idxmax()] if len(q) else np.nan
                ex = []
                for h in HS:
                    ok = i + h < len(c); ex += [ix[i + h] if ok else pd.NaT, c.iloc[i + h] / c.iloc[i] - 1 if ok else np.nan, sp.iloc[i + h] / sp.iloc[i] - 1 if ok else np.nan]
                rows.append([s, ix[i], *F.iloc[i].values, *mk.iloc[i].values, sec3, F["r3"].iloc[i] - mk["m3"].iloc[i], *ex])
    base_f = list(feats(np.arange(1, 400.0)).columns); fn = base_f + ["m200", "m3", "mvol", "sec3", "rel3"]
    X = pd.DataFrame(rows, columns=["s", "d"] + fn + [k + str(h) for h in HS for k in ("end", "f", "spy")])
    X["ym"] = X.d.dt.to_period("M"); X["calm"] = X.groupby("ym").vol.rank(pct=True) <= .5
    print("표본 %d 종목 %d (지금 상장된 종목만)" % (len(X), X.s.nunique()))
    names = ["아무거나(전체)", "A 순위 AI 10개", "B 덜 출렁이는 절반에서 순위 AI", "C 오를 확률 AI 10개", "D 덜 출렁+오를 확률 AI", "E D + 하락장(SPY<200일선)엔 쉼", "F 덜 출렁이는 10개(AI 없음)"]
    for h in HS:
        f, sp, end = "f%d" % h, "spy%d" % h, "end%d" % h
        W = X.dropna(subset=[f, sp]).copy(); W["rk"] = W.groupby("ym")[f].rank(pct=True)
        P = {n: [] for n in names}
        for y in range(2014, 2027):
            tr, te = W[W[end] < pd.Timestamp(year=y, month=1, day=1)], W[W.d.dt.year == y]
            if len(tr) < 5000 or te.empty: continue
            kw = dict(max_depth=3, learning_rate=0.03, max_iter=200, l2_regularization=2.0, min_samples_leaf=200, random_state=0)
            rg = HistGradientBoostingRegressor(**kw).fit(tr[fn], tr.rk); cl = HistGradientBoostingClassifier(**kw).fit(tr[fn], tr[f] > 0)
            te = te.assign(p=rg.predict(te[fn]), q=cl.predict_proba(te[fn])[:, 1])
            top = lambda t, col, asc=False: t.sort_values(col, ascending=asc).groupby("ym").head(10)
            P[names[0]].append(te); P[names[1]].append(top(te, "p")); P[names[2]].append(top(te[te.calm], "p")); P[names[3]].append(top(te, "q"))
            d = top(te[te.calm], "q"); P[names[4]].append(d); P[names[5]].append(d[d.m200 > 0]); P[names[6]].append(top(te, "vol", True))
        for title, lo, hi in (("앞 기간 2014~2020", 2014, 2020), ("뒤 기간 2021~ (확인용)", 2021, 2027)):
            print("\n== %d거래일 뒤 · %s ==" % (h, title))
            for n in names:
                z = pd.concat(P[n]); z = z[(z.d.dt.year >= lo) & (z.d.dt.year <= hi)]
                if z.empty: continue
                co = z.groupby("ym")[[f, sp]].mean()
                print("%s | 오름 %.1f%% | 평균 %+.1f%% (SPY %+.1f%%) | -20%%↓ %.1f%% | 산 달 %d" % (n, (z[f] > 0).mean() * 100, co[f].mean() * 100, co[sp].mean() * 100, (z[f] < -.2).mean() * 100, len(co)))
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
