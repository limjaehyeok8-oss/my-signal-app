# 주봉 20선 저항 vs 같은 '20선 아래' 상태인데 저항 터치가 없는 주 비교 (정보 제공용)
import yfinance as yf, pandas as pd, numpy as np, warnings
warnings.filterwarnings("ignore")
T = """AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO ORCL ADBE CRM AMD INTC QCOM TXN MU AMAT LRCX KLAC NFLX CSCO IBM NOW INTU PANW CRWD SNOW DDOG NET
JPM BAC WFC GS MS C V MA AXP BLK SCHW UNH JNJ LLY PFE MRK ABBV TMO ABT AMGN GILD REGN VRTX ISRG MDT CVS
WMT COST HD LOW TGT NKE SBUX MCD KO PEP PG PM MO MDLZ DIS CMCSA T VZ TMUS
XOM CVX COP SLB EOG OXY CAT DE BA GE HON LMT RTX UPS UNP FDX MMM
LIN NEM FCX SHW APD PLD AMT EQIX NEE DUK SO
UBER SHOP SQ PYPL ROKU RBLX U PLTR COIN SNAP PINS DASH ABNB ZS TTD APP HOOD SOFI AFRM MSTR SMCI ARM SNDK DELL WDC STX""".split()
H = 13
K = ["A 20선 아래·저항 터치 후 음봉(신호)", "B 20선 아래·터치 없이 그냥 아래(비교)", "C 아무 주(기준)"]
S = {k: [] for k in K}
for i in range(0, len(T), 30):
    part = T[i:i+30]
    try: df = yf.download(part, period="max", interval="1d", auto_adjust=True, progress=False, group_by="ticker", threads=True)
    except Exception: continue
    for t in part:
        try:
            x = df[t].dropna(subset=["Open", "High", "Low", "Close"]).resample("W-FRI").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            if len(x) < 150: continue
        except Exception: continue
        o, h, l, c = [x[k].values for k in ("Open", "High", "Low", "Close")]; n = len(c); yr = x.index.year.values
        ma = pd.Series(c).rolling(20).mean().values; last = -99; lb = -99
        for j in range(60, n-H-1):
            e = o[j+1]; hi = h[j+1:j+H+1]/e-1; lo = l[j+1:j+H+1]/e-1
            above4 = bool((c[j+1:j+5] > ma[j+1:j+5]).any()); first_up = next((q for q in range(1, H+1) if c[j+q] > ma[j+q]), 99)
            rec = (c[j+H]/e-1, hi.max() >= 0.10, hi.max() >= 0.20, lo.min() <= -0.10, above4, first_up <= 13, yr[j])
            below = (c[j-6:j+1] < ma[j-6:j+1]).sum() >= 6
            if j % 4 == 0: S[K[2]].append(rec)
            if below and h[j] >= ma[j] and c[j] < o[j] and c[j] < ma[j] and j-last >= 3: S[K[0]].append(rec); last = j
            elif below and h[j] < ma[j]*0.98 and j-lb >= 3 and j % 2 == 0: S[K[1]].append(rec); lb = j
print("주봉 · 입장=다음 주 시가 · 13주 안 지표")
for era, lo_ in (("전체", 0), ("2015년 이후", 2015)):
    print(f"[{era}]")
    for k, v in S.items():
        a = np.array(v, dtype=float); a = a[a[:, 6] >= lo_]
        if len(a) < 50: print(" ", k, "n", len(a)); continue
        print(f"  {k:36s} n={len(a):6d} | 13주 중앙 {np.median(a[:,0])*100:5.2f}% 평균 {a[:,0].mean()*100:5.2f}% | +10% 도달 {a[:,1].mean()*100:4.1f}% +20% 도달 {a[:,2].mean()*100:4.1f}% | -10% 이탈 {a[:,3].mean()*100:4.1f}% | 4주 안 20선 위 마감 {a[:,4].mean()*100:4.1f}%")
