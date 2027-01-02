# [상승 적중 올리기 실험] 매달 말 '다음 63일 수익 순위'를 학습해 상위 10개를 고름. 해마다 그 전에 결과가 끝난 표본만 학습. 구글 호출 없음
import time, warnings, traceback, random
import yfinance as yf, pandas as pd, numpy as np
from ml_large import univ, feats
warnings.filterwarnings("ignore")
T0 = time.time(); H = 63
SEC = ["XLK", "XLF", "XLV", "XLE", "XLY", "XLP", "XLI", "XLB", "XLU", "XLRE", "XLC", "SMH", "IGV", "XBI"]
def main():
    import json
    from sklearn.ensemble import HistGradientBoostingRegressor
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
                if i + H >= len(c) or F.iloc[i].isna().any() or not (dv.iloc[i] >= 3e7) or c.iloc[i] < 5 or mk.iloc[i].isna().any(): continue
                q = cr.iloc[i].dropna(); sec3 = S3.iloc[i][q.idxmax()] if len(q) else np.nan
                rows.append([s, ix[i], ix[i + H], *F.iloc[i].values, *mk.iloc[i].values, sec3, F["r3"].iloc[i] - mk["m3"].iloc[i], c.iloc[i + H] / c.iloc[i] - 1, sp.iloc[i + H] / sp.iloc[i] - 1])
    base_f = list(feats(np.arange(1, 400.0)).columns); more = ["m200", "m3", "mvol", "sec3", "rel3"]
    X = pd.DataFrame(rows, columns=["s", "d", "end"] + base_f + more + ["f", "spy"])
    X["ym"] = X.d.dt.to_period("M"); X["rk"] = X.groupby("ym").f.rank(pct=True)
    print("표본 %d 종목 %d (하루 거래대금 3천만달러↑, 주가 5달러↑, 지금 상장된 종목만)" % (len(X), X.s.nunique()))
    picks = {"모델(기본 특징)": [], "모델(업종·시장 추가)": [], "단순: 6개월 많이 오른 10개": [], "아무거나(전체)": []}
    for y in range(2014, 2027):
        tr, te = X[X.end < pd.Timestamp(year=y, month=1, day=1)], X[X.d.dt.year == y]
        if len(tr) < 5000 or te.empty: continue
        for nm, fn in (("모델(기본 특징)", base_f), ("모델(업종·시장 추가)", base_f + more)):
            md = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.03, max_iter=200, l2_regularization=2.0, min_samples_leaf=200, random_state=0).fit(tr[fn], tr.rk)
            t = te.assign(p=md.predict(te[fn])); picks[nm].append(t.sort_values("p", ascending=False).groupby("ym").head(10))
        picks["단순: 6개월 많이 오른 10개"].append(te.sort_values("r6", ascending=False).groupby("ym").head(10)); picks["아무거나(전체)"].append(te)
    for title, lo in (("2014~2026 전체", 2014), ("2022~2026 최근", 2022)):
        print("\n== %s · 63일(약 3달) 뒤 ==" % title)
        for nm, L in picks.items():
            z = pd.concat(L); z = z[z.d.dt.year >= lo]
            yr = z.assign(x=z.f - z.spy).groupby(z.d.dt.year).x.mean()
            print("%-22s n=%6d 오름 %.1f%% | SPY 이김 %.1f%% | 중앙 %+.1f%% | 평균 %+.1f%% (SPY %+.1f%%) | -20%% 이상 하락 %.1f%% | SPY 이긴 해 %d/%d" % (nm, len(z), (z.f > 0).mean() * 100, (z.f > z.spy).mean() * 100, z.f.median() * 100, z.f.mean() * 100, z.spy.mean() * 100, (z.f < -.2).mean() * 100, (yr > 0).sum(), len(yr)))
if __name__ == "__main__":
    try: main()
    except Exception: traceback.print_exc(file=__import__("sys").stdout)
