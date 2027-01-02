# 하락 위험 표와 같은 칸(최근 20일 흔들림 × 40주선 대비)에서 21거래일 뒤 상승(+5%↑)·횡보(±5% 안)·하락(-5%↓) 비율. 미국 넓은 목록 2010~. 정보 제공용
import warnings, numpy as np, yfinance as yf
warnings.filterwarnings("ignore")
ns = {}; exec(open("tools/gc_slope.py", encoding="utf-8").read().split("FEE = 0.0025")[0], ns); T = sorted(set(ns["T"]))
rows = []; used = 0
for i in range(0, len(T), 40):
    try: d = yf.download(T[i:i+40], start="2009-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in T[i:i+40]:
        try: x = d[t]["Close"].dropna()
        except Exception: continue
        if len(x) < 500 or (x <= 0).any(): continue
        used += 1; c = x.values.astype(float); lr = np.diff(np.log(c))
        W = x.resample("W-FRI").last().dropna(); m40 = W.rolling(40).mean().shift(1)   # 지난주까지 39주 + 지금 가격 = 앱과 같은 40주선
        s39 = W.rolling(39).sum().shift(1); idx = np.searchsorted(W.index.values, x.index.values)
        for j in range(260, len(c) - 22, 3):
            v = s39.values[idx[j]] if idx[j] < len(s39) else np.nan
            if not v == v: continue
            g = c[j] / ((v + c[j]) / 40) - 1; vol = lr[j-20:j].std(ddof=1) * np.sqrt(252); r = c[j+21] / c[j] - 1
            rows.append((vol, g, r, x.index[j].year))
A = np.array(rows); VE = [0, .2, .3, .4, .6, 99]; GE = [-9, -.1, 0, .2, .4, 99]
def three(r): return (int(round((r > .05).mean() * 100)), int(round((r < -.05).mean() * 100)))
print("종목", used, "표본", len(A), "전체 상승·하락 %", three(A[:, 2]))
TB = []
for a, b in zip(VE[:-1], VE[1:]):
    row = []
    for lo, hi in zip(GE[:-1], GE[1:]):
        m = (A[:, 0] >= a) & (A[:, 0] < b) & (A[:, 1] >= lo) & (A[:, 1] < hi); u, dn = three(A[m, 2]) if m.sum() > 150 else (None, None)
        row.append([u, 100 - u - dn, dn] if u is not None else None)
        print(f"흔들림 {a}~{b} 40주선 {lo}~{hi}: n={m.sum()} 상승/횡보/하락 {row[-1]}  (앞절반 {three(A[m & (A[:,3] < 2018), 2])} 뒤절반 {three(A[m & (A[:,3] >= 2018), 2])})")
    TB.append(row)
import json; print("TB", json.dumps(TB))
