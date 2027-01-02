# 앱 '살 만함' 거르기(과매수 RSI≥70 · 한 달 +30% · 하락 다이버)에 걸린 뜨거운 종목이 덜 가는지 더 가는지. 매수 표시(눌림 반등·20일 돌파) + 큰 흐름 상승 자리에서 비교
# 결과 = 꺾이기(최고 종가에서 -20%) 전 최고점 · 꺾인 뒤 팔았을 때(다음 날 시가) · 3개월 뒤. 미리 정한 비교, 앞(2007~16)·뒤(2017~26) 따로
import sys, warnings, numpy as np, pandas as pd, yfinance as yf
warnings.filterwarnings("ignore")
ns = {}; exec(open("tools/gc_slope.py", encoding="utf-8").read().split("FEE = 0.0025")[0], ns); T = sorted(set(ns["T"]))
def rsiw(c):
    d = np.diff(c); r = np.full(len(c), np.nan)
    if len(c) < 20: return r
    g = np.clip(d[:14], 0, None).mean(); l = np.clip(-d[:14], 0, None).mean()
    for i in range(14, len(c)):
        if i > 14: g = (g*13 + max(d[i-1], 0))/14; l = (l*13 + max(-d[i-1], 0))/14
        r[i] = 100 if l == 0 else 100 - 100/(1+g/l)
    return r
def bear(h, r, i):                                   # 앱 recentDiv 의 하락 다이버: 고점↑ · RSI 고점↓
    lo = max(3, i-75); pv = [q for q in range(lo, i) if not np.isnan(r[q]) and h[q] >= h[q-3:min(i+1, q+4)].max()]
    if len(pv) < 2 or i - pv[-1] > 10: return False
    b = pv[-1]
    for a in pv[-2::-1]:
        if b - a > 60: break
        if b - a < 5 or h[a+1:b].size and h[a+1:b].max() > h[b]: continue
        if h[b] > h[a] and r[a] >= 60 and r[b] < r[a] - 3: return True
    return False
def one(t, x, grp):
    o, h, l, c = [x[k].values.astype(float) for k in ("Open", "High", "Low", "Close")]; n = len(c)
    if n < 600 or (c <= 0).any(): return
    S = pd.Series(c); m20 = S.rolling(20).mean().values; m200 = S.rolling(200).mean().values; r = rsiw(c)
    h10 = pd.Series(h).rolling(10).max().values; l3 = pd.Series(l).rolling(3).min().values; h20 = pd.Series(h).rolling(20).max().shift(1).values
    last = -99
    for i in range(260, n - 2):
        pull = c[i]/h10[i]-1; green = c[i] > o[i] and c[i] > c[i-1]
        buy = (green and -.15 <= pull <= -.04 and c[i] >= m20[i] and l3[i] <= m20[i]*1.02) or (c[i] > h20[i] and c[i] > c[i-1])
        if not buy or i - last < 5: continue
        last = i
        if not (c[i] > m200[i] and m200[i] > m200[i-20]) or c[i] < 5 or x.index[i].year < 2007: continue
        hot_r = r[i] >= 70; hot_m = c[i]/c[i-21] >= 1.3; dv = bear(h, r, i)
        e = o[i+1]; top = e; sell = None; end = min(i+505, n-1)
        for q in range(i+1, end+1):
            top = max(top, c[q])
            if c[q] <= top*.8: sell = o[q+1] if q+1 < n else c[q]; break
        if sell is None and end - i >= 252: sell = c[end]
        if sell is None: continue
        f63 = c[i+63]/e-1 if i+63 < n else np.nan
        rows.append((grp, x.index[i].year, t, hot_r, hot_m, dv, min(top/e-1, 3), min(sell/e-1, 3), f63, i))
rows = []
for i in range(0, len(T), 40):
    try: d = yf.download(T[i:i+40], start="2005-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in T[i:i+40]:
        try: x = d[t][["Open", "High", "Low", "Close"]].dropna()
        except Exception: continue
        one(t, x, "대형주")
sys.path.insert(0, "tools"); from bt_c_lib import load
for t, x in load()["G"]["미국 아무 종목(추첨)"][1].items():
    f = x["Adj Close"]/x.Close; y = pd.DataFrame({k: x[k]*f for k in ("Open", "High", "Low", "Close")}).dropna(); one("r_"+t, y, "무작위")
A = pd.DataFrame(rows, columns=["g", "y", "t", "rsi", "mon", "div", "peak", "got", "f63", "i"]); A["hot"] = A.rsi | A.mon | A["div"]
def line(n, q):
    if len(q) < 30: print(f"  {n:22s} {len(q):6d}건"); return
    print(f"  {n:22s} {len(q):6d}건 | 최고 평균 {q.peak.mean()*100:5.1f}% (중앙 {q.peak.median()*100:4.1f}) +20%↑ {(q.peak>=.2).mean()*100:3.0f}% +50%↑ {(q.peak>=.5).mean()*100:3.0f}% | 팔면 {q.got.mean()*100:5.1f}% (중앙 {q.got.median()*100:5.1f}) 이익 {(q.got>0).mean()*100:3.0f}% | 3개월 {q.f63.mean()*100:5.1f}% 오름 {(q.f63.dropna()>0).mean()*100:3.0f}%")
for g in ("대형주", "무작위"):
    for nm, a, b in (("2007~16", 2007, 2016), ("2017~26", 2017, 2026)):
        q = A[(A.g == g) & (A.y >= a) & (A.y <= b)]; print(f"\n[{g} · {nm}] 종목 {q.t.nunique()}")
        line("매수 표시 전부", q); line("안 뜨거움(살 만함)", q[~q.hot]); line("뜨거움(빠지는 것)", q[q.hot]); line("  └ 과매수 RSI70↑", q[q.rsi]); line("  └ 한 달 +30%↑", q[q.mon]); line("  └ 하락 다이버", q[q["div"]])
