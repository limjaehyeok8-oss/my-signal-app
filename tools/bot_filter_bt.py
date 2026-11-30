# 1년6개월 봇 '매수(주봉 초저점)' 성공률을 올리는 필터 비교 (정보 제공용 · 합성 3배 지수 + 실제 TQQQ/SOXL)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
def dl(t, s="1985-01-01"):
    d = yf.download(t, start=s, auto_adjust=True, progress=False)
    d.columns = [x[0] if isinstance(x, tuple) else x for x in d.columns]; return d.dropna(subset=["Close"])
def wrsi(c, n=14):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)
vix = dl("^VIX", "1990-01-01").Close.resample("W-FRI").last()
def synth(t):
    d = dl(t); r = d.Close.pct_change().fillna(0) * 3; s = (1 + r).cumprod() * 100
    return pd.DataFrame({"Open": s.shift(1).fillna(s.iloc[0]), "High": s, "Low": s, "Close": s}), d.Close
sets = {"합성3배(NDX·SOX 1990~)": [synth("^NDX"), synth("^SOX")]}
real = []
for t in ["TQQQ", "SOXL"]:
    d = dl(t, "2010-01-01"); real.append((d[["Open", "High", "Low", "Close"]], d.Close))
sets["실제 TQQQ·SOXL(2010~)"] = real
FIL = {
 "기준: 초저점 주 종가 매수": lambda c: True,
 "주봉 RSI 상승 전환(전주보다↑)": lambda c: c["r"] > c["r1"],
 "그 주 양봉 마감": lambda c: c["close"] > c["open"],
 "볼린저 하단 위로 복귀 마감": lambda c: c["close"] > c["lo"],
 "양봉 + 볼린저 안쪽 복귀": lambda c: c["close"] > c["open"] and c["close"] > c["lo"],
 "RSI 상승 + 양봉": lambda c: c["r"] > c["r1"] and c["close"] > c["open"],
 "VIX 30 이상(공포 구간)": lambda c: c["vix"] is not None and c["vix"] >= 30,
 "VIX 정점 지남(3주 최고보다 낮음)": lambda c: c["vix"] is not None and c["vix"] < c["vixmax"],
 "기초지수 200일선 -25% 보다 덜 깊음": lambda c: c["gap"] > -0.25,
 "기초지수 200일선 -10%보다 깊음": lambda c: c["gap"] < -0.10,
 "우하향 제외(200일선 6개월 +3%↑ 또는 1년 +15%↑)": lambda c: not c["down"],
 "우하향 구간만(비교용)": lambda c: c["down"],
}
def run(lst):
    out = {k: [] for k in list(FIL) + ["확인 후 진입: 다음 주도 상승 마감", "분할: 신호주 50% + 다음주 50%"]}
    for ohlc, under in lst:
        w = ohlc.resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
        c = w.Close; r = wrsi(c); m = c.rolling(20).mean(); lo = m - 2 * c.rolling(20).std()
        u200 = under.rolling(200).mean(); slope = (u200 / u200.shift(120) - 1); yr1 = under / under.shift(250) - 1
        dn = ((slope < 0.03) & (yr1 < 0.15) & (under < u200)).resample("W-FRI").last().reindex(w.index).fillna(False)
        ug = (under / under.rolling(200).mean() - 1).resample("W-FRI").last().reindex(w.index).ffill()
        v = vix.reindex(w.index).ffill(); vmax = v.rolling(3).max()
        for i in range(25, len(w) - 27):
            if not (r.iloc[i] <= 30 and w.Low.iloc[i] <= lo.iloc[i]): continue
            ctx = dict(r=r.iloc[i], r1=r.iloc[i-1], close=c.iloc[i], open=w.Open.iloc[i], lo=lo.iloc[i], vix=None if np.isnan(v.iloc[i]) else v.iloc[i], vixmax=vmax.iloc[i], gap=ug.iloc[i] if not np.isnan(ug.iloc[i]) else 0, down=bool(dn.iloc[i]))
            def ev(j):
                e = c.iloc[j]; f13 = c.iloc[j+13] / e - 1; f26 = c.iloc[j+26] / e - 1; mae = w.Low.iloc[j+1:j+14].min() / e - 1
                return (w.index[j], f13, f26, mae)
            for k, f in FIL.items():
                if f(ctx): out[k].append(ev(i))
            if c.iloc[i+1] > c.iloc[i]: out["확인 후 진입: 다음 주도 상승 마감"].append(ev(i+1))
            a, b = ev(i), ev(i+1); out["분할: 신호주 50% + 다음주 50%"].append((a[0], (a[1]+b[1])/2, (a[2]+b[2])/2, (a[3]+b[3])/2))
    return out
for name, lst in sets.items():
    print("\n==", name)
    res = run(lst)
    print(f"{'필터':34s} {'표본':>4s} {'독립':>4s} | 13주 승률 평균 중앙 | 26주 승률 평균 | 13주내 최대낙폭 평균 / -30%이하 비율 | 전반·후반 승률")
    for k, L in res.items():
        if not L: print(f"{k:34s} 표본 없음"); continue
        L.sort(key=lambda e: e[0]); a = np.array([[e[1], e[2], e[3]] for e in L]); ind = len({(e[0].year, e[0].month // 3) for e in L})
        mid = L[len(L)//2][0]; h1 = np.array([e[1] for e in L if e[0] < mid]); h2 = np.array([e[1] for e in L if e[0] >= mid])
        print(f"{k:34s} {len(L):4d} {ind:4d} | {np.mean(a[:,0]>0)*100:4.0f}% {a[:,0].mean()*100:+6.1f}% {np.median(a[:,0])*100:+6.1f}% | {np.mean(a[:,1]>0)*100:4.0f}% {a[:,1].mean()*100:+6.1f}% | {a[:,2].mean()*100:+6.1f}% / {np.mean(a[:,2]<-0.30)*100:3.0f}% | {np.mean(h1>0)*100 if len(h1) else 0:3.0f}%·{np.mean(h2>0)*100 if len(h2) else 0:3.0f}%")
